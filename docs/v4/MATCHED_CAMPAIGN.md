# Matched evaluation plan

> Historical pilot. The [full-clear protocol](FULL_CLEAR.md) supersedes this design for Phase 1.

[PR #6](https://github.com/bassimeledath/kitchen-rush/pull/6) is a proposal.
The private preview has a **$0 cap**. No evaluation kitchen has been sent to a
provider. The [design](MATCHED_LEVELS.md) uses one serial diagnostic and four
scored settings. It targets online execution under overlapping work and time
pressure in the presence of visible deadline priorities.

## Roster checked December 12, 2026

The [route snapshot](matched-roster.json) records OpenRouter IDs, requested efforts,
pinned providers, maximum context and rate tiers. Grok, Qwen Max and Gemini Carbon
are excluded. The selection covers current models within the retained product lines.
It does not cover every flagship. GPT-6.3 Astra and Claude Fable 5.2 occupy additional
tiers. New releases, alias updates and routing changes require rechecking before use.

| Provider | Requested low | Requested medium | Requested high |
|---|---|---|---|
| [OpenAI](https://developers.openai.com/api/docs/models) | GPT-6 Luna | GPT-6.1 Terra, GPT-6.2 Sol | |
| [Anthropic](https://platform.claude.com/docs/en/models/overview) | Haiku 5.5 | Sonnet 5.5, Opus 5.5 | |
| [Google](https://aistudio.google.com/docs/models) | [Gemini 3.8 Flash](https://aistudio.google.com/docs/models/gemini-3.8-flash) | Gemini 4 Hydrogen, Gemini 4 Neon | |
| [DeepSeek](https://api-docs.deepseek.com/quick_start/pricing) | V4.1 Flash 1017 | | V4 Pro 0813 |
| [NVIDIA](https://research.nvidia.com/labs/nemotron/Nemotron-3.5-Super-and-Lightning/) | [Nemotron 3.5 Super VL](https://openrouter.ai/nvidia/nemotron-3.5-super-vl) | | |

DeepSeek [maps medium to high](https://api-docs.deepseek.com/api/create-response/).
Request high explicitly for Pro and use the dated Flash release. The route can
affect actual effort and tool handling. Effort labels are provider-specific.
The estimand is performance of each configured system. Earlier Luna runs on
the same L0 delivered 4/8 at low and 8/8 at high. One pair suggests sensitivity
to effort. It cannot estimate an effort effect. Retain the original low setting
without selecting configurations on observed outcomes.

## Outcomes and uncertainty

For each configuration and level, ask **how often does it finish everything
on time, and what does successful execution cost?** A workload is one kitchen
episode. A task is one assigned order. Give each episode a fresh history. The
20-family bank contains 1,200 planned episodes across 12 configurations and
five settings. A ten-family prefix contains 600. L0 is a separate diagnostic.

- **Full success rate** is the number of verified, evaluable workloads with
  every task delivered on time divided by the number of evaluable workloads.
  Recovery is allowed. Show the fraction, 95% Wilson interval, planned count
  and missing count. Report each level separately with no combined ranking.
- **Sensitivity to timing** is L2 minus L4 full success on shared families.
  Multiply the difference by 100 for percentage points. Show how often each
  side alone succeeded. The two timing margins change together. Also show
  adjacent comparisons and compare systems within each setting.
- **Failure severity** is the mean number of uncompleted tasks over all
  evaluable workloads, including zeros, alongside the count missing exactly
  one. Partial progress can reward abandoning hard tasks. Use it to explain
  ties and floor effects. Eight and sixteen tasks give different exposure
  to failure. Check the first eight tasks separately when analyzing duration.
- **Cost per success** divides the sum of provider charges across evaluable
  workloads, including unsuccessful ones, by the number of full successes.
  Do the same for reported output tokens. Both are undefined at zero successes.
  Always show mean dollars, input tokens, output tokens and turns per workload,
  including failures. Suppress unavailable values. Cache prices, reasoning
  settings, tokenizers, truncation and early termination affect comparisons.
  Output already uses the provider's completion total. Never add reasoning twice.
- **Interaction** counts one response passed to the simulator as one turn,
  including empty responses. The chef attempts up to eight calls sequentially.
  A cancelled call never starts. Report attempts per turn, invalid attempts per
  100 attempts, burns, empty turns and truncated turns separately. Divide turns
  and generated tokens by all assigned tasks for a length adjustment. These
  ratios do not attribute decisions to individual tasks.
- Keep the 16,384-token response limit and separate episode caps of 30 actions
  and 30 turns per assigned task. A verified gameplay stall, context overflow
  or harness limit is a non-success. Provider failures, spending stops and
  unverifiable logs are missing. Include settled charges in the campaign bill
  and reconcile unsettled amounts separately. No best-of retries.
- Resample whole shared families 10,000 times with seed 20261212 for descriptive
  percentile intervals on paired differences. Suppress degenerate intervals
  when every paired difference is identical. Show pair counts and coverage.
  One draw per cell mixes model randomness with family variation. With ten
  families one success moves a rate by ten points. Avoid close rankings.
- Freeze the family order and apply the same prefix to every configuration.
  Retain the earlier episodes at each checkpoint. Do not replace families or
  tune settings after observing results. Adaptive stopping limits inference.

The matched report command implements these per-level summaries. The general
v4 index and historical reports have their own definitions. The first-eight
analysis requires the order event traces.

## Offline verification

The ordered panel digest is
`99a18b6a97d5cc5fbc249ee13e6b89779504479ccbcf3d1b008b2ff3c8862c73`.
It hashes the 100 instance hashes in family order, L0–L4 within each family,
before replication. The development kitchen lies outside this panel. We
regenerated all 20 families under the wake rules without substituting seeds.

- 100/100 clean witness replays, including 20 clean serial controls. The online
  controller also cleared all 80 scored instances. All 40 strict timing checks
  passed. The sequential policy cleared every control and zero scored shifts.
- All 100 offline rehearsal logs verified and separated correctly in SQL and
  Markdown. A 60-episode fake-provider campaign interrupted after 16 episodes
  verified the remaining 44 on restart without replaying the 16. A simulated
  spending stop retained its $0.005 charge after restart and sent no further calls.
- The [offline audit](../../scripts/audit_wake_v4.py) reproduces the panel digest,
  script results and separate pickup and delivery tests. Use
  `python scripts/test_protocols.py` for CI. It runs three historical test modules
  against the hash-checked v2 simulator in a temporary directory and the rest
  against current source. A bare pytest invocation uses today's package to
  verify old evidence, which fails the original protocol identity checks.

## Cost diagnostic

The [per-configuration CSV](matched-costs.csv) uses one common 16-order development
L2 kitchen. The simulator rules, tools and five development instance hashes match
the current generator. The pilot used a separate development runner. Keep results
out of the evaluation. Luna's existing low-effort run was reused. Sol reached a
conservative spending reservation twice. Both continuations verified earlier
request hashes and replayed prior responses locally before sending the next turn.
All 257 calls are counted once. The interruptions may have affected caching.
DeepSeek Pro's original route returned an unbilled HTTP 404 before any action.
The same kitchen was then attempted on Alibaba with fallbacks disabled.

Pro finished 9/16 in 64 turns at $0.77. Its first seven turns each exhausted
16,384 output tokens without a tool call. All seven are included. Flash had
one truncated turn and Nemotron two. This is material evidence of a tool-use
and output-budget interaction. Disclose it alongside results. Dropping Pro
would reduce the base estimate to $811, but selecting on observed outcomes
would compromise the comparison. Freeze eligibility before funding.

### All twelve configurations

Provider receipts total $11.26 for these L2 shifts, versus $105.95 if the same
input tokens had been charged at ordinary prompt rates. Providers reported 97.7%
of input tokens as cache reads. The estimated net saving was 89.4% of the
counterfactual bill, including the effect of writes. These numbers describe
the token mix of this kitchen. New charges were $11.22 excluding prior Luna. They do not guarantee a future discount.

| Families | Episodes | Base USD | 25% more turns USD |
|---:|---:|---:|---:|
| 1 | 60 | 43.57 | 60.36 |
| 3 | 180 | 130.71 | 181.09 |
| 5 | 300 | 217.85 | 301.81 |
| 10 | 600 | 435.69 | 603.63 |
| 20 | 1,200 | 871.39 | 1,207.26 |

Use the actual price tier of each request and reported completion charge.
For Alibaba, receipt rates varied between $0.5808 and $0.66 per million fresh
prompt tokens during this pilot. Both fit under the pinned maximum. Use the
corresponding per-request read and generation rates in the calculation.
At constant tokens the uncached comparison replaces the full prompt charge
with regular input pricing. For projections, let C be the observed L2 charge
and R its cache-read component. Price a shift at (C − R)r + Rr². Repeated
history grows with both the number of turns and their length. The short ratios
are r = 130.85/251 at L0 and 143.75/251 at L1, using mean reference actions.
Use r = 1 at L2–L4. Luna uses its own five measured shifts instead. The stress
column multiplies r by 1.25, including for each Luna shift. Another sensitivity
test charges 1% of estimated cache reads at regular input rates, adding $68.50
over 20 families. Scenarios exclude tariff changes, retries and credit fees.
One kitchen per configuration gives no statistical cost bound.

## Launch boundary

The [runner](../../scripts/matched_campaign.py) requires a new explicitly funded
manifest, matching source and price hashes, a positive cap and the exact manifest
digest for live execution. It checks route metadata and reserves at maximum
recorded rates. See [OpenRouter routing](https://openrouter.ai/docs/guides/routing/provider-selection).
Reservations can stop execution before settled costs reach the cap. Use one
ledger and reconcile outstanding provider charges before resuming. No full
evaluation or credit purchase is authorized by these instructions.
