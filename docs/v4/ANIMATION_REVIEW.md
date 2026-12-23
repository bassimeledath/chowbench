# ChowBench replay and animation review

**Phase 1 can proceed independently of the viewer.** The private recording already contains enough timing and state to reconstruct the kitchen between decisions, including the moment a run fails. Retain each original episode, its verification report, the bank, manifest and billing ledger. A new renderer can be designed after collection.

## What a viewer should help someone see

Start two models on the same kitchen. Show the next deadline, what's in each hand and which appliance needs attention. Let the viewer jump to the first missed deadline, rewind one decision, then step through the calls inside it. A reader should be able to tell whether a late pickup, an invalid call or a scheduling choice preceded the miss. The recording cannot establish what a model was thinking.

At the end, freeze the failed pane with the order and deadline that ended play. Keep a successful pane running to its own finish. Give each pane a clear outcome and show the **actual bill for that attempt** only when verified. Reserve reliability and cost per success for a group of attempts. A single clip illustrates behavior and cannot rank the models.

## What exists

| Area | Review finding | Recommendation |
| --- | --- | --- |
| [Pixel-art viewer](../../ui/app.js) and [layout](../../ui/styles.css) | The shared clock, chef poses, keyboard controls and one to four panes are useful. The viewer expects legacy `clock_gs`, scores, combos, generic burners and a latency penalty. Its file picker requires `layout` and `frames`. | Reuse visual assets and controls. Build a v4 renderer against the exported timeline. Keep the v1/v3 route for historical clips. |
| [v2 viewer](../../ui/v2/index.html) and [export](../../scripts/export_replays_v2.py) | Checks published file hashes and audit metadata, distinguishes paid and admitted actions, and hides pending orders. Its fixed 650 ms per step, quality formula and token allowance describe a different experiment. | Preserve its verification pattern. Present the actual v4 tick duration and full-kitchen outcome. |
| [v3 bridge](../../src/chowbench/v3/replay.py) and [v4 replay](../../src/chowbench/v4/replay.py) | v3 rebuilds the legacy layout. v4 verifies the engine and emits a snapshot per turn. Eight actions can happen between those snapshots. A burn inside a wait can be missed visually. | Keep the engine replay for debugging. Use the change stream for animation. |
| [Sprites](../../ui/sprites.js) and [manifest](../../ui/assets/manifest.json) | The directional chef, carrying poses, counters and effects are reusable. Named old dishes and one stove cannot identify an eight-recipe procedural menu and four appliance types with separate slots. Several new ingredients have no exact icon. | Label dishes by recipe ID and components. Display slot IDs and separate ready and burn countdowns. Keep a text fallback for missing art. |
| [Video capture](../../scripts/render_clip.mjs) | The external clock is useful. The capture path still relies on wall-time CSS and timers. `floor(duration / dt)` can omit the final state when the duration is not divisible by the frame interval. | Drive effects from playback time, explicitly capture the exact terminal tick, and hold that frame before ending. |

## Changes needed before publishing a v4 viewer

1. **Show the right clock.** Inference pauses game time. An optional real-time decision delay must freeze the kitchen. A long wait can contain multiple events. Use their recorded ticks. Preserve the sequence of events at a shared tick, including serving on the deadline before expiry. Do not animate a cancelled action.
2. **Compare only matching kitchens.** The old `mount` warns on different seeds or tiers but still builds a shared rail from pane one. Require identical protocol and full kitchen digest for a race. Keep separate rails otherwise. Reveal an order only when it arrives. Never treat future orders in a stopped pane as expired.
3. **Make seeking reproducible.** The current `seek` resets the frame index before rendering, while `step` fires effects for all crossed frames. Timers can survive a seek. Use a pure lookup by tick and sequence, with animation age derived from playback time. A pause, restart, speed change or frame export should produce the same visible state at a given position. Show the last available frame during long gaps.
4. **Keep the board readable.** At 390 CSS pixels in Chrome the single viewer needed 533 pixels of width, and two and four panes needed 542. The four-pane desktop wall was 992 pixels high at 1180 × 800. The v2 viewer fit the phone width but needed 2690 pixels of height. Fit the board and playback bar first, put details below, offer one-pane switching on phones and add reduced motion, named controls and text status beyond color.
5. **Separate display from trusted evidence.** Render captions and argument strings as text. The legacy caption inserts replay text as HTML. Validate schemas before mounting, discard stale loads and keep private logs outside the served directory. Validate published exports against an approved digest list as v2 does.

## One-way data flow

```text
runner → private episode JSONL → verifier → trusted local receipt
             │                                      │
             └──────────→ offline exporter ←─────────┘
                                  │
                       kr-animation-v1 JSON
                                  │
                    future viewer / video / stills
```

The [exporter](../../scripts/export_animation_v4.py) checks the saved receipt and file digest, applies recorded changes and checks every turn hash and the final state. It never requests a model decision or advances the engine. It reads the v4 station map and change decoder. The runner has no dependency on the viewer, video renderer or exporter. UI and replay-only edits no longer change the execution digest. The original episode remains authoritative.

```sh
python scripts/export_animation_v4.py path/to/campaign/episodes/EPISODE.jsonl path/to/new-animation.json
```

The receipt must be in that campaign's `verification/` directory. The output path must be new. The export is for local review. Keep held-out kitchens private until release.

| Field | How to use it |
| --- | --- |
| `protocol`, `kitchen_id`, `model` | Match comparisons and label each system. |
| `grid_size`, `stations`, `capacities`, `menu`, `ingredient_rules` | Draw the kitchen and the static information available to the agent. |
| `frames[]` | Read in saved order by tick and sequence. Each visible state includes chef, hands, order tickets and appliance slots. Changes at the same tick can have different causes. |
| `turns[]` | Step by decision or call. Each action records its start, end, outcome and reason. The events array records arrivals, ready times, burns and expiries. |
| `result` | Stop at the recorded final tick and show the terminal reason and deliveries. |

The export excludes raw prompts, provider responses, private seeds, future tickets in earlier frames and solution certificates. Malformed or cancelled calls omit arguments. For cost or latency overlays, add verified receipt fields to a later projection. The logs contain those records. The engine records station changes, not a continuous walking path. Interpolation is illustrative and cannot add travel time. A renderer also cannot recover what the model would have done after termination.

## Checks performed

- In Chrome, exercised playback and stepping on individual, two-pane and four-pane legacy views and v2 controls at desktop and phone widths. The six audited v2 model replay fixtures passed the accounting regression.
- Exported 50 full-clear protocol rehearsals and 100 previous pilot rehearsals. All 150 matched the engine replay's terminal outcome and tick. The new 50 yielded 2,783 visual snapshots over 1,190 turns. No pending order appeared in an earlier frame.
- Ran the selected Phase 1 kitchens through 60 simulated provider episodes with scripted successes and failures, including multi-call turns. All 60 verified. Both export paths agreed on end tick and deliveries. A repeat resume dispatched zero calls.
- The regression suite rejects changed episode bytes, checks the export without engine steps, and verifies that changing replay code leaves the campaign digest intact while changing engine code invalidates it.

The new timeline is ready for renderer development. Neither historical viewer accepts it directly. Browser checks covered existing viewers. No v4 visual redesign or video rendering was performed.
