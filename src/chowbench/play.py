"""Play one kitchen with a model under the scored rules: ``chowbench play --model opus-5.6``.

This is the quickest way to try ChowBench. It uses the prompt, tools, settings and provider
route of the published run, but one game on a public seed is not a benchmark result.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROSTER = ROOT / "docs/v4/full-clear-roster.json"
LOSSES = {
    "first_expiry": "an order was late",
    "timeout": "the kitchen closed before every order was served",
    "harness_limit": "it ran out of tool calls",
    "stalled": "it stopped making progress",
    "context_overflow": "the conversation outgrew the model's context window",
}


def find_model(name: str, models: dict) -> str:
    """Accept a full roster key or any part of one that matches a single model."""
    matches = [name] if name in models else [key for key in models if name.lower() in key]
    if len(matches) != 1:
        problem = "matches more than one model" if matches else "is not in the roster"
        raise RuntimeError(f"{name!r} {problem}. Choose from:\n  " + "\n  ".join(matches or models))
    return matches[0]


def play(model: str, level: str, seed: int, max_cost: float, *, transport=None, out: Path | None = None) -> dict:
    if not ROSTER.exists():
        raise RuntimeError("Run this from a clone of the repository installed with pip install -e '.[v4]'")
    sys.path.insert(0, str(ROOT / "scripts"))
    from matched_campaign import FullClearAdapter

    from .v4.exact_solver import ORTOOLS_VERSION
    from .v4.generator import generate_level_kitchen
    from .v4.runner import SpendLedger, run_episode
    from .v4.schema import CLEAR_LEVELS, CLEAR_VERSION, max_actions_for_n

    if ORTOOLS_VERSION is None:
        raise RuntimeError("Generating a kitchen needs OR-Tools. Install it with pip install -e '.[v4]'")
    models = json.loads(ROSTER.read_text())["models"]
    key = find_model(model, models)

    class Narrator(FullClearAdapter):
        """Print one line per reply so a long game doesn't look stuck."""

        def execute_turn(self, **kwargs):
            reply = super().execute_turn(**kwargs)
            moves = len(reply.calls)
            usd = reply.cost.get("reported_usd")
            cost = "" if usd is None else f", ${usd:.4f}"
            print(
                f"  {kwargs['tick']:>4}s  reply {kwargs['turn']}: "
                f"{moves} tool call{'' if moves == 1 else 's'}{cost}", flush=True,
            )
            return reply

    adapter = Narrator(key, models[key], transport=transport)
    # Check everything that can fail before generating a kitchen or spending anything.
    adapter.ensure_ready()
    worst = adapter.min_turn_reserve_usd()
    if worst > max_cost:
        raise RuntimeError(
            f"One reply from {key} could cost up to ${worst:.2f}, which is over the "
            f"${max_cost:.2f} limit. Raise it with --max-cost."
        )
    print(f"Generating a Level {level[1:]} kitchen (seed {seed})...", flush=True)
    kitchen, _ = generate_level_kitchen(CLEAR_LEVELS[level], seed, config_version=CLEAR_VERSION)
    print(f"{key} has {len(kitchen.orders)} orders to serve. The clock stops while it thinks.", flush=True)

    name = f"{key}-{level}-seed{seed}-{time.strftime('%Y%m%d-%H%M%S')}"
    folder = (out or ROOT / "runs/play") / name
    limit = max_actions_for_n(len(kitchen.orders))
    ledger = SpendLedger(folder / "spend.jsonl", max_cost)
    result = run_episode(
        episode_id=name, campaign_id="play", instance=kitchen, adapter=adapter,
        episode_path=folder / "game.jsonl", ledger=ledger, max_actions=limit, max_turns=limit,
    )
    result.update(model=key, level=level, seed=seed, spent_usd=ledger.settled_usd,
                  unconfirmed_usd=ledger.uncertain_usd, log=folder / "game.jsonl")
    return result


def report(result: dict) -> int:
    error = result["runner_error"]
    if error:
        print(f"\nThe game stopped early and doesn't count: {error}", file=sys.stderr)
    else:
        won = result["full_clear"]
        reason = "" if won else f" ({LOSSES.get(result['terminal'], result['terminal'])})"
        print(f"\n{'WON' if won else 'LOST'}{reason}")
    print(
        f"Served {result['served']}/{result['requested']} orders with {result['actions']} tool calls "
        f"in {result['turns']} replies for ${result['spent_usd']:.4f}"
    )
    if result["unconfirmed_usd"]:
        print(f"The provider didn't confirm every charge. It could be up to ${result['unconfirmed_usd']:.4f} more.")
    print(f"Log: {result['log']}")
    return 1 if error else 0
