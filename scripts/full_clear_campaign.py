"""Build a private calibrated bank, rehearse it, or stage one matched block of 64 attempts."""

import argparse
import json
import math
import os
import secrets
from pathlib import Path

import matched_campaign as campaign

from chowbench.v4.env import KitchenEnv
from chowbench.v4.generator import generate_level_kitchen, load_instance, save_instance
from chowbench.v4.heuristics import SequentialPolicy
from chowbench.v4.matched import online_plan
from chowbench.v4.runner import create_campaign, make_episode_id
from chowbench.v4.schema import (
    CLEAR_LEVELS,
    CLEAR_OUTPUT_LIMIT,
    CLEAR_PROTOCOL,
    CLEAR_VERSION,
    ToolCall,
    max_actions_for_n,
    semantic_sha256,
)
from chowbench.v4.verify import validate_certified_instance

BLOCKS = 15
PHASE_ONE_CAP = 30.0
SCORED_LEVELS = tuple(label for label in CLEAR_LEVELS if label != "L0")


def phase_roster():
    """Return the public, versioned tariff and request settings for the 16 models."""
    prices = campaign.read(campaign.ROOT / "docs/v4/full-clear-roster.json")
    if any(t["max_tokens"] != CLEAR_OUTPUT_LIMIT for t in prices["models"].values()):
        raise ValueError("Unexpected output limit")
    return prices


def phase_block(items, block):
    if type(block) is not int or not 1 <= block <= BLOCKS:
        raise ValueError("Block outside the draw")
    start = (block - 1) * len(CLEAR_LEVELS)
    # The serial control is generated and verified offline only.
    selected = items[start + 1 : start + len(CLEAR_LEVELS)]
    if len(selected) != len(SCORED_LEVELS):
        raise ValueError("Incomplete block")
    return selected


def build(bank: Path):
    """Freeze the draw before generation. Never select using model outcomes."""
    bank.mkdir(parents=True, exist_ok=False)
    seeds = secrets.SystemRandom().sample(range(1, 2**31), BLOCKS)
    (bank / "draw.json").write_text(json.dumps(seeds))
    rows = []
    for seed in seeds:
        for label, stage in CLEAR_LEVELS.items():
            k, cert = generate_level_kitchen(stage, seed, config_version=CLEAR_VERSION)
            save_instance(bank / "instances", k, cert)
            rows.append([label, k.instance_id, k.full_sha256, semantic_sha256(cert)])
        print(f"Generated {len(rows)} kitchens", flush=True)
    (bank / "bank.json").write_text(json.dumps(rows, indent=2) + "\n")
    print("Bank digest", semantic_sha256(rows))


def check_kitchen(k, cert, label):
    if (
        k.protocol != CLEAR_PROTOCOL
        or not cert
        or cert.get("level") != CLEAR_LEVELS[label]
        or validate_certified_instance(k, cert)
        or cert["witness_batches"] != [[a] for a in cert["witness_actions"]]
    ):
        raise ValueError(f"Invalid {label} certificate")
    cap = max_actions_for_n(len(k.orders))
    env = KitchenEnv(k, early_stop=True, max_actions=cap, max_turns=cap)
    for a in cert["witness_actions"]:
        env.step_batch([ToolCall(**a)])
    if not env.full_clear or env.burn_count or env.invalid_count:
        raise ValueError("Unclean reference replay")
    if any(
        state.served_tick != cert["diagnostics"]["serve_ticks_online"][oid]
        for oid, state in env.orders.items()
    ):
        raise ValueError("Incorrect calibration delivery times")
    if label != "L0":
        online_plan(k)
        return
    env = KitchenEnv(k, early_stop=True, max_actions=cap, max_turns=cap)
    policy = SequentialPolicy()
    policy.reset()
    ctx = env.static_context()
    while not env.terminated:
        before = env.served_count
        env.step_batch(policy.choose(ctx, env.dynamic_state()))
        if before != env.served_count and (
            env.hands or any(s.status != "FREE" for s in env.slots.values())
        ):
            raise ValueError("L0 carried work between orders")
    if not env.full_clear or env.burn_count or env.invalid_count:
        raise ValueError("L0 failed serial replay")


def audit(bank: Path):
    rows = campaign.read(bank / "bank.json")
    seeds = campaign.read(bank / "draw.json")
    if len(seeds) != BLOCKS or len(set(seeds)) != BLOCKS or len(rows) != BLOCKS * len(CLEAR_LEVELS):
        raise ValueError("Incomplete or duplicate draw")
    kitchens = []
    for i, (label, iid, digest, cert_digest) in enumerate(rows):
        block, offset = divmod(i, len(CLEAR_LEVELS))
        k, cert = load_instance(bank / "instances" / iid)
        if (
            label != tuple(CLEAR_LEVELS)[offset]
            or iid != k.instance_id
            or k.seed != seeds[block]
            or k.full_sha256 != digest
            or semantic_sha256(cert) != cert_digest
        ):
            raise ValueError(f"Bank changed at position {i}")
        check_kitchen(k, cert, label)
        kitchens.append(k)
    return kitchens


def prepare(args):
    offline = args.command == "rehearse"
    if (
        not math.isfinite(args.budget)
        or not 0 <= args.budget <= PHASE_ONE_CAP
        or (offline and args.budget)
    ):
        raise ValueError("Block cap must be $0–30, rehearsal must be $0")
    prices = phase_roster()
    prices.update(
        offline=offline,
        block=None if offline else args.block,
        phase="rehearsal" if offline else 1,
        bank_sha256=semantic_sha256(campaign.read(args.bank / "bank.json")),
    )
    kitchens = audit(args.bank)
    if not offline:
        # Only the explicitly selected block can enter the dispatch queue.
        kitchens = phase_block(kitchens, prices["block"])
    model_list = campaign.adapters(prices)
    if not offline and len(model_list) != 16:
        raise ValueError("Unexpected block roster")
    levels = list(CLEAR_LEVELS) * BLOCKS if offline else SCORED_LEVELS
    labels = {k.instance_id: level for k, level in zip(kitchens, levels, strict=True)}
    manifest = create_campaign(
        args.out,
        campaign_id=args.out.name,
        instances=kitchens,
        matched_levels=labels,
        adapters=model_list,
        pricing_snapshot=prices,
        campaign_cap_usd=args.budget,
        source_hash=campaign.source_digest(),
        split="rehearsal" if offline else "evaluation",
        instances_root=args.bank / "instances",
    )
    print(
        "Prepared",
        len(manifest["planned_episodes"]),
        "episodes. Manifest SHA256",
        semantic_sha256(manifest),
    )
    if offline:
        campaign.resume(args)


def check_phase_one(bank, manifest, prices):
    rows = campaign.read(bank / "bank.json")
    if (
        prices.get("phase") != 1
        or prices.get("offline") is not False
        or prices.get("bank_sha256") != semantic_sha256(rows)
        or not 0 < manifest["campaign_cap_usd"] <= PHASE_ONE_CAP
        or manifest.get("limit_policy") != "per_instance"
        or manifest.get("config_version") != CLEAR_VERSION
        or type(prices.get("block")) is not int
        or prices.get("protocol_variant") != phase_roster()["protocol_variant"]
        or prices["models"] != phase_roster()["models"]
        or manifest["model_setups"] != {a.name: a.metadata for a in campaign.adapters(prices)}
        or set(manifest["model_setups"]) != set(prices["models"])
        or len(prices["models"]) != 16
    ):
        raise ValueError("Incorrect block bank, roster, protocol or spending cap")
    planned = manifest["planned_episodes"]
    expected = {
        (label, iid, digest, cert_digest, model)
        for label, iid, digest, cert_digest in phase_block(rows, prices["block"])
        for model in prices["models"]
    }
    actual = {
        (
            e["matched_level"],
            e["instance_id"],
            e["instance_full_sha256"],
            e["validation_sha256"],
            e["model_setup_id"],
        )
        for e in planned
    }
    if len(planned) != len(expected) or actual != expected:
        raise ValueError("Expected one attempt per model on each scored kitchen of the selected block")
    kitchens = audit(bank)
    selected = {k.instance_id: k for k in phase_block(kitchens, prices["block"])}
    for entry in planned:
        k = selected[entry["instance_id"]]
        if (
            entry.get("primary") is not True
            or entry.get("attempt") != 0
            or entry.get("design") != CLEAR_PROTOCOL
            or entry.get("seed") != k.seed
            or entry.get("N") != len(k.orders)
            or entry.get("episode_id")
            != make_episode_id(manifest["campaign_id"], k.instance_id, entry["model_setup_id"])
        ):
            raise ValueError("Unexpected block episode metadata")


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("build", "audit", "rehearse", "prepare", "resume", "report"))
    p.add_argument("--bank", type=Path, required=True)
    p.add_argument("--out", type=Path)
    p.add_argument("--budget", type=float, default=0)
    p.add_argument("--block", type=int, default=1, choices=range(1, BLOCKS + 1))
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--approve-sha256")
    args = p.parse_args()
    if args.command != "prepare" and args.budget:
        p.error("Only prepare sets a budget. Resuming preserves the manifest cap.")
    if args.command == "build":
        build(args.bank)
    elif args.command == "audit":
        print("Clean witness and visible-state solutions:", len(audit(args.bank)))
    elif not args.out:
        p.error("Supply --out for this command")
    elif args.command in ("rehearse", "prepare"):
        prepare(args)
    elif campaign.read(args.out / "manifest.json")["protocol"] != CLEAR_PROTOCOL:
        p.error("Wrong protocol")
    elif args.command == "resume":
        campaign.resume(args)
    else:
        campaign.report(args)


if __name__ == "__main__":
    main()
