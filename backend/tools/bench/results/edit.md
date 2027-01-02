# The edit benchmark

18 edits driven through the studio's own edit call (POST /api/game/export with base_job_id and the clicked point), no UI. **Edits that worked: 18 of 18.** Worked means: the change is in the rebuilt game's spec, the running game does not contradict it, and nothing else that was named changed. 'live' is n/a where the running game cannot say (weather, colour, a rule). An edit that could not be tried because the edit before it failed counts as not worked. Below the line, 4 more edits typed with nothing clicked (not in the count): 4 of 4 worked.

Base games: A = "a knight defeats three skeletons in a graveyard at night" (job 15218); B = "a farmer collects six pumpkins on a farm with four chickens and a dog" (job 15219)

| edit | kind | on | job | s | landed (spec) | live | nothing else lost | worked | what went wrong |
|---|---|---|---|---|---|---|---|---|---|
| place a campfire here | place at a point | A | 15220 | 4.1 | yes | yes | yes | yes |  |
| place a fence here | a run along a line | A | 15221 | 4.0 | yes | yes | yes | yes |  |
| place a sign here that says Beware of the crypt | place a readable thing | A | 15222 | 4.0 | yes | yes | yes | yes |  |
| make it sunset | time of day | A | 15223 | 36.6 | yes | yes | yes | yes |  |
| replace the skeletons with zombies | swap a character | A | 15224 | 4.1 | yes | yes | yes | yes |  |
| make the player a wizard instead of a knight | swap a character | A | 15225 | 38.3 | yes | yes | yes | yes |  |
| remove the campfire | remove a named thing | campfire_here | 15226 | 4.0 | yes | yes | yes | yes |  |
| rule: blocks_enemies on | rule chip on a placed thing | fence_line | 15227 | 4.0 | yes | n/a | yes | yes |  |
| paint the fence red | recolour a named thing | fence_line | 15228 | 4.0 | yes | n/a | yes | yes |  |
| make the knight's armour gold | recolour a named thing | A | 15229 | 4.1 | yes | n/a | yes | yes |  |
| make it rain | weather | B | 15230 | 32.3 | yes | n/a | yes | yes |  |
| add two wolves as enemies here | add characters at a spot | B | 15231 | 4.1 | yes | yes | yes | yes |  |
| remove the chickens | remove a named thing | B | 15232 | 4.1 | yes | yes | yes | yes |  |
| change the goal to collect ten pumpkins | change the goal's count | B | 15233 | 32.3 | yes | yes | yes | yes |  |
| replace this with a cat | swap the character you clicked | B | 15234 | 4.1 | yes | yes | yes | yes |  |
| remove the grass from the ground | grass and ground | B | 15235 | 4.0 | yes | n/a | yes | yes |  |
| make the fog thicker | live dial (no rebuild) | B |  |  | n/a | yes | yes | yes | live only: the patch is applied to the running game and is not written to the spec, so a later rebuild starts from the old value |
| drop a bench from the palette | drag and drop (live, no rebuild) | B |  |  | n/a | yes | yes | yes | live only: it is in the running game until the page reloads; the studio stages 'place a bench here' for Apply edit to keep it |
| add a campfire next to the knight | (supplement) place (typed, nothing clicked) | A | 15236 | 36.3 | yes | yes | yes | yes |  |
| remove the campfire | (supplement) remove a named thing (typed, nothing clicked) | typed_campfire | 15237 | 4.1 | yes | yes | yes | yes |  |
| rule: safe_zone off | (supplement) rule chip on a placed thing | typed_campfire | 15238 | 4.1 | yes | n/a | yes | yes |  |
| make the campfire's flames blue | (supplement) recolour a named thing (typed, nothing clicked) | typed_campfire | 15239 | 4.1 | yes | n/a | yes | yes |  |

## What a click reports

A grid of clicks over each base game's first view, through the Inspector's own pick (window.__game.pick). Every answer is a tagged thing or 'ground'; a click with no answer hit nothing (the sky).

- A (job 15218): {"sent": 700, "answered": 663, "no_answer": 37, "picks": {"ground:ground": 663}}
- B (job 15219): {"sent": 700, "answered": 700, "no_answer": 0, "picks": {"ground:ground": 691, "npc:dog": 1, "collectible:pumpkins": 6, "player:farmer": 2}}
