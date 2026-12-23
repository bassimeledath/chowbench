"""Offline checks for the matched family and certificate boundary."""

from copy import deepcopy
from dataclasses import replace
from unittest import TestCase

from chowbench.v4.exact_solver import replay_verify_witness
from chowbench.v4.matched import generate_matched_family
from chowbench.v4.schema import ToolCall
from chowbench.v4.verify import validate_certified_instance


class TestMatched(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.family = generate_matched_family(113001)

    def test_same_parent_and_timing(self):
        parent, cert = self.family["L4"]
        self.assertEqual(cert["level"], "L8")
        schedule = cert["diagnostics"]["serve_ticks_online"]
        for i, b in enumerate((18, 18, 9, 3), 1):
            k, v = self.family[f"L{i}"]
            self.assertEqual(validate_certified_instance(k, v), [])
            self.assertEqual(k.menu, parent.menu)
            self.assertEqual(k.capacities, parent.capacities)
            self.assertEqual(len(k.orders), 8 if i == 1 else 16)
            for j, o in enumerate(k.orders):
                self.assertEqual(
                    o, replace(parent.orders[j], deadline_tick=schedule[o.order_id] + 2 * b)
                )
            self.assertEqual(k.horizon_tick, max(o.deadline_tick for o in k.orders))
            self.assertEqual(
                {r.burn_window for r in k.ingredient_rules.values() if r.appliance}, {b}
            )
            calls = [ToolCall(**a) for a in v["witness_actions"]]
            self.assertTrue(replay_verify_witness(k, calls)["ok"])

    def test_strict_clean_inclusion(self):
        actions = [ToolCall(**a) for a in self.family["L4"][1]["witness_actions"]]
        self.assertEqual(actions[-1].name, "serve")
        for i, delay in enumerate((19, 7), 2):
            later = actions[:-1] + [ToolCall("wait", {"seconds": delay}), actions[-1]]
            self.assertTrue(replay_verify_witness(self.family[f"L{i}"][0], later)["ok"])
            self.assertFalse(replay_verify_witness(self.family[f"L{i + 1}"][0], later)["ok"])

    def test_reject_unrelated_or_corrupt_sidecars(self):
        k, v = self.family["L2"]
        for key in (
            "parent",
            "parent_validation",
            "witness_actions",
            "witness_batches",
            "requested",
        ):
            with self.subTest(key=key):
                bad = deepcopy(v)
                bad[key] = {}
                self.assertTrue(validate_certified_instance(k, bad))
        self.assertTrue(validate_certified_instance(k, dict(v, level="L3")))
        altered = replace(k, horizon_tick=k.horizon_tick + 1)
        rewritten = dict(
            v, instance_id=altered.instance_id, instance_full_sha256=altered.full_sha256
        )
        self.assertTrue(validate_certified_instance(altered, rewritten))

    def test_serial_control_keeps_the_entire_short_kitchen(self):
        k, cert = self.family["L0"]
        short, _ = self.family["L1"]
        shift = k.horizon_tick - short.horizon_tick
        self.assertGreater(shift, 0)
        self.assertEqual(
            k,
            replace(
                short,
                horizon_tick=k.horizon_tick,
                orders=tuple(
                    replace(o, deadline_tick=o.deadline_tick + shift) for o in short.orders
                ),
            ),
        )
        self.assertEqual(validate_certified_instance(k, cert), [])
        bad = deepcopy(cert)
        bad["requested"]["deadline_pad"] -= 1
        self.assertTrue(validate_certified_instance(k, bad))

    def test_reliability_and_resource_denominators(self):
        import sys
        from pathlib import Path

        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        import matched_campaign as campaign

        win = dict(
            requested=16,
            served=16,
            full_clear=True,
            turns=8,
            tool_calls=40,
            invalids=1,
            burns=0,
            empty_turns=0,
            truncated_turns=0,
            usage_total=dict(input_tokens=800, output_tokens=400),
            usage_complete=True,
            cost_total=dict(reported_usd=2),
            cost_complete=True,
        )
        loss = dict(
            win,
            served=15,
            full_clear=False,
            turns=4,
            tool_calls=10,
            cost_total=dict(reported_usd=1),
        )
        cell = campaign.level_metrics([win, loss], 3, offline=False)
        self.assertEqual(cell["missing"], 1)
        self.assertEqual(cell["full_success_rate"], 0.5)
        self.assertEqual(cell["missed_tasks_per_workload"], 0.5)
        self.assertEqual(cell["one_miss_workloads"], 1)
        self.assertEqual(cell["usd_per_workload"], 1.5)
        self.assertEqual(cell["usd_per_success"], 3)
        self.assertEqual(cell["output_tokens_per_success"], 800)
        self.assertEqual(cell["output_tokens_per_assigned_task"], 25)
        self.assertEqual(cell["turns_per_workload"], 6)
        self.assertEqual(cell["turns_per_assigned_task"], 12 / 32)
        self.assertEqual(cell["invalids_per_100_attempts"], 4)
        self.assertIsNone(campaign.level_metrics([loss], 1, offline=False)["usd_per_success"])
        incomplete = dict(loss, cost_complete=False, usage_complete=False)
        cell = campaign.level_metrics([win, incomplete], 2, offline=False)
        self.assertIsNone(cell["usd_per_success"])
        self.assertIsNone(cell["output_tokens_per_workload"])
        pair = campaign.paired_success({1: 1, 2: 0, 3: 1}, {1: 0, 2: 1, 4: 0})
        self.assertEqual((pair["n"], pair["first_only"], pair["second_only"]), (2, 1, 1))
        self.assertEqual(pair["delta"], 0)

    def test_matched_rehearsal_and_live_guard(self):
        import io
        import json
        import sys
        import tempfile
        from argparse import Namespace
        from contextlib import redirect_stdout
        from pathlib import Path
        from unittest.mock import patch

        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        import matched_campaign as campaign
        import run_v4

        with tempfile.TemporaryDirectory() as tmp:
            bank = Path(tmp) / "bank"
            args = Namespace(
                bank=bank,
                out=bank / "dry",
                count=1,
                budget=0,
                roster=campaign.ROSTER,
                offline=True,
                workers=1,
                start_seed=113001,
                seeds_per_level=1,
                approve_sha256=None,
            )
            with patch.object(run_v4, "generate_matched_family", return_value=self.family):
                run_v4.cmd_build_matched(Namespace(**{**vars(args), "out": bank}))
            campaign.prepare(args)
            campaign.resume(args)
            campaign.resume(args)
            result = io.StringIO()
            with redirect_stdout(result):
                campaign.report(args)
            report = json.loads(result.getvalue())
            self.assertEqual(report["coverage"]["scorable"], 5)
            self.assertEqual(report["paid"], 0)
            model = report["models"]["policy:sequential"]
            self.assertEqual(model["L0"]["clears"], 1)
            self.assertNotIn("score", model)
            self.assertEqual(model["L0"]["full_success_rate"], 1)
            self.assertIsNone(model["L0"]["output_tokens_per_success"])
            self.assertEqual(model["success_rate_drops"]["L2 minus L4"]["n"], 1)
            from chowbench.v4.index import build_index, query_cell_summary
            from chowbench.v4.metrics import format_markdown_report, summarize_from_db

            db = build_index([args.out], bank / "instances", bank / "index.sqlite")
            summary = summarize_from_db(db)
            self.assertEqual(
                {c["matched_level"] for c in query_cell_summary(db)}, set(campaign.SETTINGS)
            )
            self.assertEqual(len(summary["cells"]), 5)
            self.assertNotIn("L8 (", format_markdown_report(summary))
            self.assertEqual(
                campaign.paired_difference({1: 0.5, 2: 0.6}, {2: 0.1, 3: 0.1}),
                dict(n=1, delta=0.5, ci95=None),
            )
            # A missing episode is absent from both the level and its matched pairs.
            missing = next(
                r
                for r in campaign.read(args.out / "manifest.json")["planned_episodes"]
                if r["matched_level"] == "L3"
            )
            path = args.out / "episodes" / (missing["episode_id"] + ".jsonl")
            path.rename(path.with_suffix(".held"))
            result = io.StringIO()
            with redirect_stdout(result):
                campaign.report(args)
            partial = json.loads(result.getvalue())["models"]["policy:sequential"]
            self.assertEqual(partial["success_rate_drops"]["L2 minus L3"]["n"], 0)
            self.assertIsNone(partial["L3"]["full_success_rate"])
            self.assertEqual(partial["L3"]["missing"], 1)
            self.assertEqual(partial["L3"]["n"], 0)

            # Avoid ambiguity when L1 and L2 share identical observations at t=0.
            joined = [
                campaign.read(bank / f"{level}.json")["instances"][0] for level in campaign.SETTINGS
            ]
            (bank / "all.json").write_text(json.dumps({"instances": joined}))
            with redirect_stdout(io.StringIO()):
                run_v4.cmd_run_baselines(
                    Namespace(
                        bank=bank / "all.json",
                        instances_dir=bank / "instances",
                        campaign_dir=bank / "baselines",
                        campaign_id="test",
                        policies="offline_witness",
                        workers=1,
                        split="dev",
                    )
                )
            baseline = summarize_from_db(bank / "baselines" / "index.sqlite")
            self.assertEqual([x["clears"] for x in baseline["cells"]], [1] * 5)
            args.out = bank / "preview"
            args.offline = False
            campaign.prepare(args)
            m = campaign.read(args.out / "manifest.json")
            self.assertEqual(len(m["planned_episodes"]), 60)
            args.approve_sha256 = campaign.semantic_sha256(m)
            with patch.object(campaign, "check_prices") as check:
                with self.assertRaisesRegex(ValueError, "positive cap"):
                    campaign.resume(args)
                check.assert_not_called()
            p = args.out / "pricing.json"
            p.write_text("{}")
            with self.assertRaisesRegex(ValueError, "Pricing or code"):
                campaign.resume(args)

    def test_wait_is_progress_and_wakes_at_first_arrival(self):
        from chowbench.v4.env import KitchenEnv

        k, _ = self.family["L1"]
        env = KitchenEnv(k, early_stop=True, max_turns=240, max_actions=240)
        for _ in range(13):
            env.step_batch([ToolCall("wait", {"seconds": 1})])
        self.assertFalse(env.terminated)
        event = env.step_batch(
            [ToolCall("wait", {"seconds": 100}), ToolCall("wait", {"seconds": 1})]
        )
        self.assertEqual((event.end_tick, event.cancel_cause), (76, "order_arrived"))
        self.assertEqual(event.actions[-1].status, "cancelled")

    def test_short_certificate_requires_live_policy(self):
        k, original = self.family["L1"]
        bad = deepcopy(original)
        # A second feasible trace is insufficient to authenticate the named controller.
        actions = bad["witness_actions"]
        actions.insert(-1, {"name": "wait", "arguments": {"seconds": 1}})
        bad["witness_batches"] = [[a] for a in actions]
        bad["witness_replay"] = replay_verify_witness(k, [ToolCall(**a) for a in actions])
        self.assertTrue(bad["witness_replay"]["ok"])
        self.assertIn("online controller", str(validate_certified_instance(k, bad)))
