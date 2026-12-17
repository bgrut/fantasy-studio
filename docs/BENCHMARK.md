# The sentence benchmark

What Fantasy Studio builds from thirty fixed sentences, measured by script. Run on 2026-12-16 on the 1.4.0 code with the fixes for the first run's misses, on the development machine (one consumer PC with an NVIDIA GPU; the planner is Gemma 3 12B through Ollama, running locally). The harness is `backend/tools/bench/`; the raw table is `backend/tools/bench/results/bench.md`.

## Results

| Measure | Result | What it means |
|---|---|---|
| Built | 30 of 30 | the build finished and passed its own checks |
| Time to a playable game | median 27 s (21 to 33) | from sending the sentence to a game that can be opened; the 3D models were already in the library |
| Named things present | 86 of 87 | the hero, the cast, how many foes, the objective and its count, the look, the camera, the sky and the weather the sentence names are in the built game, checked by rule |
| Same sentence, same seed, same game | 30 of 30, byte for byte | the two builds' specs are identical with the job number taken out of file paths |
| Runs | 30 of 30 | the page boots with no script error and holds 20 frames a second in headless Chrome at 1280x720. On the NVIDIA RTX 5070 Ti every game ran at the screen's cap of 60; on the integrated AMD Radeon 780M of the same PC, 36 to 60 with a median of 57 (`results/bench_integrated.md`) |
| The hero moves | 28 of 28 | holding the walk key for two seconds moves the hero (two games have no hero to walk) |
| Gravity holds | 19 of 19 | a walker lifted six metres comes down and stands on something |
| The mission can be finished | 25 of 25 | with every pickup touched, every foe struck down and the goal reached by the test hooks, the game declares a win. Three more missions ask for something the script cannot play (herd, hold out, name a culprit) and are not counted either way; two games have no mission to finish |

By kind of sentence:

| Kind | Sentences | Median build | Named things | Same twice | Mission finishes |
|---|---|---|---|---|---|
| collect | 3 | 27 s | 12/12 | 3/3 | 3/3 |
| combat | 3 | 27 s | 14/14 | 3/3 | 3/3 |
| vehicles | 5 | 27 s | 16/16 | 5/5 | 5/5 |
| genres | 5 | 27 s | 6/6 | 5/5 | 1/1 |
| styles | 5 | 27 s | 15/15 | 5/5 | 4/4 |
| places | 4 | 29 s | 8/8 | 4/4 | 4/4 |
| complex | 5 | 30 s | 15/16 | 5/5 | 5/5 |

## What it missed

Published as measured.

- A zookeeper is played by the ranger: the library has no zookeeper, and the nearest keeper of animals stands in.
- Frame rates in the first two runs were wrong, and low: headless Chrome drew on the integrated chip beside the GeForce, which a player's browser does not, and read as low as 16. The probe now asks for the main card and writes down which card drew each game; both cards are reported above. Why the integrated chip read 16 inside the full run and 36 measured afterwards is not known.
- Stand-ins the rules count as present but a person would notice: museum guards are plain men, and the hens are built from simple shapes, not a model.

The first run on this code (same day) missed more: three skeletons built as four, a thief and a zookeeper cast as near names, a rider cast as the horse, villagers, chickens and guards dropped from long sentences, two missions that would not close and one walker that did not land. Those were fixed and this is the run after; the changelog has each one.

## How it is measured

Each sentence is built twice with the same seed. Expectations are written next to each sentence in `prompts.json` before anything is built (for example `"hero": "knight"`, `"hostile": 3`, `"sky": "night"`) and checked against the built spec by rule; nothing is judged by eye and no model grades another model's work. Each game is then opened in headless Chrome and driven: frames counted for five seconds, the walk key held, the hero lifted and dropped, and the mission played through the game's own test hooks.

What this does not measure: whether a game is fun, how good it looks, or how a person finds the controls. Frame rates come from headless Chrome and are lower than in a real window. Thirty sentences written by the people who built the system are a small, friendly set; the sentences that were added last (the compound ones) are where it does worst.

## How this compares

There is no single recognised benchmark for turning a sentence into a game. Several were published in 2026, most of them for 2D games written by coding agents (OpenGame-Bench, GameCraft-Bench, WebGameBench), two for three.js worlds (WorldCoder-Bench, WorldBench), and they score launch success, response to controls, runtime state and whether a player can finish. This harness measures the same kinds of thing. None of the published ones measure time to a first playable game, cost per game, whether the same input gives the same output, or whether it works offline, which are the things a local system is for.

Systems that turn a prompt into something playable fall into four kinds:

| Kind | What you get | Runs | Same prompt, same result |
|---|---|---|---|
| Hosted game builders | real game code in a browser or an engine | the vendor's cloud, on credits or a subscription | not stated by any we read |
| Engine assistants | an agent inside an existing engine's editor | editor local, the AI in the cloud | not stated |
| Neural world models | streamed video that responds to input; no code, no rules, no export | the vendor's cloud | no: each generation differs, and sessions are short |
| 3D world generators | a scene to walk through, with no game rules | cloud, or large open weights | varies |
| **Fantasy Studio** | **a three.js and Rapier game with objectives, foes and physics; a zip or a Godot 4 project** | **your own PC, offline after install, no account** | **yes: measured above, 30 of 30** |

This comparison is from the other systems' public pages as read on 2026-12-16. None of them was run for it, so it says what they are, not how well they do; a head-to-head on the same thirty sentences is the honest next step and has not been done. Where a local, rule-built system should be expected to lose: mechanics nobody wrote a rule for, understanding of odd or very long sentences (the planner is a small local model), and visual fidelity next to a cloud model.

## Run it yourself

```powershell
cd backend
venv\Scripts\python.exe tools\bench\bench.py
```

With the studio running. About ninety minutes for all thirty; `--ids collect_fox,veh_tank` runs a few, `--reprobe` measures an earlier run's games again without building.
