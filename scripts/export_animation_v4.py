"""Project an already verified private v4 log into a standalone animation timeline.

This reader never runs a policy or advances the game. The verification receipt must
come from the trusted local campaign directory, never from a replay uploader.
"""

import argparse
import hashlib
import json
import sys
from itertools import groupby
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from chowbench.v4.env import VALID_TOOLS, apply_changes_to_flat_state  # noqa: E402
from chowbench.v4.schema import (  # noqa: E402
    LOG_SCHEMA,
    STATION_COORDS,
    state_at_tick_sha256,
)


def snapshot(state, orders):
    """Only include objects on screen. A ticket first appears on its arrival."""
    chef = state["chef"]
    objects = {**state["items"], **state["dishes"]}
    held = [dict(id=key, **objects[key]) for key in chef["hands"]]
    slots = []
    for sid, slot in state["slots"].items():
        item = state["items"].get(slot["item"], {})
        slots.append(dict(slot_id=sid, ingredient=item.get("ingredient"), **slot))
    visible = [
        dict(orders[oid], status=row["status"])
        for oid, row in state["orders"].items()
        if row["status"] != "PENDING"
    ]
    return dict(chef={**chef, "hands": held}, slots=slots, orders=visible)


def public_action(action):
    keys = ("call_id", "start_tick", "end_tick", "status", "reason_code")
    result = {key: action[key] for key in keys}
    result["name"] = action["name"] if action["name"] in VALID_TOOLS else "unknown"
    # Unexecuted and malformed calls can contain arbitrary model-generated text.
    if action["status"] == "done":
        result["arguments"] = action["arguments"]
    return result


def project(episode: Path):
    report_path = episode.parent.parent / "verification" / (episode.stem + ".json")
    report = json.loads(report_path.read_text())
    raw = episode.read_bytes()
    if (
        report.get("scorable") is not True
        or report.get("verified") is not True
        or report.get("episode_file_sha256") != hashlib.sha256(raw).hexdigest()
    ):
        raise ValueError("A matching verified, scorable episode is required")
    records = map(json.loads, raw.splitlines())
    meta, ref, initial = next(records), next(records), next(records)
    if (
        [r.get("type") for r in (meta, ref, initial)] != ["meta", "kitchen_ref", "initial_state"]
        or meta["log_schema"] != LOG_SCHEMA
        or meta["episode_id"] != report["episode_id"]
    ):
        raise ValueError("Unsupported episode header")
    kitchen = ref["kitchen"]
    orders = {order["order_id"]: order for order in kitchen["orders"]}
    state = initial["state"]
    frames, turns, changes = [], [], []
    final = None

    def flush():
        nonlocal state
        # Sequence order breaks ties. Do not collapse an event into the next action
        # when they happen at the same simulation tick.
        for (tick, cause), group in groupby(changes, key=lambda row: (row[1], row[8])):
            rows = list(group)
            state = apply_changes_to_flat_state(state, rows)
            if any(row[2] != "agent" for row in rows):
                frames.append(
                    dict(tick=tick, seq=rows[-1][0], cause=cause, **snapshot(state, orders))
                )
        changes.clear()

    for record in records:
        kind = record["type"]
        if kind == "change":
            changes.append(record["row"])
        elif kind in ("turn_result", "final"):
            flush()
            tick = record["tick_after"] if kind == "turn_result" else record["tick"]
            if state_at_tick_sha256(tick, state) != record["state_at_tick_sha256"]:
                raise ValueError("Change stream disagrees with the saved state")
            if kind == "final":
                final = record
                break
            turns.append(
                {
                    **{
                        k: record[k]
                        for k in ("turn", "start_tick", "tick_after", "events", "cancel_cause")
                    },
                    "actions": [public_action(a) for a in record["actions"]],
                }
            )
    if final is None or next(records, None) is not None:
        raise ValueError("Missing or misplaced terminal record")
    return {
        "schema": "kr-animation-v1",
        "protocol": meta["protocol"],
        "model": meta["model_setup_id"],
        "kitchen_id": meta["instance_full_sha256"],
        "grid_size": meta["physics"]["grid_size"],
        "stations": STATION_COORDS,
        "menu": kitchen["menu"],
        "ingredient_rules": kitchen["ingredient_rules"],
        "capacities": kitchen["capacities"],
        "frames": frames,
        "turns": turns,
        "result": {k: final[k] for k in ("tick", "terminal", "served", "requested", "full_clear")},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    doc = project(args.episode)
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(doc, out, separators=(",", ":"), allow_nan=False)
        out.write("\n")
