# ChowBench full-clear evaluation

**How complex a job can an AI agent reliably finish, and at what cost?**

One kitchen is one job. Compare configurations side by side at each level. At similar reliability, prefer lower cost. At similar cost, prefer higher reliability. A cheaper model may fail more often, especially when it fails early. There is no overall ranking or minimum reliability threshold.

| Metric | Calculation for one model and level |
| --- | --- |
| Win rate | Kitchens with every order served on time ÷ evaluated kitchens. Show the percentage, counts and 95% Wilson interval. |
| Cost per win | Sum of provider-reported USD for **all evaluated kitchens**, including failures, ÷ fully completed kitchens. Actual charges reflect cache use. |

With no clears, display **No successes** for cost. With no evaluations, both metrics are unavailable. An incomplete charge record makes cost unavailable. The cost measures observed spend per delivered job when failed jobs can be dropped. It does not estimate the cost of guaranteeing a particular job by retrying it.

Report planned and missing counts. Provider faults, unverified traces, unresolved billing and budget stops stay out of both metrics. Reconcile their charges separately in the campaign ledger. Verified stalls, context overflow and action or turn limits count as failures. Check that compared models have the same evaluated kitchens before drawing conclusions.

## Levels and protocol

Use [Phuc’s generator](https://github.com/bassimeledath/chowbench/pull/5) directly at five stages. Each row adds work or tightens timing. The same randomly drawn block supplies a seed to all five stages. Within a level, every model gets exactly the same kitchen. Across levels the menu, orders and capacity may change. A comparison between levels measures combined difficulty. It cannot isolate a single skill or guarantee monotone model performance.

| Display | Native stage | Orders | Pickup window | Delivery margin |
| --- | --- | ---: | ---: | ---: |
| L0 · unscored | L1 | 2 | 18 s | 32 s or serial rule |
| L1 | L2 | 4 | 12 s | 26 s |
| L2 | L4 | 8 | 6 s | 15 s |
| L3 | L6 | 12 | 4 s | 10 s |
| L4 | L8 | 16 | 3 s | 6 s |

For native stage `j`, workload is `2j`, recipe complexity is `min(j,4)`, time pressure is `(j−1)/(j+1.6)` and resource pressure is `0.88(j−1)/(j+2)`. The generator rounds the pressures to six decimals and maps them to discrete settings. Each delivery deadline equals the reference delivery tick plus the margin. L0 uses the later of that deadline and the serial reference delivery plus 15 seconds.

The published evaluation uses `ChowBench-64K-unrestricted-v1` on the `kitchen-rush-v4-full-clear-1` game protocol. We retain the internal name to preserve kitchen identities. The chef has four hand slots. A model may request one or more sequential tool calls without a separate per-turn cap. Only visible work can be prepared. Inference pauses the clock. Waits wake on new orders. Serving exactly at the deadline succeeds. The first expiry stops play at that tick, cancels the rest of the batch and prevents another model request. Charge the entire triggering response. A burn or invalid action alone remains recoverable. The runner allows up to `max(160, 30 × orders)` actions and the same number of turns, with a separate stall limit.

Every selected kitchen must pass its certificate, a clean reference replay and a fresh solution using visible state under the actual limits. L0 must also clear serially with no work carried between orders. Earlier pilots used different rules and must stay separate.

## Published evaluation

The [results](../chowbench-results.csv) cover 16 model configurations × 15 matched seed blocks × four scored levels. A block supplies one kitchen per level. We ran each configuration once per kitchen. L0 is an offline control. All 960 scored logs passed replay verification. Keep the private test seeds and reference solutions out of submissions.

The [roster](full-clear-roster.json) records the model IDs, provider routes, reasoning requests, tool choice, cache policy and tariff snapshot. Rates and ceilings are in USD per million tokens. The reported cost uses the provider charge for each reply. Provider faults and missing replies are tracked separately. For interrupted games we verified and replayed saved responses locally before resuming at the first unanswered decision. Delays can affect cache hits.

Each reply allows 65,536 output tokens including reasoning where the provider counts it. The budget resets after each model call. We observed 16 output cutoffs. A cutoff alone does not end a game. The model can continue if the game is still active. Responses that return no actions still cost money. Twelve consecutive decisions without progress end a game.

The engine executes tool calls in order until an arrival, burn, invalid action or terminal event cancels the remaining calls. The full response is billed even when some calls are cancelled. The earlier 32K run also imposed an eight-call cap. Its results and the separate sensitivity experiments are excluded from the table.

## Offline commands

Install the [v4 dependencies](../../README.md#try-it) and run these commands from the repository root. Use a new directory for a new draw. Building and auditing the full bank takes longer than the single-kitchen quick start.

```sh
bank=runs/v4/my-private-study
python scripts/full_clear_campaign.py build --bank "$bank"
python scripts/full_clear_campaign.py audit --bank "$bank"
python scripts/full_clear_campaign.py rehearse --bank "$bank" --out "$bank/rehearsal"
python scripts/full_clear_campaign.py report --bank "$bank" --out "$bank/rehearsal"
python scripts/full_clear_campaign.py prepare --bank "$bank" --block 1 --out "$bank/preview"
```

The bank contains 15 seed blocks. Rehearsal uses a local serial policy on all five levels. Its report is a pipeline check. The preview stages 64 attempts for one block across the four scored levels and 16 configurations. The default budget is zero. None of these commands contacts a model provider.

## Independent runs

Use a distinct output directory for each block and reuse the same bank. A live run requires a positive `--budget` at preparation, an explicit `resume` with the printed `--approve-sha256` digest, and a successful route and tariff check. The launcher caps each block at $30. Keep the ledger and manifest together when resuming. Route availability and prices may change. Check missing attempts before comparing results.

For each model and level, pool the verified games across blocks before dividing total spend by wins. Record any missing games and report Wilson intervals for win rates. The archived pilot documents describe earlier rules. Use this protocol and the table’s roster for comparisons with the released run.
