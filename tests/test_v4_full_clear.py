"""End-to-end full-clear checks. No provider connections or credentials."""

import io
import json
import sys
from argparse import Namespace
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from chowbench.v4.env import KitchenEnv
from chowbench.v4.generator import load_instance
from chowbench.v4.index import build_index
from chowbench.v4.metrics import format_markdown_report, summarize_from_db
from chowbench.v4.replay import build_v4_replay_from_jsonl
from chowbench.v4.schema import CLEAR_RULES, WAKE_RULES, ToolCall, semantic_sha256
from chowbench.v4.verify import verify_campaign

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import export_animation_v4 as animation  # noqa: E402
import full_clear_campaign as phase  # noqa: E402
import matched_campaign as campaign  # noqa: E402


def wait():
    return ToolCall("wait", {"seconds": 120})


class TestFullClear(TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.bank = Path(temp.name) / "test"
        with (
            patch.object(phase, "BLOCKS", 2),
            patch("secrets.SystemRandom.sample", return_value=[71419, 71420]),
        ):
            phase.build(cls.bank)
        rows = campaign.read(cls.bank / "bank.json")
        cls.instances = [load_instance(cls.bank / "instances" / r[1]) for r in rows]

    def test_full_clear_keeps_long_batches_and_legacy_still_caps_them(self):
        from chowbench.v4.adapters import _parse_assistant_message, build_followup_delta
        from chowbench.v4.schema import CLEAR_PROTOCOL

        msg = {"tool_calls": [
            {"id": f"w{i}", "type": "function",
             "function": {"name": "wait", "arguments": '{"seconds":1}'}}
            for i in range(17)
        ]}
        self.assertEqual(len(_parse_assistant_message(msg)[0]), 8)
        calls, history, errors = _parse_assistant_message(msg, protocol=CLEAR_PROTOCOL)
        self.assertFalse(errors)
        self.assertEqual(len(history["tool_calls"]), 17)
        env = KitchenEnv(self.instances[1][0])
        self.assertNotIn("max_batch_calls", env.static_context())
        self.assertEqual(len(env.step_batch(calls).actions), 17)
        delta = build_followup_delta({}, [], env.dynamic_state(), protocol=CLEAR_PROTOCOL)
        self.assertIn("one or more tools", delta[-1]["content"])
        self.assertNotIn("1 to 8", CLEAR_RULES)

    def test_replay_edits_do_not_invalidate_execution(self):
        before = campaign.source_digest()
        real = Path.read_bytes

        def changed(path):
            if path.name in ("replay.py", "export_animation_v4.py", "app.js", "run_v4.py"):
                return b"visual edit"
            return real(path)

        with patch.object(Path, "read_bytes", changed):
            self.assertEqual(campaign.source_digest(), before)
        with patch.object(
            Path, "read_bytes", lambda path: b"new engine" if path.name == "env.py" else real(path)
        ):
            self.assertNotEqual(campaign.source_digest(), before)

    def test_calibrated_stages(self):
        self.assertNotIn("Order completion rate", CLEAR_RULES)
        self.assertIn("Order completion rate", WAKE_RULES)
        self.assertIn("no partial credit", CLEAR_RULES)
        self.assertEqual(
            [
                (len(k.orders), c["requested"]["burn_window"], c["requested"]["deadline_pad"])
                for k, c in self.instances
            ],
            [(2, 18, 32), (4, 12, 26), (8, 6, 15), (12, 4, 10), (16, 3, 6)] * 2,
        )
        with self.assertRaises(ValueError):
            phase.check_kitchen(*self.instances[2], "L3")

    def test_expiry_interrupts_wait_and_invalid_penalty(self):
        k, _ = self.instances[0]
        for seconds, call in [(5, wait()), (1, ToolCall("invalid", {}))]:
            custom = replace(k, orders=(replace(k.orders[0], deadline_tick=seconds), k.orders[1]))
            env = KitchenEnv(custom)
            self.assertFalse(env.terminated)
            step = env.step_batch([call, wait()])
            self.assertEqual((env.terminal_reason, env.tick), ("first_expiry", seconds))
            self.assertEqual(step.actions[1].status, "cancelled")
            self.assertEqual(env.action_count, 1)
            self.assertEqual(env.orders["O2"].status, "ACTIVE")
            with self.assertRaises(RuntimeError):
                env.step_batch([wait()])
        env = KitchenEnv(k)
        env.step_batch([ToolCall("invalid", {})])
        self.assertFalse(env.terminated)

    def test_arrival_interrupts_wait_and_serve_wins_deadline_tie(self):
        k, _ = self.instances[1]
        arrival = min(o.arrival_tick for o in k.orders if o.arrival_tick)
        env = KitchenEnv(k)
        step = env.step_batch([wait(), wait()])
        self.assertEqual((step.end_tick, step.cancel_cause), (arrival, "order_arrived"))
        k, c = self.instances[0]
        orders = tuple(
            replace(o, deadline_tick=c["diagnostics"]["serve_ticks_online"][o.order_id])
            for o in k.orders
        )
        env = KitchenEnv(
            replace(k, orders=orders, horizon_tick=max(o.deadline_tick for o in orders))
        )
        for a in c["witness_actions"]:
            env.step_batch([ToolCall(**a)])
        self.assertEqual(env.terminal_reason, "full_clear")

    @patch.object(phase, "BLOCKS", 2)
    def test_phase_guard_billing_replay_resume_and_report(self):
        args = Namespace(
            command="prepare",
            bank=self.bank,
            out=self.bank / "trial",
            workers=8,
            block=2,
            budget=30.01,
            approve_sha256=None,
        )
        with self.assertRaises(ValueError):
            phase.prepare(args)
        args.budget = 30
        phase.prepare(args)
        manifest = campaign.read(args.out / "manifest.json")
        prices = campaign.read(args.out / "pricing.json")
        planned = manifest["planned_episodes"]
        self.assertEqual(len(planned), 64)
        self.assertEqual({row["matched_level"] for row in planned}, {"L1", "L2", "L3", "L4"})
        self.assertEqual(len(manifest["model_setups"]), 16)
        self.assertTrue(all(m["batch_limit_per_reply"] is None for m in manifest["model_setups"].values()))
        self.assertEqual({e["seed"] for e in planned}, {71420})
        self.assertEqual({m["max_tokens"] for m in manifest["model_setups"].values()}, {65536})
        with self.assertRaises(ValueError):
            phase.check_phase_one(self.bank, manifest, dict(prices, block=1))
        for extra in [planned[:-1], planned + [planned[0]], planned[:-1] + [planned[0]]]:
            with self.assertRaises(ValueError):
                phase.check_phase_one(self.bank, dict(manifest, planned_episodes=extra), prices)
        with patch.object(campaign, "check_prices") as check:
            with self.assertRaisesRegex(ValueError, "explicitly selected"):
                campaign.resume(args)
            check.assert_not_called()
        args.approve_sha256 = semantic_sha256(manifest)
        calls = []

        def fake(payload, timeout):
            self.assertIn("no per-turn limit", str(payload["messages"][0]["content"]))
            self.assertNotIn("max_batch_calls", str(payload["messages"][0]["content"]))
            self.assertEqual(payload["max_tokens"], 65536)
            provider = payload["model"].split("/")[0]
            if provider == "nvidia":
                self.assertNotIn("reasoning", payload)
            else:
                effort = "high" if provider == "deepseek" else "medium"
                self.assertEqual(payload["reasoning"]["effort"], effort)
            calls.append(payload["model"])
            return 200, {
                "model": payload["model"],
                "choices": [
                    {
                        "finish_reason": "tool_calls",
                        "message": {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": f"tc_{len(calls)}_{i}",
                                    "type": "function",
                                    "function": {"name": "wait", "arguments": '{"seconds":120}'},
                                }
                                for i in range(17)
                            ],
                        },
                    }
                ],
                "usage": {
                    "prompt_tokens": 100,
                    "completion_tokens": 25,
                    "cost": 0.002,
                    "prompt_tokens_details": {"cached_tokens": 70},
                },
            }

        models = campaign.adapters(prices)
        for model in models:
            model._transport = fake
        with (
            patch.object(campaign, "check_prices"),
            patch.object(campaign, "adapters", return_value=models),
            patch("urllib.request.urlopen", side_effect=AssertionError("network")),
        ):
            campaign.resume(args)
            n = len(calls)
            self.assertGreaterEqual(n, 64)
            campaign.resume(args)
            self.assertEqual(len(calls), n)
        result = verify_campaign(args.out, instances_root=self.bank / "instances")
        self.assertEqual(
            result["counts"]["scorable"],
            64,
            [r["errors"] for r in result["reports"] if not r["scorable"]][:1],
        )
        self.assertEqual({r["terminal"] for r in result["reports"]}, {"first_expiry"})
        log = Path(result["reports"][0]["episode_path"])
        replay = build_v4_replay_from_jsonl(log)
        self.assertEqual(replay["meta"]["terminal"], "first_expiry")
        self.assertEqual(replay["frames"][-1]["actions"][-1]["status"], "cancelled")
        with patch.object(KitchenEnv, "step_batch", side_effect=AssertionError("re-execution")):
            timeline = animation.project(log)
        self.assertEqual(timeline["result"]["terminal"], "first_expiry")
        self.assertEqual(timeline["turns"][-1]["actions"][-1]["status"], "cancelled")
        self.assertEqual(timeline["frames"][-1]["tick"], timeline["result"]["tick"])
        self.assertTrue(
            all(
                o["arrival_tick"] <= f["tick"] and o["status"] != "PENDING"
                for f in timeline["frames"]
                for o in f["orders"]
            )
        )
        for field in (
            "seed",
            "model_response",
            "request_id",
            "provider_call_id",
            "reasoning_details",
        ):
            self.assertNotIn('"' + field + '"', json.dumps(timeline))
        original = log.read_bytes()
        try:
            log.write_bytes(original + b" ")
            with self.assertRaisesRegex(ValueError, "verified"):
                animation.project(log)
        finally:
            log.write_bytes(original)
        final = json.loads(log.read_text().splitlines()[-1])
        self.assertAlmostEqual(final["cost_total"]["reported_usd"], 0.002 * final["turns"])
        self.assertEqual(final["usage_total"]["cache_read_tokens"], 70 * final["turns"])
        output = io.StringIO()
        with redirect_stdout(output):
            campaign.report(args)
        report = json.loads(output.getvalue())
        self.assertAlmostEqual(report["paid"], n * 0.002)
        self.assertEqual(report["reserved"], 0)
        for levels in report["headline"].values():
            self.assertEqual(list(levels), ["L1", "L2", "L3", "L4"])
            for cell in levels.values():
                self.assertEqual(cell["full_success_rate"], 0)
                self.assertIsNone(cell["usd_per_success"])
        db = build_index([args.out], self.bank / "instances", self.bank / "trial.sqlite")
        markdown = format_markdown_report(summarize_from_db(db))
        self.assertIn("USD per successful kitchen", markdown)
        self.assertNotIn("L0 (diagnostic)", markdown)
        self.assertNotIn("USD / Srv", markdown)
