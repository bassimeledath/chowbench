"""Prepare, verify or explicitly resume one matched campaign with one spend ledger."""

import argparse
import hashlib
import json
import math
import os
import random
import sys
from collections import defaultdict
from itertools import combinations, pairwise
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chowbench.v4.adapters import ModelSpec, OpenRouterToolAdapter, PolicyAdapter
from chowbench.v4.env import KitchenEnv
from chowbench.v4.generator import load_instance
from chowbench.v4.heuristics import SequentialPolicy
from chowbench.v4.matched import SCORED, SETTINGS, online_plan
from chowbench.v4.metrics import wilson_ci95
from chowbench.v4.models import MODELS
from chowbench.v4.runner import SpendLedger, create_campaign, resume_campaign
from chowbench.v4.schema import (
    CLEAR_LEVELS,
    CLEAR_PROTOCOL,
    WAKE_PROTOCOL,
    ToolCall,
    max_actions_for_n,
    semantic_sha256,
)
from chowbench.v4.verify import validate_certified_instance, verify_campaign

ROSTER = ROOT / "docs/v4/matched-roster.json"


def read(path):
    return json.loads(path.read_text())


def source_digest():
    files = [
        Path(__file__),
        ROOT / "scripts/full_clear_campaign.py",
        # A downstream animation export cannot affect execution or invalidate a resume.
        *(f for f in sorted((ROOT / "src/chowbench/v4").glob("*.py")) if f.name != "replay.py"),
    ]
    return semantic_sha256({f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in files})


def panel(bank: Path, count: int):
    """Check every hash, common parent, online game limits and clean plan before spending."""
    if count <= 0:
        raise ValueError("Need at least one kitchen")
    by_level = {level: read(bank / f"{level}.json")["instances"][:count] for level in SETTINGS}
    if any(len(rows) != count for rows in by_level.values()):
        raise ValueError("Bank too small")
    kitchens, labels, seeds = [], {}, set()
    for j in range(count):
        anchor = by_level["L4"][j]
        seed = anchor["seed"]
        if seed in seeds:
            raise ValueError("Duplicate family")
        seeds.add(seed)
        for level, rows in by_level.items():
            row = rows[j]
            k, v = load_instance(bank / "instances" / row["instance_id"])
            sha = anchor["instance_full_sha256"]
            if (
                not v
                or k.protocol != WAKE_PROTOCOL
                or row["level"] != level
                or k.seed != seed
                or row["seed"] != seed
                or row["parent_sha256"] != sha
                or row["instance_full_sha256"] != k.full_sha256
                or v["level"] != ("L8" if level == "L4" else level)
                or (level != "L4" and v["parent_validation"]["instance_full_sha256"] != sha)
                or validate_certified_instance(k, v)
            ):
                raise ValueError(f"Invalid matched family at position {j}, {level}")
            cap = max_actions_for_n(len(k.orders))
            env = KitchenEnv(k, early_stop=True, max_actions=cap, max_turns=cap)
            for batch in v["witness_batches"]:
                env.step_batch([ToolCall(**action) for action in batch])
            if not env.full_clear or env.burn_count or env.invalid_count:
                raise ValueError(f"No clean replay at position {j}, {level}")
            if level != "L0":
                online_plan(k)
            kitchens.append(k)
            labels[k.instance_id] = level
    return kitchens, labels


class BoundedAdapter(OpenRouterToolAdapter):
    """Reserve a whole context at the pinned route's highest recorded tier per request."""

    @staticmethod
    def _base_spec(key, tariff, reasoning):
        return MODELS[key]

    def __init__(self, key, tariff, **kwargs):
        from dataclasses import replace

        effort = tariff["effort"]
        expected = {"effort": effort} if effort is not None else None
        base = self._base_spec(key, tariff, expected)
        if base.model_id != tariff["model_id"] or base.reasoning != expected:
            raise ValueError("Model configuration differs from the price snapshot")
        inp, out, read_rate, write = tariff["highest"]
        spec = replace(
            base,
            max_tokens=tariff.get("max_tokens", 16384),
            route_order=(tariff["route"],),
            input_price_per_m=tariff["rates"][0],
            output_price_per_m=tariff["rates"][1],
        )
        self.reserve = (
            math.ceil(
                (tariff["context"] * (max(inp, read_rate) + write) + spec.max_tokens * out) / 1e4
            )
            / 100
        )
        self.price_limit = {"prompt": inp, "completion": out, "request": 0}
        super().__init__(
            spec,
            extra_metadata={"reserve_usd": self.reserve, "max_price": self.price_limit},
            **kwargs,
        )

    def build_params(self):
        params = super().build_params()
        params["provider"]["max_price"] = self.price_limit
        return params

    def estimate_payload_reserve_usd(self, wire_body_bytes):
        return self.reserve

    def min_turn_reserve_usd(self):
        return self.reserve


class FullClearAdapter(BoundedAdapter):
    """Use the published run's payload-based reservation at the maximum pinned tariff."""

    @staticmethod
    def _base_spec(key, tariff, reasoning):
        return ModelSpec(
            key=key, model_id=tariff["model_id"], tier=tariff["tier"],
            input_price_per_m=tariff["rates"][0], output_price_per_m=tariff["rates"][1],
            reasoning=reasoning, temperature=None, tool_choice=tariff["tool_choice"],
            cache_policy=tariff["cache_policy"],
        )

    def __init__(self, key, tariff, **kwargs):
        super().__init__(key, tariff, **kwargs)
        self.tariff = tariff
        self._extra_metadata.update(
            batch_limit_per_reply=None,
            action_policy="sequential-unrestricted-v1",
            reserve_method="wire bytes with overhead and full completion at max tariff",
            reserve_usd=self.min_turn_reserve_usd(),
        )

    def estimate_payload_reserve_usd(self, wire_body_bytes):
        inp, out, read, write = self.tariff["highest"]
        # Include protocol overhead and a full-length output, rounded up to a mill.
        n = min(self.tariff["context"], len(wire_body_bytes) + 32768)
        return math.ceil((n * max(inp + write, read, write) + self.spec.max_tokens * out) / 1000) / 1000

    def min_turn_reserve_usd(self):
        return self.estimate_payload_reserve_usd(bytes(24000))


def adapters(prices):
    if prices["offline"]:
        return [PolicyAdapter(SequentialPolicy())]
    full_clear = prices.get("protocol_variant") == "ChowBench-64K-unrestricted-v1"
    cls = FullClearAdapter if full_clear else BoundedAdapter
    return [cls(key, t) for key, t in prices["models"].items()]


def prepare(args):
    if args.out.exists():
        raise FileExistsError(args.out)
    if not math.isfinite(args.budget) or args.budget < 0 or (args.offline and args.budget):
        raise ValueError("Use a nonnegative budget, zero for rehearsal")
    prices = read(args.roster)
    prices["offline"] = args.offline
    if not prices["models"]:
        raise ValueError("Empty roster")
    kitchens, labels = panel(args.bank, args.count)
    manifest = create_campaign(
        args.out,
        campaign_id=args.out.name,
        instances=kitchens,
        matched_levels=labels,
        adapters=adapters(prices),
        pricing_snapshot=prices,
        campaign_cap_usd=args.budget,
        source_hash=source_digest(),
        split="rehearsal" if args.offline else "evaluation",
        instances_root=args.bank / "instances",
    )
    print(
        "Prepared",
        len(manifest["planned_episodes"]),
        "episodes. Manifest SHA256",
        semantic_sha256(manifest),
    )


def resume(args):
    m = read(args.out / "manifest.json")
    prices = read(args.out / "pricing.json")
    if semantic_sha256(prices) != m["pricing_sha256"] or source_digest() != m["source_hash"]:
        raise ValueError("Pricing or code has changed")
    if not prices["offline"]:
        if args.approve_sha256 != semantic_sha256(m) or m["campaign_cap_usd"] <= 0:
            raise ValueError(
                "Live execution requires an explicitly selected manifest and positive cap"
            )
        if m["protocol"] == CLEAR_PROTOCOL:
            from full_clear_campaign import check_phase_one

            check_phase_one(args.bank, m, prices)
        # Refuse stale tariffs before any model requests.
        check_prices(prices)
    result = resume_campaign(
        args.out,
        instances_root=args.bank / "instances",
        adapters=adapters(prices),
        verbose=False,
        workers=args.workers,
    )
    print(result)


def check_prices(prices):
    import urllib.request

    for key, tariff in prices["models"].items():
        url = "https://openrouter.ai/api/v1/models/" + tariff["model_id"] + "/endpoints"
        with urllib.request.urlopen(url, timeout=20) as reply:
            items = json.load(reply)["data"]["endpoints"]
        route = next((x for x in items if x["tag"] == tariff["route"]), None)
        required = {"tools"}
        if tariff.get("effort") is not None:
            required.add("reasoning")
        if tariff.get("tool_choice") != "auto":
            required.add("tool_choice")
        if (
            not route
            or route["context_length"] != tariff["context"]
            or not required.issubset(route["supported_parameters"])
        ):
            raise ValueError(f"Route changed for {key}")
        p = route["pricing"]
        limit = tariff.get("max_tokens", 16384)
        if float(p.get("request", 0)) or (route.get("max_completion_tokens") or 0) < limit:
            raise ValueError(f"Unsupported request fee or output limit for {key}")
        for tier in [p, *p.get("overrides", [])]:
            for field, limit in zip(
                ("prompt", "completion", "input_cache_read", "input_cache_write"),
                tariff["highest"],
                strict=True,
            ):
                if float(tier.get(field, 0)) * 1e6 > limit + 1e-8:
                    raise ValueError(f"Price increase for {key} {field}")


def paired_difference(a, b):
    """Resample shared kitchen families, never individual orders or turns."""
    shared = sorted(a.keys() & b.keys())
    diffs = [a[key] - b[key] for key in shared]
    result = dict(n=len(shared), delta=mean(diffs) if diffs else None, ci95=None)
    if len(shared) >= 2:
        rng = random.Random(20261212)
        draws = sorted(sum(rng.choices(diffs, k=len(diffs))) / len(diffs) for _ in range(10000))
        result["ci95"] = [draws[249], draws[9749]]
    return result


def level_metrics(records, planned, *, offline):
    """One configuration and level. Failed workloads still consume resources."""
    n = len(records)
    successes = sum(r["full_clear"] for r in records)
    assigned = sum(r["requested"] for r in records)
    missed = [r["requested"] - r["served"] for r in records]
    turns = sum(r["turns"] for r in records)
    actions = sum(r["tool_calls"] for r in records)
    invalid = sum(r["invalids"] for r in records)
    costs = [r["cost_total"].get("reported_usd") for r in records]
    usd = (
        sum(costs)
        if n and not offline and None not in costs and all(r["cost_complete"] for r in records)
        else None
    )

    def ratio(total, denominator):
        return total / denominator if total is not None and denominator else None

    def tokens(key):
        if offline or not n or not all(r["usage_complete"] for r in records):
            return None
        values = [r["usage_total"].get(key) for r in records]
        return sum(values) if None not in values else None

    generated = tokens("output_tokens")
    return dict(
        planned=planned,
        n=n,
        missing=planned - n,
        clears=successes,
        full_success_rate=ratio(successes, n),
        full_success_wilson95=wilson_ci95(successes, n),
        missed_tasks_per_workload=ratio(sum(missed), n),
        one_miss_workloads=missed.count(1),
        usd_per_workload=ratio(usd, n),
        usd_per_success=ratio(usd, successes),
        output_tokens_per_workload=ratio(generated, n),
        output_tokens_per_success=ratio(generated, successes),
        output_tokens_per_assigned_task=ratio(generated, assigned),
        input_tokens_per_workload=ratio(tokens("input_tokens"), n),
        turns_per_workload=ratio(turns, n),
        turns_per_assigned_task=ratio(turns, assigned),
        attempts_per_turn=ratio(actions, turns),
        invalids=invalid,
        invalids_per_100_attempts=ratio(100 * invalid, actions),
        burns=sum(r["burns"] for r in records),
        empty_turns=sum(r["empty_turns"] for r in records),
        truncated_turns=sum(r["truncated_turns"] for r in records),
    )


def paired_success(a, b):
    """Use exactly the same families and display the discordant counts."""
    shared = a.keys() & b.keys()
    result = paired_difference(a, b)
    result["first_only"] = sum(a[k] and not b[k] for k in shared)
    result["second_only"] = sum(b[k] and not a[k] for k in shared)
    # Resampling identical differences cannot estimate uncertainty.
    if len({a[k] - b[k] for k in shared}) < 2:
        result["ci95"] = None
    return result


def report(args):
    out = args.out
    m = read(out / "manifest.json")
    verification = verify_campaign(out, instances_root=args.bank / "instances", write_reports=False)
    valid = {r["episode_id"] for r in verification["reports"] if r["scorable"]}
    offline = read(out / "pricing.json").get("offline", False)
    result = {"coverage": verification["counts"], "models": {}, "offline": offline}
    data = defaultdict(dict)
    logs = defaultdict(list)
    planned = defaultdict(int)
    for row in m["planned_episodes"]:
        key = row["model_setup_id"], row["matched_level"]
        planned[key] += 1
        name = row["episode_id"]
        if name not in valid:
            continue
        with (out / "episodes" / (name + ".jsonl")).open() as f:
            final = next(record for record in map(json.loads, f) if record["type"] == "final")
        # Calibrated stages share a seed block, not an identical parent workload.
        block = row["seed"] if m["protocol"] == CLEAR_PROTOCOL else row["parent_sha256"]
        data[key][block] = int(final["full_clear"])
        logs[key].append(final)
    if m["protocol"] == CLEAR_PROTOCOL:
        result["scored_levels"] = [label for label in CLEAR_LEVELS if label != "L0"]
        result["diagnostic_levels"] = ["L0"]
        result["headline"] = {}
    levels = CLEAR_LEVELS if m["protocol"] == CLEAR_PROTOCOL else SETTINGS
    for model in m["model_setups"]:
        cells = {
            level: level_metrics(logs[model, level], planned[model, level], offline=offline)
            for level in levels
        }
        if m["protocol"] == CLEAR_PROTOCOL:
            result["headline"][model] = {
                label: {
                    k: cells[label][k]
                    for k in (
                        "clears",
                        "n",
                        "missing",
                        "full_success_rate",
                        "full_success_wilson95",
                        "usd_per_success",
                    )
                }
                for label in result["scored_levels"]
            }
        cells["success_rate_drops"] = {
            f"{a} minus {b}": paired_success(data[model, a], data[model, b])
            for a, b in [("L2", "L4"), *pairwise(SCORED)]
        }
        result["models"][model] = cells
    result["paired_success_by_level"] = {
        level: {
            f"{a} minus {b}": paired_success(data[a, level], data[b, level])
            for a, b in combinations(sorted(m["model_setups"]), 2)
        }
        for level in levels
    }
    ledger = SpendLedger(out / "spend.jsonl", m["campaign_cap_usd"])
    result.update(
        paid=ledger.settled_usd,
        uncertain=ledger.uncertain_usd,
        reserved=sum(ledger.reservations.values()),
    )
    print(json.dumps(result, indent=2))


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "resume", "report"))
    parser.add_argument("--bank", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--roster", type=Path, default=ROSTER)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--budget", type=float, default=0)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--approve-sha256")
    args = parser.parse_args()
    if args.offline and args.command != "prepare":
        parser.error("The manifest determines offline mode after preparation")
    {"prepare": prepare, "resume": resume, "report": report}[args.command](args)


if __name__ == "__main__":
    main()
