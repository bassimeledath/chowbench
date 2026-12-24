<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/chowbench-logo-dark.svg">
  <img src="assets/chowbench-logo.png" alt="ChowBench" width="360">
</picture>

**How complex a job can an AI agent reliably finish, and what does it cost?**

ChowBench puts one AI agent in charge of a kitchen. It uses tools to prepare dishes, juggles orders as they arrive and decides what can wait. Serve 15 orders perfectly and miss the 16th by a second, and the whole kitchen fails.

[Results](#results) · [Game and rules](#game-and-rules) · [Calibration](#calibration) · [Try it](#try-it) · [Submit results](#submit-results) · [Contribute](#contribute)

[![Four agents playing the same Level 1 kitchen. GPT-6.2 Sol and Claude Opus 5.5 are on top, with Gemini 4 Neon and DeepSeek V4.1 Flash below. Each panel shows the current tool call, orders served and game clock.](assets/chowbench-replay.webp)](https://www.bassimeledath.com/images/blog/chowbench/kitchens.mp4)

*Four models, same Level 1 kitchen. [Watch the full replay (42 seconds)](https://www.bassimeledath.com/images/blog/chowbench/kitchens.mp4).*

## Results

We ran **16 models across 960 games**. At each level, every model played the same 15 kitchens once. One missed order ends the game.

[![ChowBench results for 16 models across four levels. Opus 5.6 had the highest Level 4 win rate at 53%. DeepSeek V4.1 Flash had the lowest cost per win at every level.](assets/chowbench-results.png)](assets/chowbench-results.png)

[Results CSV with 95% Wilson intervals](docs/chowbench-results.csv) · [Model settings](docs/v4/full-clear-roster.json) · [Replays](ui/buttercup/README.md)

- **Win rate** = games in which every order was served on time ÷ games played.
- **Cost per win** = total API spend on wins and losses ÷ wins. A dash means the model never won at that level.

Read the two together. On Level 4, DeepSeek V4.1 Flash cost 37¢ per win and Claude Opus 5.6 cost $1.49. Flash won 7% of games and Opus won 53%. On Level 2, GPT-6.2 Sol and Gemini 4 Neon both won every game, so the cost difference is easier to interpret. A win cost 83¢ with Sol and 43¢ with Neon.

<details>
<summary>Evaluation settings and limitations</summary>

We requested medium reasoning for 13 models, high for both DeepSeek models, and the provider default for Nemotron. Effort labels vary across providers. Each response could contain up to 65,536 output tokens, including reasoning where applicable. The harness imposed no separate limit on the number of tool calls per response.

The table includes 378 wins across 23,345 model responses. We counted charges for truncated replies, cache reads and writes, and all losing games. We excluded unscored infrastructure interruptions and reconciled their charges separately. The first missed order ends a game, so a fast failure can be cheap. Cost per win measures observed spend across this workload. It does not predict the cost of retrying a particular kitchen.

One win moves the rate by 6.7 percentage points. The [protocol](docs/v4/FULL_CLEAR.md) explains level selection, stopping rules and what the sample can support.

</details>

## Game and rules

The agent sees the menu, active orders and deadlines, its four hand slots, the appliances and the game clock. It receives text and tool schemas. Future orders, the level number and the reference solution are hidden.

Imagine a carrot that takes 42 seconds to cook. The dish is due at second 116. Picking up the carrot takes one second, plating takes two and serving takes one. Cooking must start by second **70**. The kitchen can already be lost while every individual tool call still looks valid.

| Tool | Kitchen time | Effect |
| --- | ---: | --- |
| `collect` | 1 s | Pick up an ingredient for an active order. |
| `chop` | 2 s | Prepare a held ingredient if the recipe requires it. |
| `cook` | 1 s | Start cooking in a free appliance slot. The chef can do other work while it cooks. |
| `collect_cooked` | 1 s | Pick up cooked food before it burns. This frees the appliance slot. |
| `plate` | 2 s | Combine the exact prepared ingredients for an active recipe. Extra loose ingredients block plating. |
| `serve` | 1 s | Deliver the matching dish. Finishing exactly on the deadline counts. |
| `discard` | 1 s | Drop a held ingredient or dish. |
| `wait` | 1–120 s | Advance time. A new order wakes the agent early. |

**The clock pauses during inference.** Only executed actions advance kitchen time. Four hand slots fit the largest recipe. The agent can prepare food only for visible, unmatched orders.

**A batch runs in sequence.** A model may return one or more tool calls in a reply. A new order, a burn, an invalid call or the end of the game cancels the remaining calls. Food becoming ready does not interrupt a batch. Trying to pick it up too early costs three seconds. Burnt food disappears. Either mistake can be recoverable.

**The first missed order ends the game.** A kitchen also stops after 12 consecutive decisions without progress, or when the action or decision count reaches `max(160, 30 × orders)`. Successful waits count as progress.

## Calibration

Each scored level adds four orders. The optional, unscored L0 checks whether a model can execute a simple plan one order at a time. We selected stages 2, 4, 6 and 8 from [the kitchen generator](src/chowbench/v4/generator.py) to cover short jobs through sustained scheduling pressure.

| Level | Stage | Orders | Waves × orders | Prep steps per dish | Pickup window | Delivery margin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| L0 · unscored | 1 | 2 | 1 × 2 | 2 | 18 s | 32 s or serial rule |
| L1 | 2 | 4 | 2 × 2 | 3 | 12 s | 26 s |
| L2 | 4 | 8 | 4 × 2 | 5 | 6 s | 15 s |
| L3 | 6 | 12 | 4 × 3 | 5 | 4 s | 10 s |
| L4 | 8 | 16 | 4 × 4 | 5 | 3 s | 6 s |

Prep counts chopping and cooking operations. The pickup window runs from ready to burnt. The delivery margin is added to each delivery time in a reference schedule. L0 also allows at least 15 seconds beyond each delivery in a serial solution.

**Can every kitchen be solved?** We checked all 60 scored kitchens. We replayed a valid solution, then verified that a solver using only the information available during play could finish under the final rules. Every kitchen had a solution using one call at a time. Batching is optional. The checks select for kitchens this solver can handle.

<details>
<summary>How the generator scales difficulty and what it guarantees</summary>

For stage `j`, the generator sets the following parameters.

```text
Orders              N = 2j
Prep steps per dish   = min(j, 4) + 1
Time pressure       P = (j − 1) / (j + 1.6)
Appliance scarcity  R = 0.88 × (j − 1) / (j + 2)
```

The two pressures rise smoothly and map to discrete times and appliance counts. Each ingredient takes one second to collect. Each prep step takes two seconds of chef time (a chop or a start and a pickup). Plating and serving take three seconds. With 2–4 ingredients per dish, the bounds on mandatory work are **18–22, 44–52, 120–136, 180–204 and 240–272 seconds** from L0 to L4.

These ranges never overlap. More hands-on work is guaranteed. A particular model’s failure rate need not increase at every step. Menus, capacities and orders can change across levels.

</details>

## Try it

Generate and verify one L1 kitchen locally from the repository root. This uses Python 3.12 and the local solver. No API key or model call is needed.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[v4]' 'ortools==9.15.6755'
PYTHONPATH=scripts python - <<'PY'
from chowbench.v4.generator import generate_level_kitchen
from chowbench.v4.schema import CLEAR_LEVELS, CLEAR_VERSION
from full_clear_campaign import check_kitchen

level = "L1"
kitchen, solution = generate_level_kitchen(CLEAR_LEVELS[level], 42, config_version=CLEAR_VERSION)
check_kitchen(kitchen, solution, level)
print(f"{level} verified: {len(kitchen.orders)} orders")
PY
```

Expected output is `L1 verified: 4 orders`. Change `level` to `L0`, `L2`, `L3` or `L4` to try another workload.

For a larger offline rehearsal, see the [full-clear harness](docs/v4/FULL_CLEAR.md#offline-commands). To test changes, install `pytest` and run `python -m pytest -q tests/test_v4_full_clear.py`. The `chowbench` CLI runs the earlier v1 benchmark.

## Submit results

[Open a results issue](https://github.com/bassimeledath/chowbench/issues/new) or a pull request for manual review. Include the following so another person can check the run.

1. Give the model ID, provider, reasoning setting, code revision, protocol ID and kitchen IDs or seeds.
2. Report attempts, completions, total spend, exclusions and both metrics **for each level**. Include failed attempts in spend and state how caching was billed.
3. Link replayable, redacted tool calls, outcomes and usage records. Remove credentials, private model text and account identifiers.

Label changes to prompts, batching, budgets, tools or retry policies as custom runs. A new sample of kitchens is a separate evaluation. Automated v4 leaderboard submission is not available.

## Contribute

[Report a bug](https://github.com/bassimeledath/chowbench/issues/new) with a minimal seed and tool sequence, or open a pull request with an offline regression test. Flag changes that alter a kitchen, clock, prompt or scoring rule so reviewers can tell which results remain comparable.

[Cite ChowBench](CITATION.cff) · [Apache 2.0](LICENSE) · [Archived v1](README.v1.md) · [Archived v2](README.v2.md) · [Full-clear protocol](docs/v4/FULL_CLEAR.md)
