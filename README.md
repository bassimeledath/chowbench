<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/chowbench-logo-dark.svg">
  <img src="assets/chowbench-logo.png" alt="ChowBench" width="360">
</picture>

We love playing [*Overcooked*](https://www.team17.com/games/overcooked) and thought it’d be fun to see which LLM would make the best chef. So we built **ChowBench**, a tool-calling benchmark inspired by the game.

An LLM runs a kitchen and every action, from chopping a carrot to serving a dish, is a tool call. To win, it has to get every order out on time. Each action takes time in the game, but the clock *pauses* while the model thinks.

[Results](#results) · [Game and rules](#game-and-rules) · [Calibration](#calibration) · [Try it](#try-it) · [Submit results](#submit-results) · [Contribute](#contribute)

[![Four agents playing the same Level 1 kitchen. GPT-6.2 Sol and Claude Opus 5.5 are on top, with Gemini 4 Neon and DeepSeek V4.1 Flash below. Each panel shows the current tool call, orders served and game clock.](assets/chowbench-replay.webp)](https://www.bassimeledath.com/images/blog/chowbench/kitchens.mp4)

*4 LLMs working on the same kitchen. [Watch the full replay (42 seconds)](https://www.bassimeledath.com/images/blog/chowbench/kitchens.mp4).*

## Results

We wanted to see how often each model would win as the kitchens got harder and how much we’d end up paying per win. We gave **16 models** the same 15 kitchens at each of four levels, one attempt each (**960 games**).

- **Win rate** is the percentage of games the model won.
- **Cost per win** is total API spend on wins *and* losses divided by the number of wins. A dash means the model didn’t win any games at that level.

[![ChowBench results for 16 models across four levels. Opus 5.6 had the highest Level 4 win rate at 53%. DeepSeek V4.1 Flash had the lowest cost per win at every level.](assets/chowbench-results.png)](assets/chowbench-results.png)

[Results CSV with 95% Wilson intervals](docs/chowbench-results.csv) · [Model settings](docs/v4/full-clear-roster.json) · [Replays](ui/buttercup/README.md)

On Level 4, a win with DeepSeek V4.1 Flash cost us about a quarter of what we paid with Claude Opus 5.6. But DeepSeek won just one game. Opus won a little over half.

On Level 2, GPT-6.2 Sol and Gemini 4 Neon both won every game. We paid almost twice as much per win with Sol. In fact, we spent more on **Sol’s cached input alone** than we did on Neon’s entire Level 2 run.

We dug into the tool calls to figure out why and wrote about it in [*Five Inequalities of Agent Cost*](https://www.bassimeledath.com/blog/five-inequalities-of-agent-cost).

<details>
<summary>Evaluation settings and limitations</summary>

We used medium reasoning for 13 models, high for both DeepSeek models and the default for Nemotron. What counts as “medium” varies by provider. We allowed up to 65,536 output tokens per reply, including reasoning where applicable, with no separate limit on tool calls per reply.

We recorded 378 wins and 23,345 model replies. Costs include cache reads and writes, replies that got cut off and games the model lost. We excluded infrastructure failures and tracked those charges separately.

The game ends on the first missed order, so losing early can be cheap. Since each model played each kitchen once, we don’t know what it would cost to keep retrying the same kitchen until it won.

With 15 games per level, one extra win changes the win rate by 6.7 percentage points. The [evaluation protocol](docs/v4/FULL_CLEAR.md) covers how we picked the levels, when we stopped each game and how we handled interrupted runs.

</details>

## Game and rules

The animation above is a replay. The model gets the kitchen state as text, along with the tools it can call. It sees the menu, current orders and deadlines, what it’s holding, what’s cooking and the game clock. It doesn’t see future orders, the level number or our solution.

Say you have 47 seconds left to serve a dish and you’re holding a carrot that takes 42 seconds to cook. The other five seconds go towards putting it on the grill, picking it up, plating and serving. So the carrot has to go on the grill now. You can chop the other ingredients while it cooks.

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

- The chef can hold four items at a time, enough for the largest recipe. It can only prep food for orders that have come in and haven’t already been plated.
- The model can give us several tool calls in one reply. We run them in order. If a new order comes in, something burns or the model makes an invalid move, we cancel the remaining calls and ask the model what to do next. Food becoming ready doesn’t interrupt the sequence.
- An invalid move, like trying to use an oven that’s already full, costs three seconds. Burnt food disappears. In both cases the model can try again if there’s time.
- The game ends when the model serves the last order or misses a deadline. We also stop after 12 consecutive decisions without progress, or when either the action count or the decision count reaches `max(160, 30 × orders)`. A successful `wait` counts as progress.

## Calibration

Each level has its own parameters for generating kitchens. As you go from Level 1 to Level 4, you juggle more orders at once, with tighter deadlines and less room to recover from mistakes.

We picked stages 2, 4, 6 and 8 from [the kitchen generator](src/chowbench/v4/generator.py), adding four orders per level. We also kept an optional, unscored Level 0 that you can win by doing one order at a time.

| Level | Stage | Orders | Waves × orders | Prep steps per dish | Pickup window | Delivery margin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Level 0 (unscored) | 1 | 2 | 1 × 2 | 2 | 18 s | 32 s or serial rule |
| Level 1 | 2 | 4 | 2 × 2 | 3 | 12 s | 26 s |
| Level 2 | 4 | 8 | 4 × 2 | 5 | 6 s | 15 s |
| Level 3 | 6 | 12 | 4 × 3 | 5 | 4 s | 10 s |
| Level 4 | 8 | 16 | 4 × 4 | 5 | 3 s | 6 s |

Chopping and cooking each count as one prep step. The **pickup window** is how long you have to pick up an ingredient once it’s ready, before it burns.

To set deadlines, we first work out a way to serve every order. We add the **delivery margin** to each serving time in that solution. If we served a dish at 110 seconds on Level 4, its deadline would be 116 seconds. On Level 0, we also allow at least 15 seconds beyond each serving time in a solution that handles one order at a time.

**Are all 60 kitchens solvable?** Yes. We replayed each solution and checked that a solver could win using only the information available to the model, one tool call at a time. So you don’t have to batch tool calls to win. This also means we only tested models on kitchens our solver could handle.

<details>
<summary>How the generator scales difficulty and what it guarantees</summary>

For stage `j`, the generator sets the following parameters.

```text
Orders              N = 2j
Prep steps per dish   = min(j, 4) + 1
Time pressure       P = (j − 1) / (j + 1.6)
Appliance scarcity  R = 0.88 × (j − 1) / (j + 2)
```

Both pressure values increase smoothly. The generator converts them to whole seconds and appliance counts.

Each ingredient takes a second to collect. Each prep step takes two seconds of the chef’s time, either chopping or starting and picking up a cooked item. Plating and serving take another three seconds per dish.

With 2–4 ingredients per dish, that works out to **18–22, 44–52, 120–136, 180–204 and 240–272 seconds** of required work for Levels 0 through 4, respectively. We’ve excluded time spent waiting.

Those ranges don’t overlap, so every kitchen at the next level requires more hands-on work. That doesn’t guarantee a lower win rate for every model at every level. The menu, orders and available appliances can all change too.

</details>

## Try it

You can watch a model play a Level 1 kitchen with one command. You’ll need Python 3.12 and an [OpenRouter API key](https://openrouter.ai/settings/keys). Run this from the repository root.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[v4]' 'ortools==9.15.6755'
export OPENROUTER_API_KEY=your-key
chowbench play --model deepseek-v4.1-flash --level 1
```

You’ll see each reply as it comes in, then whether the model won, how many orders it served and what it cost. When we tried it, DeepSeek won and the game cost less than a cent.

You can use any of the [16 models we tested](docs/v4/full-clear-roster.json), go up to `--level 4` or change the kitchen with `--seed`. By default it won’t spend more than $1 on a game. Pricier models need a higher limit, so for Opus you’d add `--model opus-5.6 --max-cost 5`.

It uses the same prompt, tools and model settings as our runs, but one game won’t tell you much about how good a model is. To compare models, [run the full evaluation](docs/v4/FULL_CLEAR.md#independent-runs). You can also [try it offline](docs/v4/FULL_CLEAR.md#offline-commands) without an API key.

The other `chowbench` commands still run the earlier v1 benchmark.

## Submit results

If you’ve run ChowBench, [open an issue](https://github.com/bassimeledath/chowbench/issues/new) or a pull request. We review submissions manually. Here’s what we need to check your results.

1. Give the model ID, provider, reasoning setting, code revision, protocol ID and kitchen IDs or seeds.
2. Report attempts, completions, total spend, exclusions and both metrics **for each level**. Include failed attempts in spend and state how caching was billed.
3. Link replayable, redacted tool calls, outcomes and usage records. Remove credentials, private model text and account identifiers.

If you changed the prompt, batching rules, budget, tools or retry policy, label it as a custom run. If you generated a new set of kitchens, report those results separately.

## Contribute

[Found a bug?](https://github.com/bassimeledath/chowbench/issues/new) Share the seed and the shortest sequence of tool calls that reproduces it. If you’re opening a pull request, include an offline regression test and mention any changes to the kitchens, clock, prompt or scoring rules so we know which results we can still compare.

To run the tests, install `pytest` and run `python -m pytest -q tests/test_v4_full_clear.py tests/test_play.py`.

[Cite ChowBench](CITATION.cff) · [Apache 2.0](LICENSE) · [Archived v1](README.v1.md) · [Archived v2](README.v2.md) · [Full-clear protocol](docs/v4/FULL_CLEAR.md)
