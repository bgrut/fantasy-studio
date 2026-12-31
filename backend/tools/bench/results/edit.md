# The edit benchmark

18 edits driven through the studio's own edit call (POST /api/game/export with base_job_id and the clicked point), no UI. **Edits that worked: 18 of 18.** Worked means: the change is in the rebuilt game's spec, the running game does not contradict it, and nothing else that was named changed. 'live' is n/a where the running game cannot say (weather, colour, a rule). An edit that could not be tried because the edit before it failed counts as not worked. Below the line, 4 more edits typed with nothing clicked (not in the count): 4 of 4 worked.

Base games: A = "a knight defeats three skeletons in a graveyard at night" (job 13941); B = "a farmer collects six pumpkins on a farm with four chickens and a dog" (job 13942)

| edit | kind | on | job | s | landed (spec) | live | nothing else lost | worked | what went wrong |
|---|---|---|---|---|---|---|---|---|---|
| place a campfire here | place at a point | A | 13943 | 4.1 | yes | yes | yes | yes |  |
| place a fence here | a run along a line | A | 13944 | 4.1 | yes | yes | yes | yes |  |
| place a sign here that says Beware of the crypt | place a readable thing | A | 13945 | 4.0 | yes | yes | yes | yes |  |
| make it sunset | time of day | A | 13946 | 34.3 | yes | yes | yes | yes |  |
| replace the skeletons with zombies | swap a character | A | 13947 | 4.1 | yes | yes | yes | yes |  |
| make the player a wizard instead of a knight | swap a character | A | 13948 | 36.2 | yes | yes | yes | yes |  |
| remove the campfire | remove a named thing | campfire_here | 13949 | 4.0 | yes | yes | yes | yes |  |
| rule: blocks_enemies on | rule chip on a placed thing | fence_line | 13950 | 4.1 | yes | n/a | yes | yes |  |
| paint the fence red | recolour a named thing | fence_line | 13951 | 4.0 | yes | n/a | yes | yes |  |
| make the knight's armour gold | recolour a named thing | A | 13952 | 4.1 | yes | n/a | yes | yes |  |
| make it rain | weather | B | 13953 | 32.3 | yes | n/a | yes | yes |  |
| add two wolves as enemies here | add characters at a spot | B | 13954 | 4.1 | yes | yes | yes | yes |  |
| remove the chickens | remove a named thing | B | 13955 | 4.1 | yes | yes | yes | yes |  |
| change the goal to collect ten pumpkins | change the goal's count | B | 13956 | 32.3 | yes | yes | yes | yes |  |
| replace this with a cat | swap the character you clicked | B | 13957 | 4.1 | yes | yes | yes | yes |  |
| remove the grass from the ground | grass and ground | B | 13958 | 4.1 | yes | n/a | yes | yes |  |
| make the fog thicker | live dial (no rebuild) | B |  |  | n/a | yes | yes | yes | live only: the patch is applied to the running game and is not written to the spec, so a later rebuild starts from the old value |
| drop a bench from the palette | drag and drop (live, no rebuild) | B |  |  | n/a | yes | yes | yes | live only: it is in the running game until the page reloads; the studio stages 'place a bench here' for Apply edit to keep it |
| add a campfire next to the knight | (supplement) place (typed, nothing clicked) | A | 13959 | 36.3 | yes | yes | yes | yes |  |
| remove the campfire | (supplement) remove a named thing (typed, nothing clicked) | typed_campfire | 13960 | 4.0 | yes | yes | yes | yes |  |
| rule: safe_zone off | (supplement) rule chip on a placed thing | typed_campfire | 13961 | 4.0 | yes | n/a | yes | yes |  |
| make the campfire's flames blue | (supplement) recolour a named thing (typed, nothing clicked) | typed_campfire | 13962 | 4.1 | yes | n/a | yes | yes |  |

## What a click reports

A grid of clicks over each base game's first view, through the Inspector's own pick (window.__game.pick). Every answer is a tagged thing or 'ground'; a click with no answer hit nothing (the sky).

- A (job 13941): {"sent": 700, "answered": 663, "no_answer": 37, "picks": {"ground:ground": 662, "npc:shepherd": 1}}
- B (job 13942): {"sent": 700, "answered": 700, "no_answer": 0, "picks": {"ground:ground": 692, "collectible:pumpkins": 6, "player:farmer": 2}}
