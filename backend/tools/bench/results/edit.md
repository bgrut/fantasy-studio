# The edit benchmark

18 edits driven through the studio's own edit call (POST /api/game/export with base_job_id and the clicked point), no UI. **Edits that worked: 12 of 18.** Worked means: the change is in the rebuilt game's spec, the running game does not contradict it, and nothing else that was named changed. 'live' is n/a where the running game cannot say (weather, colour, a rule). An edit that could not be tried because the edit before it failed counts as not worked. Below the line, 4 more edits typed with nothing clicked (not in the count): 2 of 4 worked.

Base games: A = "a knight defeats three skeletons in a graveyard at night" (job 13739); B = "a farmer collects six pumpkins on a farm with four chickens and a dog" (job 13740)

| edit | kind | on | job | s | landed (spec) | live | nothing else lost | worked | what went wrong |
|---|---|---|---|---|---|---|---|---|---|
| place a campfire here | place at a point | A | 13741 | 4.1 | yes | yes | yes | yes |  |
| place a fence here | a run along a line | A | 13742 | 4.0 | yes | yes | yes | yes |  |
| place a sign here that says Beware of the crypt | place a readable thing | A | 13743 | 4.1 | yes | yes | yes | yes |  |
| make it sunset | time of day | A | 13744 | 34.2 | yes | yes | yes | yes |  |
| replace the skeletons with zombies | swap a character | A | 13745 | 34.3 | yes | yes | yes | yes |  |
| make the player a wizard instead of a knight | swap a character | A | 13746 | 34.3 | yes | yes | yes | yes |  |
| remove the campfire | remove a named thing | campfire_here | 13747 | 34.3 | yes | yes | yes | yes |  |
| rule: blocks_enemies on | rule chip on a placed thing | fence_line | 13748 | 4.0 | yes | n/a | yes | yes |  |
| paint the fence red | recolour a named thing | fence_line | 13749 | 40.3 | NO | n/a | yes | NO | the change is not in the rebuilt spec |
| make the knight's armour gold | recolour a named thing | A | 13750 | 34.2 | NO | n/a | yes | NO | the change is not in the rebuilt spec |
| make it rain | weather | B | 13751 | 32.3 | yes | n/a | yes | yes |  |
| add two wolves as enemies here | add characters at a spot | B | 13752 | 32.3 | NO | NO | yes | NO | the change is not in the rebuilt spec; not in the running game |
| remove the chickens | remove a named thing | B | 13753 | 30.3 | yes | yes | yes | yes |  |
| change the goal to collect ten pumpkins | change the goal's count | B | 13754 | 32.2 | yes | yes | yes | yes |  |
| replace this with a cat | swap the character you clicked | B | 13755 | 30.3 | yes | yes | NO | NO | changed besides: placed.cat@-11,5: None -> '|blocks_enemies' |
| remove the grass from the ground | grass and ground | B | 13756 | 32.2 | NO | n/a | yes | NO | the change is not in the rebuilt spec |
| make the fog thicker | live dial (no rebuild) | B |  |  | n/a | NO | yes | NO | not in the running game; live only: the patch is applied to the running game and is not written to the spec, so a later rebuild starts from the old value |
| drop a bench from the palette | drag and drop (live, no rebuild) | B |  |  | n/a | yes | yes | yes | live only: it is in the running game until the page reloads; the studio stages 'place a bench here' for Apply edit to keep it |
| add a campfire next to the knight | (supplement) place (typed, nothing clicked) | A | 13757 | 34.2 | yes | yes | yes | yes |  |
| remove the campfire | (supplement) remove a named thing (typed, nothing clicked) | typed_campfire | 13758 | 34.3 | yes | yes | yes | yes |  |
| rule: safe_zone off | (supplement) rule chip on a placed thing | typed_campfire | 13759 | 4.1 | NO | n/a | yes | NO | the change is not in the rebuilt spec |
| make the campfire's flames blue | (supplement) recolour a named thing (typed, nothing clicked) | typed_campfire | 13760 | 36.2 | NO | n/a | yes | NO | the change is not in the rebuilt spec |

## What a click reports

A grid of clicks over each base game's first view, through the Inspector's own pick (window.__game.pick). Every answer is a tagged thing or 'ground'; a click with no answer hit nothing (the sky).

- A (job 13739): {"sent": 700, "answered": 663, "no_answer": 37, "picks": {"ground:ground": 663}}
- B (job 13740): {"sent": 700, "answered": 700, "no_answer": 0, "picks": {"ground:ground": 692, "collectible:pumpkins": 6, "player:farmer": 2}}
