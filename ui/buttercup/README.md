# Buttercup replays

Run `npm install` and `npm run build` here with Node 22. Open `Buttercup.html` in a browser with WebGL 2. The file includes all four replays and runs offline. Select a model, then use Play, Space, the timeline or the speed menu. Run `npm test` with Chrome installed to check all four recordings.

The clips are compact extracts of ChowBench L1 kitchen 01 (`9dfa1bb33063810b`) from the 65,536-token run with unrestricted tool batching. Each contains the menu, capacities, completed actions and kitchen events. Playback interpolates the game clock between action boundaries. Walking, gestures, the item in hand and the time spent showing each action are illustrative. Compare the game clocks for in-game timing. This player reads only replay data and makes no model calls.

Edit `chefs.mjs` for the four animal rigs, hat emblems, uniform colors and tile lettering. Supply a full model name in `clip.model`. The nickname fallbacks cover earlier Buttercup clips, where Flash referred to DeepSeek. The tabby is shared by the remaining models in this roster. The costume and lettering have no effect on the underlying simulation.
