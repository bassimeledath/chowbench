"""The one-command game, played offline with canned provider replies."""

import io
import json
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from chowbench.cli import main
from chowbench.play import find_model, play, report
from chowbench.v4.generator import generate_level_kitchen
from chowbench.v4.schema import CLEAR_LEVELS, CLEAR_VERSION


def provider(batches, bodies):
    """Send one batch of tool calls per request and keep waiting when they run out."""
    batches = iter(batches)

    def transport(body, timeout):
        bodies.append(body)
        batch = next(batches, [{"name": "wait", "arguments": {"seconds": 120}}])
        calls = [
            {"id": f"c{len(bodies)}_{i}", "type": "function",
             "function": {"name": c["name"], "arguments": json.dumps(c["arguments"])}}
            for i, c in enumerate(batch)
        ]
        return 200, {
            "id": "test", "model": body["model"],
            "choices": [{"finish_reason": "tool_calls", "message": {"role": "assistant", "tool_calls": calls}}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 10, "cost": 0.001},
        }

    return transport


class TestPlay(TestCase):
    def game(self, batches):
        bodies, text = [], io.StringIO()
        with TemporaryDirectory() as tmp, redirect_stdout(text):
            result = play("deepseek-v4.1-flash", "L1", 42, 1.0,
                          transport=provider(batches, bodies), out=Path(tmp))
            self.assertTrue(result["log"].exists())
            code = report(result)
        return result, bodies, text.getvalue(), code

    def test_solution_wins_with_the_scored_settings(self):
        _, solution = generate_level_kitchen(CLEAR_LEVELS["L1"], 42, config_version=CLEAR_VERSION)
        result, bodies, text, code = self.game(solution["witness_batches"])
        self.assertIsNone(result["runner_error"])
        self.assertTrue(result["full_clear"])
        self.assertEqual((result["served"], result["requested"], code), (4, 4, 0))
        self.assertAlmostEqual(result["spent_usd"], 0.001 * len(bodies))
        self.assertIn("WON", text)
        self.assertEqual(bodies[0]["model"], "deepseek/deepseek-v4.1-flash-1214")
        self.assertEqual(bodies[0]["max_tokens"], 65536)
        self.assertEqual(bodies[0]["reasoning"], {"effort": "high"})
        self.assertEqual(bodies[0]["provider"]["order"], ["deepinfra/fp8"])

    def test_waiting_loses_on_the_first_late_order(self):
        result, _, text, code = self.game([])
        self.assertFalse(result["full_clear"])
        self.assertEqual((result["terminal"], code), ("first_expiry", 0))
        self.assertIn("LOST (an order was late)", text)

    def test_refuses_before_spending(self):
        err = io.StringIO()
        with patch.dict("os.environ", OPENROUTER_API_KEY="unused"), redirect_stderr(err), patch(
            "urllib.request.urlopen", side_effect=AssertionError("network")
        ):
            self.assertEqual(main(["play", "--model", "opus-5.6", "--max-cost", "0.5"]), 1)
        self.assertIn("--max-cost", err.getvalue())

    def test_model_names(self):
        models = {"gpt-6-luna-medium": {}, "gpt-6.2-sol-medium": {}}
        self.assertEqual(find_model("Sol", models), "gpt-6.2-sol-medium")
        for bad in ("gpt", "nope"):
            with self.assertRaises(RuntimeError):
                find_model(bad, models)
