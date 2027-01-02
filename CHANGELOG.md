# Changelog

All notable changes to Fantasy Studio are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Pre-1.0 versions are internal milestones during the constraint sprint leading to public early access and the V1.0 launch. They're documented here transparently — Fantasy Studio has never been a stealth project.

---

> **Version numbers.** App releases are the GitHub tags (`v1.1.0` … `v1.3.0`). The `1.3.x`–`1.4.x` headings further down are internal pipeline milestones from the spring of 2026, before the app had its own release numbering.

## [Unreleased]

### Hands stay hands, a market has stalls (2027-01-02)

Six new games were built and each hero was looked at from the front.

- **Hands are never recoloured.** A park ranger "in a green jacket" had green hands: his gloves are as dark as his coat, so they were taken for it. What lies past the wrist is now left out of every recolour, gloved or bare, as the head and throat already were. Armour keeps its gauntlets with the rest of its metal.
- **A chef's whites are already white.** "A chef in a white coat" had white laid over his own whites, and it ran down one trouser leg. The model already wears what was said, so nothing is recoloured and the build says so.
- **A market has stalls.** "A chef chases three chickens through a night market" ran through a dark wood with nothing for sale. A market, bazaar or fair that names no stall of its own is given three, and two lanterns by night.
- **The manor walk check is steady.** The gate read how far the pelvis rides 0.9 s after the hero set off, when a third of the window was still standing, so it sat on its 1.5 cm floor and failed one run in four. It now reads after 1.7 s of walking: 3 to 5 cm on eight runs of eight.
- **Seen and not fixed.** A jacket's colour still runs into the top of the trousers (the ranger). The lighthouse keeper keeps his own dark coat instead of a yellow raincoat, because it cannot be put on cleanly.
- **Checked.** Click-and-edit 18 of 18, plus 4 of 4 typed edits. Detailed descriptions 246 of 254 (97%, from 245); named things in the world 72 of 72; the hero's stated looks 13 of 20 (from 12). Four spot games won at 59 or 60 fps with no errors. Benchmark 30 of 30 built, named things 87 of 87; the race ran at 50 fps and the tank at 58, every other game at 59 or 60. Gate 100 of 100.

![a nurse in blue, a ranger in green and a wizard in purple, each with their own hands](.github/assets/games/v70/hands-stay-hands.jpg)

### A bank, two bridges, an anvil, and villagers who run (2027-01-02)

- **The bank.** "Five bandits guard the bank" had a saloon and no bank. A frontier town now gets one: clapboard walls behind a tall false front with BANK painted across it, a porch on posts, a door and barred windows, facing the street.
- **A wooden bridge.** Named among a shrine's things, it was never built unless the whole game was about a bridge. It now arches over a small pond ringed with stones, with red rails.
- **A rope bridge.** Round a ruin it now sags between two stone plinths with steps: planks on foot ropes, hand ropes above.
- **An anvil is a thing, not a job.** "A blacksmith's anvil" in a market square made a wizard forge three heats before the goblins he was told to defeat. The smith's things named as things are now built as things (an anvil on its stump, a hammer across it), and the goal is the one that was written. A blacksmith who forges still forges.
- **Villagers who run away.** Townsfolk a description says run, flee, scatter or hide now go about their day until a foe comes within 13 m, then run from it and calm down once it is gone. They are nobody's quarry: the hero does not hunt them and they count toward no goal. Watched in play: a villager bolted when a goblin reached 13 m and opened the gap to 24 m.
- **Not done.** A sash (a ring round the waist stands off armour like a hoop), a hat on a hero whose model already wears one, and the four stated clothing colours that cannot be put on cleanly.
- **Checked.** Click-and-edit 18 of 18, plus 4 of 4 typed edits. Detailed descriptions 245 of 254 (96%, from 241); named things in the world 72 of 72 (from 69); what a character does 31 of 31; the hero's stated looks 12 of 20. Four spot games won at 60 fps with no errors. Benchmark 30 of 30 built, named things 87 of 87; the race ran at 49 fps, every other game at 59 or 60. Gate 99 of 100 on the first pass: the haunted manor's walk check measures how far the pelvis rides and wants 1.5 cm; it read 1.4 cm on 2 of 8 reruns and passed the other 6. Nothing in this round touches the walk; the measurement sits on its limit and is to be steadied.

![the bank, the wooden bridge, the rope bridge and the anvil](.github/assets/games/v69/bridges-bank-anvil.jpg)

### Named things that went missing (2027-01-02)

The detail benchmark's list of dropped details was gone through one thing at a time.

- **A city of streets takes named things.** "Traffic lights, a bus stop, a fountain" were all left out of a city laid out on a street map, because nothing was placed there at all. They now stand on the pavement, just past the kerb of the road the way runs along, never inside a building or in the mouth of a crossing. The traffic lights the city already raised at its crossings are named, so the running game can say it has them.
- **No lamp posts in the road.** A taxi at night among traffic lights was given the lantern game: an oil gauge on the screen and a row of lamp posts standing in the carriageway. The lantern is carried on foot; a hero who drives, rides, sails or flies does not get it.
- **Blocks of ice on a frozen lake.** They were refused as standing in water. A block of ice stands on the ice as well as beside it.
- **The chickens are counted.** A farm with four chickens reported none: the hens belong to the flock, not the cast, and the game's own report left them out. They are in it now, wandering or fleeing.
- **A reef says it has coral.** What grows is named by its kind, so the running game can confirm coral, kelp and the rest.
- **A merchant at his stall.** Where a stall stands and the description puts a merchant, a vendor or a trader at one, one of the townsfolk already cast stands in front of it under that name.
- **Vines are not a vineyard.** A jungle temple "hung with vines" was planted with rows of grapes on trellises. In a jungle, a ruin, a swamp or a cave the word grows no vineyard; it raises broken stone columns wound and hung with vines instead.
- **Not done.** Villagers who "run away" still wander. A rope bridge, a wooden bridge, a bank and a sash are still not built.
- **Checked.** Click-and-edit 18 of 18, plus 4 of 4 typed edits. Detailed descriptions 241 of 254 (95%, from 231); named things in the world 69 of 72 (from 63); the hero's stated looks 12 of 20. Four spot games won at 60 fps with no errors. Gate 100 of 100. Benchmark 30 of 30 built, named things 87 of 87; the race ran at 42 fps and the tank at 53, every other game at 59 or 60. Still missed: eight stated clothing colours, the bank, the two bridges, and villagers who should run away.

### A recolour is clean, or the hero keeps their own clothes (2027-01-01)

Brandon's rule for characters is that none may be blotchy. Four more ways a stated clothing colour came out in patches were found by building heroes and looking at them, front and back.

- **The garment is the colour of the hands.** A gardener asked for green overalls had green hands; a farmer girl in blue overalls had blue ones. Where the garment that was found is skin-coloured and the hands are that colour too, no colour can tell them apart, and the figure keeps the look it came with.
- **Half the garment would be spared as skin.** A postman asked for a grey suit kept orange blots on the chest. Where much of the garment found is of a colour the recolour spares as skin, the figure is left.
- **Cleaner, or not at all.** An astronaut's white suit asked to be orange kept white blots on the shoulders. The share of cloth allowed to sit on the edge of the found colour is now 12%, down from 30%.
- **Never the face, the throat or the beard.** An explorer in a blue parka had a blue beard, blue nostrils and blue lips. What lies round the head and the upper neck is outside every recolour.
- **The postman is played by the man.** The library's postman is a blue uniform from the front and an orange one from behind.
- **What this costs.** A hero left alone does not wear the colour that was asked for, and the detail benchmark counts that as a miss. A blue parka, a brown jacket, a red jacket, a yellow raincoat and a white coat still go through, and are shown in `.github/assets/games/v67/clean-recolours.jpg`.
- **Not fixed.** A coat recoloured over dark trousers takes the trousers with it. The library's astronaut and burglar are poor models in their own right.
- **Checked.** Click-and-edit 18 of 18, with 4 of 4 typed edits. Four spot games won at 60 fps with no errors. Gate 100 of 100. Benchmark 30 of 30 built, the same twice, named things 87 of 87; the race at 48 fps and the tank at 56, every other game at 59 or 60. The detail benchmark used to credit a stated colour whenever the spec carried it; it now asks the running game, and a hero who kept their own clothes is a miss. Counted that way, detailed descriptions are 231 of 254 (91%) and the hero's stated looks 12 of 20: the pirate's red coat, the farm girl's blue overalls, the diver's yellow wetsuit and the detective's grey coat are not worn. The 93% and 16 of 20 reported for the round before counted those four as kept.

### What the hero wears on their head and carries (2027-01-01)

- **A hat the description gives the hero is on their head.** "A pirate captain in a red coat and a black tricorn hat", "a farmer girl in blue overalls and a straw hat": the coat and the overalls were worn and the hat was dropped. A tricorn, a straw hat, a fedora or a plain brimmed hat is now built in the colour that was said and hung on the hero's head bone, so it nods and turns with them. It is seated on the head that is drawn, measured from the figure's own skin, not on where the rig says a head should be.
- **Only on a bare head.** Half the library's people already wear something (a chef's hat, a woolly cap, a helmet, a hood) and a second hat on top is worse than none. Every figure's head bone sits at the same height, so the shape of the head does not tell them apart; twenty-two figures were looked at one by one and marked bare, and a hat goes on those only. A figure whose own hat is the one that was asked for (the explorer's brown hat, the detective's) keeps it and says so.
- **A shield on the arm, a staff in the hand.** "A knight carrying a silver shield" carries a heater shield on the left forearm, its face turned outward; "an old wizard with a wooden staff" holds one even when there is nothing to fight. A cloak was already made of cloth; it is now recorded with the rest of what the hero wears.
- **A sash is not made.** A ring round the waist stood off a monk's sleeves and a samurai's armour like a hoop, so it was taken out and nothing is claimed for it.
- **A jacket does not turn the face green.** A hunter in near-black clothes asked for a green jacket went green from her boots to her brow: a garment that dark cannot be told from hair and shadow. Such a figure keeps the look it came with, and a garment found by its colour stays near where it is worn.
- **The detail benchmark counts these only when the running game shows them**: a hat, shield or staff is kept when the game reports it built on the hero, or when the model's own is the one that was named.
- **Checked.** Click-and-edit 18 of 18, with 4 of 4 typed edits. Detailed descriptions 235 of 254 details kept (93%, was 90%); the hero's stated looks 16 of 20 (was 9), named things in the world 63 of 72, who the hero is 12 of 12. Four spot games won at 60 fps with no errors. Gate 100 of 100. Benchmark 30 of 30 built, the same twice, named things 87 of 87; the race at 50 fps and the tank at 57, every other game at 59 or 60. Still dropped: the sheriff's white hat and brown leather coat, the samurai's sash, the explorer's green jacket over near-black clothes.

### What a room is said to hold (2027-01-01)

- **A room holds what the description puts in it.** "Inside there is a grandfather clock, a fireplace, a grand piano, a tall bookshelf, a candle and a portrait on the wall" built the manor's hall with a crate and two chairs in it: named things were stood beside a path out of doors and nowhere else. Ten pieces are now built in code and stood at the far end of the hall, the wall the hero faces on coming in: a grandfather clock whose pendulum swings, a fireplace with a lit fire and a mantel, a grand piano with its lid propped and a bench, a bookcase of books, a candle or a branch of candles on a small table, a portrait in a gilt frame (over the fire when there is one), an armchair or a pair facing the fire, a suit of armour with a halberd, and a chandelier hung from the ceiling. Each is tagged with its own name for click-and-edit and has a collider.
- **The same inside a building you walk into.** "A knight explores a castle great hall with a roaring fireplace, a suit of armour, a chandelier and two leather armchairs" is an outdoor world with the castle at its door; the hall behind that door now holds all four. In a castle the chimney breast is coursed stone to the ceiling, in a house plaster.
- **One of it, not two.** The planner had cast the clock and the candle as library models stood somewhere in the level. When the room builds the piece, that copy is taken out of the cast.
- **Five more props out of doors:** a cherry tree in blossom with petals under it, a snowmobile, a crashed rover with a wheel off, kelp, and giant clams with a pearl. A snowmobile or rover the hero rides is still the hero's.
- **A fence is a run.** "A wooden fence" is three panels end to end along the path, not one panel standing alone.
- **Looked at:** the manor hall and the castle hall from two views each, and each outdoor prop in its own game (snowy village, arctic, Mars, reef). Not done: rooms other than a house or a castle (a cafe, a museum, a dungeon) take no named pieces; a city built on a street map still takes no named props (the night taxi's bus stop, fountain and traffic lights); a shepherdess is still played by a man.
- **Checked.** Click-and-edit 18 of 18, with 4 of 4 typed edits. Detailed descriptions: 228 of 254 details kept, 90% (was 85%); named things in the world 63 of 72 (was 52); the hero named correctly 12 of 12. Four spot games won at 60 fps with no errors. Gate 100 of 100. Benchmark 30 of 30 built, the same twice and running; named things 87 of 87; the race runs at 47 fps, every other game at 59 or 60.

### What the beach was told to hold, and four more things built in code (2027-01-01)

- **The beach the path crosses is dry.** "On the beach there are a wrecked rowboat, a treasure chest, a campfire, a cannon and a stack of wooden crates" built the island and none of the five: on an archipelago the path is levelled at the waterline's own height, so every spot beside it read as wet. Ground no lower than the path beside it now counts as dry, and all five stand there.
- **Four more props built in code:** a stone statue on its plinth, a standing torch, a block of ice and a bus stop, each raised when a description names it. A torch carried in the hand is still the hero's, not scenery.
- **A pirate's beach is not a bathing beach.** The captain landed among sun umbrellas, towels and a lifeguard hut. Pirates, castaways, treasure and wrecks leave the shore bare unless the words go bathing.
- **Under a sky is outside.** "An astronaut repairs a moon base under a black sky" was the base's corridors. A Moon or Mars base that the words put under a sky, on the surface or outside is the ground out of doors, under the stars. No base building stands on it yet.
- **A courtyard is out of doors.** "A ninja sneaks through a moonlit temple courtyard past stone statues and burning torches" was a hall under a ceiling. A theft set in a courtyard, a garden or the grounds is played outside.
- **A cowgirl is a woman.** She was played by the moustached sheriff. The library's woman plays her, under her own name.
- **Looked at, ten new games** (pirate island, jungle temple, arctic trail, city park, moon base, ninja, lumberjack, nurse, cowgirl, castaway), each in play, from the front and side-on mid-stride. Not fixed: a shepherdess is still read as a shepherd and played by a man, and rooms indoors still take no named props.
- **Checked.** Click-and-edit 18 of 18 (and 4 of 4 typed). Detailed descriptions: 217 of 254 details kept (85%, up from 82%), named things 52 of 72 (was 43), hero named 12 of 12. Four spot games won at 60 fps with no errors. Benchmark 30 of 30 built, same twice and running, named things 87 of 87; the tank game ran at 55 fps and the race at 50. Gate 99 of 100 in the run: the Crystal Works rank-perk test failed on a coin flip (a rig on a 90% seam yielded 40 ticks of 40 at rank 0, which the test reads as the perk being on already) and passed on two reruns; none of this round's code is in that game.

### Fog at night is one dark air, and a hero keeps the word you used (2026-12-31)

- **Fog at night has no skyline.** "A detective searches a foggy harbour at night" swallowed its far forest in grey fog and drew it against a navy sky full of stars: a hard grey treeline hung in the air. Thick fog at night is now one dark colour, fog and sky the same, and no stars shine through it (`__noFogSky` turns this off).
- **Called what you called them.** A zookeeper played by the ranger was named "ranger" when clicked. The model's name stays for the rules that read it; the hero now also carries the word that was said (`player.called`), and that is the name the click shows. The two benchmarks count it.
- **A ghost hunter is not a ghost.** "A ghost hunter creeps through a foggy graveyard banishing three ghosts" was played by a ghost, or by a plain man, because no ghost hunter stands in the library. The detective in the trench coat plays the part, under the hunter's own name. A shepherd, whose own model is pale and soft, is played by the robed pilgrim.
- **The boss's bar clears the compass.** In five screen layouts the bar is pinned to the top edge, where three games in five carry a compass strip, and the boss's name was written across it. The bar now drops below the strip.
- **Goals still to come can be read.** The later lines of the goal list were at less than half strength and vanished over trees; they are brighter, with a dark edge.
- **Looked at, eleven new games** (zookeeper, knight and tower, blacksmith, astronaut, shepherd, pirate captain, detective, samurai, botanist, ghost hunter, gondolier), each in play, from the front and side-on mid-stride. Not fixed: a moon base "under a black sky" is built indoors, a pirate captain's "red coat" is left alone because the model wears no coat, and the detective's coat has pale patches of its own.
- **Checked.** Click-and-edit 18 of 18 (and 4 of 4 typed). Detailed descriptions 208 of 254 (82%), hero named 12 of 12. Four spot games won at 59 to 60 fps with no errors. Gate 100 of 100. Benchmark 30 of 30 built, same twice and running; named things 87 of 87 (the zookeeper now counts); tank 57 fps, race 46, the rest 60.

### A black coat is one coat, and the sea has no sky (2026-12-31)

- **A dark garment is found whole.** "A lighthouse keeper in a yellow raincoat" came out yellow in patches: the model's coat is black, and the measure of colour divided by brightness, so black and the grey of its own highlights read as two different colours. Colour is now measured as the departure from grey, and against a dark garment the deepest folds, which have no colour left to compare, count as the garment. The keeper's coat is yellow all over; a detective's coat green, a samurai's armour red, and the nine recolours of the round before are as clean as they were. A robe's lining of another colour stays its own.
- **Coral grows, it is not cast.** "A diver collects pearls on a coral reef" lay fifty red cards on the seabed: the library's coral is a picture on a thin slab, and it was placed as one of the cast. Coral named as scenery is left to the reef's own, grown in code.
- **No sky from the seabed.** The same diver looked up at a summer sky with clouds in it. Under the surface the distance is the water's colour; the sky and the clouds return on surfacing (`__noDeepSky` puts them back).
- **Looked at, nine new games** (lighthouse keeper, beekeeper, viking, chef, ninja, mountaineer, mail carrier, knight and princess, the reef), each in play, from the front and side-on mid-stride. Walking reads right on all of them. Not fixed: the beekeeper model is pale and soft, a tower is a stone keep, and a boss's name bar sits over the compass.
- **Checked.** Click-and-edit 18 of 18 (and 4 of 4 typed). Detailed descriptions 208 of 254 (82%), hero named 12 of 12. Four spot games won at 59 to 60 fps with no errors. Gate 100 of 100. Benchmark 30 of 30 built, same twice and running; named things 86 of 87; tank 57 fps, race 50, the rest 60.

### Clean, or left alone (2026-12-31)

- **Brandon, of the heroes in the round before:** "some of these characters look to be blotchy ... this cannot happen". Two causes, both real.
- **The garment is found by its own colour.** The band of the round before cut a straight line across a one-piece suit at the thigh, and inside it coloured every texel that was not skin-coloured, so a pink shirt took blue in patches and a white shoe in spots. The figure's own texture is now read where the garment should be: the colour most of the cloth has there is the garment, up to three tones of it (lit, mid, shaded), and every texel of those tones takes the new colour and keeps its own light and dark. The edge of the colour is the garment's own seam. Where the colour really runs on past the band (a duster to the knee, a one-piece suit) it is followed; a jacket whose colour ends at its hem is not followed into the trousers. Skin stays skin. Off: `__noTintFind`.
- **Sure, or not at all.** Where no one garment holds most of the cloth in that part of the body, or much of the cloth sits on the edge of the colour that was found, the hero keeps the look they came with. A hero left alone is better than a hero in patches.
- **What this costs.** Where a model's shirt and trousers are one colour, both take the new one: "a red shirt" on the cowboy reddens his waistcoat, duster and trousers. Clean was chosen over exact.
- **Eighteen people judged by eye.** Every person in the library was drawn on one sheet and looked at. Eighteen came out of the generator smeared, fused or malformed and the measurements had passed them (the girl whose arm ran into her side, the diver with wings for shoulders, a cat burglar that was a black shape). Each is played by the nearest sound model until it is made again: girl and tightrope walker by the woman, farmer by the gardener, cowboy by the sheriff, diver, lifeguard and swimmer by the surfer, child and kid by the toon kid, baker and hot dog vendor by the chef, cat burglar by the burglar, chaser by the thug, snowboarder by the mountaineer, caravan leader by the pilgrim, prince by the knight, paranormal investigator by the detective. Off: `FS_SEEN_POOR=0`. The detective, princess and beekeeper are not good either and have no sound stand-in; they stay.
- **Walking.** The stand-ins were drawn side-on in two frames of their walk: knees bend forward on all that are used. The skier walks on skis and the wanderer's legs merge mid-stride, so neither is used as a stand-in.
- **Pictures.** `.github/assets/games/v61/garment-by-its-own-colour.jpg`, `garment-by-its-own-colour-2.jpg` (each row: back, front, the model's own look).
- **Checked.** Click-and-edit 18 of 18 (and 4 of 4 typed). Detailed descriptions 208 of 254 (82%), the hero named as asked 12 of 12, hero looks 9 of 20. Four spot games won at 60 fps with no errors. Gate 100 of 100. Benchmark 30 of 30 built, ran and matched; named things 86 of 87; tank 56 fps, race 46, factory 56, pixel art 54 this run. The first pass of the checks caught the stand-ins renaming the hero (a diver was called a surfer): the name is now the word's own and only the body is the stand-in's, and the checks were run again.

### The garment, not the girl (2026-12-31)

- **A garment colours its own part of the body.** "A farmer girl in blue overalls" was blue from her boots to the top of her hair: the colour went to everything that was not skin-coloured. Each garment now has a band of the figure's height (overalls from the ankle to the bib, a coat from the thigh to the collar, trousers from the ankle to the waist) and only what lies in it takes the colour. Off: `__noTintBand`.
- **More garments are read.** Raincoat, coat, jacket, hoodie, sweater, shirt, vest, poncho, trousers, jeans, shorts, skirt and boots join the suits, robes and armour. Where two garments are named ("a yellow jacket and green trousers") the first is worn and the second is still left.
- **Room around what the description named.** An igloo stood half inside a tree and a scarecrow in a bush. Trees, bushes, rocks, grass and litter now keep off the props a description names, as they keep off a building. Off: `__noPropRoom`.
- **Pictures.** `.github/assets/games/v60/garment-colours.jpg`, `room-around-props.jpg`.
- **Checked.** Detailed descriptions: 208 of 254 details kept (82%; was 206), the hero's stated looks 9 of 20 (was 7). Click-and-edit: 18 of 18. Four spot games (manor, moon, fox, samurai) won at 59 to 60 fps with no errors. Gate 100 of 100. Benchmark: built 30 of 30, named 86 of 87, same spec twice 30 of 30, same world 30 of 30, runs 30 of 30, moves 28 of 28, falls 19 of 19, closes 25 of 25; the tank game drew 56 fps and the race 46, unchanged. Still open: a hat, a sash and a cloak take no colour, and the second of two named garments is left.

### The things a description names (2026-12-30)

- **Named, so built.** "The farm has a windmill, a scarecrow, a stone well, hay bales, a wagon and three barrels" used to build the farm and none of the six. Twenty-four things are now built by the runtime itself, part by part in metres, and stood beside the path out of the start in the order they were named: barrel, crate, hay bale, well, scarecrow, flag, tent, cannon, water tower, wagon, tombstone, lantern post, hitching post, market stall, igloo, anchor, fountain, satellite dish, torii gate, bell, traffic light, windmill (its sails turn), cactus and rowboat. A number is kept ("three barrels" is three), a bare plural is a small group, and each can be clicked, moved, recoloured or removed like anything else placed.
- **Why not the library's models.** The first try stood the library's model for each word. The "wagon" was a car on its side, the "rover" another, the flag lay flat on the ground and the kelp was a ribbon of camouflage. Only the ship stood right, and it is the one library model still used here.
- **A prop is not a character.** The planner listed a wagon, a water tower or a fountain as cast, which sent each to be generated or played by whatever model carried the word. Those are taken out of the cast before casting and stood as props.
- **Two more words that derailed a game.** "A wrecked rowboat" in a list of things on a beach put the captain at the oars of a dory, and "a tent, a flag, a rowboat" in a meadow did the same to a walker. "A water tower" raised a castle tower with a door to walk through.
- **Seen and left.** A prop can land in a bush or beside a rock: the scenery is not cleared around it. On an island or by a lake a prop that finds no dry ground beside the path is left out and the build says so. Inside a building nothing is placed yet (the manor's clock, piano and fireplace). The hay bale is one flat colour. In a town the props stand at the street's edge, checked on one western town only.
- **Checked.** Detailed descriptions: 206 of 254 details kept (81%; was 187, 74%), named things in the world 43 of 72 (was 24). Click-and-edit: 18 of 18, and 4 of 4 typed with nothing clicked. Four spot games (manor, moon, fox, samurai) won at 60 fps with no errors. Gate 100 of 100. Benchmark: built 30 of 30, named 86 of 87, same spec twice 30 of 30, same world 30 of 30, runs 30 of 30, moves 28 of 28, falls 19 of 19, closes 25 of 25; the tank game drew 55 fps and the race 46, as in the round before. Still open: a prop can stand in a bush or against a tree, rooms get no props, and a raincoat or wetsuit colour still flattens the whole figure.

### A colour of its own, and edits that need no planner (2026-12-30)

The edit benchmark ran the same eighteen edits twice and got two scores, 13 and 12: whatever goes through the planner is not the same twice. Four kinds of edit never landed at all. And in the detail benchmark single words turned whole games.

- **Edits read from the words.** A recolour, a cast member added at a spot, a swap of the clicked or the named character, and the grass are now applied to the game's plan directly, in four seconds instead of thirty-four, the same every time. Anything not understood this way still goes to the planner.
- **Anything can be given a colour.** "Paint the fence red", "make the knight's armour gold", "make the campfire's flames blue". The hero, every character and every placed thing has a colour of its own now. A tint keeps each texel's light and dark and changes its hue, so a painted fence still shows its boards. Armour, a sword or a shield takes only what is near grey, so a knight in gold armour keeps his leather; flames and lamps take only what glows.
- **The hero wears the colour the sentence gave.** "An astronaut in an orange spacesuit", "a wizard in a purple robe", "a samurai in black armour": one garment that covers the body, with one colour, is worn. The cloth takes the colour; what is skin- or hair-coloured is left.
- **"Add two wolves as enemies here"** adds two wolves, hostile, where you clicked. **"Replace this with a cat"** on a clicked dog swaps the dog and nothing else. **"Remove the grass"** removes it and the build no longer puts it back. A rule turned off by its chip stays off: a campfire's safe zone used to come back with every build.
- **One word in a list is scenery.** "The farm has a red barn, a windmill, a scarecrow..." was built as the factory game and lost all twenty-two of its details; a mill, a bakery or a brewery named as one item of a list is now a building in the world. "Blocks of ice" no longer builds a city, "ten small fish drift in a school" no longer builds classrooms on the sea bed, "investigates a Victorian manor ... Inside there is a grandfather clock" is the manor's rooms and not a dungeon, and "two polar bears hunt the explorer" no longer gives the explorer three explorers to hunt.
- **Seen and left.** A hat, a sash, a cloak or a coat over other clothes has no colour of its own yet, so "a red coat and a black tricorn hat" is still not followed. A recoloured suit is one flat colour where its own texture was plain. The placed campfire is a bare cone of flame. Named things in the world (a water tower, a cannon, a scarecrow) are still only there when the setting happens to build them: that is the next round. The terrain, a tree or one blade of grass still cannot be picked or recoloured on its own.
- **Checked.** Click-and-edit benchmark 18 of 18 (12 before), with the four typed edits 4 of 4; "remove the chickens" is also read straight from the words now, and the farmyard hens can be clicked. Detail benchmark 187 of 254 kept, 74% (177 before): the hero's stated looks 7 of 20, named things 24 of 72, and the farm description 13 of 22 (0 before). The hens are still not counted by the running game's own cast list. Gate 100 of 100 with no failures or stale pictures; benchmark built 30 of 30, named 86 of 87, same game twice 30 of 30, runs 30 of 30, tank 54 and race 46 frames a second (58 and 50 the run before; no change here touches them). Four spot games (manor, moon, fox, samurai in black armour) won at 60 with no errors. The gate ran before the hen tag and the remove edit went in; those two were checked by the two accuracy runs after.

### Click, then change it: measured (2026-12-30)

Brandon: the claim should not be only that one sentence makes a game. A detailed description should be followed accurately, and after a build "they can click on anything and edit it to whatever". Neither had been measured. Two new benchmarks sit beside the first: `backend/tools/bench/detail_bench.py` (twelve descriptions of three to six lines, every checkable detail listed and scored against the built game) and `backend/tools/bench/edit_bench.py` (eighteen edits driven through the studio's own edit call with the clicked point, each scored on whether the change landed and nothing else named was lost).

- **Detailed descriptions: 177 of 254 details kept (70%).** Characters present 31 of 35, what they do 26 of 31, goals and their counts 30 of 32, time of day and weather 14 of 16, the place 8 of 12. The two weak kinds are the hero's stated looks (6 of 20) and named things in the world (28 of 72), and they share a cause: on a fresh build the planner has no slot for either, so they appear only when the library model or the setting's own dressing happens to match. Single words also turn a whole game: "windmill" made a farm the factory game, "blocks of ice" built a city, "a school of fish" a school. 57 of the 177 rest on the game's plan and were not confirmed in the running game. None of this is fixed yet.
- **Click and edit: 7 of 18 before, 13 of 18 after.** Three faults were behind most of the failures:
  - *Every "place X here" with a spot clicked died.* A second function named `_singular` inside the build hid the module's own from the lines above it. Renamed.
  - *A typed edit with a spot clicked died in the exporter.* The base world was carried into the edited game field by field as raw dicts, where the exporter expects typed scatter. With nothing clicked the copy helper was not even imported, the error was swallowed, and the world was not carried at all, which is the only reason those edits survived. The base world now goes through the world's own model, so "the world stays unless the edit speaks of it" holds either way; grass, trees and water count as speaking of it.
  - *The fog dial did nothing on land.* The studio's fog slider and the fog of a polish pack set a density, and on land the fog is the kind with a near and a far. The dial now sets how far the eye sees.
- **What can be clicked.** As themselves: the hero, each character, pick-ups, goal objects, things placed in the studio, breakable props. Everything else (terrain, grass, trees, rocks, buildings) answers as ground with a position. The sky does not answer.
- **Seen and left.** Nothing can be recoloured: there is no colour on the hero, a character or a placed thing ("paint the fence red", "make the armour gold" and "make the flames blue" all changed nothing). "Add two wolves as enemies here" and "remove the grass" did not land. Turning a campfire's safe zone off does not stick: the build gives it back. A campfire typed with nothing clicked was placed off the reachable ground. Each description and each edit was run once.
- **Checked.** The edit benchmark was run three times: 7 of 18 on the old backend, 13 of 18 after the fixes, and 12 of 18 in the run kept in `results/edit.md`, made after the full gate. The difference between the last two is one edit, "replace this with a cat" on a clicked dog: the planner swapped the dog both times, and the last time also set a second cat down at the clicked spot. Edits that go through the planner are not the same twice; that is the next thing to take away from it. The fog dial is counted as failed in that file because the benchmark's own check had a fault (a comment that swallowed the rest of its line), corrected since; the dial itself was checked by hand on a land game.

### The first time is at the card (2026-12-30)

Brandon, of the marketing videos: "when an explosion or something big happens it'll stall very slightly". A second probe (`backend/tools/shotgate/_hitchrun.mjs`, the benchmark's own player with a stopwatch on it) plays a game to its win and reports every frame over 40 ms, what code ran in each stall, and every shader the graphics card had to build during play.

- **What stalled.** A tank game played to its win froze for 650 ms when the first enemy tank was destroyed. Its burnt paint, the fireball and the smoke were all made at that moment, and the card builds a shader the first time each new kind of thing is drawn: three of them, there and then.
- **One of each, hidden, from the start.** The warm-up at the opening card already draws everything in the scene, hidden or not. One of each kind of effect now waits there, hidden: the sparks of a pick-up or a kill, a damage number, smoke, flame, a flash, and four kinds of point particles. They are never shown, never cast a shadow and cannot be clicked.
- **A wreck's paint is made with the vehicle.** The burnt paint of every enemy tank, helicopter and submarine is made when the vehicle is, not when it dies, and warmed with the rest, its wheels and track links (drawn as many copies of one part) included.
- **Result.** In the tank game no shader is built during play any more, and the frame in which the first tank is destroyed takes 54 ms where it took 650. Off: `?noprime=1`.
- **Seen and left.** Only the effects named here are covered; another game's own effects (a spell, a rocket, a collapsing wall) may still build a shader at first use, and each has to be found with the probe. The stalls of 0.3 to 1.0 s while the opening card is up are the warm-up itself, before play. On a machine doing other work the same game still shows stalls of 0.4 to 0.6 s that are not ours to fix.
- **Checked.** The tank game and three fresh builds (manor, moon, fox) all won with no errors, three at 60 frames a second and the tank game at 52. Gate 100 of 100. Benchmark: built 30 of 30, named things 86 of 87, same spec twice 30 of 30, same world twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25; tank 58, race 50. This is also the first gate on Windows over the backend changes made for macOS and Linux.

### The eye does not stop the world (2026-12-30)

Brandon opened a game link and it lagged: "we can't have that, it took a sec to load and sometimes lagged", and in the marketing videos "when an explosion or something big happens it'll stall very slightly". A new probe (`backend/tools/shotgate/_loadprobe.mjs`) loads a game, walks it for twenty seconds and reports what it downloaded, how long it took to be ready and every frame longer than 50 ms; with `PROFILE=1` it also says where four seconds of play went.

- **A hitch three times a second, in every game.** The eye adaptation measured the finished frame's brightness by drawing the game's canvas into a small 2D one and reading it back. The browser can only do that by finishing the whole frame on the graphics card and copying it out, there and then: every twelfth frame took 80 to 130 ms where the others take 16, and the read was a third of all the time in play. The benchmark's frames-a-second figure is a typical frame and never showed it. The frame is now shrunk to 32 by 18 on the card and read there without waiting; the result is collected at the head of a later frame; and a steady, bright scene is looked at once in a second and a half, a changing or dim one five times a second as before. In twenty seconds of walking the market, frames over 50 ms went from about 65 (each about 100 ms) to 18 (each about 55 ms). The measured brightness is the same (0.29 before, 0.29 after). The old read: `?ae=sync`.
- **Seen and left.** Collecting even a finished read still costs about 55 ms on this machine in headless Chrome, so the hitch is rarer and smaller, not gone; ending it altogether means measuring and applying the brightness on the card. A game downloads 55 to 67 MB before it starts (characters and scans 21 to 28, ground textures 15, motion data 5.4, the sky 5.2), which is the wait on a share link: not yet cut. The first explosion's stall is not yet measured. The timings were taken on a machine doing other work and move from run to run.
- **Checked.** Four spot games (the market, manor, moon and fox) were won at 60 frames a second with no errors. The gate passed 100 of 100 with no reruns. The benchmark: built 30 of 30, named things 86 of 87, same world twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25; the tank game ran at 54 and the race at 50. One figure moved: "same spec twice" was 27 of 30, not 30. In all three (samurai, race, tower defence) the only difference between the two builds is the intro sentence the planner writes; the worlds are the same. This change does not touch the planner, and the cause is not yet found.

### The longer step, and arms that swing (2026-12-30)

Brandon chose townspeople's quick short steps as the next thing, and then: "really needs to look realistic like major games before we can market". Eight frames of one villager's walk, taken side-on in a single run with everything in front of and behind the body clipped away, showed the short steps and a second fault beside them.

- **The longer step.** A townsperson crossing the market at 1.4 m/s did it on a stroll that covers 1.0, so the stroll was played 1.4 times faster: 143 short steps a minute, where a person at that pace takes about 115 longer ones. A hurried walk now swings each thigh further about the middle of its swing (up to 1.3 times) and is played that much slower, and the hips ride lower by what the longer step costs in height, so the planted foot stays on the ground. At 1.4 m/s the stroll is played 1.12 to 1.24 times faster instead of 1.4. Only the walk, only two-legged bodies within 90 m of the player. Off: `window.__noLongStep`.
- **Arms that swing.** The walk held both forearms out at the waist, still, as if carrying a tray. Each arm now hangs and swings against the leg on the other side: the upper arm goes forward as that thigh does (up to 18 degrees), and the elbow bends a little more as the hand comes forward. It fades in when a body starts to walk and out when it stops, so standing, running and fighting poses are untouched. Off: `window.__noArmSwing`.
- **Seen and left.** The planted foot slides as much as before (0.27 to 0.55 m/s against 0.13 to 0.51): the step is longer, not better pinned. The swing is modest and the hand still sits a little forward of the hip. Townspeople in this market walk straight through tall grass and planting beds. A villager who only strolls (0.9 m/s) gets no longer step, as intended. The run is unchanged.
- **Checked.** The same villager photographed over one walk cycle before and after ([picture](.github/assets/games/v55/villager-walk-before-after.jpg)). Four spot games (the market, manor, moon and fox) were won at 60 frames a second with no errors. The gate passed 100 of 100 with no reruns. The benchmark headline is unchanged (built 30 of 30, named things 86 of 87, same world twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25); the tank game ran at 57 and the race at 53.

### In its own colours (2026-12-29)

The last round left a note that the bandit's model was "one flesh colour from hat to boots: an asset fault". It was not the model. Laid out flat, the bandit's colour sheet is a beige coat, a red bandana, red trousers and brown boots, front and back. The colour was being lost in the game.

- **The enemy's glow was a flat red.** An enemy is lifted a little so it reads against the ground. By day that lift was one red-tinted glow, the same on every part of the body. In sun it was lost; in the shade of a wood it was most of the light there was, and the bandit stood pink from hat to boots. The lift now shines through the body's own colour sheet: in shade the coat is still beige and the trousers still red. Enemies with no colour sheet, and every enemy under a dim sky, are lit as before. Off: `window.__noOwnLift`.
- **Seen and left.** A hit still flashes the body red, but through its own colours now, so dark clothes flash less than pale ones. The bandit's sheet is soft on the back and blotched where coat meets trouser; a tool to repaint backs from fronts was written, found unnecessary for this fault and not kept. Three heroes photographed from behind (knight, farmer, detective) are clean.
- **Checked.** The bandit photographed from behind and from the side at 2.8 m in the forest camp, before and after ([picture](.github/assets/games/v54/bandit-shade-before-after.jpg)). Six spot games ran at 60 frames a second with no errors; the five with a mission the test driver can play were won (the rebuilt bandit camp among them), and the sixth is the sheep-herding meadow, which the driver does not play. The gate passed 100 of 100 with no reruns. The benchmark headline is unchanged (built 30 of 30, named things 86 of 87, same world twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25); the tank game ran at 53 and the race at 40, as before.

### A coat on every animal (2026-12-29)

![Top: a grey horse from two metres, before as smooth as porcelain and after with a grain of short hair. Bottom: a sheep, before with flat painted patches and after with a knobbly fleece](.github/assets/games/v53/animal-coats-before-after.jpg)

Brandon asked for the animals to be looked at next ("think those are mainly good, humans were the main problem"). Photographed from the side, a walking sheep, a standing dog, a trotting horse and a running wolf move as they should, and nothing in how they move was changed. Up close their coats were the fault.

- **The copy keeps it.** The close-up surface detail of October (thread on cloth, grain on skin, streaks of fur) and the metal and roughness painted onto each body are put on by a hook in the material's shader. Every character but the hero is given its own copy of its material, to be tinted and flashed on its own, and a copied material does not carry the hook: none of it had reached anybody but the hero. A copy is now armed again as it is made.
- **A coat on every animal.** The detail went only onto bodies that carry their own metal and roughness values. The horse, the dog and the wolf carry none and had no coat at all; the sheep did, and wore faint streaks. Every four-legged furred animal, told by its model's name, now gets the coat at full strength, since its colour sheet holds no hair.
- **Wool.** A sheep, a lamb, an alpaca or a llama gets wool in place of streaks: rounded tufts with the hollows between them dark, and a stronger relief.
- **One shader per size of body.** The body's scale is written into the detail shader, and bodies of different sizes could be handed one another's; the scale is part of the shader's key now.
- **Seen and left.** The fleece is a little blocky from very close, where its relief is steeper than the screen can slope smoothly. On a villager and a bandit the detail is in place but faint, as it was made to be on a body that wears a colour sheet, and the two look the same before and after. The bandit's model is one flesh colour from hat to boots: an asset fault, not touched. Scaled and feathered animals get no coat.
- **Checked.** Horse, sheep and dog photographed from 1.3 to 1.7 m before and after; villager and bandit from 1.4 m before and after. No shader errors in the meadow game. Six spot games ran at 60 frames a second with no errors; the five with a mission the test driver can play were won, and the sixth is the sheep-herding meadow, which the driver does not play. The gate passed 100 of 100 with no reruns. The benchmark headline is unchanged (built 30 of 30, named things 86 of 87, same world twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25); the tank game ran at 53 and the race at 40, as before.

### The ground a step covers (2026-12-29)

No picture: skating does not show in a still. The numbers are below.

The round before left the other characters' feet unchecked. Measured this time: where each foot is, frame by frame, against the ground and against the body.

- **The ground a step covers.** A villager walking at about 1.25 m/s took one stride every 2.2 seconds, in slow motion, and its planted foot was carried forward over the ground at 0.97 m/s. Every two-legged character's walk was taken to cover 2.5 m/s and its run 5; on these bodies the captured walk covers about 1.0 m/s and the run about 1.9, so both were played at half speed and the body skated the rest. Each character's walk and run are now stepped through once when it is made, and the speed its planted foot moves back under the body is measured and used. How fast a body may move is unchanged.
- **The stride follows the average.** The stride rate was set each frame from the ground covered that frame, which arrives in uneven lumps (0.8 to 3.4 m/s on a body moving at a steady 1.5), so the legs sped up and slowed down from frame to frame. It follows a short average now.
- **A hurried walk before a slowed run.** A character changes from the walk to the run at 1.7 times the walk's own pace (it was 1.45 times a pace the walk never had). A walk played up to 1.7 times still reads as a walk; a run slowed to match reads as wading.
- **The chin comes down, at any distance.** Yesterday's guard on a walker's tipped-back head reached sixty metres; it reaches the whole scene now. The manor's ghosts, 42 to 72 m away, went from ten degrees tipped back to three.
- **Seen and left.** The slide is about halved, not gone: the measure counts any forward movement of the ankle while the foot is low, which includes the ankle rolling over a planted foot, and what is left of real sliding inside it was not separated out. Townspeople at their usual 1.5 m/s now take quick short steps (a stride in 0.9 to 1.0 s), because the captured walk is a slow stroll with a half-metre step; a longer-stepped walk clip would look better than a faster short one. The captured run is closer to a jog. Four-legged animals were not touched or measured.
- **Checked.** Six villagers, before then after: one stride every 2.24 s, then 1.04; planted foot carried forward at 0.83 to 1.00 m/s, then 0.18 to 0.52. Five running bandits: one stride every 1.44 to 1.95 s, then 0.52 to 0.89; planted foot 1.11 to 2.19 m/s, then 0.28 to 0.64. Head tilt of walking villagers and running bandits, mean -3 degrees at 7 to 90 m. Five games played through and won at 60 frames a second (village, bandits, manor, astronaut, fox). Gate 100 of 100, no reruns. Benchmark headline unchanged: built 30 of 30, named things 86 of 87, same world twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25; below 59 frames a second the tank (51), the race (38) and the pixel game (58) as before, and the dragon game at 58, which was at 59 or above the round before.

### The chin comes down (2026-12-28)

![Left, before: a villager walking with the head tipped back, looking at the sky. Right, after: the same villager at the same moment, head level](.github/assets/games/v51/villager-chin-before-after.jpg)

The round before fixed the hero's walk and left the other characters unphotographed. A walking villager, taken from the side and measured bone by bone against the skeleton's rest pose.

- **The chin comes down.** A townsperson walked with the head tipped back thirteen degrees and the neck five, looking at the sky; the same body standing holds the head level. The walk clip, on this skeleton, throws the head back. A walking head tipped back more than three degrees is now brought forward by the rest, about the body's right. Two-legged characters within sixty metres of the hero only.
- **Seen and left.** The trunk of a walking villager is upright (hips to chest within four degrees) and was left alone. The legs were hidden by fences and grass in most frames and were not measured; other characters play plain walk and run clips with no leg solver, so the hero's faults of the round before do not apply to them, but their feet were not checked for sliding. Running enemies and four-legged animals were not photographed.
- **Checked.** Two walking villagers, head tilt from rest, lowest, mean and highest over two and a half seconds: -16, -13, -9 and -15, -12, -6 before; -5, -3, -1 and -4, -3, -1 after. The standing gardener, -2, 0, 1 before and -2, -1, 0 after. The manor's three wandering ghosts, 43 to 73 m from the hero, measured -13, -10, -7 before and the same after: they were outside the sixty metres, so a far walker seen through a long lens still looks up. Four games played through and won at 60 frames a second (village, manor, astronaut, fox). Gate 100 of 100, no reruns. Benchmark headline unchanged: built 30 of 30, named things 86 of 87, same world twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25; below 59 frames a second only the tank (52), the race (38) and the pixel game (58), as before.

### How a person walks (2026-12-28)

![Four rows of four frames from the side: the walk before (both knees bent, short step in front) and after (front leg straight at heel strike); the run before (chest arched back, chin up) and after (a slight forward lean, head level)](.github/assets/games/v50/walk-run-before-after.jpg)

![Left, before: a walker held against a building, the trailing leg bent backwards at the knee. Right, after: standing nearly upright at the wall](.github/assets/games/v50/knee-before-after.jpg)

Brandon, on the last pictures: the knees looked inverted, and then, after the first fix, "the leg is still super weird, it's not right like how real humans walk". Both were true. Four faults, found by photographing the hero from the side and measuring the legs and trunk.

- **A knee bends forward.** The leg solver took the knee's side from the clip's own knee, measured off the line from the hip to where the foot was being put. A foot held where the clip never had it swung that line past the knee, and the knee came out behind it: a leg bent backwards like a bird's, by up to 31 cm at a wall. The knee is now kept on the pelvis's own front side of that line.
- **A walk is not pinned.** A second pass pinned each planted foot to the ground while the body walked on, to stop it sliding. The captured stride never matches the body's pace exactly, so the pin caught each foot early and held it late: the step in front shrank from 33 cm to 20, the leg behind was dragged out to 51, and both knees stayed bent the whole stride: a crouched shuffle. Moving, the legs are now the captured stride's own; a foot is pinned only standing or turning on the spot.
- **The chest over the hips.** In a run the hips and low spine leaned forward nine degrees and the chest bent back against them, eight degrees on the knight and twenty-one on the city walker, which arched the upper body and threw the chin up. A chest tilted back more than five degrees behind the spine under it is now brought forward by the difference.
- **Stopped by a wall, not marching at it.** Yesterday's round left a body held against a wall stepping at about 1.8 m/s in a squat, because the motion matcher was still being asked for a sprint. Held hard against a wall the stride is now the pace the body really makes and a little over, and the matcher is asked for that pace.
- **Seen and left.** With the pin gone a planted foot can slide a little where the body's pace and the captured stride differ, most at a 6 m/s run, which no captured run reaches; the slide was not measured (the attempt to measure it gave noise). The hero still shuffles at the wall rather than standing dead still, and the hands do not go to it. All of this is the hero on two legs: other characters use a different leg path that has not been photographed this way, and four-legged heroes are untouched. The chest guard acts on the chest bone only: neck and head follow it.
- **Checked.** City walker and prairie knight, before then after. The foot's reach from the hip along the way it is going, walking: 51 cm behind and 20 in front, then 40 and 33. Chest tilt from the standing pose in a run: -21 and -8 degrees, then +4 and +6 (hips +9 throughout). The knee's distance in front of the hip-to-ankle line, lowest seen: at the wall -0.31 m, then +0.02; through idle, walk, run, jump, stop, backing up and sidestepping -0.03, then +0.01; samurai on mountain slopes -0.06, then +0.01. Six games played through and won (city, knight, samurai, manor, astronaut, fox), five at 60 frames a second and one at 56. Gate 100 of 100, no reruns. Benchmark headline unchanged: built 30 of 30, named things 86 of 87, same world twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25; below 59 frames a second only the tank (50), the race (41) and the pixel game (57), as before. This is also the full benchmark the round before could not finish.

### Against the wall (2026-12-28)

![A walker held against a building in the city, pushing at a slow pace instead of running on the spot](.github/assets/games/v49/city-against-the-wall.jpg)

- **Against the wall.** A hero held against a wall ran on the spot at full stride: the legs took the speed that was asked for, not the speed the wall allowed. What the wall takes now comes out of the stride. Square on, a run drops to a slow push; along a wall at a slant, to about the pace the body really makes; and the run comes back as soon as the way is clear.
- **Seen and left.** The push is the walk slowed down, not a pose of its own: the hands do not go to the wall. The stride held against a wall wavers between about 1.5 and 2.3 m/s. Only the hero on foot: characters other than the hero, riders and vehicles are as they were. The tank game's frame rate was profiled and left: standing it draws 57 fps, and neither its shadows nor its 248 small tank parts account for more than a frame or two.
- **Checked.** In "a taxi driver picks up three passengers in a busy city", run into a building: before, the stride read 6 m/s while the body moved 1.2; now the stride reads about 1.8 while the body moves 0.4, and in the open the same run reads 6 as before (the picture). In "a knight crosses an open prairie to reach a stone tower" the run over the hills was never slowed except where it struck something. Six games (a detective at a haunted manor, the prairie knight, the city taxi driver, a samurai on a mountain path, an astronaut on the moon, a fox in an autumn forest) each played to a win at 60 fps. The full gate passed 100 of 100 with no reruns. The benchmark did not finish cleanly, and not because of this change: the test machine's disk filled during it. The first 24 sentences built, matched themselves and played as before (the tank game at 53 fps, the night race at 40, the rest 59 or 60); the 25th built once with its skeleton missing, and the last five stopped with "not enough space on the disk". The benchmark figures in the repository are left as the last full run, and this round's benchmark is owed once there is room.

### The spring (2026-12-27)

![A knight a moment after takeoff, chest thrown up and back, arms coming away from the sides](.github/assets/games/v48/knight-takeoff.jpg)

- **The spring.** A jump left the ground with the trunk exactly as it stood. The push now throws the chest up and back (about 0.15 rad at its most) and the arms a little out, and both settle within a third of a second, before the tuck in the air takes over.
- **Shoulders that heave.** A winded hero bent and straightened at the waist only. The arms now come away from the sides as the chest fills and fall back as the trunk bends, against the bend, so the breath shows in the shoulders as well.
- **Seen and left.** The spring is small and easy to miss from the chase camera. The jump still leaves the ground on the frame the key is pressed: there is no crouch before it, on purpose, since a delay would be felt in the hands. Characters other than the hero get neither. Four-legged heroes get neither.
- **Checked.** In "a knight crosses an open prairie to reach a stone tower": at takeoff the spring read 0.45, the trunk went back 0.14 rad and was upright again in under 0.3 s (the picture); after a seven second run the arms swung out between 0.01 and 0.07 rad, largest when the trunk's bend was smallest. Six games (the prairie knight, a samurai on a mountain path, a nomad in the dunes, an astronaut on the moon, a detective in a haunted manor, a fox in an autumn forest) each played to a win at 60 fps. The full gate passed 100 of 100 with no reruns. Benchmark: 30 of 30 built, 86 of 87 named things, same twice 30 of 30, moves 28 of 28, falls 19 of 19, closes 25 of 25; the tank game drew 52 fps, the night race 52 (its best in a benchmark run so far, after the far-cars round: 34, 34, 45 and 41 before) and the pixel-art knight 56, the rest 59 or 60.

### Far cars (2026-12-27)

![A night street race seen from behind the hero's car, other cars down the street](.github/assets/games/v47/night-race-far-cars.jpg)

- **A car a block away drops what cannot be seen from there.** A street of forty cars drew every brake disc, grille slat, mirror, plate and lamp lens of every one of them to the end of the street, about a thousand draws a frame, and the night race was the slowest game in the benchmark. Past about 45 m a car now keeps its body, glass, wheels and lights and drops those small parts; past about 80 m it also drops its trim and rims and casts no shadow. The hero's own car and any car near the camera are whole.
- **A correction to earlier rounds.** Their notes said people other than the hero do not lean. They do, and have since September: they bank into a turn, pitch with a start and a stop, and follow a slope. What they lack is the landing fold, the tuck in the air, the dust and the breath.
- **Seen and left.** The parts go and come back in one frame, not faded; on the night street this was not visible in pictures. Other heavy props (street furniture, trees) have no such levels.
- **Checked.** In "a tokyo drift racing game through neon streets at night", on a quiet machine, the frame rate standing at the start went from 46 to 53 and on a drive down the street from 53 to 55 up to 60, with draws per frame down from about 760 to about 590; 28 of the 37 cars were at the far level and 5 at the middle one (the picture). The benchmark does not show the gain clearly: its night race drew 41 fps this run against 34, 34 and 45 in the last three, which is inside the spread, and the short play test draws 60 on a quiet machine both before and after, so the measured gain is the standing and driving probe above and nothing more. Five games (the night race, a desert tank fight, a taxi in a busy city, a detective in a haunted manor, a knight on a prairie) each played to a win; the last four drew 60 fps and the night race 38 while other work was running. The full gate passed 100 of 100 with no reruns. Benchmark: 30 of 30 built, 86 of 87 named things, same twice 30 of 30, moves 28 of 28, falls 19 of 19, closes 25 of 25; the tank game drew 49 fps and the pixel-art knight 58, the rest 59 or 60.

### Out of breath (2026-12-27)

![A knight standing a little bent in prairie grass just after a long run](.github/assets/games/v46/knight-out-of-breath.jpg)

- **A run winds the hero.** A body stopped after a long run as fresh as it started. After about five seconds flat out, a hero that stops now stands a little bent and the trunk heaves, fast at first, then slower and shallower as the breath comes back. A short dash does little; walking does nothing.
- **A correction to the round below.** Its note said the feet still sink and float on a steep slope because the legs do not reach. That was wrong: the gait engine has bent the legs and lowered the hips to the ground under each foot since October. A second leg-reach written this round fought it, measured worse, and was thrown away.
- **Seen and left.** Only the trunk moves: the shoulders do not rise and the hands do not go to the knees. The hero is winded the same on the moon in a suit. People other than the hero are never winded.
- **Checked.** In "A knight crosses an open prairie to reach a stone tower", after a seven-second run the trunk's forward bend swung between 0.01 and 0.09 rad for six and a half seconds after stopping and was still from then on (the picture is one frame of it; a still cannot show the heave). That game, the samurai, the desert nomad, the moon astronaut, a haunted-manor detective and an autumn fox were each played to a win by the benchmark's runner at 60 fps. The gate passed all 100 with no reruns. The benchmark built 30 of 30, 86 of 87 named things, the same twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25; inside the run the tank game drew 50 fps, the night race 45 and the pixel-art knight 58, the rest 59 or 60.

### Feet on the slope (2026-12-27)

![A samurai standing on a hillside, both feet lying along the slope](.github/assets/games/v45/samurai-feet-on-slope.jpg)

- **The soles lie along the ground.** On a hillside the hero's feet stayed level, so the toes dug in going up and hung in the air going down. A foot that is down now takes the ground's tilt, along the way the body faces and across it; a foot in the swing of a stride keeps the clip's. Standing still on a slope the feet stay tilted. Not indoors, on a deck or in the air.
- **Seen and left.** Four-legged heroes and people other than the hero do not do it.
- **Checked.** In "A samurai climbs a rocky hill to a shrine and fights three bandits" the tilt was measured against the ground's own normal on runs in four directions over slopes of 0.34 to 0.89 rad: the sole came within 0.08 rad of the ground on three and 0.16 on the steepest (the picture). That game, the desert nomad, the prairie knight, the moon astronaut, a haunted-manor detective and a snow-pass climber were each played to a win by the benchmark's runner at 60 fps. The gate passed all 100 with no reruns. The benchmark built 30 of 30, 86 of 87 named things, the same twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25; inside the run the tank game drew 53 fps, the night race 34 and the pixel-art knight 58, the rest 59 or 60.

### The hill (2026-12-27)

![A samurai running up a wooded hillside, the trunk leaning into the slope](.github/assets/games/v44/samurai-uphill.jpg)

- **A body leans into a hill.** The hero went up a slope and down it as upright as on the flat. Moving on a slope the trunk now leans into the hill on the way up and sits back a little on the way down, by how steep the ground is along the way they are going and how fast; standing still they are upright. On a rig with a spine, out of doors, on foot.
- **One step dust, not three.** The footfalls of the round before were laid on top of two older step-dust effects I had missed: each put a pale blob under a runner every fifth of a second on any ground, grass and floors included, and on a forest floor they stood out as grey blobs. Both are retired. The one that is left kicks back from the foot that is down, takes its colour from the ground (darkened), is thin over grass, and is not raised indoors or in water.
- Seen and left: the feet do not tilt to the slope and the stride is the same length uphill as down; four-legged heroes and people other than the hero do not lean; on earth and grass the step dust is now so thin it is hard to see at all; one screenshot of the prairie knight from a camera pinned beside them came out black with only the HUD drawn, as one did two rounds ago, and 42 more frames did not (the pinned camera may have been inside a rock; not confirmed).
- **Checked.** In "A samurai climbs a rocky hill to a shrine and fights three bandits" the trunk leaned 0.30 rad into the hill on a run up it and 0.12 rad back on the way down, and came upright within half a second of stopping (the picture); in "A nomad runs across desert dunes to find four water jars" the same, smaller, on the dunes. Those two, the prairie knight, the moon astronaut, the autumn fox and a haunted-manor detective were each played to a win by the benchmark's runner at 60 fps with the older dust retired. The gate passed all 100 with no reruns. The benchmark built 30 of 30, 86 of 87 named things, the same twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25; inside the run the tank game drew 52 fps, the night race 34 and the pixel-art knight 57, the rest 59 or 60.

### Footfalls (2026-12-27)

![An astronaut running on the moon past the lander, small grey puffs of dust left behind each step](.github/assets/games/v43/moon-footfalls.jpg)

- **A run kicks up dust.** A run over bare dry ground left no mark between a takeoff and a landing. Each step of a run now kicks a small puff back from the foot that is down: grey on the moon, pale on sand and snow, rust on Mars. None out of grass, in water, on a deck or indoors, and none at a walk.
- **No air, no cloud.** On the moon or an asteroid dust does not billow, because there is no air to carry it: every grain now flies its own arc under the low gravity and falls back to the ground, from a step and from a landing alike.
- **Sand and Mars are different dust.** Desert dust was a darker tan than the sand it came from and could not be seen against it; it is now the pale colour of dry sand, and Mars has its own rust.
- Seen and left: on sunlit sand the puffs are a faint haze and easy to miss; snow puffs were not picked out in a picture; people other than the hero raise none; mud and wet ground are not told apart from dry.
- **Checked.** In "An astronaut collects four rock samples on the moon" a run left a trail of grey puffs that fell back to the ground (the picture); in "A nomad runs across desert dunes to find four water jars" a run raised a faint pale haze behind the back foot. Those two, "A climber crosses a snowy mountain pass to light three beacons" and "A knight crosses an open prairie to reach a stone tower" (grass: no puffs) were each played to a win by the benchmark's runner at 60 fps. The gate passed all 100 with no reruns. The benchmark built 30 of 30, 86 of 87 named things, the same twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25; inside the run the tank game drew 52 fps, the night race 34, the pixel-art knight 55 and the dragon game 58, the rest 59 or 60.

### Dust (2026-12-27)

![An astronaut running on the moon beside the lander, a low grey cloud of dust hanging where they came down from a jump](.github/assets/games/v42/moon-landing-dust.jpg)

- **A landing raises dust.** A hard landing and a skid left the ground as they found it. Out of doors on dry ground they now raise a low ring of dust round the feet that drifts out, rises a little and is gone in under a second: more of it the harder the landing, pale on snow, grey on the moon, sandy in a desert, and only a little out of a meadow. Not in water, on a deck or indoors.
- **The forward leg leads a jump.** The tuck always led with the left leg and was the same all the way through. The leg that was forward when the ground was left now leads; the legs are long on the way up and on a fast way down, and drawn up most over the top.
- Seen and left: in tall grass the dust is hidden by the blades; it is the same dust on rock, mud and sand; people other than the hero raise none.
- **Checked.** In "A knight crosses an open prairie to reach a stone tower" four running jumps led twice with each leg. In "An astronaut collects four rock samples on the moon" a running jump left a grey cloud where it came down (the picture). Those two and "A fox crosses a river to collect five acorns in an autumn forest" were each played to a win by the benchmark's runner at 60 fps. The gate passed all 100; the building check failed once inside the full run and passed alone. Its hip-ride reading (how far the hips bob in a walk) had caught a late landing's crouch and read 0.12 m against a limit of 0.09; the reading now leaves out a landing's crouch and a jump's tuck, and on a rebuilt manor the check passed three times running at 0.03 to 0.04 m. The rest of the gate was not run again after that one-line change. The benchmark built 30 of 30, 86 of 87 named things, the same twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25; inside the run the tank game drew 48 fps, the night race 33 and the pixel-art knight 57, the rest 59 or 60.

### Knees (2026-12-27)

![Two frames of a knight in plate over prairie grass: in the air with the leading knee drawn up, and landing in a crouch on bent knees](.github/assets/games/v41/knight-tuck-and-crouch.jpg)

- **Legs tuck in the air.** In a jump the legs kept the stride they had left the ground with. They now tuck, the leading knee drawn up more than the other, and come down again as the ground arrives.
- **A landing on bent knees.** A landing was taken on straight legs with only the trunk folding. The thighs now go forward and the shins back by the same angle, so the feet stay where they are and flat, and the hips sink between them, deeper the harder the landing. Four-legged heroes, riders, platformers, swimmers and flyers are as they were.
- Seen and left: the tuck is the same in every jump and always leads with the left leg; people other than the hero do none of this; one landing picture in testing came out black and did not happen again in four more runs.
- **Checked.** In "A knight crosses an open prairie to reach a stone tower" a standing jump lifted the leading foot 0.26 m above the other at the top, and on landing the hips sank 0.06 m and came back within half a second with both feet on the ground; "A samurai climbs a rocky hill to a shrine and fights three bandits" did the same (0.27 m and 0.06 m). Both were played to a win by the benchmark's runner at 60 fps. The gate passed all 100 with no reruns. The benchmark built 30 of 30, 86 of 87 named things, the same twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25; inside the run the tank game drew 50 fps, the night race 37 and the pixel-art knight 58, the rest 59 or 60.

### Arms in the air (2026-12-26)

![A knight in plate in mid-jump over prairie grass, both arms held out from the body](.github/assets/games/v40/knight-jumps.jpg)

- **Arms come away in a jump.** A jump and a fall were made with the arms where the walk had left them. Off the ground the upper arms now come away from the sides for balance, a hard landing throws them out a little further as the trunk folds, and they settle with it. Not while something is carried or a blow is being struck; four-legged heroes, riders, platformers, swimmers and flyers are as they were.
- Seen and left: the legs keep the walk's pose in the air and the knees do not bend deeper on a landing; people other than the hero do none of this.
- **Checked.** In "A knight crosses an open prairie to reach a stone tower" the hands stood 0.50 m apart at rest, 0.88 m at the top of a standing jump and 0.51 m again a second after; in "A samurai climbs a rocky hill to a shrine and fights three bandits" 0.70, 1.09 and 0.70. Both were played to a win by the benchmark's runner at 60 fps. The gate passed all 100 with no reruns. The benchmark built 30 of 30, 86 of 87 named things, the same twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25; inside the run the tank game drew 51 fps, the night race 34 and the pixel-art knight 58, the rest 59 or 60.

### Bulrushes in the wind (2026-12-26)

![A river bank in pine forest: reeds bent one way by the wind, brown bulrush heads on some stems](.github/assets/games/v39/bulrushes.jpg)

- **Reeds bend in the wind.** The reeds of a river bank stood still while the grass beside them moved. They now bend from the root, more toward the tip, all one way, and harder as a gust crosses them.
- **Bulrush heads.** Three stems in nine carry a brown seed head near the top, and the tips of the leaves are darker, so they no longer go pale in strong sun.
- Seen and left: the reeds still cast no shadow; a seed head is two crossed cards and reads flat from close by.
- **Checked.** "A fisherman walks a green riverbank to find three lost lures" (836 reed clumps) and "A fox crosses a river to collect five acorns in an autumn forest" were each played to a win by the benchmark's runner at 60 fps. The gate passed all 100 with no reruns. The benchmark built 30 of 30, 86 of 87 named things, the same twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25; inside the run the tank game drew 50 fps, the night race 37 and the pixel-art knight 56, the rest 59 or 60.

### From the waist (2026-12-26)

![A knight in plate landing from a running jump in tall prairie grass, trunk folded forward over bent legs](.github/assets/games/v38/knight-lands.jpg)

- **A body leans from the waist.** The lean of the last round turned the whole body about its feet, like a plank: the heels lifted in a start and the soles tipped in a turn. On a hero with a spine and a chest the trunk now takes most of the lean, half in each bone, and the legs stay under it. Four-legged heroes, riders, platformers, swimmers and flyers are as they were.
- **A landing folds the trunk.** Coming down from a jump or a drop the trunk folds forward over the knees by how hard the landing was, and comes up again in about a third of a second.
- Seen and left: the knees do not bend deeper on a landing and the arms do not swing out; people other than the hero neither lean nor fold; the lean on a steady run is slight.
- **Checked.** In "A knight crosses an open prairie to reach a stone tower" the head led the hips by 0.11 m in a start and sat 0.05 m behind them in a stop, with the standing foot on the ground, and an ordinary jump folded the trunk 0.13 rad on landing; "A samurai climbs a rocky hill to a shrine and fights three bandits" leaned the same way, and the fox, on four legs, was unchanged. All three were played to a win by the benchmark's runner at 60 fps. The gate passed all 100 with no reruns. The benchmark built 30 of 30, 86 of 87 named things, the same twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25; inside the run the tank game drew 52 fps, the night race 50 and the pixel-art knight 56, the rest 59 or 60.

### The water's edge (2026-12-26)

![A river through pine forest, reeds standing in the shallows along both banks](.github/assets/games/v37/reedy-bank.jpg)

- **Reeds along a river.** A river that was not a creek met its bank on a clean line, grass on one side and water on the other. In green outdoor games reeds now stand in the shallows and on the wet margin, thick in stretches and gone in others, and small scanned stones lie on the shore above them. Both keep off the way down to the water, decks and bridges, the goal, the people and what is to be found. A creek keeps its own reeds; a sea, a beach, a pond, a canal and a swamp are left as they were.
- Seen and left: the reeds do not move in the wind and cast no shadow; in strong sun their tips are pale; the shore stones are small and mostly hidden in the grass.
- **Checked.** "A fox crosses a river to collect five acorns in an autumn forest" (855 reed clumps) and "A fisherman walks a green riverbank to find three lost lures" (836) were each played to a win by the benchmark's runner at 60 fps. The gate passed all 100 with no reruns. The benchmark built 30 of 30, 86 of 87 named things, the same twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25; inside the run the tank game drew 49 fps, the night race 37 and the pixel-art knight 57, the rest 59 or 60.

### A body leans (2026-12-25)

![A knight setting off across a prairie, leaning into the run](.github/assets/games/v36/knight-leans.jpg)

- **The hero's trunk moves with the push.** The legs ran and the trunk rode above them like a post, through a start, a stop and a turn alike. On foot the body now leans into a start and into a run, sits back against a stop and a skid, and banks into a turn by how fast it is going and how tight the turn is. Sneaking it leans a third as much; an animal on four legs banks the same and pitches less (it already stood along the slope under it). A side-view and a platform game keep the old upright body.
- **Measured at the head** on "A knight crosses an open prairie at sunset to reach a watchtower": the head is 2 cm behind the feet standing, 24 cm ahead setting off, 15 cm ahead at a steady run and 11 cm behind coming to a stop. The bank's direction is from the axes, not measured: the body's turning lag swamped it at the head, and the one picture from behind is too small to tell.
- Seen and left: the lean turns the whole body from the feet, not the spine, so a hard lean lifts the heels a little; people other than the hero do not lean.
- **Checked.** The knight and "A fox crosses a river to collect five acorns in an autumn forest" were each played to a win by the benchmark's runner at 60 fps. The gate passed all 100 with no reruns. The benchmark built 30 of 30, 86 of 87 named things, the same twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25; inside the run the tank game drew 54 fps and the night race 33, the rest 59 or 60.

### A stone stands in the open, and ferns grow beside it (2026-12-25)

![Scanned boulders beside a river in an autumn forest, short grass round them and ferns at their feet](.github/assets/games/v35/boulders-in-the-open.jpg)

- **The scanned boulders can be seen.** The round before set them down wherever the ground was free, and most stood half inside a bush or in grass to their shoulders. They and the stumps now keep clear of every tree and bush that was planted, the grass is short round each of them and round the fallen boughs, and more of them lie near the way than far from it.
- **Ferns.** The fern scan left out of the round before is in: its leaves are cut out by the scan's own alpha map (Poly Haven, CC0, one more 115 KB download), baked into the colour picture. Two to four grow at the foot of a boulder, a few by each stump and bough, and some along the way; about 45 in a game. They are not solid and cast no shadow.
- Seen and left: the ferns are small and dark beside the grass, and some of their stems read as black lines; the boulders are still the scan's own brown and grey.
- **Checked.** "A fox crosses a river to collect five acorns in an autumn forest" (19 boulders, 6 stumps, 5 boughs, 47 ferns) and "A ranger hikes a mossy forest trail to find four lost hikers" (12, 6, 4, 44) were each played to a win by the benchmark's runner at 60 fps. The gate passed all 100 with no reruns. The benchmark built 30 of 30, 86 of 87 named things, the same twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25; inside the run the lowest two games drew 51 and 53 fps, the rest 59 or 60.

### Scanned stone and deadwood (2026-12-25)

- **Stones photographed in the round.** Every stone in a wood was a shape grown in code wearing a photograph. Beside the way through green country now lie boulders, stumps and fallen boughs that were scanned whole: thirteen mossed boulders in twos and threes, two stumps, a dead bough (Poly Haven, CC0; `backend/assets/scans`, 5 MB, listed in its `ATTRIBUTION.md`). They are set down once the game is built, clear of the way, the water, the hero, the people and everything the mission needs; boulders and stumps are solid. Not in snow, sand, desert, a farm, a park, a city, indoors or in a drawn style. `?scans=0` is without. ![a scanned boulder on a river bank](.github/assets/games/v34/scanned-rock.jpg)
- **A cloud takes little from what is already in shade.** The round before dimmed everything under a cloud alike, and under trees the two shades multiplied into murk. The dimming now scales with how bright the place was.
- Seen and left: the fern scan was downloaded and left out (in this format its leaves come on black cards with no cut-out); the boulders are the scan's own weathered brown, not grey; many of them stand half hidden in bushes and tall grass, which grows up to their sides; two small stone scans were downloaded and not used. The picture is from the build that still had the ferns, cropped to the boulder.
- **Checked.** "A fox crosses a river to collect five acorns in an autumn forest" (20 boulders, 6 stumps, 5 boughs) and "A ranger hikes a mossy forest trail to find four lost hikers" were played to a win by the benchmark's runner at 60 fps; "A shepherd gathers six lost sheep on a green hillside" ran at 60. The gate passed all 100 with no reruns. The benchmark built 30 of 30, 86 of 87 named things (the zookeeper is still named a ranger), the same twice 30 of 30, hero moves 28 of 28, falls 19 of 19, mission closes 25 of 25; inside the run the tank game drew 50 fps and the night race 33, the rest 59 or 60.

### Clouds cross the land, and a meadow grows in patches (2026-12-25)

- **Clouds throw their shade.** A fine day lit every metre of a meadow alike, from the hero's feet to the far trees, and it read as a model under a lamp. The sky's clouds now shade the land in drifts some sixty metres across that travel with the wind, over grass, water, trees, mountains and the hero alike; in the shade the light is dimmer and cooler. It is one full-screen pass that reads each pixel's place in the world back from the depth the scene was drawn with. Fine days and sunsets out of doors only: not under rain, snow or fog (the light is already even), at night, indoors, in a cave, under water, in space or in pixel art. `?clouds=0` is without. ![a hillside with cloud shade crossing it](.github/assets/games/v33/cloud-shade.jpg)
- **A meadow grows in patches.** Every square metre of grass stood the same height in the same green, a carpet. It now stands in rank tussocks and grazed lawns a few metres across, darker where it is lush and strawed where it is thin. The flagship's grass is unchanged.
- **A correction to the entry below.** It says the night race read 51 fps alone. That was my quick frame count, which reads low on every game (it gave 44 for a game the benchmark's runner plays at 60). Played alone with the benchmark's runner the night race holds 60; inside a full benchmark run it still reads lower.
- Seen and left: the shade is not cast by the clouds you can see overhead, only by clouds like them; it dims the sky's light as well as the sun's; a game can open with its hero standing in shade.
- **Checked.** "A fox crosses a river to collect five acorns in an autumn forest", "A shepherd gathers six lost sheep on a green hillside" and "A knight rides a horse across a sunset prairie to reach a windmill" were built and played with the benchmark's runner: 60 fps each, the fox's and the knight's played to a win (the runner cannot herd sheep). The full benchmark read 30 of 30 built, 86 of 87 named things, the same twice 30 of 30, hero moves 28 of 28, falls 19 of 19, missions closed 25 of 25; inside the run the tank read 51 fps and the night race 36. The first run of the gate stopped before any gate ran: the flagship demo's copy of the grass file was stale. The demo was rebuilt and the full gate then passed 100 of 100 with no reruns.

### A compass, and a fox that shakes itself dry (2026-12-25)

- **A compass across the top.** Open country had no instrument at all: the way on was the guide's words and a beacon somewhere ahead. Where the top of the screen is free (the game keeps its count elsewhere) and there is no city map, three games in five now carry a compass strip in their own accent and face: the points slide past as you turn, and a mark rides it where the next place lies. `?compass=1` shows it in any such game. ![the compass over an autumn wood](.github/assets/games/v32/compass.jpg)
- **An animal shakes itself dry.** A fox, a dog, a bear or a penguin that has been in over its legs and then stands still on the bank shakes: the body twists fast along its length for a second and the water flies off it in a ring. People, vehicles and swimmers do not. ![the fox shaking on the bank](.github/assets/games/v32/shake-dry.jpg)
- Seen and left: the shake is the whole body turning, not the coat moving over it; the compass is not shown in a city (it has its map), indoors, from the side, on a touch screen, or where the count sits top centre.
- **Checked.** "A fox crosses a river to collect five acorns in an autumn forest" built, ran at 60 fps and was played to a win by the probe; waded into the river and stood on the bank, the fox shook once; the compass's mark lay under the needle when the camera faced the goal. The full gate passed 100 of 100 with no reruns. The full benchmark read 30 of 30 built, 86 of 87 named things (the zookeeper is still named a ranger), the same twice 30 of 30, hero moves 28 of 28, falls 19 of 19, missions closed 25 of 25. The night race read 36 fps inside the run and 51 alone; the previous round's build of it read the same 51 alone, so the round did not slow it, but it is not a 60 fps game.

### After the release (2026-12-19)

- **1.5.0 is released**, and was installed from the published release into an empty folder to see what a stranger gets: a minute and a half on the development machine's connection, every download's checksum checked, all 591 models in place. From that copy "a cat burglar chases a pigeon across the roof of a skyscraper at sunset" and "a fox collects five acorns in an autumn forest" built, ran at 60 fps and were played to a win by the probe. Not run: the setup window itself and the Ollama step.

## [1.5.0] - 2026-12-19

Three days of rounds since 1.4.0, each built, looked at, gated and recorded below, newest first.

### A 1.5.0 installer, built and tested here (2026-12-19)

- **Built.** The desktop app's version is 1.5.0, and `package_release.py 1.5.0` made the engine zip (1.05 GB, the committed backend and the built interface) and the installer (1.8 MB) with their checksums. The model library, the interface and the desktop shell have not changed since 1.4.0, so the library pack published with 1.4.0 still serves.
- **Installed into an empty folder.** The first-run setup installed its own Python, the packages and all 591 models from the local engine zip and library pack, and finished without an error.
- **Five games built from the installed copy.** The rooftop, the iceberg, the wizard and the dragon at the castle, the courier on a motorbike and the ghost in the mansion each built and ran at 60 fps in a browser. The probe played the iceberg, the dragon and the courier to a win; the rooftop and the haunting have people who flee, which the probe does not chase, as on the development copy.
- Not run: the setup window itself, the real downloads from GitHub, and the Ollama step. Not released: the installer fetches its engine from a `v1.5.0` release, which does not exist yet.

### The street is not full of you (2026-12-19)

- **Ordinary cars at the kerb.** In a city you drive through, the parked cars and the traffic were copies of the hero's own vehicle. With a hero on a motorbike the streets held thirty-four copies of rider and bike, each ninety-six separate parts: 3,368 draws a frame, and the game ran at 25 to 30 fps. Where the hero's vehicle is built in code (a motorbike, a kart, a tank) the street's cars are ordinary cars. The same street is 1,338 draws at its busiest and 60 fps. ![the courier's street](.github/assets/games/v31/street-cars.jpg)
- **A hoverbike rider rides.** "A synthwave hoverbike rider collects six neon orbs on a sunset highway" walked. A hoverbike, a speeder bike or a light cycle is played by the motorbike, and "a motorbike rider" or "a biker" rides as surely as someone "on a motorbike".
- **No grass through the asphalt.** The same game had grass standing through every street. The scattered grass was meant to be off in cities and was not; it is now, outside a park.
- Seen and left: the hoverbike is a motorbike on wheels, it does not hover; its "sunset highway" is a city street by day; "a ninja sneaks across temple rooftops" plays inside the temple hall, not on its roofs; the fisherman stands in his rowboat; the low poly astronaut is still a chrome figure under one moon. "A fisherman catches four fish from a rowboat on a misty lake at dawn" was right as built.
- **The opening fits its screen, and a correction.** The benchmark run on this round still showed "a robot repairs three antennas on a space station" with a hero who never moved. The cause given in the entry below (the level bar lying over the Begin button and taking its click) was wrong: that game's opening, four paragraphs of prologue under a two-line title, stood taller than a 720-line window, and the Begin button lay below the bottom edge where no mouse could reach it. Any game with a long prologue could do this in a small window; the arrangements only changed which opening this game drew. The opening now gives up its last paragraphs, then its mark, then some of its title's size, until the button is on screen. Rebuilt with the benchmark's own seed, the game started and was played to a win.
- **Checked.** The hoverbike rider's game and "a courier on a motorbike outruns two police cars through a rainy cyberpunk city" were both played to a win by the probe; the courier's read 60 fps, the hoverbike's 35 on its first run and 60 on the next two. None of the four new games logged an error. The full gate passed 100 of 100 with no reruns, before and after the opening fix. The full benchmark, run again after every fix, read 30 of 30 built, 86 of 87 named things (the zookeeper is still named a ranger), the same twice 30 of 30, hero moves 28 of 28, missions closed 25 of 25. The night race read 45 fps inside the run and 60 fps twice when measured alone, as before, so the stored results are left as they were.

### Where a game keeps its count (2026-12-19)

- **Eight arrangements, one per game.** Every game showed its objective, its hearts and its level bar in the same place, top centre, whatever its faces and colours: the one thing no two shipped games share. Each game now draws one of eight arrangements from its seed: a crown at the top (the old place), a plaque at the foot of the screen, a rail down the right or the left side, a ticker across the top with the level as a line over it, a tag pinned in the corner, a headline under a small title, a slate low on the left. The title's corner and the guide's card move to leave it room. With the faces, accent and frame a game already draws, two games rarely read alike. `?lay=<name>` picks one. ![one game in the eight arrangements](.github/assets/games/v31/hud-layouts.jpg)
- **A touch screen keeps the crown.** Thumbs need the lower corners, so the arrangements apply where there is a mouse.
- **The README shows the last week.** The newest builds section opens with the rooftop, the iceberg and pack ice, the castle bridge and its dragon, the ghost in its mansion, the riders, the desert tomb and the eight arrangements, and the honest state section says what the week's test sentences showed.
- Seen and left: the opening line of a step still arrives in the middle of the screen (it already comes high, low or to the side); the minimap, the boss's bar and the timed meters keep their own places.
- **Two faults the benchmark found, both mine.** The full benchmark was run on rounds 24 to 30 together and two of its thirty games had gone wrong. (1) Since the round that coloured dragons, a sentence that names a dragon with no colour word ("defeats the dragon at the castle") threw an error where the colour was looked up, and the dragon was never made: the mission could not be finished. That fault was in the four rounds pushed before this one. A dragon with no colour word is now left as the library made it. (2) In the first cut of the arrangements, the level bar at the foot of the screen lay over the Begin button and took its click, and "a robot repairs three antennas on a space station" never started. The count, the hearts, the level bar and the step list no longer take clicks. The gate had passed 100 of 100 on both faults; it has no game with an uncoloured dragon and does not press Begin in every arrangement.
- **Checked.** One game was photographed in all eight arrangements, and after the fix a game was started and walked in each of the eight. The benchmark before the fixes read 30 of 30 built, 86 of 87 named things, the same twice 30 of 30, hero moves 27 of 28, missions closed 23 of 24; the two games that failed were rebuilt after the fixes and both were played to a win by the probe (the dragon's five steps of five, the robot's antennas). The night race again read 42 fps inside the run. The stored benchmark results are left as they were, since the whole run was not repeated after the fixes. The full gate, run again after the fixes, passed 100 of 100 with no reruns.

### On a rooftop (2026-12-19)

- **A roof over the city.** "A superhero stops three robbers on a city rooftop at night" was a street at the foot of the towers, in daylight. What happens on a rooftop now happens on one: a flat roof forty-six metres across with a parapet and coping, a brick stair head with a lit door, a wooden water tank on its legs, air handlers, skylights that glow at night, vents and a mast with a red lamp; the street forty-six metres below, picked out in lamps; and the city's towers on every side, some below the roof and some far above it, their windows lit. ![the rooftop at night](.github/assets/games/v31/rooftop-night.jpg)
- **At any hour, in any look.** "A cat burglar chases a pigeon across the roof of a skyscraper at sunset" is the same roof in a low sun, and the comic book version is seen from the side along it. ![the rooftop at sunset](.github/assets/games/v31/rooftop-sunset.jpg)
- **Nobody leaves by the edge.** The parapet is solid. Whoever goes over it is set back where they last stood on the roof, and those who flee are turned at the parapet and cornered there, not run off into the street.
- Faults found on the way: the three robbers, who flee, ran off the edge and stood in the street forty-six metres down; and a block sixteen metres long, meant as the stair head of a neighbouring tower, stood on the roof itself.
- Seen and left: the robbers flee and the probe strikes only those who fight, and the hero hovers six metres up until the player dives, so the fight is closed by script here (three robbers put down, then the beacon); a street lamp from the path's dressing stands on the roof; the comic look's night is pale yellow, not dark; the neighbouring towers are plain boxes with one facade each; the low poly astronaut is still a chrome figure under one moon. "A shepherd herds six sheep into a pen before a storm" and "a noir detective follows a suspect through rainy streets" were right as built.
- **Checked.** All three rooftop games ran at 60 fps; the sunset chase was played to a win by the probe, and the superhero's was won by script. The full gate passed 100 of 100 with no reruns.

### Five letters that can be delivered (2026-12-19)

- **In a side view the work is on the lane.** "A papercraft rabbit delivers five letters across a windy meadow" is seen from the side, where the hero is held to one lane. Four of its five doors stood thirty to fifty metres off that lane, so only the first letter could ever be delivered and the game could not be won. Seen from the side, each place to deliver, mend or light now stands just behind the lane at its own distance along it, no two closer than seven metres and none on the start. This held for every side-view game with such a step, not only this one.
- **A small hero is framed.** A side view that is not a platformer showed eighteen metres of height whoever played, and the half-metre rabbit was twenty pixels tall. A walking hero under a metre is framed in a few body heights, as a platformer's is.
- **Grass that does not hide the hero.** The rabbit ran behind tufts taller than itself. In a side view with a small hero the grass is cut to the hero's size, and lower again between the lane and the camera. ![the rabbit on its lane](.github/assets/games/v31/rabbit-letters.jpg)
- Seen and left: the rabbit is still small and grey against the meadow and stands facing the camera; siege engines stand in the meadow; the probe's own loop for such steps runs longer than its time limit, so the five deliveries are played by hand here; a zero-size framebuffer warning is logged once as the side view starts, on the build from before this round as well.
- **Checked.** All five letters were delivered by hand and the game was won; it ran at 60 fps. The full gate passed 100 of 100 with no reruns.

### A ghost in its house (2026-12-19)

- **A haunting is indoors.** "A ghost haunts a victorian mansion scaring four guests at midnight" was a pine wood with gravestones and no house. A ghost who haunts a building haunts its rooms: the game is inside the mansion, the guests in its hall and rooms. ![the ghost in the hall](.github/assets/games/v31/ghost-mansion.jpg)
- **The ghost you play is a ghost.** The hero was a solid grey figure. Whatever body plays it, it is now the cold translucent figure the game's other ghosts are, and casts no shadow.
- **Scared off, not defeated.** The step read "Defeat 4 guests" and the guide said "You will have to fight. Put down 4 guests." It reads "Scare off 4 guests", and the guide says to drift up close and press F to frighten them away.
- **Four guests, not eight.** The planner's own four guests stood still beside the four who flee, one of them on the ghost's own spot. Only those who flee are in the house.
- Seen and left: the mansion's rooms are plain boards and plaster, nothing Victorian in them; the probe does not chase those who flee, so the scaring is played by hand here; after the last guest the step reads "Reach the beacon"; in "a papercraft rabbit delivers five letters across a windy meadow" the rabbit is hidden in grass taller than it is, its step reads "repair letters", and the probe timed out on it; the low poly astronaut is a chrome figure and the alien planet has one moon, not two. "A blacksmith forges three swords in a mountain village while goblins raid" was right as built.
- **Checked.** The ghost's game ran at 60 fps; all four guests were scared off by hand and the step closed. The full gate passed 100 of 100 with no reruns.

### A mouse you can see (2026-12-19)

- **Filmed from closer.** "A mouse steals cheese from a giant kitchen while a cat prowls" filmed its 20 cm hero from a metre and a half back, because the camera stood off by the length of the body and a mouse is mostly tail: it was a speck on the kitchen floor. A hero under 35 cm is now filmed from about two thirds of that distance. ![the mouse on the kitchen floor](.github/assets/games/v31/mouse-kitchen.jpg)
- **A room has no mist.** The pixel art version of the same sentence was planned at night in fog, and the mouse was lost in grey haze a metre from the camera. A giant room's air is clear, and it is night in it only when the sentence says so.
- Seen and left: the pixel art kitchen is still pale and low in contrast, the white floor washing out the picture, though the mouse can now be made out; the mouse itself is a pale grey on a white tile; the game is still titled "Midnight Cheese Heist" in daylight. Three other new sentences were right as built and are unchanged: a robot gardener in a greenhouse dome on Mars, a pirate captain on a jungle island, and a climber crossing a rope bridge over a gorge.
- **Checked.** Both mouse games ran at 60 fps and the pixel art one was played to a win by the probe. The full gate passed 100 of 100 with no reruns.

### On a castle bridge, and a dragon of its own colour (2026-12-19)

- **What happens on a castle's bridge has a castle.** "A cel shaded wizard duels a fire dragon on a castle bridge" was a clearing in a pine wood with no castle and no bridge. A fight, a duel or a stand on a castle's bridge or drawbridge is now the castle of the storm: the road, the moat, the drawbridge down and the gate behind it, with whoever is fought on the bridge's end. "A knight holds the castle drawbridge against four orcs" is the same place. ![orcs at the drawbridge](.github/assets/games/v31/castle-bridge.jpg)
- **A fire dragon is red.** The library's dragon is pale stone, and a fire dragon, an ice dragon and a black dragon all flew in as the same white one. The word the sentence puts before the dragon colours it (fire, ice, black, green, gold, blue, storm and others), keeping the model's own light and dark; a fire dragon glows a little. ![the fire dragon over the gate](.github/assets/games/v31/fire-dragon.jpg)
- Seen and left: in the cel-shaded look one of the castle's towers and its hall are plain white beside the stone curtain wall; the dragon flies over the bridge and does not land on it; "a viking rows a longship up a fjord to raid a monastery" starts on the shore with no longship drawn up behind them; the lighthouse keeper's game stands in a pine wood; the ice dragon's knight starts in the trees and the first step reads "Reach mountain peak".
- **Checked.** The wizard's duel ran at 60 fps and was played to a win by the probe; the drawbridge stand ran at 60 fps (a five-minute survival, which the probe does not sit through). The full gate passed 100 of 100 with no reruns.

### An iceberg has a top and a side (2026-12-19)

- **A high end, a low end and a sheer side.** The iceberg of the round before was a flat white island with a beach. It is a block of ice standing in deep water now: the hero starts on its high end eleven metres up, the ice falls toward the far end where it comes down near the water, a pinnacle stands behind the start, and all round the edge is a sheer wall into the sea with no shore. Where the ice stands sheer it is bare and blue, banded, deepest at the waterline; snow lies on the top. ![the side of the iceberg](.github/assets/games/v31/iceberg-side.jpg)
- **Other bergs in the sea.** The ring of snowy shore and boulders that stood round the sea is gone. The horizon is open water with other icebergs standing in it, steep-sided, six to twenty metres out of the water, and nothing rides them. ![the sea from the iceberg](.github/assets/games/v31/iceberg-sea.jpg)
- **Pack ice is many floes.** "A polar explorer crosses the pack ice" and "a polar bear hunts three seals on the ice floes" walked one floe. The pack is many floes a step above the water with leads of open water between them; the way across is whole. A lead is knee-deep over a shelf of ice: a seal that slips in swims, and a walker wades across and climbs out the other side. ![a polar bear on the pack ice](.github/assets/games/v31/pack-ice.jpg)
- **Back on the ice.** The sea round a berg is deep and its sides are sheer, so whoever goes into the deep water is set back where they last stood on the ice.
- A fault found on the way: with the leads first cut six metres deep, the seals that fled the bear walked down into them and stood on the sea bed, where the bear could not follow. That is why a lead is a shallow shelf.
- Seen and left: the probe cannot hunt by stealth, so the bear's hunt is closed by hand here (three seals caught, then the beacon); a woman in a flying jacket still stands on the ice beside the bear; the far bergs are soft-edged; nothing slides on the slope, the penguin walks down it; the snowy ranges still stand beyond the sea.
- **Checked.** The penguin's game and the explorer's built, ran at 60 fps and played to a win by the probe; the bear's ran at 60 fps and its hunt was played to the end by hand. The penguin put into the sea was set back on the ice. The full gate passed 100 of 100 with no reruns.

### An iceberg stands in the sea (2026-12-19)

- **Ice with the sea round it.** "A penguin slides down an iceberg collecting six fish" was a snowfield with grass tufts and gazanias growing out of the snow and no water anywhere. An iceberg, an ice floe or pack ice is ice with the sea round it and nothing growing on it; round an iceberg the sea is open water, not a frozen sheet. ![the iceberg](.github/assets/games/v31/iceberg.jpg)
- **Every penguin is the penguin.** The penguins of the cast were still the library's thin-legged ones. They are the one built in code now, each a little different in its waddle. ![one of the colony](.github/assets/games/v31/penguin-colony.jpg)
- **On the ice, not under it.** With the sea in, the cast's penguins were put down on the sea bed. A penguin placed under the water is moved to the ice.
- Seen and left: the iceberg is flat, with no slope to slide down and no cliff of blue ice at its edge; a ring of snowy shore with boulders stands round the sea; "pack ice" is one floe, not many; the polar explorer wears summer khaki and the night is the planner's; the explorer's steps read "Reach penguin 1" to "Reach penguin 4".
- **Checked.** The penguin's game and "a polar explorer crosses the pack ice to photograph four penguins" built, ran at 60 fps and played to a win by the probe. The full gate passed 100 of 100 with no reruns. The full benchmark, run on rounds 20 to 23 together, read as before: 30 of 30 built, 86 of 87 named things (the zookeeper is still named a ranger), the same twice 30 of 30, 25 of 25 missions closed. The night race read 37 fps inside the run and 60 fps twice when measured alone, as in the last benchmark, so the stored results are left as they were.

### A penguin, and a tomb in the desert (2026-12-19)

Four new sentences were built and looked at: a samurai duelling bandits in a bamboo forest in the rain, an archaeologist in a desert tomb, a penguin on an iceberg, a witch gathering herbs in a foggy graveyard. The samurai and the witch were right as built.

- **A penguin is a penguin.** The library's penguin stood half a metre tall on two long thin legs, a wading bird in a dinner jacket. A penguin hero is now built in code: one plump body from tail to crown, black over the back and head, white down the front, gold at the throat; a beak, two eyes, two flippers that hang and swing, two webbed feet that step, a stub of a tail. It rocks from foot to foot as it goes, and stands 0.8 m so the camera behind it has something to look at. ![the penguin](.github/assets/games/v31/penguin.jpg)
- **A tomb in the desert is a tomb.** "An archaeologist explores a desert tomb and finds four golden idols" was open dunes with a wooden arch at the end. The tomb under the ground (painted columns, braziers, the sarcophagus) was only built when the sentence said Egypt, a pharaoh or a mummy. A tomb in a desert, or one an archaeologist goes into, is that tomb. ![the tomb](.github/assets/games/v31/desert-tomb.jpg)
- Seen and left: other penguins in a scene are still the library's; a woman in a flying jacket stands on the penguin's iceberg; the iceberg is a snowfield with no sea round it and no slope to slide down; the tomb's idols lie on the floor with no plinths; the building gate's landing reading (last round) was not looked into further: a diagnostic copy of the gate hung and was removed.
- **Checked.** The penguin's game and the archaeologist's built, ran at 60 fps and played to a win by the probe. Full gate: 100 of 100, no reruns. The benchmark was not rerun this round.

### A fire is a mass of flame (2026-12-19)

- **Flames that climb.** A fire was seven tongues standing where they were put, each swelling and shrinking in place. Flames are now born wide and white-yellow at the bed, climb, lean in toward the middle and with the draught, narrow to a lick and go out red at the top, one after another, in three shapes of tongue over a steady bright bed. This is every fire: the campfire, the burning building, the fire a firefighter puts out. ![the burning building](.github/assets/games/v31/burning-flames.jpg)
- **The ground of a camp is trodden bare.** Long grass grew up through the tents and the fire. No grass grows inside a camp. ![the camp's fire](.github/assets/games/v31/camp-fire.jpg)
- **A camp the sentence names is there.** "A chef gathers four mushrooms in the forest and brings them to camp" and "a ranger sneaks into a goblin camp to steal three gems" ended at a lamp post in the grass: the camp was only built when the planner wrote the last step as reaching it, and here it had written none. Where the walk ends at no named building and the sentence has a camp in it, the walk ends at the camp, and the last step reads "Reach the camp". ![brought to camp](.github/assets/games/v31/camp-named.jpg)
- Seen and left: the fire in a window has a pink haze round it by day; the firefighter's ladder rescue is not played by the probe; the goblin camp's gems lie about the meadow, not in the camp; a zookeeper is still named ranger in the benchmark's one missed check.
- **Checked.** The ranger's raid, the chef's camp and "a knight frees four prisoners from a goblin camp" built, ran at 60 fps and played to a win by the probe; the firefighter's game built and ran at 60 fps. Full gate: 99 of 100 on the first pass; the building gate failed once and passed on its automatic rerun. Run alone ten times it failed twice, each time on one reading: the camera's dip on landing from a jump read 0, as if the probe's jump had not been taken. This round does not touch jumping or the camera; whether it is the probe or the game is not found, and it is the next thing to look at. The benchmark was not rerun this round.

### On horseback, and head first (2026-12-19)

- **The last round unseated every rider of a horse; they are back.** The rule that nobody rides a mount smaller than they are measured the mount against 1.2 times the rider's height, and a horse of ordinary size is not that long: from the last commit a cowboy, a knight or a wizard on a horse was a horse alone again. Only the pegasus, then 3 m tall, passed. The measure is now three quarters of the rider's height, which still turns away a dragon the size of a dog. The gate does not look for a rider, which is how this got through; the riders were looked at this time, each one.
- **"On horseback" is riding.** "A cowboy on horseback herds five cattle into a corral" was a cowboy on foot, and "a knight rescues the princess from the tower and escapes on horseback" a knight on foot: only "rides", "riding", "mounted on" and "astride" were read. "On horseback" (and camelback, elephantback, dragonback), and "on her horse", "upon his dragon", put the hero in the saddle. ![on horseback](.github/assets/games/v31/horseback.jpg)
- **A dragon flies head first.** The library's dragon stands reared up, and flew that way, like a statue carried along. A flying creature that stands taller than it is long leans into its flight as it gathers speed, nearly level at full speed, and rears up again to hover; its rider leans with it. ![the dragon in flight](.github/assets/games/v31/dragon-flight.jpg)
- **A wing is not a sheet of paper.** The pegasus' wings arch from root to tip and droop to their trailing feathers, a feathered arm runs along each leading edge, and a second, shorter row of feathers lies over the first. ![the wings](.github/assets/games/v31/pegasus-wings.jpg)
- **A pegasus is a big horse.** It was sized with the dragons, 3.2 m, so the horse that plays it stood 3 m with a knight like a child on its back. A pegasus is 2 m.
- Seen and left: the dragon has no wingbeat (its model has no animation); over the floating islands the white wings are lost against the white cloud; the wings beat as one piece, with no fold at the wrist; herding is still not played by the probe.
- **Checked.** The dragon and the pegasus games built, ran at 60 fps and played to a win by the probe; so did the knight's rescue on horseback; the cowboy's herding built and ran at 60 fps. The rider is seated in all four. Full gate: 100 of 100, no reruns. The benchmark was not rerun this round.

### A rider in the air (2026-12-19)

- **Whoever rides a thing that flies is on it.** "A knight rides a pegasus between floating islands" flew a horse with nobody on it, and "a wizard rides a dragon over a volcano" a dragon alone: a rider was only ever seated on a mount that walks. The rider is seated on a flyer the same way, at the back's own height behind the withers, and goes where it goes.
- **A pegasus has wings.** The horse that plays one is given them: two wings of white feathers from the withers, scalloped along the trailing edge, that beat (quicker in the air, folded up and back at a stand on the ground). ![the pegasus](.github/assets/games/v31/pegasus.jpg)
- **Big enough to carry somebody.** The library's dragon is the size of a large dog, and the wizard stood on it. A dragon or a wyvern that carries a rider is 3.6 m, a griffin, a phoenix or an eagle 2.6; and nobody is seated on a mount shorter than they are tall. ![the dragon](.github/assets/games/v31/dragon-rider.jpg)
- Seen and left: the pegasus' wings are flat sheets, thin from behind; the dragon flies upright, as it stands; a horse that plays a pegasus is 3 m tall.
- **Checked.** Both sentences built, ran at 60 fps and played to a win by the probe, the rider seated in each. Full gate: 100 of 100, no reruns. The full benchmark, run after this round over the five rounds since the last one: 30 of 30 built, 86 of 87 named things, same twice 30 of 30, 25 of 25 missions closed, the same as before. The race game read 38 fps inside the run and 60 alone, twice, so the published table is left as it was.

### A low poly beach is not a white room (2026-12-19)

- **Sand you can see.** "A low poly pirate digs up three treasure chests on a tropical island" was white from the hero's feet to the horizon: pale sand with no texture to carry it burnt out under the sun, the sea ended in a wall of haze one world's width away, and grey snow-capped ranges ringed the tropics. In the flat looks (low poly, papercraft) a very light ground is taken down to a sand the shadows show on; an island's sea is seen to its horizon; and no mountain ring stands round an island. ![the island](.github/assets/games/v31/lowpoly-island.jpg)
- **Palms in the tropics.** A tropical island, a lagoon, a pirate's or a castaway's beach grows palms: the planner's flora where the sentence named no tree, and in the drawn looks the kit's own palms in place of its round oaks.
- Seen and left: the low poly island is a bare spit, its few palms far from the start; the low poly sky is pale to white at the horizon in every world; an anime shrine at sunset has ground crushed to black in the long shadows; "a knight rides a pegasus between floating islands" flies a horse with no knight on it and no wings (a rider is only seated on a mount that walks).
- **Checked.** The island built, ran at 60 fps and played to a win by the probe; a claymation baker, an anime schoolgirl and the pegasus sentence built, ran at 60 fps and played to a win unchanged. Full gate: 100 of 100, no reruns. The benchmark was not rerun this round.

### Who rides, rides a horse (2026-12-19)

- **The cowboy's horse is a horse.** "A cowboy rides a horse across the prairie and rounds up five cattle" put the cowboy in the saddle of a second cowboy, while the horse stood at the rail: the western rule recast whatever the hero was as the cowboy, and the hero was the mount. Who rides is in the saddle already, and the mount stays the mount. ![the cowboy rides](.github/assets/games/v31/cowboy-rides.jpg)
- **A rider's head stays on straight.** On a horse, the code that turns the hero's head to look about found the rider's head (the horse's rig has none of that name) and turned it against the wrong body, a little more each frame: within a few seconds the cowboy's head had wound round and down between his shoulders. This was every rider of a horse, not only this one. A rider's head is left alone; measured for six seconds, it does not move.
- **A unicorn.** "A princess rides a unicorn through an enchanted forest" had no unicorn: the library has none, the nearest thing it offered was a wolf, and the princess stood in the grass. A unicorn, a pegasus, a pony, a mustang or a warhorse is played by the horse, and a horse ridden as a unicorn is given the horn: a spiral of pearl from the top of the head, leaning forward, that goes with the head. ![the unicorn](.github/assets/games/v31/unicorn.jpg)
- Seen and left: a pegasus has no wings; the knight who "escapes on horseback" after freeing prisoners is still on foot (the sentence does not say he rides until the end); herding is not played by the probe.
- **Checked.** Both sentences built and ran at 60 fps; the unicorn game played to a win by the probe. Full gate: 100 of 100, no reruns. The benchmark was not rerun this round.

### A camp is tents round a fire (2026-12-19)

- **Not a log cabin.** "A knight frees four prisoners from a goblin camp" and "a chef gathers four mushrooms and cooks a stew at camp" both ended at the same log cabin with a stone chimney, a pale disc hung over it. A camp is a fire in a ring of stones with ridge tents drawn up behind it, found by its firelight and smoke.
- **Whose camp it is.** A camp of goblins, orcs, bandits, raiders or pirates is theirs: four tents of patched hide, stitched; a palisade of sharpened stakes round its back; red rags on poles either side of the way in; skulls on spikes; a rack of spears and axes by the fire. ![the goblin camp](.github/assets/games/v31/goblin-camp.jpg)
- **Anybody else's** is three canvas tents, logs to sit on, a pot hung from a tripod over the fire, crates and a bedroll. ![the chef's camp](.github/assets/games/v31/chef-camp.jpg)
- Seen and left: long grass grows through the camp's trodden ground; the knight still has no horse to escape on.
- **Checked.** Both sentences built, ran at 60 fps and played to a win by the probe. Full gate: 100 of 100, no reruns. The benchmark was not rerun this round.

### A burning building burns (2026-12-19)

- **Fire where the sentence says fire.** "A firefighter rescues three hostages from a burning warehouse" stood a sound brick warehouse in a quiet wood. Where the sentence says the place is burning, on fire, ablaze or in flames, fire stands in its upper windows and along its roof, smoke rises off it, embers climb, and its front is lit by a light that flickers. ![the warehouse](.github/assets/games/v31/burning-warehouse.jpg)
- **Hostages and prisoners are people.** Neither word was one the cast list knew, so three hostages and four prisoners were glowing orbs. They are played by people from the library now (a man, a wanderer), and with the round before they stand the height of a person and keep still.
- Seen and left: the knight who "escapes on horseback" has no horse and no escape; the goblin camp is a log cabin; the ninja's temple has no rooftops to cross; the flames are tall single tongues, not a mass of fire; the wood round the warehouse does not catch.
- **Checked.** The firefighter and the knight both built, ran at 60 fps and played to a win by the probe. A shepherd herding six sheep into a pen built and ran; herding is not played by the probe. Full gate: 98 of 100 on the first pass; two of the flagship's gates (seams, and the reveal) failed once and passed on their automatic rerun. This round does not touch the flagship; cause not found. The benchmark was not rerun this round.

### A wreck to row to, sailors in the water (2026-12-19)

- **A wreck you row to is on the rocks, not on the bottom.** "A lighthouse keeper rows to a wrecked ship at night and rescues three sailors" had no ship: the wreck the runtime knew was a diver's, sunk on the sea bed, and "wrecked ship" was not a phrase it read. For a rower she now lies aground in a fathom or two of open water about fifty metres out, broadside to whoever comes, listing, masts snapped, her deck clear of the sea, a lantern hung in what is left of the rigging. The step ends alongside her, not at the lighthouse door.
- **People are not tokens.** The three sailors were half-metre fishermen hung a metre in the air, turning, each in a ball of light. Somebody to be rescued or found is the height of a person, stands still, faces the way help comes from and carries a small light at the head. Round a wreck aground they are in the water to the shoulders. ![the rescue](.github/assets/games/v31/wreck-rescue.jpg)
- Seen and left: the sailors hold the arms-out pose of a model with no movement of its own; people to be found on land (hostages, lost miners) take the same rule and were not looked at this round.
- **Checked.** The keeper's rescue played to a win by the probe at 60 fps, all three steps; "a mountain rescuer finds three lost hikers in a blizzard and brings them to the cabin" built and played to a win unchanged. Full gate: 100 of 100, no reruns. The full benchmark, run after this round over the four rounds since the last one: 30 of 30 built, 86 of 87 named things, same twice 30 of 30, 25 of 25 missions closed, the same as before; the zoo, now in its park, read 60 fps inside the run. The drift game again read 31 inside the run and 60 alone, twice, so the published table is left as it was.

### A beachcomber on the beach, a keeper at the oars (2026-12-19)

- **A beachcomber is on the sand.** "A beachcomber collects five shells while crabs scuttle and a jellyfish drifts in the shallows" put a street racer under the sea, swimming over a reef: a jellyfish in the sentence meant the sea floor, and "beachcomber" was no one the cast list knew. An animal of the sea named beside a beach, a shore, sand, the shallows or a tide pool no longer sinks the world, and a beachcomber is played by the hiker. The game is a walk along a beach with parasols and a lifeguard tower.
- **Shore crabs keep to the shore.** They were spread over the whole map, most of them out under the water. On a shore they start on the wet sand just above the waterline. The crab also stands lower on shorter legs. ![a crab on the beach](.github/assets/games/v31/beach-crab.jpg)
- **Who rows to a wreck rows.** "A lighthouse keeper rows to a wrecked ship at night and rescues three sailors" walked along the shore: the rowing rule wanted a bay, a sea or a lake named, and a lighthouse or a wreck was not enough to say there was water. It is now. ![the keeper rows](.github/assets/games/v31/keeper-rows.jpg)
- Tried and taken back: watering "six sunflowers on a rooftop garden in a cyberpunk city" as a watering job put six doorsteps in the street where the sunflowers should be, so it stays a collection of sunflowers.
- Seen and left: the keeper's wrecked ship is not built, and the step ends at the lighthouse door; the three sailors are things picked up; a rooftop garden is a street.
- **Checked.** The beachcomber and the keeper both built, ran at 60 fps and played to a win by the probe; so did a chef gathering mushrooms for a stew at camp and the robot gardener, unchanged. Full gate: 100 of 100, no reruns. The benchmark was not rerun this round.

### A colony of domes, a crab and a ray (2026-12-19)

- **A colony is more than one dome.** "An astronaut repairs four domes on a mars colony before the dust storm" stood one glasshouse on bare sand, with four plates to mend scattered on the open ground. Where the sentence has a colony or counts more than one dome to mend, habitat domes stand round the glasshouse: white panelled shells on a curb with a ring of lit ports, an airlock facing home, a mast with a beacon and a dish, tanks on a skid, and a ribbed crawl tube back to the glasshouse. One for every dome counted past the first (up to four), two where the sentence only says colony. ![the colony](.github/assets/games/v31/mars-colony.jpg)
- **A dome is mended at the dome.** The plates to repair are on the domes: one on the glasshouse by its airlock, one on each habitat's wall.
- **A crab is a crab.** The library has no crab, so "crabs scuttle" were skipped and the beach was empty of them. The runtime builds one: a low toothed shell, eyes on stalks, eight legs in two fans that step in turn, two claws with a finger that opens, and it travels sideways. ![a crab](.github/assets/games/v31/crab.jpg)
- **A ray is a ray.** A manta ray was played by a plain fish. It is built now: one skin over a diamond plan, re-laid each frame so the wings beat from shoulder to tip, faster when it hurries; dark above, white below with gill slits and its own spots; horns, eyes, a whip of a tail. A manta is 3.4 m across, a stingray 1.2. ![a manta ray](.github/assets/games/v31/manta-ray.jpg)
- **An animal to photograph is the animal.** "A diver photographs a jellyfish, a crab and a manta ray" asked for a crab and a ray and got glowing orbs for both. What is found or photographed is the built animal, alive.
- **Giant means the thing it is said of.** "Three manta rays ... and a giant crab" made the rays giant too.
- Seen and left: the beachcomber of "collects five shells while crabs scuttle ... in the shallows" is cast as a street racer and the beach is under water; the crab's legs are long for its shell; the ray's pale shoulder marks are faint from most angles.
- **Checked.** The colony, the diver's three photographs, the three rays with the giant crab, and the giant squid sentence from the round before all built, ran at 60 fps and played to a win by the probe. Full gate: 100 of 100, no reruns. The benchmark was not rerun this round.

### A park in the city is a park (2026-12-19)

- **The city's park is lawn, not an avenue.** "A zookeeper finds an escaped penguin, a monkey and a tiger in a snowy city park" stood on asphalt between glass towers: the word "city" laid a street grid, and the park the runtime knows how to build (gravel walks, a fountain, benches, lamps, a pond, a playground) was never reached. A park named as the city's (a city park, Central Park, a town park, a park in the city) is now that park, with trees and bushes for its dressing instead of apartment blocks.
- **And the city stands round it.** Past the trees the towers rise on every side, windows lit, so the park reads as a clearing in a city and not a meadow. ![a city park](.github/assets/games/v31/city-park.jpg)
- **A park under snow.** In snow the benches and picnic tables carry it, the pond is ice with cracks and drifted snow, and the fountain is off. ![the park in snow](.github/assets/games/v31/city-park-snow.jpg)
- Seen and left: the zookeeper is played by the library's ranger and is named "ranger" on the spec (the benchmark's one missed check); the towers stand close and tall; a seaside town is low brick streets with the sea only at the end of one; Mars has one dome where the sentence asked for four.
- **Checked.** The zoo sentence and "a girl walks her dog through central park and finds five lost tennis balls" both built, ran at 60 fps and played to a win by the probe. Full gate: 99 of 100 on the first pass; the flagship's tutorial gate failed once and passed on its automatic rerun (it does not touch the park; cause not found). The benchmark was not rerun this round.

### A raid is made on foot (2026-12-19)

- **The raider is the hero, not the ship.** "A viking rows a longship across a fjord and raids a monastery for three golden chalices" was a sea battle against three enemy ships, and the monastery was never entered: a longship in the sentence made the hero a ship. Where what is raided, looted, sacked or stormed is a place on land (a monastery, an abbey, a village, a fort, a hall), the ship only brought the raider there. The viking walks, sword in hand; the mission is the monastery and then the three chalices inside it, with the monks to get past.
- **And is not left rowing.** With the sea battle gone the same sentence put the viking in a rowing boat for the whole game, at the foot of a stair no boat climbs. A raider gets out of the boat.
- **The ship that brought you.** The longship lies where it was run ashore: bow on the shingle at the nearest water to where the raid starts, heeled a little, striped sail, shields along the gunwale, oars out. ![the raid](.github/assets/games/v31/viking-raid.jpg)
- **Whoever meets you belongs to the time, woman or man.** A guide in a viking, samurai, western or medieval sentence was dressed for it only if the planner had cast a man; a woman came in a bomber jacket. Both are cast from the setting's own people now.
- Seen and left: the fisherman who meets the viking wears yellow oilskins; eight monks hunt one raider.
- **Checked.** The raid played to a win by the probe, on foot, all three steps; the beached ship seen from the shore. Full gate: 100 of 100, no reruns. Full benchmark: 30 of 30 built, 86 of 87 named things, same twice 30 of 30, 25 of 25 missions closed, the same as before the guide change. Inside the run the drift game read 30 fps and the zoo 48; measured alone straight after, both read 60, so the published table is left as it was.

### A sandstorm that is there, a swarm to lead (2026-12-18, night)

Two of the things left as seen from the last round.

- **A sandstorm is there.** "While a sandstorm closes in" dug under a clear evening. A sandstorm or a dust storm in the sentence is now weather: the air thick with the place's own dust so the far ground and the hills go, a wall of it standing over the horizon, grains driven flat past you, and all of it in gusts, the wall nearer with each one. On Mars the dust is Mars's. ![the storm](.github/assets/games/v31/sandstorm.jpg)
- **A swarm to lead.** "A beekeeper leads a swarm of bees back to the hive" walked alone. A swarm in the sentence is a cloud of two hundred and forty bees that hangs over the hero's shoulder and trails after them, each on its own small orbit, the cloud stretching when you run and gathering when you stand; at the hive it draws in and goes home. ![the swarm](.github/assets/games/v31/bee-swarm.jpg)
- **An apiary where a hive is the goal.** Where the way ends at a hive and the place has not built one of its own (the lavender farm has its straw skep under the drying rack already), three box hives stand on their stands under tin roofs held down with stones, a skep on a stump beside them, bees coming and going at every door. Built, and not yet seen in a game: the one sentence tried ends at the lavender farm's own hive.
- Seen and left: the grains of the storm are faint in a still picture; the hero's portrait view shows no storm (it is drawn by another path); the viking's raid is still a sea battle.
- **Checked.** The dig in its storm and the beekeeper's walk each played to a win by the probe. The full gate passes 100 of 100 with no reruns.

### A cauldron to brew in, a dig to dig (2026-12-18, evening)

Six more new sentences were built and looked at: a viking raid, a mail round on a bicycle, a witch in a swamp, a firefighter, a fossil dig, a beekeeper in lavender.

- **A fossil is dug, not picked off the air.** "A paleontologist digs up four dinosaur bones in the badlands" hung four glowing beads over the ground. A find is as a dig leaves it: a low heap of the place's own earth, turned and dried paler, the bone lying half out of it, a square of string on four pegs round it with a coloured tag, a trowel and a brush left on the heap. Four finds, four bones: a thigh bone with its condyles, a skull on its side with its teeth, a run of vertebrae with four ribs curving up, a great claw with two toe bones. Old ivory gone ochre, cracked along its length. ![a skull](.github/assets/games/v31/fossil-skull.jpg) ![ribs](.github/assets/games/v31/fossil-ribs.jpg)
- **The last thing the sentence does is a step.** "A storybook witch gathers five herbs in a swamp and brews a potion in her cauldron" stopped at the fifth herb. What the hero does last at a thing the sentence names (brews, cooks, boils, stirs in a cauldron, over a fire) is the last step, and the herbs are carried there.
- **A witch's cauldron.** A black iron pot on three legs over a fire in a ring of stones, riveted under the rim, the brew glowing in it and turning, bubbles rising and bursting, coloured steam climbing off it, a long spoon standing in the pot; beside it a stump with her bottles on it, and bunches of herbs hung to dry from a forked stick. The brew is green unless the sentence says what it is for: a love potion is pink, a sleeping draught violet. ![the cauldron](.github/assets/games/v31/cauldron.jpg)
- Seen and left: the viking who "rows a longship across a fjord and raids a monastery for three golden chalices" is the longship, in a sea battle, and the monastery is never raided; the seaside town of the mail round is flat, and its carrier is a cyclist in a helmet; no sandstorm closes in on the dig, and its paleontologist is dressed for a parade; the beekeeper's swarm is not there to lead. The firefighter's game was right: a ladder to the burning window for each cat, and the fire to put out.
- **Checked.** The witch's game and the dig each played to a win by the probe; the cauldron and three of the four finds seen close. The full gate: 99 of 100 on the first pass. The genre gate lost its page in the middle of the tower defence (the browser navigated under it, cause not found); it passed on the rerun and on three more runs after.

### What happens on a bridge has a bridge (2026-12-18, later)

"An anime samurai duels three ronin on a bridge under cherry blossoms" was a clearing of bare earth with five square fountains and a dozen hay carts in it. 'Bridge' named the world, and nothing built one.

- **A bridge to fight on.** A fight, a duel or a stand on, at or across a bridge is now a river at the path's shoulder with the arched bridge laid on it, and the mission is the fight and then the crossing: whoever holds the bridge is met on the way to it. Rope bridges, drawbridges, a ship's bridge and bridges in cities keep the rules they had. Where there is a fight the deck is half as wide again, room to swing.
- **In Japan the rails are vermilion.** The stone arch keeps. Over it, in place of the parapets: lacquered posts with dark onion caps, two rails that follow the hump, a stone kerb, and a lit stone lantern at each corner. ![the bridge](.github/assets/games/v31/samurai-bridge.jpg)
- **A market's furniture is Europe's.** The anime, cartoon and watercolour looks brought carts, fountains and banners to every place. A sentence set in Japan brings none.
- **The probe stands where the game does.** A bridge moves the last step to its own near end; the play-test walked to the path's end instead and called the game unwinnable. The runtime now says where the last step is really stood, and the probe walks a walk that comes before a fight first.
- Tried and put back: the walk to the bridge as the first step, the fight second. The walk did not close while the ronin were already about, and they won. The fight first, then the crossing, plays.
- **Checked.** The samurai's game played to a win by the probe, both steps; "a knight holds the bridge against four bandits" builds a stone bridge on its river. The full gate passes 100 of 100 with no reruns.

### A squid that is a squid, and the sky of Mars (2026-12-18)

The things left as seen in the last round, taken in turn.

- **The sky of Mars is not blue.** A Mars sky had no atmosphere of its own and took the day's: pale blue over red ground. Dust colours that sky, not air. It has a dome of its own now: butterscotch at the horizon, a darker tawny overhead, the dust thickest at the rim, a small sun with the cool pale glow that dust scatters round it; and what shines on the rover's metal is that sky, not Earth's. ![the sky over Mars](.github/assets/games/v31/mars-sky.jpg)
- **Who meets you on Mars wears a suit, and brings no cat.** "A robot gardener waters four greenhouses on mars" was met by a gardener in shirt sleeves, because the word gardener was asked about before the word Mars, and a garden's cat padded about outside the airlock. The place is asked first, and no garden cat is cast where there is no air.
- **A squid is built, not stood in for.** "A deep sea diver ... escapes a giant squid" was chased by a shark, the nearest thing that swims. The library has no squid and no octopus, and eight arms that curl are not a stand-in's to play. The runtime builds them: a mantle of mottled hide that breathes, two fins that beat, the great round eyes, a siphon, eight arms with their two rows of suckers down the inner side, and a squid's two long tentacles ending in clubs. Each arm is laid along its curve again every frame: the arms open and close with the stroke, a wave runs down each to its tip, and they draw together when the animal moves fast. A giant's mantle is two metres. An octopus is the same animal with a bag for a mantle, a bar for a pupil and longer, thicker arms. ![the squid](.github/assets/games/v31/squid.jpg) ![the octopus](.github/assets/games/v31/octopus.jpg)
- **What swims, swims.** Where the hero swims, a shark, a squid and a shoal walked the seabed like dogs, hopping as they went. The sea's own keep to the water above the bed now, never above the surface, and one that hunts comes to the diver's own depth: put nine metres from the squid, the diver had it at arm's length in two seconds, at their depth.
- **What you escape you do not have to kill.** The mission ended on "defeat squid", and a diver has nothing to fight a squid with. The thing a sentence says is escaped, fled, outrun or evaded stays a hunter, and the last step is getting away: the planner's own last walk if it gave one, else a way out the place has (under the sea, the diver's submarine, which the runtime builds and parks there), else safety.
- Looked at and left: the lighthouse's lamp already lights when the keeper reaches the top of the stair (October's work); it was miscounted as a miss.
- **Checked.** Both Mars games rebuilt and looked at; the squid and the octopus seen close, swimming; the diver's game and the pearl diver's each played to a win by the probe. The full gate passes 100 of 100 with no reruns.

### A sentence with two jobs in it (2026-12-17, evening)

Six new sentences, longer than the benchmark's, were built and looked at. The worst was "a robot gardener waters four greenhouses on mars and repairs the broken solar array": a factory on green grass, with nobody in it.

- **A hero with errands is an adventure.** Greenhouses and an array read to the planner as a base to expand, and it chose the factory. A factory has no hero. A sentence whose subject is someone who goes and does things (waters, repairs, rescues, delivers, explores), and that names nothing to produce (no belt, no line, nothing made into anything), is theirs to play. The bakery where grain is milled into flour is a factory still.
- **A greenhouse watered is its beds watered.** "Waters four greenhouses" had no step at all: watering was a job only for plants. Off the Earth, a greenhouse, a dome, a planter or a nursery to water is four trays of wilting seedlings, and they stand in the dome's aisles between the spokes of its beds, not out on the open ground. ![the dome](.github/assets/games/v31/mars-dome.jpg)
- **The second job is a job.** The work rule read one piece of work from a sentence, and the runtime laid out one. Everything further that the sentence says is fixed, repaired, mended or restored is its own step, in the sentence's order, in place of the planner's walk to it; the runtime gives each its own fault panels, and only the job the mission has reached can be worked. "An engineer collects three fuses, repairs the generator and fixes two broken pumps" is three steps and can be finished.
- **A solar array is an array.** Three tilted panels of cells on a frame, a cable to the fault panel on its post, one panel dark, askew and cracked until it is mended; then it sits true and lights like the others. It stands out past the airlock, in sight of it. ![the array](.github/assets/games/v31/mars-array.jpg)
- Left as seen: it is one dome, not four; the guide on Mars is a gardener in shirt sleeves, and the planner's cat walks about outside; the sky over Mars is pale blue. Of the other five sentences: the anime samurai's bridge is a row of pale pools, the lighthouse lamp is a place to walk to, not a thing to light, and "escapes a giant squid" became "defeat the squid".
- **Checked.** The Mars game and the mine game each played to a win by the probe, both jobs done in order. The full gate passes 100 of 100 with no reruns. The 30-sentence benchmark reads as before: 30 of 30 built, 86 of 87 named things, the same game twice 30 of 30, 25 of 25 missions closed. Inside that run the drift race read 32 fps and the zoo 47; measured again on their own, three times, both hold 60, so the published table is left as it was.

### An acorn that is an acorn, a squirrel that is not a wolf (2026-12-17)

- **A nut is modelled, and lies where it fell.** The library's acorn was three orange beads on a dark sliver, hanging a metre in the air. The runtime builds it now: a streaked nut, tip first, in a cup of fine overlapping scales on a short stalk, one in four still green. A chestnut is dark and glossy with its pale scar, a hazelnut pointed, a walnut wrinkled along its seam, a pine cone nine rings of woody scales that open toward the base. Each lies on its side on the ground. Nuts and bolts are left to the mechanic. ![acorn](.github/assets/games/v31/acorn.jpg) ![pine cone](.github/assets/games/v31/pinecone.jpg)
- **Short grass round a small thing.** Lying in the meadow, the acorn was under the blades: the first picture of it was a picture of grass. A nut, a mushroom, a page or a piece of litter on open ground now has the grass round it grown short and dry for a metre and a half, as it is where things fall and are trodden.
- **A pool of light, not a card.** The glow that marks a pickup is a picture that faces the camera; on a thing that lies on the ground the earth cut it in half and it read as a tan card stood behind the acorn. A fallen nut is lit by a soft pool on the ground under it, and a small glow at its own height.
- **A squirrel is not a wolf.** "A squirrel collects six pinecones" was played by a wolf, the first name on the four-legged list. A hero the library lacks is stood in for by its kin in the thesaurus (a squirrel by the fox: red, bushy-tailed, quick), and failing that by the animal on the shelf nearest it in size. The stand-in is drawn at the size of the animal it plays, as far as its own shape allows: the fox that plays a squirrel is 0.25 m at the ears, not 0.45.
- **Small animals are not slow.** The speed ceiling scaled with height, so a half-metre fox walked at 0.6 m/s and ran at 1.75, and crossing its own forest took minutes. Speed at a gait goes with the square root of leg length (the Froude number): the fox trots at 1.3 and runs at 3.7, a squirrel-sized one at 1.1 and 3.3, and the legs turn over faster, as a small animal's do. People and anything over 1.8 m are as before.
- Left as seen: the grass blades inside the short patch show pale at the foot; a pickup that is not a nut still hangs in the air and turns, by the convention of the form; the library still has no squirrel of its own.
- **Checked.** The acorn, cone and chestnut each seen close and from walking distance; an acorn on the ground is picked up by walking onto it; the fox and squirrel sentences play through to a win. The full check, 100 gates, all passed on the first pass, run twice (after the nuts, and again after the speed rule).

### What the benchmark missed, mended (2026-12-17)

The benchmark's own list of misses, taken one at a time. Each was rebuilt with the seed of the run that caught it.

- **The sentence's count is the count.** "A pixel art knight storms a castle at night and defeats three skeletons" fought four, called guards: the castle rule only counted guards, soldiers and knights. It counts whoever holds the castle, and names them: three skeletons.
- **Whoever rides is in the saddle.** "A wizard rides a horse" was a horse alone, with three wizards walking about the village. The hero is still the mount (you ride it), and the rider the sentence names sits it: their own figure, legs down the flanks, hands forward to the reins. The seat is read from the mount's shape (the long axis, the end that carries the head, the height of the back behind the withers), not from its bones' names: the horse's rig names its hind legs the front, and the first try sat the wizard facing the tail. `player.rider`, `player.rider_asset`. The people of the village are no longer the rider's doubles. ![the wizard on the horse](.github/assets/games/v30/wizard-on-horse.jpg)
- **Hens.** "A farmer feeds five chickens" kept five fireflies, the nearest thing in the library that flies. The library has no bird of the yard, so the runtime builds the flock (`proc:chicken`): hens of a dozen parts each, 0.4 m tall, in farmyard colours, a cockerel among more than three. They walk, scratch, dip to peck, and run with their wings out from a walker inside 2.5 m or anything driven inside 6 m. ![hens](.github/assets/games/v30/hens.jpg)
- **No hen run for a tractor.** The same sentence put its eggs inside a wired run whose gate nothing driven gets through. A driven hero's game has no coop; the eggs lie in the open.
- **A zookeeper is the ranger**, not whoever the weather dresses (it was the mountaineer, because of the snow).
- **A foe struck down early is struck down.** "Defeats the dragon at the castle" could not be finished if the dragon fell on the way there: the step counted only kills made after it began. Kills already made count for as many as the living can no longer supply.
- **The lost are seen from the air.** A rescue helicopter had to come within two metres of a lost climber, as a walker does. From a flying hero it is nine.
- **The benchmark's checks.** A thief played by the library's burglar is a thief. A cast member counts under its name, its model, the part it plays (four men on guard are guards) or as what an objective puts in the world with a model of its own (three villagers to rescue). The probe holds E at things to mend or find, and indoors tests a fall inside the room instead of from above the ceiling.
- Left as seen: the driven hero's pickups are drawn large (the eggs are half a metre); the rider does not post to the trot, only rises and falls with it; a rider is seated on a walking mount only, not a flying one.
- **Checked.** The full check, 100 gates, all passed. The benchmark again, all thirty sentences built twice: 30 of 30 built in a median of 27 seconds; the same seed gave the same game 30 of 30; named things present 86 of 87 (was 80); missions finished 25 of 25 (was 21 of 23); a lifted walker came back to ground 19 of 19 (was 18 of 19). The one miss left: the zookeeper is played by the ranger, since the library has no zookeeper. Two games ran under 20 frames a second in headless Chrome (the mystery at 16, the pixel castle at 19), one more than last time.

### The frame rates were the test's, not the games' (2026-12-17)

- **The wrong graphics card.** The benchmark put the mystery manor at 16 frames a second and the pixel castle at 19. Headless Chrome was drawing on the PC's integrated AMD Radeon 780M, not the RTX 5070 Ti beside it; the runtime asks for the fast card and a player's browser gives it, the test browser did not. The probe now forces the main card (`GPU=integrated` measures the weak one) and records which card drew each game; the report names it.
- **Measured again, all thirty, on both.** RTX 5070 Ti: every game at 60, the screen's cap. Radeon 780M: 36 to 60, median 57, none under 20. No game code was changed for speed. Not explained: the same chip read 16 to 24 inside the full benchmark run and 36 or more afterwards.
- **The fall test waits for rest.** A walker set down inside the museum's roof slab took two seconds to work free before dropping, and a fixed three-second wait sometimes caught it in the air.
- **The mission is played from a fresh start.** The museum heist closed only sometimes: the thief had stood through the walk and fall tests and been caught by the guards, and the game, rightly lost, would not be won. `__game.quest()` now says `lost`.
- **Checked.** Runs 30 of 30, hero moves 28 of 28, falls 19 of 19, missions 25 of 25, on both cards. The full check: 99 of 100 on the first pass; the flagship's rank-perks gate (`fworks`, untouched by this) failed once on a seam that yielded 40 of 40 at rank 0 and passed on the runner's rerun.

### An egg the size of an egg, a rider who rides (2026-12-17)

- **Small things are small.** A pickup whose model came with no measured size was drawn 0.55 m across, so eight eggs lay in the farmyard like footballs and a fox gathered acorns half a metre wide. A thing held in the fingers (an egg, an acorn, a pearl, a key, a gem, a berry) is 0.24 m, the smallest that can still be found in grass; a thing held in the hand (an apple, a shell, a mushroom, a candle, a scroll) is 0.32 m. A model with a measured size keeps it.
- **The rider goes with the horse.** The wizard sat bolt upright at a gallop. The rider now leans forward over the withers as the mount gathers speed (0.21 rad at a run, measured), gives a little on each beat of the stride, and sits up again at a stand.
- `_evalj.mjs` takes `OUT=` and saves the frame as the expression left it.
- Left as seen: the library's acorn reads as a cluster of orange beads, not an acorn; pickups other than ground things still hang a metre in the air.
- **Checked.** The farm, the fox and the wizard sentences rebuilt and looked at; the full check, 100 gates, all passed. The benchmark was not run again.

### After the release (2026-12-16, night)

- **1.4.0 is released**, and was installed from the published release into an empty folder to see what a stranger gets: two minutes on the development machine's connection, every download's checksum checked, all 591 models in place. Not run: the setup window itself and the Ollama step.
- **The seven games on the share hub carry the new grace**, published over themselves so their links did not change (`publish_showcase.py "job=Title@id"`; the publish call takes the id of a game already on the hub). The README opens with them: "Play one now, in your browser".
- The full check on the release's code: 100 of 100.
- **The benchmark on the release's code** (`docs/BENCHMARK.md`): 30 of 30 built, median 27 seconds; the same sentence and seed the same game byte for byte, 30 of 30 (it was 1 of 30 that morning); 80 of 87 named things present; 21 of 23 missions finished by the script. The probe now walks a side-on game with D, counts a landing on a roof as a landing, and lists a mission it cannot play as not played.

## [1.4.0] - 2026-12-16

Eight weeks of work since 1.3.0, in one installer. The entries below this summary are the day-by-day record.

### Added
- **Vehicles built in code**: a bicycle, a bus, a tank, a helicopter, a rocket, a flying saucer, a submarine, a tractor, a motorbike with its rider, a moon buggy, a train that runs.
- **Vehicles that fight**: tanks with turrets that lay themselves and shells that arc; helicopters with rockets that steer; submarines with torpedoes; enemies that stand off and fire back; wrecks that burn or sink.
- **Places and things to do**: a ship boarded and fought on its deck, a castle to storm, a tomb with traps, an abbey raid, a temple duel, a gold mine and its cart, a caravan and an oasis, soapbox carts, a night market.
- **A bigger library that knows its models by other names**: 98 photoscanned CC0 props at their true sizes, pickups built in code, a thesaurus, stand-ins said out loud.
- **A sentence benchmark** (`backend/tools/bench`): thirty sentences built twice and driven in a browser.
- **Seven games playable from a link** on the share hub.

### Changed
- **The same sentence and seed build the same game**: the planner draws from the build's seed.
- **Pixel art is rebuilt**: finer blocks decided with their neighbours, an ordered dither, a blue night, the camera in the world.
- **People**: everyone in the library can move, sharper faces, bones in the sleeves, a walk that is a walk, a person who swims.
- **Water, ground and weather**: creeks you can see into, bridges you can walk, fog that is fog, the Moon as the Moon.
- **Nobody attacks a player who has not moved**: foes hold off while the hero stands where the game began, for up to a minute.
- **The model library ships in parts** and downloads to disk; the install guide agrees with the README.

### Fixed
- "Export game" and publishing after a restart; "a village with a windmill" built a factory; rain on Mars; a low-poly sunset that was black.

### Measured and fixed: the sentence benchmark; the same sentence and seed build the same game (2026-12-16, evening)

- **A benchmark that measures, not looks.** `backend/tools/bench/bench.py` builds thirty fixed sentences (collecting, combat, vehicles, genres, art styles, places, long compound sentences) twice each with the same seed and drives each in a browser: did it build and in how long, is everything the sentence names in the spec (checked by rule against expectations written beside each sentence), are the two builds the same, does the page run, does W move the hero, does a hero lifted six metres come back down, does the mission end in a win when its targets are met. First run: 30 of 30 built, median 27 seconds, 80 of 87 named things present, 29 of 30 ran clean. The table is `backend/tools/bench/results/bench.md`.
- **The same sentence and seed did not build the same game.** The level was laid out from the seed, but the planner that reads the sentence drew from the clock: across the thirty, only 14 came out as the same world twice (one byte-for-byte). A diver's reef had a different cast the second time. A build now draws its seed before the planner speaks, and every planner call it makes carries that seed. Eight sentences rebuilt after the change, six of which had differed: 8 of 8 byte-for-byte the same, story text included.
- **"Export game" and publishing failed after a restart** with "asset missing". A game restored from disk carried the page's own copy of its spec, whose models are named as the page finds them; it is restored from the full spec written beside it for that purpose.
- **Seven games are playable from a link**, published to the share hub and each loaded from its public address to confirm it plays (17 to 45 MB, playable in 11 to 32 seconds on this connection): tanks, helicopters, submarines, the clay tractor, the pixel farm, the pixel castle, the orchard. `backend/tools/publish_showcase.py` does it; `backend/tools/shotgate/_netweight.mjs` measures what a browser downloads.
- **The install guide agrees with the README.** It listed an 8 GB graphics card as the minimum and Blender as a prerequisite; Game mode needs neither, and the guide now says which needs what.
- **A 1.4.0 installer was built and its setup run into an empty folder.** The first-run setup installed its own Python, the packages and all 591 models from a local engine zip and library pack, and the installed copy built a fox game, a tank battle, the pixel castle and a submarine hunt that ran in a browser. Not run: the setup window itself, the real downloads, and the Ollama step. Not released yet.
- **The model library ships in parts.** It had passed 3 GB and its one zip 2.5 GB; a GitHub release file may be 2 GiB. `assets_pack.py` writes parts of at most 1.6 GB of models, `fetch_assets.py` reads every part and downloads to disk, not memory, and takes a pack from a local folder (`--from`) for an offline install. Packs in parts are released as `library-*`, which an engine before 1.4.0 does not look at.
- **The full check on fresh builds, with the planner seeded: 100 of 100**, studio build and standalone demo.
- **Nobody attacks a player who has not moved.** The start gave eight seconds before anything charged: a knight left standing at a castle gate was defeated in twenty-five, and so was anyone who opened a shared link and read the card first. The grace now holds while the hero is within three metres of where the game began, for up to a minute, and ends six seconds after they set off; enemy tanks, helicopters and submarines hold their fire the same way. Checked on fresh builds: thirty-five seconds standing still cost no hearts in the castle or the tank battle, and both were engaged after walking off.
- **What the benchmark still shows.** Named things missed: "defeats three skeletons" built four; a thief was cast as a burglar and a zookeeper as a mountaineer (near names, different models); a wizard who rides a horse was cast as the horse; villagers, chickens and museum guards named in long sentences were left out. Missions the script cannot play (herd, deliver, repair, hold out, name the killer) are listed as not played, not as failures. Frame rates are from headless Chrome on the development machine and are low next to a real window.

### Changed: pixel art is rebuilt (2026-12-16)

Pixel art was the weakest look. Six sentences built as they were showed why: every one was a speckled field seen from straight above, and the castle, the town and the bamboo forest their sentences named were not in the picture.

- **One pixelation, not two.** The style pass has averaged the picture into blocks since October, and an older line still shrank the framebuffer under it, so the two multiplied: 160 blocks across a 1600 px window, a hero twelve blocks tall, and a town that drew into the corner of its own canvas. The picture is now 180 rows of blocks whatever the window.
- **A block is decided with its neighbours.** Grass and stone vary a little from block to block, and stepped into bands that was salt and pepper over every field. A block that is much like its four neighbours takes their mean; one that differs keeps itself, and the darker side of a strong edge is drawn darker. Tones between two steps alternate in an ordered dither. Nine steps of light, not seven; a bright sky is folded under white so it keeps its colour.
- **A pixel night is blue.** Night and dusk get more fill, a cool tint, and a darkest step that is a dark blue, not grey. Sunset, dawn and overcast get fill too.
- **The camera stands in the world.** Pixel art no longer forces the overhead view, which showed fourteen metres of ground. "Top-down", "overhead view", "bird's-eye", "2D" or "from above" in the sentence still ask for it, and that view is now tilted to three-quarters.
- **Pixel worlds grow their forests** (they were switched off for this look), and are dressed with the town kit, not the space kit.
- **"A village with a windmill" is a village.** It built a factory, because a windmill can be one; something a place has (`with`, `beside`, `behind`, `under`) is scenery.
- **Checked.** Ten pixel sentences built and looked at, before and after: a castle at night, a farm, a dungeon, a beach, a bamboo forest at sunset, a snowy town at night, an autumn orchard, a desert pyramid, a neon city, and one asked for top-down. Before and after are on `backend/pixel_art_2026-12-16.jpg`. Left as seen: the desert is pale; the farm has no windmill in it; the top-down hero is still small; nobody has played these in motion, where a moving camera can make blocks shimmer. The full check on fresh builds: 100 of 100, studio build and standalone demo.

### Added: gunships and submarines shoot; a tractor built in code; four looks mended (2026-12-15, night)
"A gunship destroys three tanks" and "a submarine hunts three enemy submarines" had nothing to shoot with. Brandon said to arm them, and to keep trying the sentences people might write, in other looks as well.
- **Rockets.** A helicopter with something to fight carries a seven-tube rocket pod under each stub wing and a three-barrel gun under the chin (one sent to rescue keeps its searchlight). F fires a rocket, left pod and right in turn, about two a second. It steers a little toward whatever hostile is nearest the line of the nose (within 125 m), trails smoke, and bursts in fire: three points on what it hits, one on what is near. With nothing ahead it flies straight and comes down seventy metres on.
- **Torpedoes.** A submarine with something to fight carries two tubes slung under the bow in place of the sample arms and basket. F fires one a second or so. It runs at 21 m/s, turns for what is ahead (within 85 m), rides over the seabed instead of digging into it, trails bubbles and bursts in a white cloud of them: four points on a hit.
- **What shoots back.** An enemy helicopter holds about forty metres off, turns to face you and fires a rocket every four to six seconds, unguided and scattered. An enemy submarine holds thirty metres off and fires a slow torpedo (9.5 m/s) that turns after you gently; you can turn inside it. Either one within three and a half metres costs a heart. Enemy tanks already fired on a helicopter.
- **What is left of them.** A helicopter shot down spins into the ground, bursts and stays there, black, with smoke going up. A submarine holed sinks to the bed, rolling, and lies there streaming air.
- **A hunt of things that shoot back is a fight.** "A navy submarine hunts three enemy submarines" was planned as a hunt, found no prey (what it hunts was cast hostile) and was left with no aim at all. It is now won by sinking them.
- **Soft smoke.** Rocket smoke, torpedo bubbles and the smoke over a wreck (tanks too) are soft-edged sprites, not dark balls; a rocket lays its trail by distance, so it is a line and not a row of dots.
- **A tractor.** "A farmer on a tractor harvests six pumpkins" put the farmer on foot beside a parked model. The tractor is the eighth vehicle built in code: a bonnet in the sentence's paint with louvres and a slatted grille, lugged rear tyres and ribbed front ones that turn with the ground covered, mudguards, an exhaust stack, drawbar and lift arms, a roll bar with a beacon, and the farmer at the wheel in a straw hat. "On a tractor" and "drives a tractor" make it the hero's.
- **Low poly at sunset.** With no texture to carry them, faces turned from a low sun fell under the first step of the look: the far hills, half the fox and every blade in shade were black. Low-poly worlds in low light get more fill, the far hills take the colour of distance, and the darkest step of every stepped look is now a dark colour instead of black.
- **Comic under water.** The ink line traced every fleck of sand and ripple of light into static. Under water the line is thin and the colour has more steps. A craft that flies or dives is also played from behind in looks whose camera is side-on (comic, noir, papercraft); side-on, the submarine was off the page.
- **Pixel art.** The camera looked straight down from 46 m, so a knight was three blocks of colour. It now looks down at three quarters and from closer, and a pixel night is lifted before it is stepped.
- **No rain on Mars.** "Takes off before the sandstorm" rained on a red planet. Nothing falls under a Mars or space sky.
- **Tools.** `tools/shotgate/_ordfight.mjs` fights by script with rockets or torpedoes and reports shots, hits, what went down and the hearts left.
- **Checked.** The script won: three helicopters over a canyon (12 rockets, 10 hits, no hearts lost; an earlier run lost two), four over a neon city, three submarines (19 torpedoes, 8 hits), five sharks, and three tanks from twelve metres up (22 rockets, 10 hits). Flown down onto the ground among the tanks it lost. Twenty-one new sentences were built and looked at, in ten named looks and the default; pictures are on `backend/armed_craft_2026-12-15.jpg`. Left as seen: the script never stayed in an enemy's sights long enough to judge how hard they hit, and nobody has flown these by hand; the chin gun is modelled and does not fire; pixel art is still the weakest look (a pixel castle at night is a flat dark field with no castle in it); the comic sea is yellow; "a firefighter rescues three cats from a burning building" shows no fire. The full check on fresh builds: 98 of 100 on the first pass; the two that failed (the blueprint and the foreman's first steps, both in the flagship and untouched by this round) passed when run again on their own.

### Added: tanks fight with their guns; pickups come at their own sizes (2026-12-15, evening)
"A tank crosses a desert battlefield to destroy three enemy tanks" built a fine tank that could only bump into the others, and enemies that could only bump back.
- **The hero's gun.** A tank the hero drives lays its turret on the nearest enemy by itself (out to 95 m) and F fires: a flash at the muzzle, the barrel run back on its recoil and the turret rocked, a shell that flies its arc with a tracer behind it and bursts where it lands in fire and dust. A round on a tank costs it two of its three points, a near miss one; with nothing in range the round goes sixty metres down the barrel. One and a half seconds to reload.
- **The enemy's.** An enemy tank no longer rams. It closes to about twenty-four metres, stands off, lays its own gun on you (slower than yours) and fires every four to six seconds. Its rounds scatter more the further away it is, and you can see them coming and drive out from under them; one that lands within three metres costs a heart, and the defeat screen says what it was.
- **Wrecks.** A tank that is killed stays where it died: burnt black, turret askew, gun dropped, a fire on the deck and smoke going up. It is no longer removed after six seconds like a fallen body.
- **Seen from far enough back.** A vehicle built in code has its own chase camera (fifteen metres behind a tank, seventeen behind a bus, nineteen behind a helicopter); the car's distance sat on the tank's engine deck.
- **A lemon is not the size of a bucket.** Every pickup was scaled to 0.55 m across whatever it was. A model that arrived with its true size is now placed near it, never under 0.24 m (it still has to be found in grass) and never over a metre: lemons 0.24 m, buckets 0.63 m, kite shields 1.0 m.
- **Tools.** `tools/shotgate/_tankfight.mjs` fights a battle by script (steers at the nearest enemy, fires when the gun bears) and reports rounds, hits, wrecks and hearts.
- **Checked.** The script fought the desert battle eight times across the builds of the day: between 9 and 22 rounds fired, 6 to 18 hits, two or three of the three enemy tanks wrecked each time. It won three; the script stops and stands still at close range, and standing still it usually loses the last duel (against the tougher lead tank) to return fire. "A tank commander holds a snowy mountain pass at dusk against four enemy tanks" came out as waves: seven to eleven wrecks in a minute. The muzzle flash, incoming rounds, a wreck and the three pickup sizes are on `backend/tank_gunnery_2026-12-15.jpg`. Left as seen: a helicopter or a submarine has no weapon yet; the desert has a pool that tanks drive into; the smoke is plain dark puffs. The full check on fresh builds: 100 of 100, studio build and standalone demo.

### Added: seven vehicles built in code: a bicycle, a bus, a tank, a helicopter, a rocket, a flying saucer, a submarine (2026-12-15)
The words the library still could not cast were living things and vehicles. Living things wait for the main engine; vehicles are hard surfaces, which code builds best. Brandon said to build them.
- **One module, `runtime/proc/vehicles.js`.** Each vehicle is authored in metres, nose first, standing on the ground, and everything that does not move is merged by material, so a tank of several hundred parts draws in about seventy calls and a bus in twenty-four.
  - **Bicycle** (1.8 m): a diamond frame in the sentence's paint, spoked wheels, chain and chainring, mudguards, rack, lamp and bell; a rider in a helmet whose legs follow the pedals, the cranks turning with the ground covered. It leans into its turns.
  - **Bus** (10.8 m): one rounded shell, a band of tinted glass between pillars, two sets of doors on the kerb side, a lit destination board, six wheels, mirrors, the cooling unit on the roof. "School bus" is yellow with its stop sign; "double-decker" has an upper deck.
  - **Tank** (9.4 m to the muzzle): a welded hull with a sloped glacis, two tracks of 78 linked shoes each that run round six road wheels, a sprocket and an idler, skirts, a wedge turret, the gun with its bore evacuator and muzzle brake, a cupola with the hatch open, a machine gun, smoke dischargers, aerials, stowage. Camouflage is painted per tank; a desert gets sand colours.
  - **Helicopter** (13 m): a cabin with a wrap of glass and a pilot at the stick, engine cowling with intakes and exhausts, four blades on a hub, a tail boom with fin, stabiliser and tail rotor, skids, a winch, a searchlight, navigation lamps and a flashing beacon. Rescue red, police blue or army green from the sentence.
  - **Rocket** (13 m): a white hull with roll checks and bands in the sentence's paint, portholes in riveted rims, a hatch and a ladder, four swept fins it stands on, a main bell and four verniers. In flight it goes nose first on a plume that flickers.
  - **Flying saucer** (7 m): a brushed-metal disc, a glass dome over its pilot and console, sixteen rim lamps that chase, a glowing ring underneath. In the air it wobbles with its beam on; landed it stands on three legs with a ramp down.
  - **Submarine** (8.5 m): a research submersible with a glass bow you can see the pilot through, a sail with hatch and masts, ballast tanks, a shrouded propeller and two side thrusters that turn, floodlights, two arms and a sample basket. Yellow unless the sentence says otherwise; grey for a navy.
- **Who gets one.** The hero is one when the hero is one ("a rescue helicopter flies over snowy mountains"), when their trade says so (a cyclist, a bus driver, a helicopter pilot), or when the sentence puts them on or in one ("a girl rides her bicycle", "an alien in a flying saucer"). In the cast, a name that means one of these is built the same way: enemy tanks hunt you, a parked helicopter stands with its blades still, rivals of a hero on a bicycle ride bicycles of their own in different jerseys. A goal that names one has it standing there ("reach the rocket"; a "crashed ufo" lies over on its side), and the cast's copy of the same thing is not placed beside it.
- **In the library's eyes** these seven resolve to `proc:<kind>` (`library.proc_vehicle`), never to a file and never to the image-to-3D engine; a fish tank, a dirt bike and a bottle rocket are not vehicles. Of the 315 everyday words, 85% can now be cast (20 of them built in code), up from 83%. The 48 left are living things, plus a tram.
- **Tools.** `tools/shotgate/vehview.html` is a turntable for the module (served from the repo root) and `_vehshot.mjs` photographs it; `_vehdrive.mjs` holds W in a built game and reports whether the hero's machine went nose first.
- **Found by building.** The first build failed its own file check, which looked for `proc/bicycle.js`. A sneak "past two tanks and a helicopter" to a bunker was planned as an interior and the tanks stood in its corridor: indoors, only a bicycle is placed. A landed saucer in the cast was put in the air like a drone: a parked flyer stays on the ground.
- **Checked.** Twenty games built (about thirty seconds each, nothing generated). All seven heroes measured nose first (cosine 0.99 to 1.0 between travel and nose) and each was looked at in its game (`backend/vehicles_2026-12-15.jpg`). Left as seen: the planner still makes "sneaks past two tanks to reach the bunker" an indoor level, so that game has no tanks; a hero the planner names oddly ("keeper" for a cyclist) keeps the name; the submarine in a game whose diver walks a beach sits on the sand. The full check on fresh builds: 100 of 100, studio build and standalone demo.

### Added: 98 photoscanned CC0 props in the library at their true sizes; seven more pickups built in code (2026-12-14, night)
Of the 74 everyday words the library could not cast, the things (an axe, a shield, a bucket, a ladder, fuel) are the ones somebody has already scanned and given away. Brandon said to bring in CC0 packs.
- **98 models from Poly Haven** (polyhaven.com, CC0: no attribution required, commercial use allowed), each packed to one self-contained GLB with its 1k colour, normal and roughness maps and filed under the word a sentence would use: tools (axe, hatchet, shovel, pickaxe, sledgehammer, crowbar, wrench, handsaw, drill, toolbox, ladder, bucket, basket, sack, jerrycan), things carried (suitcase, binoculars, compass, pocket watch, camera, radio, flashlight, lantern, medkit, gas mask), arms (kite shield, war hammer, mace, dagger, katana, pistol, rifle, cannon), food and the table (croissant, lemon, banana, pear, onion, wine bottles, goblets, tea set, pot, vase), play (football, chess set, ukulele, gamepad) and furniture and the street (chair, table, sofa, cabinet, four-poster bed, grandfather clock, crate, fire hydrant, trash can, road barrier). `tools/cc0_library.py` fetches them and can be run again; `assets/library/CC0_SOURCES.md` lists every one with its page. 238 MB.
- **True sizes.** Each model arrives at real scale, so its measured extents are kept (`assets/library_sizes.json`) and a placed bucket stands 0.55 m and a kite shield 1.39 m, where a thing nobody had measured stood 1.0 m (`library.default_height`).
- **Their other names.** 106 more same-words (a spade is the shovel, a fuel can the jerrycan, a first aid kit the medkit, a couch the sofa, a bin the trash can) and 48 more stand-ins (bread by the croissant, a revolver by the pistol, a guitar by the ukulele, a throne by the chair). Words that used to be stand-ins and now have their own model use it: a lantern is a lantern, a wrench a wrench, a crate a crate.
- **Seven more things built in code**, the plain shapes no scan gives: a heart and a star (bevelled solids, coloured from the sentence), a pearl in its open shell, an arrow with head and fletching, a bow with its string, a battery with its cap and charge bars, a coil of rope.
- **Measured again.** Of the 315 words, 83% can now be cast (151 by name, 30 under another name, 12 built in code, 67 by a stand-in), up from 77%. The 55 left are almost all living things and vehicles: a pig, a chicken, a giraffe, a spider, a bicycle, a helicopter, a tank, a clown, a captain.
- **What was tried for those and did not serve.** Objaverse's CC0 subset is 3,465 models, nearly all museum scans (a horseshoe crab, a plaster boar); it has no giraffe and no helicopter. Poly Pizza's CC0 models are flat-shaded low-poly figures that would stand beside photoscans and generated heroes like toys, and the site stopped answering an automated search partway, so it was left alone. Animals and vehicles wait for the main engine (the Hugging Face sign-in) or to be built in code like the motorbike and the train.
- **Found by building.** "Fuel cans" and "six bottles" by a cannon both came out as the litter bottle that a beach clean-up scatters, with the jerrycan and the wine bottles unused: a bottle or a can is litter now only where the sentence is a clean-up or the library has no model. "Pocket watches" asked the library for a "pocket watche" and got glowing orbs: plurals in -ches and -shes lose both letters.
- **Checked.** Seventeen games built (about thirty seconds each, nothing generated) and each pickup looked at close (`backend/cc0_props_2026-12-14.jpg`): the axe, the shield, the medkit, the bucket, the pocket watch, the jerrycan, the bottles, and the star, pearl, arrow, battery and rope from code. Left as seen: a heart in a rose garden is small and was caught edge-on; the "desert junkyard" is a pine wood; pickups are sized to 0.55 m across whatever they are, so a lemon is the size of a melon. The full check on fresh builds: 101 of 101, studio build and standalone demo (the creative-mode gate failed once in the run and passed when run again on its own).

### Added: the library knows its models by other names; coins, potions and feathers built in code (2026-12-14, evening)
The library held some 380 models and eight synonyms, so a sentence that said "hare", "sorcerer" or "sailor" found nothing and a mesh was made on the spot. Seven more sentences nobody had tried were built to see what that cost (`backend/thesaurus_games_2026-12-14.jpg`).
- **A thesaurus** (`app/game_export/thesaurus.py`), two tables kept apart. *Same*: another word for the very thing the library has (a hare is the rabbit, a sorcerer the wizard, a tome the spell book, a treasure chest the gold chest; 237 words), and plurals find their singular (wolves, berries). It always applies. *Kin*: the nearest thing on the shelf where the word names something the library lacks (a miner by the engineer in the hard hat, a sailor by the fisherman, a king by the prince, a lion by the tiger, an eagle by the hawk, an orc by the goblin, a lantern by the lamp; 361 words). A stand-in is said as one in the build notes.
- **Measured.** `tools/library_words.py` asks the library for 315 everyday game words (people, animals, vehicles, things). Under its own name it had 44% of them. With the thesaurus 77% can be cast: 140 by name, 25 under another name, 5 built in code, 71 by a stand-in. The other 74 (a pig, a chicken, a bicycle, a helicopter, a shield, a clown, a giraffe and so on) would still have to be made; the tool lists them.
- **Stand-ins only while the real thing cannot be made well.** A kin is used where the alternative is the quick fallback mesh engine. Once the main engine is ready on a machine (its gated image encoder in the Hugging Face cache; `library.main_engine_ready`), the real thing is made instead. `FS_STANDINS=1/0` forces it either way.
- **The planner can be shown the shelf, and is not by default.** A note listing the library's sound models by kind (about 250 names) can be put at the end of its instructions, with the request to use those names where one is what the idea asks for (`FS_PLANNER_SHELF=1`). With it on, the full check failed two gates: the local planner added what the idea had not asked for, a wizard as the hero of the haunted manor and four wolves in a factory on a dead moon. So it is off, and the casting is done after the planner by the thesaurus, where nobody can be invented.
- **The word itself before the scenery.** The hero rule guessed a costume from the setting, so an alchemist in a haunted library was the detective and a doctor in the Andes the postman. The nearest person to the word comes first now: the wizard, the scientist. A sentence's subject can be someone only the thesaurus can cast ("an alchemist ... guarded by two skeletons" had taken the skeleton for its hero). A creature's kin is the thesaurus's before the old table's: a wyvern was played by a firefly, now by the dragon.
- **One name for one model.** The first build with the thesaurus spent a quarter of an hour rigging a second rabbit called "hare" and a second wizard called "sorcerer". Whatever rigs or caches by name does it under the library's own name (`library.canonical`). Both copies were deleted.
- **Three more things built in code.** A coin (a struck disc with a milled rim and a star on each face, gold or silver), a potion (a corked glass flask with a glowing draught, its colour from the sentence) and a feather (a quill with its vane, coloured for a phoenix, a raven, a jay). "Gold coins" had first come out as gold nuggets: gold as a colour is no longer a lump.
- **Nothing from the fallback engine on this machine.** `FS_FALLBACK_GEN=0` (off by default, set in this machine's `backend/.env`) makes a build take the nearest thing or go without rather than make a mesh with the quick engine while the main one is not ready; the old rule that queued "the real lion" in the background honours it. A lion made that way during the first run is set aside with the day's others.
- **Smaller.** "An eagle hunts three hares" hunted "3 threes": a count in words is a count. A fire aura was a solid orange column round a sorcerer on a volcano: its motes are half the size. Reading the shelf no longer tidies raw library entries as a side effect.
- **Checked.** The seven games were built twice; with the fixes each builds in about thirty seconds with nothing generated, and each was looked at: a sailor (the fisherman) gathering coins on a beach with a lion (the tiger) about, an alchemist's potions in a library, an eagle (the hawk) over a glen, a sorcerer (the wizard) with a wyvern (the dragon) overhead, a doctor (the scientist) in the Andes, a king's messenger (the courier) on a forest road, a rat (the mouse) after cheese, an elf (the archer) against six orcs (goblins). The beach game was rebuilt after the last fix and its gold coins are coins. The full check on fresh builds: the first run, with the planner shown the shelf, failed two gates (the manor got a dark wizard for a hero, the moon factory four wolves), which is why that is off by default; the run with it off passed 100 of 101 lines, and the one that failed (the genres check) passed when run again on its own.
- **Not done.** A stand-in is still a stand-in: the sailor wears yellow oilskins, the lion has stripes, the doctor a lab coat in the snow. The hawk is a perched bird and flies upright. The doctor's donkey follows on foot beside them; nobody rides. The farmhouse kitchen was a yard outside its door. The feather shows edge-on from some sides. 74 everyday words have nothing near them in the library: closing that needs new models, either made by the main engine once it is signed in, or brought in from free packs.

### Added: a ship boarded and fought on its deck (2026-12-14, later)
The one sentence of this morning's five left open (`backend/boarding_before_after_2026-12-14.jpg`: before left, after right).
- **To board is to fight on a deck.** "A pirate captain boards an enemy galleon, fights five sailors and steals the treasure map" was a sea battle between ships under sail. Where the sentence has someone board a ship, the hero stays on foot and the runtime builds the scene: two ships thirty-five metres long lashed side by side in open water, their rails cut away to each other amidships with two planks over the seam and grapnel lines holding them.
- **The ships.** Each is built in metres: a planked deck to the shape of the hull (round stern, fine bow), bulwarks with a cap rail on stanchions, the side in its paint with a coloured band, down to the swell at the waterline; three masts with yards, furled courses, a topsail drawing on each, tops and shrouds; a bowsprit; a stern cabin with a door, two lit windows, lanterns and a railed roof; the wheel; seven guns on carriages; a hatch grating, casks, a coil of line. Your ship flies the black flag, theirs an ensign, and both stir. The decks are ground for everyone who walks, and masts, guns, casks, cabins and rails stop a body.
- **The crew holds its own deck.** The count is the sentence's (five). On two ships lashed together everyone is within fifteen metres, and the first build had all five over the rail at a boarder who had not yet moved. They stand in three knots, one at the gap, the rest forward and aft, and a knot comes at you when you are on their ship and near it, or when you strike one of them. They carry cutlasses and their leader is the bosun.
- **What you came for.** The chart lies before their cabin: parchment with a coast, a dotted course and a red cross, drawn in code. Take it and get back aboard your own ship to win.
- **The sea takes a heart.** Off either deck you are hauled back aboard your own ship, one heart the poorer. Beaten in the fight, "continue" wakes you on your own deck with the crew back at its stations (they had stood over the place the boarder woke and put him down five times running).
- **Who plays whom.** A hero the planner calls only "pirate" is played by the library's pirate captain. The first build had begun making a "pirate" with the fallback engine and hung on it for twenty-five minutes; that mesh is set aside with this morning's three in `assets/library/_retired/fallback_2026-12-14/`. The sailors are played by the library's fisherman, in yellow oilskins: the library has no seaman of the period.
- **Checked.** Played by a new script with real keys (`tools/shotgate/_boarding.mjs`): across the planks, all five put down by hand with no test hook, the chart taken, back aboard and the win card, in 99 seconds. The script walks in and strikes and never dodges, and was beaten six times on the way, each time going on from "continue". Standing still on your own deck for twelve seconds costs nothing; a step off the rail cost one heart and stood the hero back on deck. The full check on fresh builds: 100 of 100, studio build and standalone demo.
- **Not done.** The sailors are fishermen in oilskins. Two of the aft knot can stand inside each other. The ships do not roll. There is no climbing the shrouds and the cabins cannot be entered. An island can lie close alongside. The police car's roof bar from this morning is still unseen in its final place.

### Added: a motorbike with its rider, a gold mine and its cart, fires to light, a wizard's staff; the README shows December (2026-12-14)
Five sentences nobody had tried: a courier on a motorbike outrunning police in a rainy city, a wizard defending a library from a dragon, a miner riding a cart through a gold mine, a pirate boarding a galleon, a park ranger tracking a bear and lighting campfires (`backend/new_games_before_after_2026-12-14.jpg`: before above, after below).
- **Who rides a motorbike sits on it.** The courier walked down the avenue holding a sword. A person the sentence puts on a motorbike, a scooter or a dirt bike rides one, built in metres: spoked wheels in fat tyres, forks, a tank in the sentence's paint, the engine and its pipe, a lit headlamp, the delivery box on the rack, and the rider in jacket and full-face helmet with hands on the bars. It leans into its turns by how fast it is turning.
- **Police you outrun are police cars.** They came out as two more copies of the hero's own vehicle, or as followers trailing behind like pets. A police car is built by the car builder, dark, on its wheels, a red and blue bar flashing on the roof, and where the sentence has you outrun, escape or flee them they are after you.
- **A mine is worked, not grown.** "An abandoned gold mine" was a crystal cave on a green floor. A mine is now a cave with what miners leave: a narrow track down the way on its sleepers, timber sets holding the roof every few strides with knee braces and lagging boards, a lamp under every other cap (the cave's lights follow them), heaps of broken ore by the rails with gold showing, a buffer stop where the track ends, gold in the walls where the crystals were, and a dark stone floor.
- **Who rides a mine cart rides in it.** The cart had been made on the spot as a mesh and cast as a follower: a figure lying on the ground. The tub is built in code (tapered iron-bound planks, four flanged wheels, a lamp on its bracket, ore heaped in the back) with the miner standing in it under a lit cap lamp. Driven by `tools/shotgate/_moondrive.mjs` with W, A and D only: five nuggets and the way out, 226 m, won in 103 seconds.
- **Gold is built, not generated.** A nugget is a lumpy fist of gold made in code. A miner the library lacks is played by its man in the hard hat. The three meshes the first build made with the fallback engine (miner, mine cart, nugget) are set aside in `assets/library/_retired/fallback_2026-12-14/` and are not in the library.
- **Fires are lit as well as put out.** "Lights three campfires before nightfall" had no step at all. Each fire is laid cold in a ring of stones with a log to sit on and split wood beside it, in a clearing kept for it before anything is planted (the first ones stood in a thicket, one against a trunk). Hold E: a spark, then it catches, burns and lights the ground round it. Played by `tools/shotgate/_campfires.mjs`: three lit, about 3.5 seconds each.
- **A park ranger is not a park.** The word "park" laid a city park's gravel walks, benches, lamps and litter bins through the forest. A park ranger, warden or keeper is a job.
- **A wizard carries a staff.** Wizards, witches, mages, druids and their kind held a knight's sword. The staff is dark wood taller than the arm, bound in bronze, forked round a crystal that glows and turns; the weapon chip reads "Staff".
- **The hero is the ship.** A Viking raid floated the planner's own "longship" prop, a library mesh that reads as a white car, in the fjord beside the built longship. Where the hero sails the ship, the prop is dropped.
- **Two lines of the story.** "Put out the unlit campfires" and "Hold out against 600 the dragon's assault" are "Light the campfires" and "Hold out against the dragon's assault".
- **The README shows December.** A new picture strip and ten captures of the month's games (castle, temple duel, train roofs, Moon, mine, courier, campfire, wizard), taken clean by a new script (`tools/shotgate/_readmeshot.mjs`), and a line in "Honest state of things" about how first builds of new sentences fare.
- **Checked.** Each game was rebuilt and looked at after its change. The full check on fresh builds: 100 of 100, studio build and standalone demo.
- **Not done.** The pirate who "boards an enemy galleon and fights five sailors" was still a sea battle (built later the same day, entry above). The mine cart is steered freely and can leave its rails. The police car was looked at once, dark and on its wheels with its bar a hand too high over the roof; the bar was lowered after that and the car had driven off before the next picture, so its final seat is not seen, and a chase was not played. The wizard's attack is a strike with the staff, not a spell, and the library is one floor, not a tower. The miner in the cart is a simple built figure, not the library's person. The rigged file named "scavenger" is a dog (seen while choosing a stand-in), like the cat burglar's cat. `graphify` is not installed on this machine, so the code graph was not refreshed.

### Fixed: everyone in the library can move; nobody is cast as a statue without a word (2026-12-13)

After the ronin turned out to be three statues, every person and animal in the library was checked for a skeleton. Before and after: `backend/unrigged_audit_before_after_2026-12-13.jpg`.

- **The audit** (`backend/tools/rig_audit.py`, reads only, changes nothing): of 484 meshes, seven people and five animals had no rigged file, and one rigged file was the wrong body. Looked at by picture, three of the twelve were not what their name says: "guide" is a car lying on its side, "rival" a purple flower, "opponent" a boxer cut off at the thigh.
- **Rigged from their own meshes, nothing generated**: guest, prince, cattle, wendigo, cub. Each walks, idles and passed the character judge (guest 0.90, prince 0.73, cattle 0.96, wendigo 0.88, cub 0.75). The cattle and the cub were lying on their sides or backs and were stood up first.
- **A role is not a body**: a person named only "guide" or "rival" is the generic person, dressed by the setting; "mice" are played by the mouse, "water bender" by the waterbender, a "cat burglar" among the cast by the burglar (the rigged file under that name is a cat), a "lost cub" by the cub (its own rig came out lying down and was thrown away).
- **No silent statues**: when a rig bake fails, the build used the unrigged mesh and said nothing. Now a person who has to move and has no skeleton is played by a rigged man or woman and the build's notes say so; an animal keeps its mesh and the notes say it glides.
- **Guests are people**: "guest", "bride", "groom", "dancer", "servant" and nine more were on no list of people, so twenty guests stood a metre tall at a prince's duel and a groom was classed an animal. Plural person words ("guests") are a person's height too; cattle, cubs and the wendigo have their own heights.
- **A palace is a period**: a prince's rival was a man in a shirt; palaces, princes and royal settings now dress foes as knights. When the game asks to defeat one foe named by their part ("the rival", "the usurper"), the boss carries that name, and keeps their sword: the weapon rule reads what they are, not the title.
- **Checked**: "a prince duels his rival in the palace garden while the guests watch" (guests full height and idle, "The rival" armed with a longsword, duel played 100 s with no errors); "a ranger returns a lost cub to its mother while a wendigo hunts them" (cub and wendigo rigged and moving); "a farmer drives the cattle home past a guide at the gate while mice run through the barn" (fifteen rigged cattle, eight mice, the guide a person).
- **Not done**: guest and prince were repainted by the bake and came out with pale hands, and the guest's hair went white; twenty guests are one woman twenty times; the cub's coat is blotchy and it is a lion cub whatever the story says; the "guide", "rival" and "opponent" meshes are still in the library, unused by the cast; the cat burglar's rigged file is still a cat.

### Added: the Moon is the Moon; whoever fights is armed; a moat that drowns (2026-12-12, evening)
Three things the last rounds left open, and what building them turned up (`backend/moon_castle_arms_before_after_2026-12-12.jpg`: before above, after below).
- **The Moon.** "An astronaut drives a rover across the moon" drove over grey paving (the grey ground wore the masonry photo), between ferns, gazanias and dry branches, past a hidden treasure chest, to a tripod sixty metres off, on ground without one crater in it, a beige plain beyond. The ground is dust now, pocked with craterlets from a hand's width to a stride. Thirty-four craters are cut into the ground itself, bowls with raised rims from four metres across to twenty-eight, the big ones off the way; the land beyond is the same grey to the horizon; stones are the scanned moon rocks and nothing that ever grew. The lander stands where the drive ends: an eight-sided descent stage in crinkled gold foil on four legs with dished footpads and contact probes, the engine bell under it, a nine-rung ladder down the front leg to a porch; over it the cabin with its two triangular windows and hatch, the tanks either side, the thruster quads on their outriggers, the docking tunnel, the radar and the steerable dish. An expedition's flag stands on a staff with a crossbar, boot prints go out from the ladder's foot, and beside it the surface station is set out: the central station under its helical aerial, the generator with its fins, the seismometer under a foil skirt, the laser reflector, ribbon cables lying between them. The Earth hangs over the way you are going, blue and white, lit by the same sun.
- **A traverse has its work.** The sentence came back as one step. Whoever drives a rover across the Moon is out to bring stone home: three rock samples lie out on the plain some sixty metres off in three directions, and the drive ends back at the lander. Driven by `tools/shotgate/_moondrive.mjs` with W, A and D only: 345 m, three samples, the lander reached, won in 64 seconds.
- **Whoever fights for a living is armed.** The hero has carried a blade since August; the four guards of a castle came at a knight with empty hands. A man-at-arms now holds an arming sword, the heavy one a flanged mace, the quick one a short sword, the one who hangs back a spanned crossbow, their captain a longsword; a ronin holds a katana, a pirate a cutlass, a raider an axe, an orc a spiked club. Each is made in metres and bound to the right hand, so it moves with the arm. Only where the name or the sentence says what kind of fighter this is: a museum's night guard is not handed a sword, and nothing with four legs is.
- **What a person shoots.** The guard who hangs back "spat" the same glowing green ball a swamp creature does. A shot is what its thrower would loose: a crossbow bolt that flies point first, a throwing star that spins flat, a knife or a stone that tumbles; only a creature's is still the orb.
- **The captain of the guard.** A knight storming a castle met a boss called "The knight". The one who leads a castle's guard is its captain; a foe who shares the hero's name anywhere else is "the rival" of that name.
- **A moat that is water, and drowns.** It was a flat pale sheet between two dirt slopes, and a knight in plate who walked off the drawbridge stood waist deep and could wade to either bank. A slow ripple moves on it now and breaks the sky's reflection, green-black under it; both banks are faced with rough stone at the waterline; reeds stand in the shallows with their brown heads, lily pads lie off the bridge, two mooring posts stand by it. Off the bridge and into the water is a splash, a heart, and the road again (`tools/shotgate/_moat.mjs`).
- **The three ronin were statues.** Looking for their katanas found none in their hands, because they had no hands to bind to: the ronin had never been rigged, and stood in the court arms out, sliding. Two faults sat behind it. The step that turns a body to face forward read the saved Blender setting after checking it, so it called the old machine's Blender 5.1, failed with "file not found", and the build quietly took the unrigged mesh (the same slip is mended in the generator's facing check). And a body that arrives carrying colour layers of its own kept them in front of its clean coat, so the game drew it white and the repaint that follows had nothing to fit and died without saying why; the coat is now the only colour a body carries, and a paint step that dies says what killed it. The ronin was rigged and repainted from its own mesh (nothing generated): it walks, swings and holds its katana. Its judge's score is 0.66, still under the bar, so it stays on the list to be remade.
- **Checked.** The castle was rebuilt and walked: four guards armed (sword, mace, crossbow, longsword), bolts loosed, the moat fall counted and the hero stood back on the road; the ending still opens the gaol. A new script fights it by hand with no test hook (`tools/shotgate/_stormfight.mjs`: strikes in reach, runs from the red ring, rolls clear): it put down the two on the bridge both times and both times fell to the captain and the crossbow in the ward, so a whole win by hand is still not played; a defeat offers "continue from the last objective". The duel was replayed with the new ronin: one fell in ninety seconds, no errors.
- **The full check.** 100 of 100 on fresh builds, studio build and standalone demo.
- **Not done.** The craters lie off the way, so a drive that keeps to its line never has to cross one. The speckled library rock the planner sometimes places still dithers at a distance. The Earth is a painted ball, not a map. Pirates, raiders and orcs were given their arms by rule and were not built and looked at this round. `graphify` is not installed on this machine, so the code graph was not refreshed.

### Added: the train runs; a castle to storm (2026-12-12, later)
The two things left open this morning (`backend/train_castle_before_after_2026-12-12.jpg`).
- **The train runs.** A roof run was on a standing train. The line is now a circuit some five hundred metres round, cut through the country and banked over its hollows, passing under where you start; the train pulls away when play begins and keeps 6.5 m/s round it, steam trailing, the engine's wheels turning. The roofwalks and the tender are decks that move. Whoever stands on them, or is in the air over them, goes with the train and turns with it; so do the gold on the roofs and the place the run ends. Standing still for eight seconds, the robber was carried 37 m and stayed within 12 cm of the middle of the coach. A running train has no ledge to pull up on, so its gaps are a stride shorter (1.6 m) and a hand on the far edge is enough. Leaving the train, down a gap or off the side, costs a heart and stands you back on the coach you left. Played by `tools/shotgate/_roofrun.mjs`: four jumps, all four pieces of gold taken, no falls, the engine reached and the game won in 16 seconds.
- **A robbery has its loot and its end.** The same sentence came back from the planner as "reach the safe carriage", "collect 3 satchels", "collect the strongbox", or with nothing to take; one time in four the hero was "player", the first noun that resolved was the train, and you drove the locomotive. A noun that only says whose robber, driver or guard someone is, is no longer a candidate for the hero. A robbery along the roofs is always loot from the roofs, then the engine; loot the library lacks is the gold it has, not something made on the spot.
- **A castle stormed.** "A knight storms a castle gatehouse, fights four guards and frees the king from the dungeon" began in a bare stone room. To storm a castle is to come at it from outside: you start on the road, thirty metres from the gate. The moat is cut along the whole front with dark water in it; the drawbridge is down on its chains, oak planks on beams with trestles under it and a rail either side; the portcullis is drawn up into the arch with its points showing and the gates stand back against the passage walls; torches burn by the gate. Inside is the courtyard the engine already built (walls and wall-walk, towers, keep, stables, smithy, well). At the foot of the keep stands the gaol: a stone lock-up barred across its front, straw and a bench inside, a torch on its pier, and the king behind the bars. Two guards hold the bridge's end and two the ward, each keeping to his own ground. When the guards are down and you reach the gaol, its door swings out and the game is won ("The king is free").
- **The count and the prisoner are the sentence's.** Four guards where it says four. With no king in the library and the main engine down, the king is played by the prince, named "the king" over his head; nothing was generated.
- **Guards in armour are not pink.** Under a dim sky every hostile was lifted with a red-heavy glow, and on polished plate that read as a pink figure. A hostile now takes the same lift as anyone, a shade warmer, and goes back to it after the flash of a hit.
- **Checked.** `tools/shotgate/_stormplay.mjs` walks it with real keys: the road, the bridge, the gate and the ward to the gaol in 40 to 50 seconds. All four guards fell. The script cannot dodge and one guard strikes from range, so on its own it was beaten before the gaol; with the guards put down through the game's test hook it reached the gaol, the door opened and the win card came up. A win with every blow struck by hand has not been played.
- **The full check.** 100 of 100 on fresh builds, studio build and standalone demo. One planner line went in after it (a roof robbery's loot is settled before anything can be generated: a build had made a lump of gold with the fallback engine, now set aside with the satchel); it was checked on its own build, which took three gold chests and reached the engine with one fall on the first curve.
- **Not done.** The moat is pale under mist. A hero who falls in the moat was not tried. Nobody but you is on the roofs: the planner's guards are dropped from a roof robbery, and its guide still stands on the ground where the train was. On a map under 190 m across the train still stands, as before.

### Added: a temple court for a duel, a moon buggy with its driver, a run along the roofs of a train (2026-12-12)
Four of the six sentences from 2026-12-11 were built again and what each still lacked was made (`backend/new_games_before_after_2026-12-12.jpg`: before above, after below).
- **A temple courtyard is a courtyard.** "A samurai duels three ronin in a snowy temple courtyard at dusk" stood in a pine wood with a flag in the snow. The court is now the place: plastered walls between dark posts under tiled copings, the gate barred behind you, the hall across the flags at the head of its steps with its offering chest and bell rope, eight stone lanterns lit down the way, the bronze bell under its own roof with the striking beam, the water basin and its ladles, six banners stirring on their poles, two braziers alight either side of the duelling ground. In snow it lies on the copings, the roofs and the lanterns, drifts against the walls, and is swept from the way and trodden where the fight will be, with trails of footprints across it. The three ronin wait in a line before the steps and keep to the open flags: the opening grace used to walk them off through the hall's wall, and a hostile with a ground of its own now paces that ground.
- **Who drives a rover sits in it.** "An astronaut drives a rover across the moon" walked beside an overturned green van. A person the sentence has driving a rover or a moon buggy takes its seat, and the runtime builds the car round them: an aluminium frame, four woven-wire wheels under dust guards that turn with the ground covered, two webbing seats, the hand controller, the gold umbrella dish and the camera at the nose, the tool pallet behind, and the astronaut seated in suit, pack and gold visor. The planner's stray "rover" prop is dropped. An uncrewed "mars rover drives across red dunes" is still the six-wheeled robot.
- **Along the roofs.** "A train robber leaps between the carriages of a steam train" stood on the track behind the train. Whoever leaps, robs or runs the roofs starts on the last coach's roofwalk. The coaches stand 2.4 m apart, each gap a running jump; each has its boards on saddles, a ladder and platform at both ends and a brake wheel; what the sentence has you collect lies on the roofs ahead; the way ends on the tender behind the cab. A missed jump, or a step off the roof's shoulder, costs a heart and stands you back on the middle of the coach you left. A new script plays it (`tools/shotgate/_roofrun.mjs`): five jumps, no falls, the tender reached in 12 seconds, and one deliberate step off the side counted as one fall.
- **Ten sheep are ten.** "A shepherd guides ten sheep down an alpine pass" asked for six. Where a number stands before the sheep, it is the count: "Herd 10 sheep into the pen", twelve on the hill.
- **Checked.** Each game was rebuilt and looked at after its change; the duel was played by script (`tools/shotgate/_duel.mjs`: the ronin hold their ground, one fell, then three at once beat a fighter who never dodges).
- **Not done.** The train stands still; a moving one is the next step. The dusk over the snowy court reads as a grey afternoon, which is how dusk with snowfall lights everywhere, and was left alone. The knight's castle is still the dungeon's rooms, and the falconer was not looked at again this round. The builds asked for a satchel, a strongbox and a train guard the library lacked and made them on the spot; with TRELLIS.2 still down on this machine (entry below) they came from the fallback engine, so all three were set aside in `assets/library/_retired/fallback_2026-12-12/` and are not in the library. The knight's build judged yesterday's king a bust and retired it; its library line is removed with it.
- **The full check.** 100 gates on fresh builds: 99 passed first time; the flagship's played tutorial (`fplay.mjs`) timed out once on the studio build, passed on the standalone demo, and passed when the check ran it again.

### Fixed: nobody carries a tray; the walk is a walk; a person waiting looks ahead (2026-12-11, night)
"The characters walk in the A-pose, or with their hands held out, not down at their sides." The joints said otherwise (hand under the shoulder, upper arm ten degrees off straight down), and the pictures agreed with Brandon: through the whole walk every person held both hands turned a right angle out at the wrist, palms up, and the forward forearm near level. Evidence: `backend/walk_arms_before_after_2026-12-11.jpg` (twelve people mid-walk: before, after from the front, after from the side), `backend/walk_in_game_2026-12-11.jpg` (running games: the old soldier above, new builds below).
- **The hand continues the forearm** (`orchestrator/retarget_rot.py`). The rotation transfer matches each of our bones to the actor's by its rest direction. CMU's hand joint is a stub a tenth of a unit long with the finger base and the thumb as children, so its rest direction is their average and points at the ceiling. Matched to that, our hand was turned ninety degrees at the wrist in the walk, the run and the swing. The hand's reference is now the forearm's rest direction, which is where a hand at rest lies.
- **The face looks where the actor's does.** For the neck and the head, bone direction is the wrong thing to match: our head bone runs to the crown, wherever a hat or hair puts it, and turning that onto the actor's upright line tipped chins up through the walk. Neck and head now take the actor's turn from the reference pose and nothing more.
- **A person waiting looks ahead.** The standing take's performer carries neck and head some twenty degrees forward of the suit's reference (measured: mean head direction 0.34 forward of vertical), and every person stood with the head bowed. For a clip that is not a gait the mean lean is taken out and the movement kept.
- **A different walker** (`assets/mocap/catalog.json`). Five licensed walks were measured with a Blender probe. 02_01, used until now, bends the elbow 12 to 65 degrees and never straightens the knee past 11, a low walk with a raised forearm. 07_01 bends the elbow 5 to 48, swings the upper arm to 26 from straight down and straightens the knee in stance; it leads now. The runtime reads each clip's stride from the clip, so nothing there changed.
- **Everyone re-rigged, nobody repainted.** All 92 riggable people were re-rigged with `tools/rerig.py` (skeleton, weights and clips only) and every one looked at in each clip, front and side, before the 92 were installed; the earlier rigs are in `assets/library/_retired/rerig_2026-12-11/` or in git. A new probe, `tools/shotgate/_armswing.mjs`, measures elbow, forearm and hand through any clip. The idle's knees, trunk and arm angles are unchanged (6.2, 0.3, 6.3).
- **Wardrobes for nine people** (`asset_gen/reference.py`). The baker, detective, samurai, diver and caravan leader are asked for empty hands and narrow sleeves, the wizard and ninja for narrow sleeves; new reference photos with the arms out were made and chosen for all nine (kept in `renders/_remake_candidates/`, not in git).
- **Checked.** Full gate 100 of 100 after the install; a soldier and an explorer filmed walking and standing in fresh builds, no errors.
- **Not done: the nine are not remade.** TRELLIS.2 does not run on the rebuilt machine: it loads `facebook/dinov3-vitl16-pretrain-lvd1689m`, which is not in the local cache, is gated on Hugging Face (HTTP 401 without a signed-in account) and is not on the backup drive. The first remake (the baker) fell through to TripoSR, a much poorer mesh; it was stopped and the baker put back exactly as it was. The raw meshes generated on this machine on 2026-12-11 are 2 to 3 MB against some 20 MB for a TRELLIS.2 one, so they very likely came from TripoSR for the same reason (not checked one by one). Brandon has to accept the model's terms and sign in to Hugging Face on this machine before any hero is made again; DINOv3's licence should be read against the commercially-safe rule first.

### Fixed: the bones are in the sleeves; no vertex is left behind; a hat is the head's (2026-12-11, evening)
The entry below blamed the ballooned sleeve on the shape of the mesh. It was mostly the skeleton. Drawn over the bind pose (`tools/shotgate/_herosheet.mjs BIND=1`), the arm bones of the worst people ran at a fixed forty-five degrees under arms the mesh held level, or through empty air beside arms held at the sides. Evidence: `backend/sleeves_rerig_before_after_2026-12-11.jpg` (library, idle), `backend/sleeves_in_game_2026-12-11.jpg` (running games).
- **The arm is what is on top** (`orchestrator/mocap_retarget.py`). The arm line was fitted through each slice's median height, and a hip, a skirt, a coat hem or a ski pole in one slice threw the fit out, after which the chain fell back to a default. Each slice now keeps only what lies within an arm's thickness of its own top, walked inward from the hand so ears and hat brims over the shoulder are not taken for the arm. Where the old fit and the new agree the old is kept, so a figure that rigged well rigs the same.
- **Arms held at the sides.** A figure made with its arms down has nothing reaching out to slice; its chain now runs down just inside the body's outline between shoulder and hip (the mail carrier, whose bones were outside the body).
- **No vertex is left without a bone.** A few hundred vertices per person, mostly fingertips, came out of the skinning with no weight; the exporter hung them on a bone that never moves, and they stayed where the reference held its hands: a spike a metre long from the palm, on 37 library people. Each now takes its nearest weighted neighbour's weights.
- **A hat is the head's.** Over the shoulders and above the chin, whatever the arm chain held is handed to the head (an explorer's brim, a wizard's hat tip).
- **Re-rigged without repainting** (`tools/rerig.py`). A finished person carries a coat and painted views; rebuilding from the static mesh would repaint them. The tool rigs the finished file's own mesh afresh and grafts only the skeleton, weights and clips back; mesh, UVs and texture bytes are untouched. All 92 riggable people were re-rigged into a scratch folder and every one compared before and after, standing and walking; 44 were installed (the old rigs are kept in `assets/library/_retired/rerig_2026-12-11/`).
- **Measured.** Sleeve over 9% of height: 27 people before, 20 after; the anime schoolgirl 14.6 to 4.7, gardener 13.6 to 3.9, soldier 11.8 to 4.9, toon child 14.2 to 4.5. The number over-counts bulky coats (the woman's jacket reads worse by it and plainly better in the picture), so the pictures decided what was installed. Knees, trunk and arm angles of the idle are unchanged.
- **Checked.** Full gate 100 of 100 after the install; soldier and explorer photographed standing and walking in fresh builds, no errors.
- **Not fixed.** Left as they were because the new rig was no better: caravan leader (a cloak over both arms), ninja, wizard, detective, baker (hands on hips), pirate captain and samurai (arms bent, holding things), tightrope walker, goblins. The diver could not be re-rigged this way (its finished mesh differs from what the rig step returns). These want new meshes, not new bones.

### Measured: how every person stands (2026-12-11, afternoon)
"The characters are not standing correctly": before changing anything, the stance was measured, in the library and inside running games (`tools/shotgate/_stance.mjs`, `_motionshot.mjs`; `backend/stance_survey_2026-12-11.jpg`).
- **What is sound.** Of 95 rigged people, the idle holds the knees at a median 6 degrees and the trunk upright (0.3 degrees), arms 6 degrees off the sides. In four running games the hero's ankles ride 9 cm up with the soles on the ground and the toes 4 to 20 degrees below level: nobody stands on tiptoe, though boots seen from above read that way. A change that levelled planted feet was written, shown by these numbers to be unneeded, and taken out again.
- **What is wrong, as a number.** The sleeve: how far the surface that moves with the upper arm stands off the arm's own line. The median is 5.6% of the body's height; 27 people are over 9% (16 cm on a grown man), the pirate captain worst at 15.7%. These were modelled with the arms spread and the sleeve joined to the body, so with the arms down the cloth hangs off the shoulder like a bag. It is the shape of the mesh, not the pose or the weights: a rigid sleeve keeps its bulk wherever the arm goes.
- **Still open.** The sleeves want mending where the people are made (a reference with the arms lower, or the web cut at the bake), then those 27 made again, each checked against this measure. Nothing in the runtime was changed in this entry.

### Added: a tomb's traps; heroes and creatures made on the spot are cast the next time; six more sentences tried (2026-12-11)
Six more sentences nobody had tried: a samurai duel in a snowy temple courtyard, a shepherd bringing ten sheep down a pass before a storm, a train robbery in a canyon, a rover on the Moon, a falconer on a Scottish moor, a knight storming a gatehouse (`backend/traps_cast_before_after_2026-12-11.jpg`).
- **The tomb has its traps.** "Past three traps" had none: the way to the sarcophagus was a walk. Where the sentence has traps the passage is crossed by bands of sunken slabs pierced with holes, a red line painted before and behind, and bronze spikes come up through them on a beat: up for a breath, down for two. Wait for them to drop and walk over, or take a run and jump the band (yesterday's jump makes that a real choice); stand on one as it rises and it costs a heart. The count is the sentence's, three where it only says traps.
- **What the library lacks is made, and now really is.** The first builds cast the falconer's hawk as a dragon, the rabbits as cats and the three ronin as plain men, each with a note that the real one was being made in the background. Until yesterday's Blender fix that making failed silently on this machine. It ran: the hawk, the rabbit and the ronin are in the library, and the second build of each sentence casts them (a ronin in a straw hat and travelling coat by the shrine gate).
- **A train robber is the outlaw.** He was the explorer in a safari hat. Whoever robs a train or a stagecoach is cast as the outlaw, in his duster.
- **To storm a place is not weather.** "A knight storms a castle gatehouse" rained. The verb is set aside before the sentence is read for its weather; "in a storm", "a stormy island" and "before the storm hits" still read as they did (the rule is tested on those sentences; no game has been rebuilt with it yet).
- **The storm is a clock too.** "Before the storm hits" put yesterday's deadline on the shepherd's screen without any new work (303 seconds).
- **Checked.** The full check on fresh builds with everything in this entry and the one below it: 100 of 100, on the studio build and the standalone demo. The traps, the recast games and the outlaw were each looked at in their own builds.
- **Still open, from these six.** The train robber stands on the track behind the train: the roofs of the carriages are not yet a place to run and leap. The samurai's temple is a shrine gate in the pines, not a courtyard. The shepherd is asked for six sheep of his ten. The astronaut walks beside the rover instead of driving it. The knight's castle is the dungeon's rooms with the keep standing behind them; its second build has the four guards and the fight, and the king is being made for the third.

### Changed: the hero moves like a body; a person swims; new heroes can be rigged on a fresh Blender (2026-12-10, evening)
How the hero moves was measured first (`tools/shotgate/_moveprobe.mjs`: the ramp to a walk and a run, the stop, a turn-about, a standing and a running jump, a tapped jump, Space held down), then rebuilt, then measured again on open flat ground.
- **A jump has weight.** Every jump was the same jump: 2.4 m up and a second and a half in the air whether Space was tapped or held, falling as slowly as it rose, and with Space held the hero hopped again the frame it landed (three hops in four seconds). Now a jump is asked for by a press and not by a held key; a press a moment early is remembered and a step off an edge is forgiven (0.14 s and 0.12 s); letting go on the way up cuts the rise short; and the fall is heavier than the rise. Measured: a tap is a 1.0 m hop over 0.6 s, a hold is 2.1 m over 1.1 s, and a held key is one jump. A platformer's islands are spaced for the old arc, so a platform world keeps it exactly.
- **A run carries.** From a flat-out run the hero stopped in 0.4 m and turned about in a tenth of a second. A run now takes about a metre to stop (more the faster it was going); turned about at speed the feet dig in and skid to a stop before the body goes the other way; at speed the heading swings round in an arc while a walk still turns on the spot; and in the air the body keeps the speed and heading it left the ground with, steered only a little. A run downhill skims the ground between strides and is not counted as a flight.
- **A slope is felt.** A climb slows the pace (to 0.6 of it on a steep one) and a descent quickens it a little; a long drop is landed on bent knees and takes most of the run out of the legs.
- **A person swims lying in the water.** The diver stood bolt upright on nothing and ran on the spot whether he moved or not (`backend/swim_before_after.jpg`). Someone with arms and legs now lies forward along the way they are going and kicks at a swimmer's beat; rising, the body tips up toward the surface, diving it tips down; still, they hang upright and tread water.
- **The diver is a person.** He was classed as a sea creature, so he was never rigged: a stiff figure, and as it turned out one lying on his back. He is stood up, rigged (21 bones) and given his clips.
- **New heroes can be rigged on a fresh Blender.** Rigging goes through a Blender add-on that was only found if someone had installed it into that Blender by hand, and the code named Blender 5.1 at a fixed path, with a saved setting naming it again. On the rebuilt machine (Blender 5.3, nothing installed) the bridge never came up and no new hero could be made, without a word said. The add-on now loads from the studio's own folder, and where a named Blender is not on disk the one found by looking is used. The diver's bake ran end to end here in 108 seconds.
- **Checked.** Measured on open ground after the rebuild: 0.35 s to reach a walk or a run, 0.9 m to stop from a 7 m/s run, a 0.4 m skid on a turn-about. The full check passed with this in (see the entry above): the platformer's islands are still all inside a jump, and the walk's ramp, the landing dip and the lean read as before.
- **Still open.** The diver holds a sword where a knife belongs, and his suit's texture is poor. The other hard-coded Blender 5.1 paths (`services/asset_healer.py`, two tools) are not changed. The tomb still has no traps.

### Added: a tomb you go down into, an abbey for a Viking raid, three cats down one ladder, clocks the sentence sets; the planner asks for its own window (2026-12-10)
Eight sentences nobody had tried were built and each looked over from five cameras: a Viking raid up a fjord, an Egyptian tomb, a fire rescue, a beekeeper's orchard, a wreck dive, a Paris bistro, a pumpkin harvest and a summit in a blizzard. What follows is what they showed (`backend/new_games_before_after_2026-12-10.jpg`).
- **The planner asks Ollama for the window it needs.** A fresh Ollama serves every model with a 4,096-token window, and the OpenAI-shaped endpoint the planner used has no way to ask for more: the planner's prompt is far longer, so on any machine nobody had configured by hand the sentence fell through to the keyword reader without a word said (yesterday's four failing gates). `OllamaClient.chat` now speaks Ollama's own `/api/chat` and sends `num_ctx` with every call (16,384; `OLLAMA_NUM_CTX` changes it), handing back the same message shape as before, pictures and tool calls included; a server with no `/api/chat` still gets the old request. `llm_service` and the panorama caption ask for the same window, so the model is not reloaded between callers. Checked against a second Ollama started at the 4,096 default: the old request is refused ("the prompt is longer than the context length"), the new one reads back a word hidden at the top of a 9,000-token prompt.
- **A tomb you go down into is underground.** "An archaeologist descends into an egyptian tomb by torchlight to find the golden sarcophagus past three traps" was open dunes at night with a well where the sarcophagus should be: the painted tomb (October) was only built when the sentence also said cave or underground. A pharaoh's tomb, a burial chamber or the inside of a pyramid is now the tomb: painted walls, papyrus columns, braziers, a ceiling of gold stars on blue, the sarcophagus in the last chamber.
- **An abbey is not a gompa.** "A viking chieftain rows a longship up a fjord at dawn to raid a cliffside monastery" sailed under Tibetan chortens and prayer flags. Where the sentence is a northern or a European one the monastery is a stone abbey: a nave under a steep slate roof with buttresses and round-headed windows, a square tower in three stages with paired belfry openings and a cross, a dorter range, a well and grave slabs in the court, high crosses with their rings at the foot of the stair. A Himalayan or a bare sentence keeps the gompa. Two things the same build showed are fixed for every monastery: the court is cut into the hill as well as raised on it (a fjord's wall came up through the paving and buried the church to its eaves), and a cloud thins to nothing as the camera enters it (the game opened on a white screen).
- **Three cats, three rides.** "A firefighter rescues three cats from a burning apartment block" read "Bring apartment block down from the burning window", with the cats as three pickups lying in the street. A number of them is that many waiting along the sill; the ladder goes up once for each, the one brought down sits on the pavement by the engine, and the game is won when the last is down. Played through by a probe (`tools/shotgate/_ladderplay.mjs`): three rides, the win screen, no errors.
- **A deadline the sentence sets is a clock.** "Before the air runs out" was planned as a survive step, dropped for want of an enemy, and the dive had all the time in the world. What a sentence says must be done before (the air, the tide, midnight, closing time, the bell) is a countdown on the screen sized to the work, and running out loses with a line that says what happened ("Out of air."). The diver has 151 seconds of air; the bistro closes in 300.
- **The sea floor is whole.** A flat navy sheet cut across the diver's reef and hid the wreck in its hollow: the far sea bed, laid 28 m under the surface whatever the floor did. It now lies under the lowest point of the floor.
- **An orchard in the Alps has apple trees.** "Six hives in an alpine orchard" took the Alps' spruce and pine, which have no apple among them, and the orchard's rows stood empty (0 trees). The rows are planted wherever the sentence has an orchard: 120 trees, in fruit.
- **What prowls is not fought.** "While a bear prowls" put a sword in the beekeeper's hand. Where the sentence asks for no fight and no step of the game is one, the hero stays unarmed and dodges.
- **Five dishes are five.** The bistro asked for 8 orders (the count is read in words now, and of dishes as much as of orders) and filled the room with eight copies of the chef, cast as traffic and tinted like cars; nobody in a cafe is a vehicle, and nobody there is the hero twice.
- **Two more faces closed, one stood in for.** The archer had a notch at his temple and the saxophonist a tear in his cheek; the plug had declined both. It now measures a figure stored one unit tall as a person, and paints its patch smaller where the texture sheet is full (`backend/face_plug3_before_after.jpg`). The mail carrier's head turned out to be a sliver with no sides, not a texture fault: a mail carrier is cast as the postman, whose model is sound, until he is made again (his files are untouched).
- **The hero is the sentence's whole name for them.** "A mail carrier delivers five letters in a snowy village" came back from the planner with a hero called "carrier", which the library does not know, so one was made: a silver lump shaped like a van, lying on its side in the snow. Where the planner kept only the last word of a two-word role the sentence uses and the library knows the two-word role, that is who is cast. The lump's entry is out of the library index.
- **On the rebuilt machine, making a new prop works.** The dive's captain's chest was generated here from nothing (reference picture, then mesh), the first such run since the reinstall: about nine minutes, most of it downloading the picture model again.
- **Checked.** The full check on fresh builds, with everything above in but the last two lines of work: 100 of 100, on the studio build and the standalone demo. The beekeeper's empty hand and the mail carrier's casting came after it and were checked on their own builds: her hands are empty, the dungeon's knight still holds his blade and the combat gate passes on that build, and the mail carrier is the postman (`backend/abbey_ladder_before_after.jpg`).
- **Still open, from the same eight.** The tomb has no traps. The Viking raid is still a sea battle (the longship rule), where the sentence wants a landing under the abbey. The diver is a static figure: he has no swimming animation. The pumpkin farm made its tractor (it is in the library now) but the harvest is not hauled by it, and there is no market at the end of the road. The mountaineer's summit is a mound among pines, not a peak above the trees. The bistro's walls are bare tile. The mail carrier wants making again, and the pirate captain still wants his tricorn.

### Added: Crystal Works has a rim; two more faces closed; the planner can read again (2026-12-10)
- **The worldlet's edges are weathered rock.** A grown world ended at a ruled line: the meadow ran to the corner and stopped like a sheet of card, and from a little way off the worldlet was a box with a wire round it. Its twelve edges now carry a broken kerb: mossed lumps that wrap the corner and show on both faces, with smaller stones and spills of pebbles lying within a stride of the edge on either side, in heaped runs with bare stretches between, so it reads as worn and not as a border. The stones ride the two batches the meadow's stones already use (no new draw call), are laid out on their own random clock (no existing layout moves), and a run gives way to anything built on the edge tile either side of it. Plated worlds keep their clean edge (`backend/rim_before_after.jpg`).
- **The surfer and the cowboy have whole faces.** The hole scan's findings were looked at one by one on a contact sheet. Most are slivers under a hat brim or at a collar that no camera sees. Two were real: the surfer had gaps through his nose, cheek and brow you could see the sky through, and the cowboy a slot across the bridge of his nose under the brim. Both are plugged with their own skin (`backend/face_plug2_before_after.jpg`). The plug declined two others and they are unchanged: the archer (the tool does not read him as standing) and the saxophonist (no free room in his texture sheet).
- **Ollama's window is raised on this machine.** `OLLAMA_CONTEXT_LENGTH=16384` is set for the user and Ollama restarted. The haunted manor has its three ghosts, its horror grade and its night again, and the dungeon its skeletons and boss: the four gates that failed yesterday pass. The full check, rerun on fresh builds with the rim in: 100 of 100, on the studio build and the standalone demo.
- **Still open.** The studio's installer puts a fresh Ollama on every new machine, and a fresh Ollama has the same 4,096-token window, so a new user's sentences are being read by the keyword fallback without a word said. The planner should ask for the window it needs in its own request instead of relying on the machine's setting. The mail carrier's head is ragged at the sides (missing hair, not a hole), and the archer and saxophonist want their plugs by another route.

### Fixed: a hole is not paint, a wizard's hat is his photo's blue, and a captain's hair is hair (2026-12-09)
- **The botanist's olive patches were holes.** Two patches of his vest's colour sat on his cheek and brow through every repaint of his face, because they were never in the paint. The generated head is a hollow shell, and in two places the shell is punctured: through the puncture you looked across the inside of his skull at the back of his own head, which wears whatever the texture put there. The probe from last time found it once it was told to list every surface behind a patch pixel instead of the first: the nearest one facing the viewer was 15 cm behind the face. A new tool (`tools/face_plug.py`) looks at a head from the front, finds every walled-in spot where the first surface lies behind the middle of the skull, and closes it with a small sheet at the depth and colour of the skin round it. The botanist had five (brow 5.8 cm², cheek 2.8 cm², a temple and two specks); all five are closed and the face reads clean from the front and from both three-quarter sides (`backend/face_plug_before_after.jpg`).
- **Every new face is closed before it ships.** The repaint step runs the plug at its end, so a punctured head no longer waits to be noticed (`FS_FACE_PLUG=0` turns it off). `face_plug.py --scan` reports the whole library and changes nothing.
- **The wizard's hat is deep blue.** His photo wears a navy pointed hat; the repaint had left the brim blue and painted the cone as brown leather. The cone now takes the photo's blue, keeping its folds, with the lit side lifted gently so dark felt does not turn electric (`tools/hat_tint.py`, `backend/hat_tint_before_after.jpg`).
- **The pirate captain's hair is black.** His photo has black hair tied back; his head had come back with the hair painted cream, a nightcap over a black beard. The pale scalp now takes the colour of his own beard, and his face is not touched (`hat_tint.py --hair`, `backend/hair_tint_before_after.jpg`).
- **The gates on the rebuilt machine.** After the move to a fresh Windows the full check was run as a baseline: 96 pass and 4 fail, the same two gates on both builds (the haunted manor's fixture and the dungeon's fight). Both fail for one reason outside the code: a freshly installed Ollama gives the planner a 4,096-token window, the planner's instructions alone are longer, Ollama refuses the request, and the game is built from keywords, so the manor comes out a sunny park with no ghosts and the dungeon has no skeletons. Raising Ollama's context length (16k is plenty) is the fix; nothing in the repo was changed for it.
- **Still open.** The scan flags 30 of the library's 133 heroes, and not all of those are faces: a hand or a sword held at head height is counted (the samurai, the pilot), and a zombie's eye sockets may be meant. Only the botanist was plugged; the rest want looking at one by one before the tool is let loose on them. The captain keeps a thumb-sized cream patch at his left temple, and he has no tricorn: his photo has none, and a hat is geometry, not paint. The old files of all three heroes are kept under `assets/library/_retired/`.

### Fixed: faces matched to the wall, a river you follow, and a brook that holds the sky (2026-11-17)
- **Grey faces had a cause, and 13 heroes were wearing it.** Each character's face is painted to match the skin in its reference photo. For some photos the "skin" was read off the studio wall behind the head: one photo had a thin dark line along its top edge, the figure finder took that line for the top of the head, and the pirate captain's face was matched to warm grey plaster. The skin is now read inside the photo's own cut-out of the figure, never off the backdrop. A scan of the library found 13 characters with a wrong reference (among them the explorer, sheriff, wizard, blacksmith, firefighter, pilgrim, wanderer and the pirate captain); their faces were painted again and each one compared with the old by eye. Eleven are kept: the pilgrim, the wanderer and the blacksmith lost their white hair and stone skin, and the pirate captain has a tanned face and a black beard. Two came back worse (a plaid bandana across the outlaw's face, a purple cast on the firefighter's) and keep their old faces.
- **A face painting has to be a photograph.** A costume from another century pulled five of six face paintings to oil portraits and the sixth to a hand-tinted Victorian photo. Each painting is now checked for being a real colour photograph before it is used, and asked for as a film still of an actor in costume.
- **No more magenta cheeks, and no green ones either.** After the colour match, any skin far from the photo's skin tone (a hot pink blush) is pulled back to it. The tool that warmed magenta skin by hand had a bug of its own: it blended hue numbers at the edge of each cheek, and halfway between magenta and skin on the colour wheel is cyan, so every warmed cheek got a green ring. It blends colours now.
- **A river you follow is beside you.** "A shepherd follows the river through an autumn valley" walked a meadow with the river twenty metres off behind the trees, and ended at a beacon. Followed, walked along, gone up or down, a river now runs at the path's shoulder with bends of its own, and with nowhere else named, the walk ends where an old stone bridge crosses it: a packhorse arch standing on the river itself, spanning the water.
- **A river has no surf.** Rivers were shaded as lakes, so a broken line of foam ran down both banks the whole way and read as frost. A river now has a narrow edge of dark wet stones, faint riffles and the sun spread across them.
- **Crystal Works: a brook that holds the sky.** The brooks were one flat navy from bank to bank, a crack across the meadow from the air. Now the gravel bed shows through clear water at the edge, the middle is dark, and at a slant the water holds the nebula's violet and rose. The salt faces' brine channels share the change.
- **Narrators that belong.** A shepherd's walk was told on "The Shepherd's Recipe Card". A recipe card is offered only where something is cooked or grown for the table, and an incident report, a dispatcher or a work order only in a town, an emergency or a place of work.
- **Still open.** The botanist still has two olive patches of his vest's colour on his cheek and brow. They are in the texture itself and survive every repaint; four likely causes were tested and ruled out, and a new probe (`_facepick.mjs`) now points straight at the texels for the next attempt. The wizard's hat came back brown instead of grey.

### Improved: fog that is fog, heroes the sentence names, a drowned city with things in its water, and smelters that wear their site (2026-11-15)
- **Crystal Works: you can see where a smelter stands.** A smelter by the water now hangs a riveted quench tank on its back, with hoops, a spout out of the furnace and the tongs left across the rim; its steam comes off the tank. One over a fissure stands on a firebrick kerb with a grate round its feet, and the vent's glow comes up between the bars, smouldering between melts and flaring in one. Before, the only sign was the label.
- **Fog is a grey day.** "In the fog" with no hour named was planned at night: a navy starry sky over a white fog bank. Fog the sentence names, with nothing of the dark in it, is now an overcast day, palette and all. A blue sky over thick fog is grey too.
- **Thick fog swallows the far forest.** Distant trees and ranges keep some of their colour through ordinary haze so a far view reads; in thick fog that left a ring of pale cut-out pines standing above the white. They go into the fog now.
- **The hero the sentence names.** "A pirate captain" came back from the planner as "captain" and was played by the safari explorer; "a botanist" was the forest ranger. Both are now made for the game, and the florist, paleontologist, nomad and scout from the benchmark's own list have outfits written for them. The first faces came out badly (a white marble bust under a powdered wig, a magenta grin) and were regenerated; they are better and still not good enough, which is said plainly below.
- **A farm's rows are the farm's.** A lavender farm had knee-high meadow flowers planted down its dirt track and between the rows. Flowers keep off a farm's fields, its track and the walked line.
- **No ship's log inland.** The botanist's lavender farm was narrated as "Captain Thorne's log, 1888". A ship's log or a captain's orders are offered only where the sentence has a sea, a ship or a station in it.
- **A drowned city has things floating in it.** Rafts of algae drift into the lee of the walls, planks, beams and a barrel lie on the water, and the standing columns wear a collar of weed where they meet it.
- **One tomb is one.** "To find a hidden tomb" could come back as "Collect 5 a hidden tombs". A label never carries its article now, and a single place the sentence goes to find (a tomb, a shrine, a door, a spring) is reached, not gathered by fives.
- **Still open.** The regenerated pirate captain lost his tricorn and has a soft grey face; the botanist's face is warm now but blotchy.

### Added: a station worth defending, and in Crystal Works where a smelter stands matters (2026-11-13)
- **Crystal Works: build by the water, or over the heat.** A smelter beside a brook or the brine quenches its ingots in the water, and one over a glowing ember fissure is fired from below: either melts a tick faster. It says so when you look at it, lets off steam or sparks while it works, and the first one says so on screen. The rule reads the same mask the ground is drawn from, so where you see water is where it counts: about an eighth of the meadow face, a fifth of the salt faces, a fifteenth of the ember faces. A new gate (`fsite.mjs`) holds it on both builds.
- **"Defends the station from goblins" is a defence.** It was ten goblins to kill on a bare plain: the defence rule only knew the word "defend" and a list of castles and forts. Now a hero who defends or protects a place (a station, a lighthouse, a cabin, a shrine, a camp, a settlement) from something holds it against waves, with towers to raise.
- **A station is a field station.** It was a plaster cottage. Now it is a clad prefab under a flat roof with panels on it, a braced radio mast with its dish and a red light, a generator and fuel drums, a water tank on its stand, floodlights, a windsock, and sandbag emplacements either side of the way in, each bag its own. A research station that is defended stands outdoors instead of being a lab room with the station built inside it.

### Changed: a creek is water you can see into, stepping stones are stones, saltbush on the salt (2026-11-09)
- **A creek is clear and running**: it was drawn as a lake, so a knee-deep creek held the whole overcast sky and read as wet concrete. Its water now shows the pebbles on its bed, takes the bed's colour at the edges and a peat darkness in the run, and its riffles catch the light in short glints.
- **A creek bends**: between the long sweeps that bring it across the way, it now wanders a metre and a half each way every twenty metres or so, so its banks are not a canal's.
- **Stepping stones, not a row of pots**: ten equal drums in a ruled line, each with a green lid. Each stone is its own now: lumpy, wider than tall, a worn top just clear of the water, staggered where a foot would land, moss on a shoulder of some.
- **Saltbush on Crystal Works' salt faces**: the meadow's full bushes stood there in copses and read from orbit as bright green blobs on white. The salt grows fewer, lower bushes.
- **The test runner**: the gate's scratch copy had vanished; the repo copy (`tools/shotgate/_gateall.py`) now finds its build script beside it.

### Changed: Crystal Works' ground, real water, bridges you can walk, and where the freezes came from (2026-11-05)
- **The meadow at eye level**: grass was fat cones standing on green felt. Blades now spring narrow, swell a third of the way up and draw out to a long point, in every game. Crystal Works draws twice the blades for the same vertices (fine and curved close to, plain far off), in long-grass drifts, taller and lusher along the water.
- **Water that is water** on the crystal and salt faces: brooks were painted lines with grass growing through them. A stream now runs right across the face and tributaries run down into it, widening as they go; the shader darkens the bed, wets the margin, flows and ripples, and holds the night sky. Stones lie in the bed and along the banks.
- **Stones are stone**: terracotta loaves are now grey rock with lichen, and moss over their crowns on the green faces.
- **Copses, not an orchard**: trees stand together, thick at the heart of a wood with bushes round its rim, instead of evenly scattered singles.
- **Ember's cracks breathe**: the fissures glow and pulse from below. Its heath is short now; at a meadow's height it read as hair.
- **A salt pan is a crust**: white dots half a metre wide were blurred blobs at eye level and a rash from orbit. Pans are one cracked sheet thinning at the edge, samphire grows in beds of little stems instead of airbrushed circles, and the brine holds the sky.
- **No squares on the ground**: nine thousand pale rectangles read from the air as tiles under the meadow. Irregular flecks now, and over them the sward's own grain, on a map painted at twice the pixels.
- **Fixed a black box in Crystal Works**: one bad pixel from any shader went through the bloom and came out a hard black square over the hub.
- **A bridge crosses something**: "repairs three broken bridges" laid each one on dry grass over a strip of painted stream. Mending bridges now brings a creek through the land, with each bridge square to the flow where the way crosses it. You walk up a plank ramp, along the deck to the gap, and over it once it is mended; nothing was solid before.
- **Nothing in a moon base grew on a tree**: bark-textured chairs and a mossy stump in its corridor are moulded polymer and brushed steel.
- **Water under a storm**: the sky in it follows the light you can see, so a creek in a dark storm is no longer the brightest thing in the picture. It still reads pale grey under heavy overcast, more like wet concrete than water, and that is not done.
- **Where the opening freezes came from**: with `_linktime.mjs`, a trivial shader in an empty page takes about 1.7 s to link in Chrome on the development machine, with its GPU sandbox on, and about 7 ms in Edge, which is the engine the desktop apps run on. The same world froze for 56 s in total after Start in Chrome and not at all in Edge. So these were not game code, and the shipped apps' flags are unchanged. The gates and probes now run without that sandbox; the hitch gate keeps it, so a warm-up that stops covering something still shows as a stall.
- **You walk round a tree**: with trees standing in copses, a straight walk stopped dead against the first trunk it met, on 2 of 16 headings from the start. You now step round a trunk on the side you were already leaning.
- **A platformer is a level long**: a 120 m world capped the lane at 50 m, and on some seeds that was five islands. A platformer's world is at least 170 m now, which is the 70 m lane the game asks for.

### Changed: five new things a game can make you do; levels that match their sentence (2026-11-04)
- **Most games had no system of their own**: the benchmark put 50% of games at "no mechanic", because the only ones were tracks, freshness, lantern, gusts and cold. Five more, each chosen from what the sentence says, each checked by playing it:
  - **Breath** on a climb: every metre gained and every stride run costs breath, spent you can only trudge, and stone cairns at the turns of the way give it back.
  - **Load** on a gathering: each thing taken makes the basket heavier and your step slower, and home empties it, so going back is a decision.
  - **Resonance** on a search: there is no marker, what you seek hums, quicker and higher the nearer you are.
  - **Watch** on an escape: lights sweep across the way out (searchlights on masts, watchmen's lanterns at a castle, cold wisps on a moor, drones indoors); stand in one too long and you are sent back to the last light you slipped past.
  - **Trouble** on a patrol: smoke, a flare or a signal lamp goes up somewhere along the round, and there is a limited time to get there.
- **A landform no longer takes the mechanic away**: a game whose ground belongs to a volcano or a coast was never given one; the ground's shape is owned, how the walk plays is not. "A mountaineer climbs a volcanic ridge" now runs short of breath.
- **A seaside village stands on land**: "a postwoman delivers letters around a fishing village" set its ring of cottages round a green that lay out in the harbour, a dozen thatched roofs standing in the sea. The green is inland of the shore now, behind the warehouses.
- **A shrine is small**: "a hidden shrine in a redwood forest" was a four-tier Maya pyramid, what every shrine outside East Asia became. Away from a jungle or a desert it is a mossy stone wayside chapel on two worn steps, a robed figure with its face worn away in the niche, candles on the ledge, flagstones up to it and old stones standing about, with no beacon over it: it is hidden.
- **A sea stack you can climb**: "climbs to the top of a sea stack" walked a flat sandbar to a flag while the stacks stood far off. It is now a pillar of rock in the sea, joined to the shore by a spit, with a ledge winding twice round it up to the top, cairns on the way.
- **An escape leaves the place**: "a knight escapes from an old castle" started in the woods and walked to the castle gate. The castle now stands behind you at the start, and the way out is ahead, through the lights.
- **A salt marsh is a marsh**: it was bare red earth and boulders. It is a knee-high sward in sea-green and samphire russet, with tidal pools and driftwood, and no dead forest standing in it.
- **Who the hero is no longer changes the world**: a snowboarder brought snow to a marsh, a snow leopard stopped a snowy peak from snowing, a retired astronaut stood on an airless plain with the storm dropped, and a cat burglar was played by a half-metre house cat. "Follows the river" no longer lays animal tracks.
- **Smaller accuracy fixes**: a samurai's castle is a tiered Japanese one, not a Scottish keep with a torii beside it; autumn villages have olive and straw grass instead of bare dirt; the sparkles round a witch no longer loop into shapes that read as letters, and the ones round a ghost are no longer a solid purple column.
- **Fixed a freeze in the lantern mechanic**: lighting each lamp added a new light, which made every shader in the world recompile mid-game. One light, there from the start, now moves to the nearest lit lamp.

### Changed — flowers with petals, crystal that grows from rock, no grass in space; hats kept as hats (2026-10-31)
- **Crystal Works, no grass hanging in space** (flagship): standing near an edge of the worldlet, a field of short coloured dashes hung in the dark beyond it. The grass is drawn in a patch that travels with you and reaches past a face's edge, and a blade with nothing to grow on was flattened but kept its width and its fold, a thin sliver. Those blades now collapse to a point and draw nothing.
- **Crystal Works, flowers you can tell are flowers** (flagship): each wildflower's head was one flat triangle of colour, and the drifts looked like scraps of blue paper in the grass. A head is now five petals round a gold eye, cut out close to so the grass shows between them, shaded in the grass's own green a little further off, and blended to the flower's colour where it is smaller than a pixel. No extra draw call, the same blades; the draw-budget and frame gates still pass.
- **Crystal Works, crystal grows out of rock** (flagship): the small ore outcrops scattered round a seam were two octahedra on a stone, and the ore's glow lit the whole piece, so the dark rock read as a pale cyan slab. The glow is now on the ore alone, the crystal is a little cluster of six-sided points with pyramid tips (the seams' own quartz), and the rock wears the photographed rock face the seams stand in.
- **No more shattered faces**: the 17 people the eye review held back were not unlucky draws; the sheriff's face came back a black, broken mask at every seed while the portrait painted for it was clean. The face-first layout lays the face out as the front camera sees it, and a generated head is often two skins a centimetre apart, or folded: every layer facing forward went into the same piece of the sheet, so the hidden layers shared the face's pixels and showed through its tears in the hat's colours. Only the surface the front actually sees goes into the face's piece now; what lies behind it keeps a piece of its own (UV faces sharing texels on the sheriff's head: 3,638 before, 321 after, fewer than the old layout's 412).
- **Thirteen people repainted, judged by eye**: with the fix, the 17 held back and 16 kept people whose sheets had the same fault were painted again, compared side by side with what shipped, and only the better ones kept: the sheriff, outlaw, gladiator, beekeeper, pilot, firefighter, courier (whose cap had "RAW" lettered on it), lumberjack, gondolier, scientist, baker, woman and storm chaser. Most were repainted head only: a new mode keeps the character's own clothes, carried into the new layout through their old one, and paints the face alone, because the full repaint washed some clothes grey (a bandit's duster, a woman's sleeves). The crowd's walking woman was baked again from the new woman.
- **A hat stays a hat in the face repaint**: the portrait prompt asked for the hair colour read off the reference photo's crown, which on a sheriff, a wizard or an outlaw is the hat, and the brim came back painted as hair. No hair colour is asked for under a hat now, and the side views of the head name the hair too (they never did, and the archer came back bald). A skeleton, a robot or an astronaut behind a closed visor is not given a skin and pores at all (the visor came back with a web of lines across the glass).

### Changed — sharp faces on every person, real children in the soapboxes, flowers in Crystal Works' grass (2026-10-30)
- **Faces get three times the detail**: a generated person's skin is one 2048-pixel sheet, and only 15% of it was used. The noisy mesh cut into about 7,000 islands, most of them a triangle or two, each with its own margin, and the face came out about a hundred pixels across: soft at any distance closer than a few metres. The sheet is now laid out face first. The front of the head is one piece, unwrapped the way the front camera sees it, and every island is sized to its real area times its worth (the face four and a half times, the rest of the head two and a half, specks of noise half), then packed by exact shape. On the explorer, face detail went from 663 to 2,148 texels per metre and the whole body from 374 to 619, in the same file size. Every person in the library is repainted this way, each judged by the character check before and after: a face that passed and then failed gets another attempt, then the old one back.
- **Every face judged by eye**: the repaint was kept for 60 people and 30 animals. Where it came out worse, with a smeared beard or visor, a darker face or lost jacket detail, the old texture stays: 17 people and 7 animals, held for another try. The automatic judge had scored several of these higher.
- **A witch who stands, an otter on its legs, a pilot on his feet**: a cloaked witch was laid on her side three times and thrown away each time. Her flared cloak fooled the step that turns a model to match its picture, and the rescue for a body lying down weighed her as an animal, for which lying long is right. A person found lying down is now stood up by the turn that makes them tallest and reads best as a person standing, then turned to face front. The witch was made on the first try. The pilot had been lying on his side since he was made, and walked as a tangle; he stands and walks now. The otter, which walked curled into a ball, was made again.
- **Textures stay sharp at an angle**: a model's own textures were read without anisotropic filtering, so a cheek or a sleeve turned away from the camera fell to a blurred mip level. Every loaded model now uses 8x filtering.
- **A crowd of everyday people**: city crowds were three figures: a courier in a white cycling suit (which read as undressed), a hoodie carrying a bat, and a detective. They had no texture at all, just colour per vertex, so every face in a crowd was a smear. The walkers are now baked from the HD people (man, woman, detective, photographer) with 1024-pixel sheets, and a crowd draws from them. The girl and the hiker stay out: the girl's jacket mesh breaks into shards up close, and the hiker's sheet has a stain on the back of the head. The courier and the hoodie still ship for the games that ask for them.
- **Soapbox drivers are the game's own child**: the driver was a doll of capsules with a ball for a head. Each cart now carries a copy of the game's generated child, seated with knees up, feet to the front and hands forward on the rope; each limb is aimed in the cart's frame, so the pose holds on any rig. Rival carts no longer play the child's walk on their drivers.
- **The night market has no road paint**: the centre line of the avenue it replaced ran down the aisle between the stalls.
- **Crystal Works, flowers in the grass** (flagship): the meadow's wildflowers were specks painted into the ground sheet, and under the blades they blurred into pale and blue smudges. Wildflowers now grow in the grass itself, in drifts a couple of metres across: white oxeye, buttercup gold, harebell blue and campion pink on the crystal faces, and sea lavender on the salt marsh. Each is a stem standing a little above the sward with its head turned up, drawn in the grass's own pass, with no extra draw call and no new shader.
- **Crystal Works, a salt marsh without polka dots** (flagship): seen from the air, the salt face was dotted with soft white discs. The salt pans were airbrushed blobs, and the grass's bare patches showed the pale crust through the sward. Pans are now only their cracked plates, finer and duller, lying along the brine channels, and the salt face's grass has no bare holes.
- **Crystal Works, far worlds' edges painted in** (flagship): each world hanging in the sky drew its lit edge wire as a separate line, one draw call per world in view, which left the frame one call under its budget. The wire is now painted into the world's own face in its edge colour and looks the same, so the frame has two calls to spare.

### Added — soapbox carts down a village hill, a Taipei night-market alley, wind-rippled dunes; Crystal Works' trees stand on their trunks (2026-10-29)
- **Soapbox races**: "kids race soapbox carts down a steep village hill, first to the hay bales at the bottom wins" put the kid in a red roadster on flat grass, with three hay wagons wandering the green as the "carts". The kid now sits in a real soapbox: a plank chassis, a hand-painted crate cowl with a race number in a white roundel, four spoked pram wheels that turn as it rolls, a front axle that swings on its kingpin, a rope to steer by, and a leather helmet and goggles. There is no engine: W is a push off the line and the hill does the rest, the cart gathering speed down the steep part and running out on the flat; S drags a shoe. Three rival carts in other colours line up abreast on the start ledge.
- **A race down a hill is a descent**: a sentence that runs downhill (soapboxes, gravity racers, billy carts, toboggans, "down the hill") now gets a course that falls from the start to the finish, gently bending across the slope, level at the top to push off and level at the foot to run out.
- **A hill village is a street down it**: on a descent the cottages line both sides of the course, fronts to it, and the course is a cobbled street of granite setts, worn pale down the middle and grassed at the kerbs. The green and its well lie beside the finish. Hay bales sit on the outside of every bend and are stacked two high across the run-out; a START banner hangs over the top and a chequered FINISH banner over the line, both strung with bunting.
- **Cottages on a slope stand on their plinths**: a cottage on a hillside was set at its lowest corner and buried to the sills on its uphill side. It now stands at its highest corner, its stone plinth running down to the ground on the low side, with stone steps up to the door where the ground falls away. This applies to every village.
- **Night markets are alleys**: "a night market in Taipei, squeeze down the crowded alley of food stalls to find the stinky tofu stand" laid the stalls along a cross street of a six-lane avenue, off sideways from the goal. The market now runs along the street through the start that heads toward the goal, and the goal is the stinky tofu stall at the far end. Both sides are lined with narrow shophouses, three to five storeys: a lit shop and its signboard under an awning on the ground floor, tiled storeys above with caged windows (some lit), air conditioners hung under the sills, vertical neon signs standing out over the aisle, and cables strung across overhead. A third of the city's walkers crowd the aisle between the stalls, and no traffic drives through. The stalls themselves had their counters and canopies turned a quarter turn the wrong way: the counters now line the aisle.
- **Rival karts and soapboxes start on the grid**: they were set up before the code that paints them had run, so they failed to appear. They now line up abreast of you, a second row behind, at a kart's spacing rather than a car's eight metres.
- **Dune sand is drawn**: the sand photo was a damp, mottled beach, and over a caravan's dunes it read as packed dirt. Dry sand now has wind ripples a hand's width apart, each with a long windward back and a short steep lee, the dark heavy grains collected in the troughs and a fine grain everywhere. The brown pebbles and black twigs that lay over the sand like coins are gone; palms grow at an oasis, not on every crest.
- **Crystal Works, trees with trunks** (flagship): since the grove was planted, the line that adds the trunks sat inside a code comment, so no trunk was ever drawn: oaks and birches were canopies floating over the meadow, and the ember faces' dead trees did not exist at all. Trunks stand under them now, and the ember faces grow only charred snags; the meadow's bright green bushes no longer sit on the cinders. To pay for the trunks inside the 250-machine draw-call budget (169 went to 178), the grove grows one oak shape instead of two, trunks cast no shadow of their own under the canopy's, and a bush's hidden stems are not drawn (170).

### Added — a caravan, an oasis, a forge at work; Crystal Works' ember face and real stones (2026-10-28)
- **Caravans**: "a desert caravan leads camels across the dunes to an oasis at sunset" was one camel walking alone in noon haze. The hero is now a caravan leader in indigo robes on foot, with five camels roped head to tail behind him, each following the one in front on a sagging lead rope and quickening when it falls behind. Every camel carries a striped blanket over its hump, rolled rugs and sacks slung on its flanks, and a water skin.
- **A route over the dunes, not through them**: the path to the goal was levelled flat, so on dunes it cut a trench through every ridge with sand walls at fifty degrees, and the caravan walked a slot with its camels on the walls. On dunes the route now keeps a third of their height and blends back into them over a broad shoulder, so a caravan climbs over the crests.
- **Oases**: an oasis is a pool of water in a hollow between the dunes, ringed with reeds and grass that thin into the sand, date palms leaning over it, and a black goat-hair tent in their shade with rugs, a hearth and brass pots. It replaces the little roofed well that stood on bare sand.
- **A sunset stays a sunset**: the paper looks (dunescape, storybook and the rest) painted daylight over a sentence that asked for sunset, dawn or sunrise. The sky the sentence asks for now wins, as it already did for night and storms.
- **A smith forges at his own anvil**: "a blacksmith forges a sword at the anvil" sent the smith 70 m into a wood to "reach anvil". The work is now at the smithy, in three heats. Hold E at the anvil and the smith hammers: sparks fly off every blow, fewer and redder as the blade cools from near white to grey, and the bellows breathe on it while it goes back into the coals. After the last heat it is quenched in the barrel in a burst of steam and lies on the anvil bright steel. The smithy has its own plot (it was built half inside the cottage next door), and its walls are hung with hammers, tongs and horseshoes, with coal heaped by the hearth and a bench with a vice.
- **Crystal Works, the ember face** (flagship): from orbit it was a blur of soft red spots. It now has old lava flows lying in dark lobes with ropy skins, basalt broken into plates, sulfur crusted round black vents, and heather and ash as fine grain, under the glowing fissures.
- **Crystal Works, stones in the turf** (flagship): the meadow's stones were painted on, and at eye level a painted stone is a flat grey disc. They are real boulders now, a big one bedded low with smaller ones round it, in the stones' own batch, so they cost no extra draw call.

### Added — sentences the studio had never seen (2026-10-22/23)
Three rounds of stress tests built dozens of unusual sentences and gave each kind of place, vehicle and play that came out wrong a builder of its own:
- **Giant rooms**: a tiny hero (an ant, a mouse, a toy) in a kitchen, bedroom, living room, bathroom, library or cellar sees it from the floor, laid out in real metres at the hero's scale.
- **The sea floor** for any sentence set under the water; **islands in the sky** over a sea of cloud, bridged for heroes who cannot fly.
- **Surfing**: swells that roll in and break, a board that rides them, and a new objective, *ride N waves*.
- **Backyards** (house, deck, fence, shed, swing set, tyre swing; snow and a snowman in winter) and **parks** (gravel walks, fountain, benches, lamps, playground, duck pond, picnic tables).
- **Vehicles built in code**: a hot-air balloon you fly (burner and vent) over Cappadocia's fairy chimneys, a six-wheeled planetary rover, a steam locomotive on its line.
- **Kites** that fly downwind on a sagging string; **spacewalks** that float beside the station above the Earth; **skiing** on snow; **hurricanes** that rain.
- **Casting**: the rider rides the mount, the ghost can be the hero, a snowball fight is kids throwing snowballs, a giant robot stays giant, period settings dress their crowds, a creature is never played by a person.
- **Crystal Works, a painted sky** (flagship): a green worldlet now floats in its complement, a violet night with a rose nebula and a warm amber giant over the horizon, cool shadows and warm lights, instead of a green haze. Islets adrift round it: a domed meadow dotted with tufts and small flowers over layered rock narrowing to a point, low trees on top, roots hanging below, water spilling off a rim into the dark, the whole ring drawn in two calls. The neighbouring worlds are hand-painted: Ember Reach's basalt split by glowing lava, Frostline's ice crazed and drifted, The Long Drift's dark plating pricked with lit windows.
- **Paper cranes** (flagship): two skeins of origami cranes, folded in washi cream, faded vermilion and indigo, fly loose V formations round the green worldlet among its islets, beating their paper wings slowly. They ride in the islets' own batch, so the ring still draws in two calls.
- **Viking longships**: "a viking longship raids a foggy coast" sails a clinker-built longship with a dragon prow, shields along the gunwales, oars out and a striped square sail, against longships of its own kind under other colours, on a spruce-and-birch northern coast. Its crew throws spears.
- **Biplanes you fly**: "a mail plane pilot flying over the snowy peaks of the Andes" walked a snowfield. A pilot now flies a biplane built in code (doped-fabric wings with ribs showing, struts and rigging wires, a polished cowl with its cylinder heads, a wooden prop, wheels in spats, a painted tail; AIR MAIL on the flanks and a mail sack up front when there is post to carry). It cruises where the nose points, banks to turn, climbs and dives, and keeps itself above the treetops, over a world grown large enough to fly across.
- **Water towns**: "a paper lantern festival on a river in an old Chinese town at night" built a red-brick English town. A Chinese town on a river or canal is now a water town of the Yangtze delta: whitewashed houses with lattice windows lit amber, dark tile roofs that lift at the corners, stepped gable walls, granite quays and round-arched bridges, canopied boats, weeping willows, a pair of red lanterns at every door and strings of them across the water; a festival sets lotus lanterns drifting down the canal and paper lanterns rising into the night. Broadleaf trees and bamboo round it, not pines.
- **Markers that belong to the place**: the gold and red beams over beehives, letterboxes and lost hikers are gone. A hive is found by its cloud of bees and the ribboned cane beside it (green once checked), a letterbox by the lamp on its bracket, a lost hiker by the red smoke of their flare.
- **The log drive**: "a log driver riding timber down a wild Canadian river" drove an SUV through the woods. A log driver is now a lumberjack standing on a half-sunk spruce log with a pike pole, carried down the river's own channel by the current among the rest of the drive: W poles on, S checks the log, A and D work it across the river; rocks break the surface with white water torn off them, and a rock or a drifting log knocks the log back and sets it rolling. The ride ends at the sawmill on the bank, its wheel turning in the river and its timber stacked against the wall. The north woods (Canada, Alaska, the taiga, the logging camps) grow spruce, pine and birch.
- **Country seen from a cockpit**: a plane's world was a ten-metre forest floor with the ranges only at the rim. It is now landscape for flying: the Andes rise in ridged crests to 150 m with a valley along the route, grey rock and scree, tawny tussock on the valley floors, snow above a ragged line and on the summits, and pines only below the treeline. Farm country under a crop duster lies flat in a surveyed patchwork of ripe wheat, green crop, ploughed earth, stubble and pasture, each field drilled its own way, hedgerows between them and a lone tree here and there, out to an open horizon.
- **The French Quarter**: "a jazz saxophonist playing on a rainy New Orleans street at night" walked between glass towers. New Orleans is now two to four storeys of pastel stucco and old brick, with cast-iron galleries on the street faces: balconies with lace railings at every upper floor, most standing out over the banquette on slender posts, ferns hanging from some.
- **A fish market hall**: "a sushi chef buying fish at a busy Tokyo fish market at dawn" walked a European quay of brick warehouses. A fish market is now a long open-sided shed under a curved corrugated roof on steel columns, wet concrete underfoot, aisles of stalls with white boxes of fish on crushed ice under bare bulbs, whole tuna laid out on some counters, indigo noren dyed with a white fish, turret trucks parked in the aisles and red lanterns along the eaves.
- **A spacewalk on the outside of the station**: "an astronaut fixing a broken solar panel on the outside of a space station" stood on nothing 34 metres under the station with the camera inside the astronaut's helmet, beside a warehouse door labelled "the station". The outside of a station is now a spacewalk: the astronaut floats up to the torn wing.
  - The station has more detail. Its truss is an open lattice (four longerons, frames every three metres, cross-bracing, yellow handrails), not a solid bar.
  - Its modules are wrapped in quilted thermal blankets, stitched panel by panel, one in gold foil.
  - A generated "space station" no longer hangs beside the real one.
- **Crystal Works: hot ground on the ember face**: the ember face was a dull purple-brown with olive grass. It is now a heath of rust and burnt-orange heather over ground split by fissures, charred black with their lips lit orange from the heat below.
- **An old town, not a downtown**: "a street musician playing violin in a snowy Prague square at night" stood between glass offices on a four-lane road. Forty-odd old European cities (Prague, Vienna, Kraków, Bruges, Lisbon, Edinburgh, Florence and their kind) now build as an old town:
  - houses of three to five storeys wall to wall in rendered stucco (ochre, cream, salmon, sage, rose) under steep red-tile roofs, a church tower over them;
  - lanes of granite setts with no paint on them;
  - at its heart, one paved square laid in fans with a baroque column and its gilded saint.
- **Busking**: a street musician plays for the passers-by. Three pitches round the square, each an open case on the cobbles with a hat beside it; hold E to play, notes rise and the coins ring into the case.
- **A ramen shop**: "a chef cooking ramen in a tiny Tokyo restaurant late at night" cooked in a bistro of round tables and potted palms. A ramen kitchen is now:
  - pale hinoki counters, dark slatted walls and a slate floor, red paper lanterns, an indigo noren split over the door, and the menu on hanging wooden plaques;
  - tall stock pots steaming beside the noodle boiler, and a bowl station of chashu, eggs, scallions and nori.
- **A cat up a tree**: "a firefighter rescuing a cat from a tall oak tree in a quiet suburb" was a dirt clearing with the cat on the ground (and, being a firefighter, a burning building nobody asked for). A suburb is now a town of houses, and the cat sits on a limb of a big tree in a front yard with a ladder against the trunk; reach its foot and the cat comes down into your arms.
- **Rowing passengers, a monarch, no flat cards**: a ferryman rowing passengers now rows; a monarch butterfly is a butterfly, not a king; a generated model that came out as a flat picture card (a "milkweed" of black slabs) is left out of the world. A car is offered to steal only in a story of crime or a chase.
- **Photographs, not tokens**: "a scuba diver photographing sea turtles on a coral reef" collected six glowing orbs called "photos". The turtles are now what you find, life size and unlit, and each one is a picture taken: a white flash, the click of a shutter, and "Snap! 2/5 sea turtles photographed".
- **Crystal Works: a salt marsh you can read**: the salt face was soft white airbrush over pale sage, and walking onto it felt like walking into haze. It is now a dark sage marsh with brine creeping along winding channels, white crust dried into cracked plates with lit rims, and samphire going red, its growth sea-purslane green, not pale straw.
- **A train standing in the snow**: "a night train conductor walking along the carriages through a snowy forest" walked a clearing past an overturned van, with nothing to do. Someone on foot beside a train now walks a railway through the trees with the train standing on it: an engine at the head, steam drifting off its chimney, and three to six coaches with their windows lit at night. The walk ends at the engine. (Coach roofs, which lay on their sides in every train game, now arch over the top.)
- **A glassblower's hot shop**: "a glassblower shaping a vase in a glowing workshop" was an explorer at a campfire in a pine wood. A glassblower now works in an open-fronted brick shed: a furnace with its glory hole white-hot, a reheating drum, the marver, the bench with a molten gather on its pipe, a rack of blowpipes, the annealer, and shelves of finished vases, bottles and bowls in coloured glass, all in flickering firelight.
- **A henhouse to raid**: "a fox stealing eggs from a henhouse on a moonlit farm" was a vegetable plot with nothing to steal. Where a sentence keeps hens, a coop on legs now stands beside the way, with a ramp, nest boxes, a chicken-wire run and straw, and the eggs lie in the nest boxes and the straw.
- **A farmers market**: a farmers market is now a village green ringed by market stalls, not a pine wood.
- **Never nothing to do**: four of eight new sentences came back with no goal at all. When the planner writes none, the sentence's verbs now give one: stealing eggs collects them, landing in a field of poppies reaches the poppy field, floating down a river reaches its end, walking along a train reaches the engine. A feeling is no longer a thing to pick up ("collect peace", "collect resonance").
- **Floating on the water**: an otter, a duck or a swan that floats or drifts now lies on the surface instead of swimming along the bottom.
- **Up the lighthouse stair**: "a lighthouse keeper climbing the stairs in a storm to relight the lamp" stepped through the door into a castle's great hall forty metres long, in a tower six metres across, and the walk ended at the door. Inside a lighthouse is now one round room of whitewashed stone, and a stone stair winds up its wall round a thick newel: ninety treads with a brass handrail, deep-set windows on the storm and oil lamps on brackets. It climbs to a landing under the lantern room, where the great lens stands dark. The lamp and its beams over the sea stay out until the keeper reaches the top and lights it. Indoors there is no sea under the floor and no rain falling, and a stair passing over the way out no longer puts you back outside.
- **A snail race along a mossy log**: "a snail racing a beetle across a mossy log" raced across a lawn under a glowing orange hoop seven metres high. A log a small hero goes along or across is now the course: a fallen trunk from start to finish with furrowed bark, cushions of moss, cut ends showing their rings and a few small toadstools, its back the ground the racers run on. Race hoops and the finish line are built to the racers' size.
- **A hill above a seaside town**: "a child flying a kite on a windy hill above a seaside town" was a street grid of brick houses with grass up through the roads. The town is now a village of cottages on the coast, and the path climbs a grassy hill from it to a crown above the beach.
- **Walking the sea floor**: "a deep sea diver walking on the ocean floor past a sunken galleon" swam, bobbed at the surface (the title said "galleon", so the diver was floated like a boat), and saw the seabed's rim break the surface under the stars. The diver now walks the bottom in weighted boots with a helmet lamp lighting the sand ahead, nothing breaks the surface, and the galleon lies broadside at the journey's end.
- **Honey from the hives**: "a beekeeper collecting honey from the hives" picked glowing "honeys" off the path. The honey now comes out of the hives along the lavender rows: hold E as the lid comes up and you lift out a frame of comb.
- **A firefly gathers its swarm**: each firefly found wakes and follows, blinking, so the cloud of lights round the hero grows as the meadow is searched.
- **Packed snow, not a dirt lane**: a winter village's lane is trodden snow with sledge runners and ski grooves down it, not a strip of brown earth.
- **A paper boat in the gutter**: "a paper boat sailing down a rainy gutter in Paris" was a six-metre rowing boat stranded on the asphalt. The hero is now a boat folded from newsprint, a hand long, carried by the rainwater running along the edge of the street, rain rings on the stream, leaves, a bottle cap and a cigarette end drifting with it; A and D steer past what floats, W gives it a push, and the stream ends at a cast-iron storm drain. The camera sits down at the water.
- **Hydroponics on a space station**: "a robot gardener watering plants on a space station" was a station of bunks with nothing growing. When the sentence is about plants, half the modules are grow bays (racks of lettuces three high under magenta grow light), and watering is its own job: trays of wilting seedlings that stand up green as you hold E.
- **Cliff ledges over a glacier**: "a mountain goat leaping between cliff ledges above a glacier" walked a sandy wood. A crag sentence now builds a band of rock shelves climbing to the top, each a leap above the last, a sheer wall on one side and a twenty-metre drop to the glacier on the other; a goat leaps (Space) and scrambles up, and a fall puts it back on the last ledge it stood on.
- **Night markets**: "a lantern-lit night market in Taipei with steaming food stalls" walked an empty neon street. The street the hero starts on is now the market: rows of stalls under striped canopies strung with warm bulbs, signboards (臭豆腐, 小籠包, 珍珠奶茶...), food on the counters, steam rising from the woks and red paper lanterns strung overhead.
- **Sunflower fields** turn to the sun: every head faced away and was backlit olive; they face the sun now, deep gold round dark seed heads, and the wildflowers among them are gold too.
- **Bayous at night**: the black water no longer breaks in white surf at its banks, the night mist is dark air rather than snow, and fireflies blink yellow-green.
- **The high wire**: "a tightrope walker crossing between two skyscrapers high above the city at night" walked the street. Two towers now rise clear of every roof round them, their windows lit, a parapet, water tank and blinking red mast on each roof, a steel cable strung between them with its sag. The walker starts on the first roof with a long balancing pole; W walks the wire, the wind leans the body and A and D lean back against it, and leaning too far is a fall back to the first roof.
- **A grotto of glowing jellyfish**: "a deep sea diver discovering a cave of glowing jellyfish" swam a sunlit reef to a beacon on open sand, and one build had no jellyfish at all. The deep is dark now; the sea floor is levelled under an arch of boulders opening into a domed rock chamber, and the jellyfish (always there when the sentence goes to see them) drift in it, translucent bells lit from within in pink, cyan and violet, pulsing as they swim, some casting their light on the stone.
- **Cenotes**: "an archaeologist exploring a flooded Mayan cenote by torchlight" walked a dark English wood. A cenote is now a sinkhole in the limestone: a round pit open to the sky with sheer walls, a ledge cut into the wall spiralling down from the rim to a pool of clear turquoise water, torches burning along the ledge, vines hanging down the stone, a carved stela by the water, and jungle round the mouth (the Maya lands grow jungle). The pool is its own goal, with no lamp post standing in it.
- **Street vendors**: "a hot dog vendor serving customers on a snowy Chicago street corner" was played by a dog. A food is not a creature; a vendor is made for the game in a padded winter jacket and apron, and carries the food to the customers along the street.
- **Duels**: "a samurai duel in a bamboo forest" made the samurai the enemy and a park ranger the hero. A duel, a joust or a showdown is between two of a kind.
- **A fish market in its city**: in Tokyo (or any city) the market hall now stands in its neighbourhood instead of a forest: an asphalt street round the yard, two and three storeys of shop-houses with roll shutters, vertical kanban signboards, water tanks on the roofs and utility poles with their wires sagging between them, and towers rising out of the haze beyond.
- **Greenhouse domes**: "an astronaut tending a greenhouse garden inside a dome on Mars" was a stone dungeon corridor. A dome, a greenhouse or a biodome is now a geodesic shell of glass panes on a lattice of struts standing in the open (here on red Martian ground), an airlock facing the way you come, and inside raised beds of greens and tomatoes in spokes round hydroponic racks under magenta grow lights.
- **Rowing**: "a lighthouse keeper rowing supplies across a stormy bay at night" walked along the shore. A rower now stands at the oars of a clinker dory laden with crates and a lantern on the stem, afloat on the bay and pitching in the storm's swell; W pulls, S backs water, A and D turn her, and she grounds where the water gives out.
- **Penguins toboggan**: in Antarctica (ice to the horizon, no trees, a dark-rock shore and an icy sea) a penguin waddles, and Shift lays it on its belly to slide.
- **Golden hour**: "lavender fields of Provence at golden hour" stood under a pale noon sky with a white glare where the sun was. A sunset's sun is amber now, its captured sky is graded amber along the horizon and a deeper blue overhead (the light it casts warms with it), and the light shafts take the sun's own colour instead of washing the view white. Lavender bushes are cushions of silvery needles under their purple spikes, not smooth green domes.
- **The tower ladder**: "a firefighter rescuing a cat from a burning apartment building" put the cat on the pavement beside a pale fire. A fire with someone to rescue now burns in a brick or stone block, flames in its real windows, soot up the wall above them and a thick dark plume leaning off the roof. A fire engine stands below, light bar going and outriggers down, its three-section ladder resting its basket on the pavement. Step in and press E: the boom lifts you to the burning window where the cat waits on the sill, the cat hops into the basket, and the ladder brings you both down.
- **Herding**: "a shepherd herding sheep down a Scottish glen in the rain" stood among the sheep with nothing to do but reach a village. Herding is now its own job. The flock grazes until you come near, then shies away from you, keeping together, and you walk it on through the open gate of a pen at the end of the way. The pen is dry-stone in a glen or the dales (laid stone by stone, the coping set on edge, following the ground) and post and rail elsewhere, with a hay rack inside. Any number of sheep, cattle, goats, geese, horses and the like can be herded.
- **Skating**: a sentence about skating on a frozen pond or rink puts the hero on steel-bladed skates instead of a skateboard. The ice now bears the skater's weight, and the skate takes them across it to the far side.
- **Gondolas**: "a gondolier singing on a Venice canal at sunset" walked the quay. A gondolier is a rower who stands: the hero now stands on the stern deck of a black-lacquered gondola, eleven metres long and rising at both ends, with the steel ferro on the bow and a red-cushioned seat amidships. The long oar rests in its forcola and sweeps with the stroke. She casts off in the middle of the canal and is rowed to its far end.
- **Venice in its lagoon**: round the city the land goes under shallow water with a few mud banks showing, instead of wooded brown hills, and nothing grows out of the water.
- **Archaeological digs**: "an archaeologist brushing sand off a buried statue in the desert" was asked to pick up one "sand". The find now lies half sunk in a trench, roped off on pegs under a canvas shade, with a sieve, buckets and a trowel by it. A mound of sand lies over each part of it, and holding E brushes each mound away in a puff of dust. In the desert it is an Osiride pharaoh in weathered sandstone: a striped nemes with its paint flaking, arms crossed over the chest holding the crook and flail, and a broken base. Elsewhere it is a draped marble figure, and dinosaur bones and fossils lie as a skeleton.
- **Dutch villages**: "a girl skating across a frozen pond in a Dutch village at dusk" was one cottage on a strip in an ice sheet to the horizon. A Dutch village is now a ring of narrow two-storey brick houses facing the green gable-first. Each gable is stepped up to a pinnacle with white stone on every step and a hoist beam at its peak. The houses have tall white-framed windows lit warm at dusk, green doors under fanlights and dark glazed pantile roofs. A smock windmill turns its lattice sails beyond them. A pond in a village is a pond in the land, not a sea.
- **Polders**: "a miller grinding flour in a windmill on a sunny Dutch polder" walked a pine wood on red earth. Holland is now level green land to a flat horizon, drained by straight ditches either side of the dyke road and lined with pollard willows (bare and bristling in winter). A few broadleaves stand about, there are no boulders, and the windmill waits at the end of the road. A skater's polder has a frozen pond dug in its fields, and the skater is always on the ice, never under it.
- **Bulk goods come in sacks**: grain, flour, rice, coffee or seed to collect are sacks, and wheat and barley are sheaves, instead of glowing orbs for "grains".
- **Clay is not claymation**: "a potter throwing a clay bowl" asked for clay bowls, not a claymation art style.
- **Potteries**: "a potter throwing clay bowls on a wheel in a hillside workshop" stood an explorer in a dirt pit and asked for "clays". A potter now works in a limewashed shed on a levelled terrace beside the spawn. It has a pantile roof on rafters, kick wheels in a row with a slip bucket and sponge at each, shelves of pots drying on the back wall, a wedging table, a clay bin and boards of upturned bowls. Glazed pots stand on a bench out front and a bottle kiln smokes in the yard with its firemouth glowing. Holding E at a wheel centres the clay and opens it into a bowl while the head and flywheel turn. The potter wears their own clothes, as do bookbinders, weavers, cobblers and other craftspeople.
- **Mail planes**: "a pilot flying the mail plane over snowy mountains at dawn" made the plane itself the player and hovered it through a pine wood. A named pilot now flies the biplane from the cockpit. The round starts on a strip of rolled snow (or mown grass) laid the way the ground is kindest, with a Nissen hangar, a windsock, fuel drums and a cart of mail sacks. Three alpine villages lie out along the route, each a ring of stone-and-timber chalets with balconies and shutters round a field marked with a target. The first has a white church with a steeple. Fly low over each field and hold E to drop a sack, then fly home to the strip.
- **Attics**: "a bookbinder searching a cluttered attic for a lost page" searched a birch wood at night. An attic is now one long room under the rafters, with wide old boards, knee walls, purlins and collar ties, and brick gables. A round window throws a shaft of light with dust turning in it. Along the walls lies a century's clutter: trunks, furniture under dust sheets, stacks of books, a dressmaker's dummy, a dappled rocking horse, frames, a mirror, a birdcage, hatboxes and cobwebs. A bookbinder's bench under the window holds the press, the sewing frame, the glue pot and an oil lamp.
- **Pages are paper**: a page, letter, note, map or scroll to find is a sheet of aged paper lying curled on the ground, written in a slanting hand, printed with a folio, or inked with a coast and an X. It is no longer a generated lump.
- **Venice, filled in**: Venice keeps to its level, so palazzi no longer stand on the hills past its edge. Every edge of land on water is a brick wall under a stone coping, so no earth shows in a canal, and all of the city's ground is paved. A second row of palazzi stands behind each bank, with a campanile on the skyline. Geraniums hang in window boxes, washing is strung across the calli, and each campo has its well-head and a café under cream umbrellas. The lagoon runs to the sky with low salt marsh showing, instead of pine forest and mountains.
- **Seals live on cold shores**: "a girl rescuing a seal pup on a stormy beach" stood among palms. Seals, puffins and gannets, or a storm on a beach, now give the northern coast, grey-green dune grass and rock.
- **Clock towers**: "a clockmaker climbing inside a great clock tower to mend the gears before midnight" walked a torchlit dungeon. A clock tower is now a square stone shaft, climbed by a timber stair of four flights round its walls with turned balusters, landings in the corners and lanterns. A brass pendulum swings the length of the well past the weights on their cables. At the top is the clock room: the movement in a green iron frame drives rods out to four great dials, lit from behind by the night with their numerals reading backwards, and the bell hangs in its oak frame above. A wheel with sheared teeth waits on the wall at each landing and the last in the movement. Each one mended swings the pendulum wider and moves the hands on, and the last brings them to midnight and rings the bell. On the ground floor stand the clockmaker's bench with its tool rack and a long-case clock.
- **Tea estates**: "a tea picker on misty terraced hills in Darjeeling at dawn" walked a misty conifer meadow. A tea garden is now a lobed hill with clipped tea hedges along every contour, flat-topped at the plucking table and flushed pale green. Picker's paths are cut up through the rows, and silver oaks stand thin among them for shade. A red laterite road with its ruts winds up to the factory on the crest: two storeys of whitewashed walls, rows of small-paned windows, a green corrugated roof with a louvred ridge and a brick chimney. Beside it is the weighing shed with its beam scale and woven baskets, and mist lies in the valley. The leaves to pick are two leaves and a bud on top of a bush.
- **Circuses**: "a ringmaster opening the show under a striped circus big top" walked a pine clearing. A circus is now a big top on a fairground: red and cream canvas striped from the cupola to a scalloped valance, pennants and a lit CIRCUS marquee over the entrance, bulbs on posts down the way in, and painted wagons on sunburst wheels, one barred for the lions. Inside are king poles, a sawdust ring raked in circles inside a red curb with a gold star at its centre, six tiers of benches packed with an audience, trapeze platforms, fairy lights under the canvas and the performers' curtain under a gilt arch. When the ringmaster takes the star, the follow spot finds them, the crowd rises, confetti falls and a fanfare plays.
- **Treehouse villages**: "a girl crossing rope bridges between treehouses in a rainforest canopy" walked a lakeside meadow of oaks. The village now stands in kapok giants: a deck round each trunk a dozen metres up under a cone of palm thatch, some walled in split bamboo, with lanterns, baskets and a rope rail. Rope bridges of planks on foot ropes sag between the decks, with hand ropes and netting. A stair winds once round the first tree from the forest floor. The walk ends in the last house, walled all round. A rainforest grows kapok, canopy trees, palms and ferns again rather than oak and birch.
- **Polar stations**: "a scientist launching a weather balloon from an Antarctic research station" stood among lab benches indoors. A polar station is now out on a wind-cut ice shelf. Its modules are raised on ski legs, blue and red with lit window bands, joined by enclosed bridges. Round them stand a balloon shed with its door rolled up and helium racked outside, a lattice met mast with turning cups, a louvred screen, a radome, drums, a snowcat and skidoos. Lines of black flags on canes run between the doors. On a polar night an aurora folds across the sky. A weather balloon is now launched: gather the sonde, parachute and reel round the base, then hold E to fill the balloon from the helium line. Let go, it climbs with its payload swinging under it and the camera follows it up.
- **Tuscany looks like Tuscany**: wine country, Tuscany, the Cotswolds and rolling countryside have low round hills to the horizon in a patchwork of stubble, meadow and vines, instead of snowy alpine peaks. A Tuscan farmhouse has its dovecote tower and a vine pergola over the door.
- **Crystal Works: the shade side** (flagship): the underside of the green worldlet was the top's meadow turned near black. It is now the floor of a wood that never sees noon: leaf litter in drifts, ferns opened flat and pale toadstools standing in fairy rings. On foot, the survey lanes and grid lines fade out a few tiles away, so a meadow no longer reads as a lit board to the horizon. Overhead and from orbit they still show for planning.
- **Crystal Works: faces with things in them** (flagship): from orbit the crystal face was one even blue-green and the salt face was dotted with round white spots of one size. The meadow now has brooks winding under banks of brighter growth, grey stones breaking through the turf, and drifts of white, gold, blue and pink wildflowers. The salt pans lie along the brine channels as long ragged crusts, small ones and a few great flats. This is all painted into the faces, so it costs no extra draw calls. Add `?clean=1` to the address to put the held tool away for clean pictures.
- **The README shows the newest games**: a new collage and a table of twelve recent builds (the knight's courtyard, the rope bridge, the creek, sumo, the can alley, the big top, the clock tower, the treehouses, the polar station, the tea estate and the sawmill), new Crystal Works pictures, and the engine's places and physics brought up to date.
- **Capes are cloth**: "a knight in a red cape" wore no cape at all. A hero the sentence puts in a cape or cloak now wears one in the colour it names, a sheet of cloth pinned across the shoulders. It hangs at rest, swings with a walk, streams out behind a run, flares round a turn and settles when you stop. The wind lifts its hem, and the body underneath keeps it off the back and legs. A knight's or a king's has a gold hem; a vampire's is black with a red lining.
- **Wading**: walking into a lake, a creek or the shallows did nothing at all. The water's depth now slows the walk, from a slow wade at the knee to a push at the waist. Every stride rings the surface, every footfall throws a splash that falls back and rings it again, and the steps sound wet. Standing still in the water rings it slowly, and a hero who was in deep comes out dripping.
- **Things that break**: barrels, crates and clay pots now break when you swing at them. Staves and iron hoops, planks and curved shards fly as real bodies and lie where they fall. What was inside spills out: apples roll, coins scatter and straw bursts from a crate.
- **Castle courtyards**: "a knight smashes barrels in a castle courtyard looking for the hidden key" stood in a birch wood with a small castle far off. You now start inside the walls by the gatehouse, its portcullis down. Curtain walls have a wall-walk and a stair up to it, round towers stand at the corners and the keep rises across the cobbles with steps to its door. Banners and tower flags move in the wind. Stables, a smithy with its forge and a storehouse stand along the walls, with a well, a cart, archery butts and a quintain that spins when you strike it. Barrels and crates are everywhere, and one of them holds the key.
- **Rope bridges over gorges**: "a monk crosses a swaying rope bridge over a misty gorge to reach a cliff temple" climbed the monastery stair with no gorge and no bridge. A sheer gorge with mist lying in it now cuts across the way, and the only crossing is a rope bridge: planks on two foot ropes, hand ropes on posts with a cairn at each rim and prayer flags along a Himalayan one. The bridge is a hanging rope. It sags under its own weight and further where the walker stands, the low point travels with them across, each step bounces it and the wind swings it sideways.
- **Creeks and frogs**: "a kid splashes through a shallow creek catching frogs" stood beside a river six metres wide, chasing fish that stood on the grass. A creek is now narrow, knee deep at most, and wanders back and forth across the way. Stepping stones mark where the path crosses it, pebbles show through the clear water, reeds and cattails line the banks, and lily pads float in the slow reaches, some in flower. Frogs sit on the banks and on the pads, spotted green with gold eyes and their throats pulsing. Come at one fast and it kicks out its hind legs and hops away, often into the water; creep up on it (C), or tire it out, to catch it.
- **Felling trees**: the trees to fell were stacks of green cones. They are now grown like the forest round them, with snow on the boughs in a snowy wood and a blaze of paint on the bark. The lumberjack turns to the tree and swings the axe on a rhythm, each blow throwing chips and opening the notch. The tree falls slowly at first and faster as it goes, crashes down, bounces, throws up the snow and lies where it fell, solid. Each felled tree puts a log on a sled that follows the lumberjack on a rope, sliding and turning to the pull.
- **Sawmills**: a sawmill now stands at its goal: an open timber shed under a snow-laden shingle roof with its circular saw, the carriage on its rails, sawdust, a log deck, plank stacks and a steam engine smoking beside it. When the sled comes in the logs roll off onto the deck and the saw runs flat out.
- **Sumo**: "a sumo wrestler pushes rivals out of the ring at a tokyo tournament" was a stone plaza in a wood, with men in street clothes to fight with a sword. It is now a tournament at a shrine:
  - the clay dohyo on its square, its straw-bale ring and swept sand;
  - the roof hung over the ring on four pillars wrapped in the season colours, with a purple drape and four tassels;
  - a crowd seated on tiered mats on three sides, nobori banners in the wind and a vermilion torii at the way in.
  The rivals wait by the ring and step up one at a time. A bout is a pushing match: hold W to drive into him and F for a palm thrust, and he drives back harder each bout and works round you. Whoever's foot leaves the straw loses: he is thrown down off the ring, or you start the bout again. The hero and rivals are cast as sumo wrestlers, drawn in a yukata outside the ring.
- **A can alley at the fair**: "a kid knocks down tin cans at a fairground stall to win a giant teddy bear" picked up glowing cans in a clearing. The stall is now the game: a candy-striped booth with a lit KNOCK 'EM DOWN sign, three stands each with a pyramid of ten cans, and plush prizes on the back wall with the giant bear in the middle. At the counter F throws a ball on a real arc, and the cans are real bodies that topple and fall. Clear all three stands and the bear comes down into the kid's arms. Bunting, string lights, a hoopla stall and a Ferris wheel turning over the trees make it a fair.

### Fixed
- **"Fix 4 gear"**: gear counts as a mass noun, so a clock's wheels were never made plural; inside a clock tower the step reads "Mend 4 broken wheels".
- **A rainforest grew oaks**: "rainforest" and "jungle" were missing from the words the flora reads from the sentence, so a rainforest canopy grew a temperate wood.
- **Sports people were played by the explorer**: "wrestler", "boxer", "skater", "surfer" and other sports words were not read as people, so the hero fell back to a stand-in.- **Railway coaches had no roofs**: the line that put each coach's curved roof on had slipped inside a comment.
- **A black box over half the frame**: one NaN pixel (the lighthouse beam's shader) went through the bloom blur and came out as a hard black rectangle. The beam is clamped, and bloom now skips any pixel that is not a number.
- **"The pyramids of Giza" built no pyramid**: the goal was plural and only "pyramid" was read.
- Fog is still air: a sentence that names fog or mist and no weather is no longer rained on.
- A "paper lantern" (or a paperboy) no longer turns the whole game into papercraft.
- Badlands, deserts, canyons and other dry country are no longer rained on unless the sentence brings the weather.
- No more palms among the pines: the random cypress draw grows palms only where the place is warm.
- "Searches a snowy slope for three lost hikers" made three plain walk-to goals: a search with the place in between is now a search, each lost hiker found by reaching them under the red smoke of their flare.
- The story is told what the player is told: a beekeeper checks hives, a lumberjack fells trees, a rescuer finds the lost, a firefighter puts out fires (the story used to say "repair" for all of them); and the guide no longer sends the player to gold lights that were removed.
- The Sahara, Arabia and the Gobi grow no cactus; a goal of the sea, or rowing across a bay, lays a coast.
- A person the sentence names by what they do (a saxophonist, a violinist) is made for the game, not swapped for the generic man or dressed up as the explorer; and a character generated lying on its back is stood up rather than thrown away as a bust (the saxophonist was made three times and retired three times).
- Side-on games (the dune look) no longer show a grey void across the bottom of the screen: the orthographic camera's lower rows ran beneath the ground; a dark near ridge stands in front of the lane now, its crest following the dunes.
- A trade word is a person: "vendor" was classed as a vending machine (never rigged, the generic man played the hot dog vendor) and a "hot dog vendor" was sized as a dog; the head noun decides both.
- A cat is a cat's size: a small animal the planner made person-sized (a 1.7 m cat) is sized by its kind, unless the sentence makes it giant.
- Markdown on title cards: a ship's name came through as "\*Sea Serpent\*".
- **Whole plans thrown away**: one out-of-range number in the planner's answer (a 5 cm ant, a 30 m robot) discarded the entire spec; the spec now repairs itself.
- **Insects rigged standing on their tails**: the upright check reads where the body's mass sits.
- **Seconds of boot in every world with stone**: a texture stored in a material's `userData` was JSON-serialised, image and all, on every clone.
- Keyword rules that misfired on unusual sentences: sailing is not a sea battle, a raid is not a car race, a factory you roll through is a place, "orbit" is not an asteroid field, a snowboarder on a salt marsh keeps the marsh.

## [1.3.0] - 2026-10-22

### Added
- **A real Windows installer** (`FantasyStudio-Setup-1.3.0.exe`, about 2 MB) and a first-run setup window that installs its own Python, the engine, the model library and Ollama, every download checked against published SHA-256 checksums. Replaces the PowerShell one-liner.
- **Weather you can see**: rain that lands and splashes, snowstorms that blow, mist that lies in the hollows.
- **Places the sentence names are built**: drowned cities, jungle temples with hidden gardens, castles with towers, harbours, doorsteps for deliveries.
- **A maker per game**: its own minimap style, emblem and typefaces (41 more open-licence families, 95 in all).
- **Drawn worlds get drawn people**; sharper faces; 2K photo-scanned ground and building materials.
- **Crystal Works** (the flagship) reads as a small world from orbit, with a new build mark and grass.

### Fixed
- The scene is antialiased where it is drawn (the ambient-occlusion pass rendered the scene without multisampling), and forest level-of-detail changes no longer stipple.
- A multi-second freeze at Start in many worlds (a light budget that changed the shader count on the first frame).

## [Development log] - July 2026

### Added — Phase 60+61: 1:1 reference texturing + new game genres (2026-07-11)
- **Texture v2 (`texture_v2.py`, FS_TEX_V2 default on)** — kills the
  "half-stretched face/body" on CPU-generated heroes. The v1 flat side
  projection mapped face/chest/rump onto a thin strip of photo pixels; v2
  bakes a smart-UV atlas (numpy rasterizer, no Cycles), keeps the photo where
  the surface faced the reference camera, and pyramid-inpaints the smear
  zones (~20% of the surface on bear/cat). Verified by front-render A/B:
  streak bands gone; flanks stay 1:1 with the reference. Companion fix:
  skin v2's geodesic graph is now WELDED BY POSITION so atlas UV-seam vertex
  splits can't fragment it (the harness caught a cat morph regression from
  exactly that — fixed, all gates pass).
- **Battle royale (`eliminate` objective)** — "battle royale / last one
  standing / eliminate all rivals" spawns hostile rivals of the player's own
  kind plus a SHRINKING STORM ZONE (translucent wall + ground ring, closes
  over 150 s, 1 HP/s outside). Win = all rivals down. Verified live in
  browser: 3 rivals, quest "Last one standing — eliminate 3 rivals 0/3",
  zero errors.
- **Sports (`score` objective)** — "soccer / score N goals" spawns an arcade
  ball (gravity, bounce, rolling drag, world-bounds), walk into it to kick
  (Shift = power), goalposts at the level goal, GOAL! burst + counter, win at
  N. Verified live in browser: "Score 2 goals — 0/2", ball physics running
  clean during play.
- Both genres wired end-to-end: spec Literal, LLM grammar + keyword fallback
  (works with Ollama down), runtime, quest log/HUD. Style/view snapshot
  re-baselined for the intended runtime change; morph gate untouched.
- **Godot multiplayer starting point** — every Godot export now ships
  MULTIPLAYER_GUIDE.md: the 5-step Godot 4 high-level networking path
  (ENetMultiplayerPeer, MultiplayerSpawner/Synchronizer, per-peer authority,
  server-authoritative mission RPCs) mapped to this project's player.gd/
  mission.gd structure. Honest scope: web builds stay single-player; Godot
  is the multiplayer route.

### Added — Phase 57+58: orientation telemetry + gated retopo keystone (2026-07-11)
- **Phase 57 (orientation)**: auto-fix was REJECTED BY EVIDENCE — two
  independent geometric leg-gap detectors false-positived on known-good rigs
  (one flipped a correct polar bear twice; caught by visual render checks,
  file restored + re-verified). Ships as detection-only telemetry
  (`verify_glb_orientation`, FS_ORIENT_VERIFY, off by default) + a visual QA
  tool (`scripts/_render_pose_check.py`). Orientation stays guaranteed where
  it is provable: the bake-time 24-view silhouette gate vs the reference +
  feet-down/head-up priors + rig-cache mtime invalidation.
- **Phase 58 (retopo keystone, FS_RETOPO=1 opt-in)**: `app/game_export/
  retopo.py` — voxel remesh (manifold/watertight/shard-fusing, density-guarded)
  + hygiene pass + largest-island filter + best-effort QuadriFlow + UV/material
  transfer, inserted before rigging in both anim bakes; failure restores the
  original mesh. HONEST FINDINGS: Blender 5.1's QuadriFlow rejects the
  voxel-remeshed TRELLIS heroes ("needs manifold/consistent normals") even at
  0 non-manifold verts / 1 island / consistent normals — probed exhaustively
  (symmetry off, triangulated, mesh-doctor); a cube passes in the same
  session. Voxel-only keystone measured MIXED on the harness: bear 0.702→0.668
  (better), cat 0.613→0.749 (worse), fox 0.320→1.725 (fur is hundreds of
  legitimate alpha-strip shells — island filter + voxel destroy them).
  Therefore OPT-IN ONLY; library keeps the Phase 54 rigs. Upgrade path:
  standalone instant-meshes (BSD-3) or newer Blender + per-pattern gating —
  GPU-day. Bridge ops learned: quadriflow needs a long-timeout call (420 s);
  never read_factory_settings through the bridge (kills the addon socket).

### Added — Phase 53+54: quality harness + quadruped skin v2 (morphing fix, part 1) (2026-07-11)
- **Quality harness** (`scripts/quality_harness.py`): the regression gate for all
  character/scene quality work. `morph` mode measures p95 EDGE STRETCH on the
  animated library rigs via headless Blender — wrong-bone skinning weights
  stretch edges between limbs, so this is the "morphing" defect as a number.
  `styles` mode hashes fixed-seed exports per style/view preset to catch drift.
  Baselines live in `renders/quality_baseline/` (gitignored); `--compare`
  fails on any regression, so every quality change is proven, not eyeballed.
- **Quadruped skin v2** (`app/game_export/skin_v2.py`, flag `FS_SKIN_V2`,
  default on, per-step auto-fallback to the untouched Euclidean path):
  1. *Same-side/same-end constraints* — a left-leg bone can never claim a
     clearly-right-side vertex (ported from the proven biped mocap skin).
  2. *Geodesic surface distance* for leg bones — pure numpy+heapq multi-source
     Dijkstra over the mesh edge graph (bridge Python has no scipy). Surface
     distance makes the inner thigh "far" from the other leg even though it is
     physically near — the root cause of cross-limb weight bleed.
  3. *Laplacian weight smoothing* + max-4-influence clamp.
- **Measured (harness, p95 edge stretch, lower=better):**
  polar_bear 0.934 → 0.702 (−25%) · cat 0.737 → 0.613 (−17%) ·
  fox 0.698 → 0.320 (−54%) · man 0.481 (untouched biped path, unchanged).
  Visual A/B mid-run confirms: legs read as legs instead of sheared sheets.
- Re-baked cat/fox/polar_bear rigs promoted to the library; every future
  quadruped bake gets v2 automatically. Remaining stretch is the thin
  triangle-soup leg geometry itself — that is the QuadriFlow retopo keystone's
  job (next phase).

### Fixed — Phase 53: rig cache invalidates when its static mesh is re-baked (2026-07-08)
- **The bug (why the bear STILL looked upside-down after Phase 52)**: the game
  player uses the RIGGED `<kind>_anim.glb`, not the static library mesh.
  `ensure_playable` returned the cached `_anim.glb` whenever it merely EXISTED,
  with no freshness check — so after Phase 52 re-baked the static polar bear
  feet-down, the game kept loading the older `polar_bear_anim.glb` that had been
  rigged from the belly-up mesh. Fix corrected the source, cache served the
  stale derivative.
- **Fix (scalable, all rigged assets)**: `ensure_playable` now serves the cached
  rig ONLY if its mtime is ≥ the static mesh it was rigged from; otherwise it
  re-rigs. Any future static re-bake (orientation, texture, mesh re-roll) now
  auto-invalidates the derived animation — no more stale rigs shipping silently.
- Regenerated `polar_bear_anim.glb` from the fixed static → verified feet-down,
  standing (12-bone quad rig, idle/attack/walk/run). `bake.py` compiles clean.
- NOTE: existing GAME BUILDS bundle a COPY of the rig in their dist/, so a game
  built before this fix must be REBUILT to pick up the corrected bear.

### Fixed — Phase 52: quadruped feet-down orientation prior (2026-07-08)
- **The bug**: the generated polar bear shipped BELLY-UP in-game (legs in the
  air) at silhouette IoU 0.34. Root cause: the 24-view silhouette orientation
  gate had geometric up/down priors for BIPEDS (head-up) and VEHICLES
  (wheels-down), but NONE for quadrupeds — and the 2D silhouette centre-of-mass
  tiebreak can't tell a chunky animal's back from its belly (both outlines look
  nearly identical), so a belly-up pick sailed through.
- **Fix (scalable, all quadrupeds)**: added a `quad_feet_down` geometric prior
  to `_orient_hero_by_reference`, mirroring the biped one. After the silhouette
  pick + azimuth-normalize, it measures the LEG-GAP (belly clearance between the
  front/back leg pairs along the body axis, and the left/right leg split across
  it) in the bottom vs top Z-slabs. If the leg-gap is at the TOP, the animal is
  belly-up → roll 180° about Y (the body long axis), preserving the heading the
  silhouette already chose. Reference-independent; fixes bear, dog, horse,
  tiger, etc. — not a per-asset override. Wired in `bake.py` for
  `pattern == "quadruped"`.
- Verified: re-baked the polar bear (raw mesh cached) → renders standing
  feet-down, head forward. `composer.py` + `bake.py` compile clean.
- KNOWN (GPU-day, not this fix): the fur texture is still single-view baked, so
  off-camera faces show brown/tan patches — the real fix is multi-view texturing
  (needs a GPU). Tracked separately.

### Fixed — Phase 51: hero casting never crosses species (2026-07-08)
- **The bug**: "a polar bear that must defeat 3 knights to reach the sacred
  igloo" spent ~30-60 min attempting to generate the bear on CPU, the attempt
  failed, and the casting ladder silently fell back to `library.resolve("man")`
  — a human who, in a `defeat` mission, spawns holding a sword. The player got
  a man-with-a-sword instead of a polar bear, and nothing was saved to the
  library. Root cause: the failure fallback degraded the hero to a completely
  different SPECIES.
- **Fix 1 — honest same-species stand-in**: new `library.nearest(kind, pattern)`
  returns the closest asset of the SAME category, so an un-buildable quadruped
  degrades to a quadruped (polar bear → wolf), a vehicle to a vehicle, an
  aquatic to a whale — NEVER a man. Both blind `resolve("man")` fallbacks in
  the player-casting ladder now route through it, with a loud, self-healing
  note: "Couldn't build 'polar bear' yet — needs a GPU; cast 'wolf' as a
  stand-in; re-run once your GPU is in to get the real one."
- **Design intent preserved**: the generate-then-place path stays PRIMARY and
  is always attempted — CPU generation works (~25-30 min once, then cached; the
  cat and fox were both born this way). The `nearest()` stand-in fires ONLY on
  a genuine generation failure, so a hero is never a man-with-a-sword, but the
  normal flow is still "not in library → generate → place." (An earlier draft
  of this fix wrongly gated generation behind a GPU; reverted.)
- Verified: `nearest()` maps polar bear/grizzly/tiger → wolf, ferrari → car,
  dolphin → whale, cat → cat; TripoSR confirmed available in the backend venv;
  both edited files compile clean.
- **Fix 3 — a bridge hiccup no longer discards a generated mesh**: root-cause
  of THIS report was not generation at all — the SDXL+TripoSR mesh generated
  fine (cached), but the final "optimize to game budget" step (which needs the
  Blender bridge) failed because the bridge was down/deadlocked, so the whole
  build fell back to a stand-in. `ensure_asset` now catches an optimize failure
  and registers the RAW generated mesh as a raw library entry, so the CORRECT
  species plays immediately and `resolve()` auto-optimizes it (orientation +
  texture projection + decimation) the moment the bridge is healthy again.

### Docs — Phase 50: README rewrite, front-and-center game engine (2026-07-08)
- **Rewrote `README.md` to lead with what Fantasy Studio IS today**: a
  local-first, no-code desktop app that turns one sentence into a playable 3D
  game OR a cinematic video. Games are now front-and-center (previously the
  README was video-first and barely mentioned the game side).
- **New "game engine" section** covers the full loop that shipped in Phases
  42–49: prompt → playable game, real-time Inspector (hover to identify,
  click-to-place with Point/Line tools), honored rules + the Truth Table,
  user-picked style presets, 2D/3D view presets, walk-in destinations, level
  projects, and the Community Marketplace share link. Added a "Share it"
  section (marketplace / zip / Godot 4 export with parity).
- **Removed every stale reference**: all "Mid-May 2026 launch" banners/FAQ
  answers replaced with an honest "public early access, active development"
  status; the old `python scripts/export_game.py` CLI framing and the
  "single-subject V1 only" positioning are gone.
- **Kept the strong positioning**: local / deterministic / you-own-it /
  render-not-diffusion, the comparison table (now with a games row), honest
  GPU-day constraints, acknowledgments, and BSL 1.1 license.
- Also fixed the "Mid-May 2026" note in this changelog's own preamble.

### Fixed — Phase 49: WebGL resilience, full-viewport canvas, mobile HUD (2026-07-08)
- **"Error creating WebGL context" (constrained Chrome)**: the game asked for
  a WebGL context with no fallback, so Chrome refused when its global context
  limit was hit (many tabs) or hardware acceleration was off. Now it tries
  three configs (high-perf → default → low-power, all with
  `failIfMajorPerformanceCaveat:false` so software rendering is allowed); if
  all fail it shows a helpful message ("close some tabs or enable hardware
  acceleration") with a Retry button instead of a dead end. Verified by
  forcing getContext to return null: the recovery UI + Retry appear.
- **Firefox/desktop black gap**: the canvas is now pinned to fill the
  viewport (`width/height:100%`, `setSize(...,false)` so resizes don't
  overwrite it) plus a post-layout re-fit. Verified: canvas matches
  innerWidth/innerHeight exactly.
- **Mobile HUD overlap**: a `max-width:640px` breakpoint truncates the title
  to one line and moves the objective/hearts to the bottom, so the long
  title no longer collides with them. Verified at 375px: title one line,
  zero overlap.

### Fixed — Shared games: "click a level, nothing loads" (2026-07-08)
- **Root cause**: the worker served a directory URL (the hub `/g/:id`, or a
  level `/g/:id/levels/lvl_N/dist`) WITHOUT a trailing slash as a plain 200.
  With no trailing slash the browser resolves the hub's relative card links
  one path level too high (`levels/lvl_1/dist/` → `/g/levels/lvl_1/dist/`),
  which 404s — the published game's level cards led nowhere.
- **Fix**: the worker now 301-redirects any extension-less directory URL to
  add the trailing slash (standard web-server behavior), so relative links
  always resolve against the canonical directory. Applies to game hubs,
  nested level dirs, and character pages. Verified: `/g/:id` → 301 →
  `/g/:id/` (200 hub), level dirs and `/c/:id` redirect too, all files and
  the API unaffected. **Fixes already-published games server-side — no
  re-publish needed.** The game files themselves were always byte-perfect
  (confirmed identical to local); this was purely a navigation bug.

### Fixed — Texture warm-fill: the gray "unwrapped" patches are gone (2026-07-08)
- Root cause audited in a neutral-light viewer: side-projection baking
  leaves off-axis texels (haunches, back, chest) as desaturated gray smears —
  the "texture doesn't wrap the character" look. New
  `scripts/warmfill_texture.py` recolors those texels toward the asset's own
  fur palette (hue+sat transfer, luminance kept; whites/darks protected;
  rigs and animations untouched — only the embedded texture bytes change).
- Applied to the demo trio (cat, wolf, dog + animated variants; originals
  in `assets/library/_pre_warmfill/`). Verified in-viewer (haunches read as
  soft fur, not gray plastic) and in-game (wolves close-up with intact
  detailed faces). True multi-view texture baking remains the GPU-day
  upgrade; this closes most of the visual gap on CPU.

### Fixed — Character faces + forest depth + style/view edit protection (2026-07-08)
- **No more half-cut-off faces**: generated character meshes are open shells,
  and single-sided rendering showed holes through heads/ears at grazing
  angles. Player, NPC and placed-creature materials now render DoubleSide —
  the CPU-tier fix until GPU-day watertight meshes.
- **Forests stopped being plastic**: scatter props get per-instance color
  variation (±8% tone, seeded) — every tree reads as an individual. (The
  flat look was the low-poly asset tier by design, not a lighting bug;
  textured photoreal props are a GPU-day upgrade.)
- **Style + view are sacred during edits**: the base game's style/view carry
  forward through every LLM edit; only explicit words ("make it horror",
  "make it top-down") may change them. Verified: an edit rebuild preserved
  style=default view=3d while adding health packs and keeping placed cats.

### Added — Phase 48: Quality uplevel — living placements, structure flavors, sky life (2026-07-08)
- **Placed creatures are ALIVE**: placements resolve to the already-baked
  animated variant when one exists and play their idle clip — a cat placed
  at the shelter breathes instead of freezing in bind pose. Never triggers
  a bake; uses only what's cached. `__game.placed()` reports `alive`.
- **Goal structures have flavor**: "reach the castle" builds a stone keep
  with four cone-capped corner towers and a parapet; "reach the lighthouse"
  adds a striped light column with a lamp visible for miles. Everything
  else keeps the warm cottage. All walk-in, all verified.
- **Sky life**: day-family skies get 7 drifting soft clouds and a wheeling
  bird flock (canvas sprites, near-zero cost, seeded per world). Horror
  skies stay dead quiet, as they should.

### Added — Phase 47: The goal is a PLACE — walk-in buildings + creative-prompt readiness (2026-07-08)
- **Walk-in goal structures**: when a reach objective names a structure
  ("reach the cat shelter", "the cabin", "the lighthouse" — 20 nouns), a
  real building stands at the goal instead of the abstract beacon: open
  doorway facing the approach path, warm windows, a lit hearth inside, a
  glowing welcome mat, wall colliders with the doorway open — you win by
  STEPPING INSIDE. Verified: outside the wall = no win, through the door =
  win.
- **The keyword fallback speaks every verb**: an Ollama hiccup used to
  degrade rich prompts to an empty stroll (the cat-with-9-lives prompt lost
  ALL its objectives). The fallback now parses collect/defeat/survive/reach
  + hostile mentions ("avoid the hostile wolves") deterministically — every
  prompt yields a playable mission on both extraction paths.
- **"9 lives" → 9 HP**: numbers the user writes are game facts.
- **Generic collectibles never stall**: "food"/"supplies"/"treasures" render
  as glowing pickups instantly with a note pointing at the specific-noun
  path ("fish", "bones") — no more accidental 35-minute generation.
- Friendlier note when the AI imagines a creature that isn't in the library.
- Verified end-to-end on the cat demo prompt: cat cast, 9 hearts, 6 food
  pickups, hostile wolf, GOLD win inside the shelter.

### 🚀 THE COMMUNITY IS LIVE (2026-07-08)
- The first Fantasy Studio hub is deployed at
  `fantasy-studio-share.fantasy-labai.workers.dev` and baked in as the
  app's DEFAULT community — every install browses it with zero setup
  (`FS_COMMUNITY_HUB` env overrides for private hubs).
- **First publishes, verified from the public internet**: the Winterfang
  game (108 files, plays in a plain browser at /g/3d3b5801/) and the wolf
  character (installable into any library). Feed, playback and per-level
  URLs all confirmed live.
- Fixes shaken out by the real deployment: directory-style URLs now fall
  back to index.html in the worker (level pages 404'd); per-file upload
  retries with backoff (large GLBs hit transient TLS resets).

### Added — Phase 46: Community Marketplace + share worker v2 + privacy policy + Godot parity (2026-07-08)
- **Community Marketplace** (replaces the template marketplace page): browse
  the community feed, ▶ play shared games in-app, install shared characters
  straight into your library (they become castable kinds), and publish your
  own games/characters behind an explicit consent checkbox. Includes a
  6-step in-app setup wizard for the one-time Cloudflare wiring.
- **Share worker v2** (infra/share-worker): community feed (feed/index.json,
  capped 500), character publishing + serving (/c/:id/), unpublish
  (DELETE /api/items/:id), CORS. Games and characters share one
  create→upload→publish flow.
- **Backend share bridge** (app/api/share.py): the publish token lives
  server-side only (renders/share_config.json, local); endpoints for
  status/config/feed/publish game/publish character/install character.
  Config saving verifies the worker actually answers before persisting.
- **PRIVACY.md**: the local-first promise (no telemetry, local AI), exactly
  what Publish uploads, CC-BY-4.0 sharing terms, content rules, removal
  path, third-party attribution requirements.
- **Godot export parity (Phase 46)**: placed items spawn as primitive props
  with colliders (fence/campfire/building/sign/book/chest/rock/beacon);
  rules are HONORED (safe zones hold hostiles at the glow's edge,
  blocks_enemies pushes NPCs out, hurt zones drain 1 HP/s); books/signs are
  readable with E; top-down/side orthographic views; styles map to
  environment color grading (horror adds fog). STEAM_GUIDE updated with the
  parity list and honest approximation notes. Verified structurally on a
  spec with fences+rules+side view.

### Added — Phase 45: 2D view presets — top-down + side-scroller (2026-07-08)
- **View chips** next to the style chips: 🧊 3D · 🗺️ Top-down 2D ·
  🎞️ Side-scroller. User-selected like styles, never LLM-guessed; edits can
  switch deterministically ("make it top-down").
- **Top-down** = orthographic overhead camera (the 2D-Zelda feel), wheel
  zooms the map, world-aligned WASD. Pairs beautifully with 👾 Pixel style.
- **Side-scroller** = orthographic side camera locked to one lane: A/D run,
  Space jumps, terrain becomes the platforming. Gameplay honestly projected
  to the lane — goal, collectibles, health packs land on it and creatures
  drift onto it, so every objective stays reachable. Verified: ran +3.6m on
  the lane (z locked at 0), jumped +1.9m, fox-runs-to-cabin frame reads as
  a real platformer.
- Fog pushed out by the ortho camera standoff in 2D views (the whole world
  used to sit inside the fog band). Inspect/picking/free-fly all work in
  both views. Same world, three games.

### Added — Phase 44: Style presets, the Line tool, rule chips + the Truth Table (2026-07-08)
- **Style presets (user-selected, never LLM-guessed)**: 🎬 Photoreal ·
  🖍️ Cartoon (cel bands + ink outlines) · 🌸 Anime (soft cel + bloom) ·
  🕯️ Horror (midtone crush + grain + closing fog) · 👾 Pixel (chunky
  low-res + posterize) · 📐 Low-poly (flat shading). Picked as chips BEFORE
  building; one GLOBAL post/render pack applies coherently to the whole
  game — hero, props, terrain — unlike per-asset stylers. Edits can also
  switch styles deterministically ("make it horror"). Verified visually:
  cartoon (outlined fox + fence) and horror (crushed dark + grain).
- **📏 Line tool**: Inspect gains Point/Line modes. Two clicks define a run;
  "place a fence here" tiles 2m segments A→B with correct heading — a new
  procedural fence prop ships (posts + rails; wall/railing/hedge/barrier
  alias to it). Purpose clauses parse ("a fence TO BLOCK THE DOGS" = fence).
  Verified: 6 segments along a 12m line, blocks_enemies auto-on.
- **Rule chips**: click a placed item in Inspect → toggle 🔥 safe zone ·
  🚧 blocks enemies · ⚡ hurts on touch. Every chip is an HONORED runtime
  behavior (fence line held a hunting dog out — 2.76m minimum approach —
  and it correctly flanked the open ends; cursed rock drained 1 HP/s).
  Toggles are fully deterministic (no LLM), re-export in seconds.
- **📜 The Truth Table**: one panel listing every rule the game actually
  enforces — hero stats, mission steps, hostile behavior ranges, placed-item
  rules, rewards — derived from the resolved spec, so nothing listed is
  decorative. The "auditable game" vision, rendered.

### Added + Fixed — Props tell the truth, Inspect free-fly, biped birds (2026-07-08)
- **Placed props are real game rules**: campfires (and beacons) are SAFE
  ZONES — hostiles fear the light: they will not enter the glow, and back
  off to its edge while you stand inside. A sign that says "stay near the
  fire" is now mechanically TRUE. Verified: fast hostile held 9m from the
  fire for 9s, zero damage. (First brick of the rules engine — richer
  honored-rule vocabularies ride the grammar roadmap.)
- **Inspect free-fly camera**: while Inspecting, WASD/arrows pan the EDITOR
  CAMERA across the world (hero stays put, slightly wider framing) — scout
  any hill, click, place. No more walking the hero around to reach spots.
  Verified: camera panned 40m, player moved 0.00m, distant pick landed.
- **Penguins have two legs**: the body-type classifier had cached
  penguin=quadruped, so its SDXL reference was drawn "standing on all four
  legs" — that's where the extra legs came from. Flightless upright birds
  (penguin/ostrich/emu/kiwi/dodo) now hard-classify as bipeds; stale cache
  purged. Regenerating the penguin asset itself is one ~35-min CPU pass
  (or minutes on GPU day).

### Fixed — Demo-feedback round: combat feel, inspect freeze, hero cast, placement trust (2026-07-08)
- **Combat feel**: melee reach 2.3→3.2m, swing arc widened, and AIM ASSIST —
  the swing snaps toward the marked target. A red diamond MARKER floats over
  the nearest hostile in reach, so you always know who the hit lands on.
  Verified headless: off-angle attack at 2.9m kills in one press.
- **Inspect = soft freeze**: while Inspecting, enemies stop, damage stops and
  the run/survive clocks hold (shifted on exit, same math as pause) — you
  can't die mid-edit. Camera, player and rendering stay live. Verified:
  adjacent hostile frozen 2.5s, zero damage.
- **Subject is the hero**: "a wolf roaming the mountains" once cast a FOX
  with a wandering wolf NPC. If the extracted player noun never appears in
  the prompt, the first prompt noun that resolves in the library takes over
  (its duplicate non-hostile entity is dropped) — with a visible note.
- **Placement trust**: placed items never stack (a new item landing on an
  earlier one is nudged ~2m aside — the sign-inside-the-campfire report);
  "place a X here" without a clicked spot is now caught in the studio with
  a helpful message instead of letting the LLM guess coordinates; Inspect
  mode survives rebuilds (only stale picks clear).

### Fixed — Explicit words beat the AI's pick for sky/weather edits (2026-07-08)
- "make it a starry night" once came back as `sky="space"` (airless glare +
  the grade's dark-palette lift = washed-out daylight, not night). Two-layer
  class fix: (a) sky normalization handles multiword values ("starry night",
  "night sky", "moonlit") and falls back to token scanning; (b) in the edit
  path, when the change TEXT literally names a sky or weather (night, dusk,
  snow, rain, …), that deterministically overrides whatever the LLM chose —
  with a visible note ("your words beat the AI's pick"). Verified by
  replaying the exact failing edit: sky=night, 4 health packs.

### Fixed — Inspect-mode ergonomics + prompt-chip scrunch (2026-07-07)
- **Screen jumped upward in Inspect mode**: every arrow press refocused the
  game iframe, and plain `focus()` scrolls the page to the element. All
  programmatic focus now uses `preventScroll` — the studio never jumps.
- **Camera drag restored while Inspecting**: dragging orbits the camera like
  normal play; a STILL click (moves < 6px between down and up) is what picks.
  You can look around freely and still select exactly what you mean.
  (Applies to games built/opened after this change — opening a level tile
  or applying any edit re-exports with the new runtime.)
- **Prompt idea chips scrunched**: truncated multi-column pills (full text
  on hover) instead of ten full-width rows — the level tiles and player sit
  a scroll higher.

### Added — Phase 43: Level tiles + scene tiles — the Inspector methodology everywhere (2026-07-07)
- **Level tiles (game)**: the levels dropdown is now the hub's level-select
  cards, live in the studio. Click a tile → that level re-exports in seconds
  and opens in the player — play it, Inspect it, edit it. A **Save to level N**
  button writes the edited game back into the SAME tile (one evolving level,
  not accumulating copies). New endpoints:
  `POST /api/game/projects/{pid}/levels/{i}/open`, `PUT .../levels/{i}`.
- **Scene tiles (video)**: 🎬 scenes panel with per-scene ▶ Watch (in-app
  player — scenes were already served under /outputs), ✎ **Change** ("make it
  a snowy night" → Ollama rewrites the scene prompt, the full pipeline
  re-renders it, the mp4 swaps in place with live status on the tile), and
  ✕ remove. `POST /api/video/projects/{pid}/scenes/{i}/edit`. A failed
  re-render never touches the original scene.
- **Video export buttons fixed** (same WebView2 bug class as the game side):
  "Watch film" plays in an in-app player, "Show mp4 in folder" opens
  Explorer at the file (`POST /api/video/projects/{pid}/reveal`).

### Added — Phase 42: Inspector mode — visually build the game in real time (2026-07-07)
- **Picking bridge**: toggle 🎯 Inspect over the running game — hover
  identifies anything under the cursor (wolf · hostile · speed 3), click
  selects a spot or thing. The game raycasts and reports world coordinates
  to the studio via postMessage; standalone exports keep the bridge inert.
- **Click-to-place**: with a selection active, "place a book here that says
  'follow the river'" is DETERMINISTIC — no LLM round-trip, the item lands
  at the exact clicked coordinates in seconds. Longer edits still go through
  the LLM patcher, which now receives the selection as context ("here"/"this"
  mean the clicked spot) with a coordinate safety net.
- **placed_items in the spec**: procedural props render instantly (book,
  sign, chest, building, rock, beacon, campfire + aliases like house/torch/
  scroll); any other noun resolves through the same casting ladder as
  entities — placed items are always user-invited, so unknown nouns may
  generate (once, then cached).
- **Interact verb**: placed items with text are READABLE — proximity prompt
  ("E — read the sign"), press E, a panel shows the hint/lore. Books with
  hints, trail signs, notes: games can now teach and tell stories.
- Verified end-to-end: headless probes (5 props placed, E-panel text exact,
  picks report coords + identity tags) AND the full studio loop (build →
  Inspect → click ground → "place a sign here that says…" → sign at the
  clicked spot with readable text, 16 checks passed).

### Fixed — Export buttons did nothing in the desktop app (2026-07-07)
- **Root cause**: both post-export actions were plain `<a>` links. The
  desktop shell (WebView2) ignores `target="_blank"` (no new-window handler)
  and has no browser download UI, so "Play it" and "Download zip" silently
  no-oped. Same bug class as the old open-in-tab fullscreen link.
- **▶ Play it** now plays the exported game (hub + level select + all
  levels) right inside the studio in an embedded player, with Fullscreen
  and Close — better than a new tab anyway. Verified end-to-end: export →
  play → hub renders → level 1 launches with a live canvas.
- **⬇ Show zip in folder** replaces the download link: a new
  `POST /api/game/projects/{id}/reveal` opens Explorer with the exported
  zip selected (path-guarded to the projects dir). That's the
  desktop-native version of "download" — the file is already on disk.

### Fixed + Added — White-screen recovery, health packs, difficulty edits (2026-07-07)
- **White-screen root cause**: NOT a build bug — WebView2 caps live WebGL
  contexts, and after many game loads the new canvas silently gets none
  (HTML UI keeps working, canvas shows the white page). The exact "broken"
  build rendered perfectly when re-verified. Two-layer fix: games detect
  `webglcontextlost` and self-reload with an honest message; the studio
  iframe is keyed per game so old contexts release.
- **Health packs**: `world.health_packs` — heart pickups on the ground
  restore 1 HP (politely don't consume at full health). "add health packs"
  works in prompts AND edits.
- **Difficulty edits**: the edit bar understands "make it harder/easier" —
  hostile speed/count/hp and player HP adjust through the existing schema.

### Fixed — Texture polish push: white-wash + stretch on NPC bodies (2026-07-07)
- **Root cause 1 — wrong interpreter**: the batch re-bakes ran under system
  Python (no PIL), so subject-bbox detection silently fell back to
  "whole image" and mapped background margins onto bodies. All library kinds
  re-baked under the venv interpreter (correct bbox).
- **Root cause 2 — silhouette bleed**: up/back-facing surfaces sample pixels
  at the photo's silhouette edge where the white studio background bleeds in
  (the washed wolf spine). New `_fill_reference_background`: background
  pixels are replaced by their nearest subject color (iterative masked
  dilation), so UV overreach samples fur, never white. Cached per-ref as
  `*_fill.png`; graceful skip when PIL is absent.
- Stale `_anim` rigs dropped for re-baked kinds — they re-rig from the
  improved bodies (with foot ground-plant) on next use.

### Added — Motion session: foot ground-plant + airborne body language (2026-07-07)
- **Foot ground-plant (#119)**: every mocap bake now evaluates the finished
  clip and keys the ROOT height so feet neither sink below ground nor hover —
  penetration always corrected, float pulled down gently (capped so run
  flight-phases survive). Root-only correction: bone curves untouched, so it
  cannot introduce limb bugs by construction (the three historical retarget
  bugs live in bone space and stay fixed). Knight + fox re-baked;
  render-verified across the walk cycle: clean stride, separate legs, feet
  planted with contact shadows. Known polish left: faint elbow smear on
  armor (skin falloff — GPU-day item).
- **Airborne body language**: walking characters tilt back on a jump's rise
  and lean into the fall — the cheap half of jump articulation until a jump
  clip joins the CMU catalog.

### Added — Godot-for-Steam enrichment + style coherence + game shell (2026-07-07)
- **Godot export is a real GAME now**: the emitted Godot 4.3 project carries
  the full mission system (collect/defeat/reach/survive with quest log +
  progress), hostile AI with player health and win/lose/retry, spawned
  collectibles and goal beacon, survive waves, jump, the narrative intro
  overlay, and the Made-with credit. Every export includes **STEAM_GUIDE.md**
  — the honest step-by-step from "open in Godot" through export templates,
  Steamworks ($100 app fee), GodotSteam, and SteamPipe upload. (Structurally
  verified; full `godot --headless --import` validation runs wherever a Godot
  binary exists — none on this machine.)
- **Art-direction coherence (style system v1)**: a whole-frame color grade
  pulls every element toward the sky palette's mood + scatter props get
  albedo-nudged toward the same tint at load — photoreal heroes and low-poly
  props finally share one look. Consistency is the cheapest "looks expensive"
  trick in games.
- **Game shell**: Esc pause menu — Resume, Sound ON/OFF, Restart. Pausing
  freezes movement, NPCs, the run clock AND survive timers (play-verified:
  4.5m moved → frozen at 0.00 during pause → clean resume).

### Fixed + Added — Pickup lag spike, rival gaits, SURVIVE verb (2026-07-07)
- **Pickup lag spike KILLED (Reddit report)**: every collectible carried its
  own PointLight, and removing a light recompiles every shader in the scene —
  a ~1s freeze per pickup on iGPUs. Replaced with a shared additive glow
  sprite: visually identical, free to remove.
- **Race rivals animate**: rivals resolved the static mesh ("{kind}_anim" was
  never a registry key) — the gliding fox. Rivals now cast through
  ensure_playable, same as every other NPC.
- **Collect labels generate their own mesh**: "collect 6 fireflies" produces
  firefly meshes even when no matching entity was cast — the label is a noun
  like any other. Ambient nouns (snow, rain, fog, stars…) never generate.
- **Grammar verb 2 — SURVIVE**: "survive 90 seconds against the wolf waves" →
  live countdown in the quest log, escalating waves every 20s from a DORMANT
  pre-built hostile pool (no mid-game loading hitches — same philosophy as
  the glow-sprite fix), "Wave N!" pops. Play-verified headlessly: timer
  counts, waves wake on schedule (pool 7→5 at t=20s), step advances on
  survival. Needs at least one hostile; drops honestly otherwise.

### Added — Narrative layer, adaptive performance, Made-with stamp (2026-07-07)
- **Narrative layer**: the LLM now writes a 1-2 line quest intro (START
  screen, set like game flavor text) and a victory line (win screen) for
  every game — content, not code, so it can't break a build. "Collect 6
  fireflies" becomes "The fireflies have scattered across the frozen wood…"
- **Adaptive performance governor**: sustained sub-28fps sheds cost tiers
  automatically — resolution first, then bloom, then frozen shadow updates —
  instead of letting the game lag. Never oscillates back mid-run.
- **"⚡ MADE WITH FANTASY STUDIO" stamp**: on the START screen and as a
  persistent corner badge — it travels with every exported zip, so every
  shared game advertises the product.
- **Strategy locked in the blueprint** (vs Rosebud AI + Summer Engine):
  breadth via verified grammar expansion, never free codegen; depth via the
  Godot off-ramp; distribution before depth; sandboxed-DSL behaviors parked.

### Added — R-B medals + R-ITER "Edit this game" (2026-07-06)
- **Medals**: 🥇/🥈/🥉 on the win screen, judged against a par time computed
  from the actual level geometry (spawn → collect points → goal distance at
  cruise speed) — the same fair formula for every game class.
- **R-ITER — conversational game editing** (the Summer Engine answer): every
  built game gets an "Edit this game…" bar. A follow-up prompt patches the
  existing GameSpec via the local LLM and re-exports — SAME seed, so it's the
  same world with your change applied; cached assets make the rebuild itself
  take seconds. Verified end-to-end: "make it night time with snow falling"
  on a fox meadow → sky=night, weather=snow, identical seed/world, in 120 s
  total (~90 s of that is CPU LLM inference — GPU day makes the loop ~10 s).
  Specs persist to disk (spec_full.json) so games stay editable across
  restarts.

### Added — R-A juice pack + marketplace architecture (2026-07-06)
- **Juice**: gold particle burst + floating "+1 label · n/count" on every
  pickup, red burst on kills, decaying screen shake when the player takes
  damage. Verified headlessly: full pearl run → win screen showed
  "time 0:34 — new personal best!", zero console errors.
- **Marketplace architecture** documented in the blueprint: (1) `.fsbundle`
  export/import (no server — assets/games/videos as manifest-carrying zips),
  (2) hosted community registry API (browse/search/feed; app stays fully
  offline-capable), (3) presence/payments only after demand is proven. The
  orientation gate + heading facts + license manifest make downloaded assets
  drop-in — that's the moat. Parity rule recorded: every game-feel feature
  ships a video twin.

### Added — Game-feel pass 1: sound + timers + the success blueprint (2026-07-06)
- **Every game has SOUND**: WebAudio-synthesized (zero asset files, zero
  network) — pickup chime, attack whoosh, kill thud, hurt sting, race
  countdown beeps + GO, win fanfare, lose fall. Activated by the START click
  so browser autoplay policy is satisfied by design.
- **Every win answers "how well?"**: run timer on the win screen, personal
  best remembered per game (localStorage), "new personal best!" callouts,
  your best time shown on the START screen, and a Play-again button.
- **Success blueprint**: `backend/docs/game_success_blueprint.md` maps what
  perennial best-sellers do (legible loop, juice, progression, ownership,
  session shape) to a concrete runtime-template roadmap (R-A juice pack →
  R-B score/medals → R-C ownership → R-D marketplace readiness).
- **Library-wide orientation trust**: dog, monkey, penguin, samurai re-baked
  through the orientation gate (render-verified upright + textured); the cat
  was a pre-pipeline Sketchfab asset with no reference to verify against —
  retired and regenerated from scratch through the modern pipeline.

### Fixed — Reliability triple: wolf autopsy findings (2026-07-06)
- **Blender bridge self-heal**: the headless Blender behind the bridge dies
  sometimes (flaky iGPU driver); every asset bake after that failed silently —
  the wolf took 40 CPU-minutes to generate and then vanished because the bake
  couldn't reach Blender. Bakes now detect a dead bridge, relaunch the headless
  instance, and retry; animated-rig bakes fall back to the static mesh rather
  than dropping the character. Wolf re-baked and registered (library = 14).
- **Zombie job self-heal**: jobs left "rendering" by a crash/restart sat in the
  pipeline monitor forever (the ghost "horse galloping across a sunny meadow"
  was a demo-film job orphaned YESTERDAY — nothing was actually rendering).
  On startup, any in-flight-marked job is now honestly failed with a reason.
- **Collectibles are the real thing**: the dragon game generated a "fire flame"
  mesh for 30 minutes and then spawned generic orbs anyway. Collect objectives
  now carry the generated asset into the game — flames look like flames,
  pearls like pearls (emissive-lifted so they read at night); orbs are only
  the fallback when no mesh exists.

### Added — Breadth pass: procedural motion, alien worlds, rewards (2026-07-06)
- **Wings flap and whales undulate — no rig needed**: fly/swim heroes deform in
  the vertex shader (wing flap grows toward the wingtips; a traveling nose→tail
  body wave for swimmers), keyed off geometry so it works for ANY generated
  creature. Amplitude follows speed — gentle at idle, full when moving, extra
  on climb/dive. Verified in-browser: dragon flies mid-flap over the peaks,
  whale swims with a live tail wave, zero shader errors. (The full bone-based
  motion library #116/#117 still lands later for ground gaits — this makes
  every flyer/swimmer alive TODAY.)
- **Six new world classes**: mars (butterscotch haze, rust rock fields, no
  grass), moon/space (airless black sky, hard sun, gray craters), castle
  (stone yard, braziers), ruins, cave, jungle — each with terrain amplitude,
  scatter recipe, and sky palette. Extractor maps "on mars" → mars sky + rust
  ground automatically; new sky moods `mars`/`space`/`dusk`.
- **Rewards**: "the winner gets a banana" → the win screen says so. New
  `reward` field extracted from any prompt.
- **Prop sanity**: monkeys/penguins/bottles/crates get real-world default
  sizes; unknown static props default small instead of person-sized.
- **Sample prompts refreshed** to show the breadth: dragons over mountains,
  whale pearl dives, mars duels with rewards, knight-vs-knight races, a
  penguin on the moon — plus the proven classics.

### Fixed — Spawn-embedded-in-terrain (the REAL "doesn't move" root cause) (2026-07-06)
- **Whale/dragon couldn't move because they spawned INSIDE the terrain**: spawn
  height assumed flat ground, so on mountain (16 m amplitude) or seabed worlds
  the physics capsule started embedded and the character controller blocked
  every move — keys turned the body, camera orbited, position froze. Spawn,
  teleport, and fall-respawn are now terrain-aware (`spawnHeight(x,z)`): flyers
  start airborne (+6 m), swimmers start mid-water clear of the seabed.
  Play-verified headlessly on 16 m mountain terrain (dragon: 24 m straight in
  4 s) and 6 m seabed (whale: 18 m cruise + 3.2 m C-dive).
- **Race rivals are the player's own kind** — foxes race foxes, whales race
  whales; a "race" verb never conjures phantom cars again. Rival speed scales
  to the player's for foot races.
- **Every noun generates, not just the player**: entities and props missing
  from the library now go through the same image→3D pipeline as the hero
  (created once, cached forever, honest progress notes). Extractor-verified on
  wild prompts: "cat fighting a monkey on mars" → cat (library) + monkey
  (generates); "monkey hitting bottles in a castle" → monkey + bottle both
  generate. Generic humans (npc/guy/guard/villager) alias to the man rig.

### Changed — Control feel + camera polish, self-tested headlessly (2026-07-06)
- **"Inverted controls" root-caused and fixed**: heroes spawned facing the
  camera (modelYaw 0), so the first input whipped them 180° and the whole
  first turn read backwards; heroes now spawn facing away. Turn damping was
  also linear on angles — crossing the ±π seam turned 270° the wrong way —
  now angle-aware (always the short way). Verified with the new headless QA
  hook (`window.__game.state`): straight-line W, short-way turns, C-dive.
- **Pro camera**: mouse-wheel zoom (0.45×–2.6×) and auto-recenter — the camera
  swings back behind the player while moving so you can see into turns, and
  yields for 3 s after a manual drag-look.
- **Dragon auto-liftoff**: a flyer moving along the ground catches air instead
  of dragging its belly across terrain.
- **Pickup radius scales with hero size** (an 8 m whale no longer needs to hit
  a 1.4 m bullseye to collect a pearl).
- **Per-asset heading facts**: `assets/library_heading.json` (data, not
  heuristics) feeds `player.yaw_offset_deg` for meshes whose nose sign differs.
- **Git LFS**: `backend/assets/library/*.glb` tracked via LFS going forward —
  also the path for community-shared assets.

### Changed — Heavy audit: bake-time orientation + pre-game UX (2026-07-06)
- **Orientation is now VERIFIED at bake time, never guessed at runtime**: every
  generated asset runs the 24-orientation silhouette gate (render each candidate,
  score IoU against the SDXL reference image, bake the winner; upright-biped /
  wheels-down constraints per pattern). All runtime orientation heuristics were
  removed from the game runtime — they stacked and false-positived (the
  vertical-mesh guard rolled the *correctly upright* dragon on input). The only
  runtime transform left is the render-verified nose-forward alignment for
  drive/swim. Dragon, whale, knight re-baked through the gate and render-verified
  upright from fixed axes. See `backend/docs/audit_2026-07-06_orientation_gameplay.md`.
- **Universal START overlay**: every game now opens with its title, objectives,
  and mode-specific controls plus a START button; the world idles as a live
  backdrop and nothing moves until Start. Race countdowns (3-2-1-GO) begin after
  Start — rivals and player throttle both hold for GO.
- **Whale actually swims**: max-dim-normalized heroes now pivot at their center
  (was tail), and aquatic speeds raised to 6 m/s cruise / 14 m/s burst.

### Added — Phase 37: real-city maps + world detail pack (2026-07-05)
- **REAL CITIES in games**: prompts naming a city (New York, London, Tokyo, Paris,
  Chicago, San Francisco) now build the actual district from OpenStreetMap — the
  same OSM fetch/parse the video pipeline has used since Phase 19.5, now shared.
  Real building footprints extrude into a single merged mesh (per-building tint,
  box colliders); real streets are painted as asphalt into the ground texture.
  World grows to 360 m to hold a real district; buildings never block the mission
  path, spawn, or goal. Attribution: © OpenStreetMap contributors (ODbL).
- **World detail pack (all prompts)**: 1024px painted ground (soft tonal blotches,
  bare-dirt patches, fine speckle) with a worn trail drawn along the level path;
  tree SPECIES variants (oak / pine / birch + bush understory) built procedurally
  and mixed per setting recipe — shared with the video dressing pass; undergrowth
  tufts stay plant-green on brown forest floors.
- **Vehicles drive nose-first**: long-axis auto-alignment for drive-mode players
  and rival vehicle NPCs (generated car GLBs lie along X; runtime forward is +Z) —
  fixes the "car hovers sideways" bug. Suspension feel: pitch under accel/brake,
  roll into turns. (Wheel spin needs separable wheel meshes — queued for GPU day.)

### Added — Phase 38: Story Director — one prompt → a FILM (2026-07-05)
- **Story Film tier** in Scene Studio: Ollama plans a 3-act beat sheet
  (`story_director.py` — same subject wording in every scene for actor-cache
  continuity; deterministic fallback plan when Ollama is down), each scene
  renders through the SAME slot pipeline as single renders (strictly
  sequential — iGPU-safe), scenes land in a **Video Project** as they finish
  (partial progress survives; re-order/extend in the UI), and the finished
  film auto-exports via the project's ffmpeg concat.
- API: `POST /api/story` (render), `POST /api/story/plan` (beat-sheet preview,
  no rendering), `GET /api/story/jobs/{id}`. Progress rides the render_jobs
  table (`__story__` rows) → pipeline bar, Gallery, Insights.

### Fixed — game polish round (2026-07-05, same commit)
- **Night scenes: the hero is always readable** — camera-parented moonlit
  fill (lights whatever you look at, any orbit angle) + "moonlit hero" grade
  (the player's own texture doubles as a faint emissive map, so dark-furred /
  dark-armored characters don't vanish). Verified on the snowy-night fox.
- **Environment reflections everywhere**: an irradiance map baked from the
  same procedural sky (PMREM) — car paint finally reads as paint (the
  blotchiness was flat lighting as much as the texture; full texture regen
  still queued for GPU day).
- **Race rules are visible**: glowing orange gates every ~6 waypoints along
  the route, a checkered finish banner at the goal, and drive-mode HUD
  instructions ("W throttle · S brake/reverse · A/D steer · Shift boost —
  follow the orange gates to the checkered finish"). All derived from the
  level path — works for any race in any world.

### Fixed/Added — Phase 37.1: street-pinned racing + facades + blade grass (2026-07-05)
- **Nose direction verified by rendering** (not eyeballed): the alignment sign
  was flipped once from an ambiguous follow-cam screenshot; now the car/truck
  GLBs were Blender-rendered from known axes — car nose is +X (−90° align),
  truck already lies nose-+Z (no rotation). Comment in the runtime warns
  against re-flipping without renders.
- **Races run on REAL streets**: Dijkstra route through the OSM road graph
  (longest chain from the district center, resampled to ~10 m waypoints); the
  whole district shifts so the route starts at the player spawn. Rivals line
  up on a starting grid beside the player facing down the street and follow
  the route (verified: all 5 rivals at 0.0 m from the street polyline through
  the full race). Goal + collectibles pin to the route; OSM cities are dead flat.
- **Procedural building facades on every building**: extrusions split into
  walls/roofs; walls get a metre-scaled window-grid texture with a matching
  emissive map (a fraction of windows glow) — no assets, works for any city.
- **Grass is blades, not rectangles**: tapered to a tip, bowed, random lean,
  dark-rooted vertical shading; skips building interiors.
- **Vehicle paint**: glossier material response (roughness 0.38 / metalness
  0.28) masks most of the CPU-era texture blotchiness; true fix is the GPU
  texture-tier regeneration on day 1.

### Added — Phase 26/26.5: playable game export (2026-07-02)
- **New output backend**: `backend/app/game_export/` turns a prompt or PRD into a
  playable, self-contained three.js web game (offline; vendored three.js r170 MIT +
  Rapier 0.14 Apache-2.0). CLI: `python scripts/export_game.py --prompt "..."`.
- Ollama GameSpec extractor (shared LLM client with the video slot extractor) with
  keyword + default fallbacks; every export runs a static verify gate (structure,
  libs, JS syntax, GLB skins/animation clips).
- CPU-Blender animation-set bake: idle/walk/run CMU mocap retargeted IN-PLACE onto
  named glTF animations (reuses the Tier A+B auto-rig + voxel-proxy skinning).
- NPC entities (wander/follow AI), collectible objectives with HUD + win screen,
  physics character controller, boundary walls, third-person camera.
- SHARED world-dressing: procedural tree/rock/lamp prop library scattered in games
  AND in Blender video scenes (background ring; night scenes get firefly motes).
- Asset library manifest (`assets/library.json`) + GLB decimation for game-budget
  NPC assets (494k → 40k tris).
- Docs: `backend/docs/game_engine_plan.md` (Godot adapter next; Unreal opt-in later).

### Added — Phase 34: Game Projects (2026-07-03)
- **Build a whole game, not just levels**: 'Add to my game' collects finished
  builds into a named project; **Export game** emits ONE self-contained build —
  hub menu (level select), per-level next-level progression on win, back-to-menu
  link — playable in-app instantly and downloadable as a zip for itch.io/static
  hosting. Levels re-export from their RESOLVED specs (exact, no LLM re-roll).
- Player casting accuracy: prompts star the RIGHT character — species-correct
  rig+animations bake on first use (quadruped trot gait / biped mocap set).

### Added — Phase 30: Studio game mode + desktop app (2026-07-02)
- **Game/Video mode chooser** in the Studio: game mode = prompt → Ollama GameSpec →
  built + verified + **embedded playable** in the app (~30-60s, no GPU needed).
- Backend: `POST /api/game/export` (background job), `GET /api/game/jobs/{id}`,
  `GET /api/game/health`, `/games` static mount serving built games.
- **Tauri 2 desktop shell** (`desktop/`, Aurora pattern): native Fantasy Studio
  window, `launch.ps1` single-terminal dev launcher (backend + vite + window).
  Installer bundling (PyInstaller sidecar) on the roadmap.
- Also: Phase 28 Godot 4 export adapter (headless-validated) and Phase 27
  on-demand asset generation glue (GPU-gated, first live run when GPU returns).

### Planned for V1.0.0 launch (Mid-May 2026)
- Public source release under BSL 1.1
- Marketing website live at [fantasylab.ai](https://fantasylab.ai)
- Patreon launch with premium recipe / asset tier
- Discord community open
- Curated launch gallery (50+ hero renders)
- Onboarding video series

---

## [1.4.6] - 2026-04-30

### Fixed
- **Runtime usage stats no longer drift into tracked `library.json`.** Pre-V1.4.6, every render bumped `use_count` and `last_rendered_ts` on the live `library.json`, producing a meaningless per-render git diff and leaking personal usage stats into the public repo
- New `backend/app/services/library_stats.py` module owns the gitignored `backend/app/data/library_stats.json` per-user counters file. Atomic writes (tmp + replace), thread-safe bumps, idempotent merge-back-onto-entries on read
- `library_curator.promote_asset` now routes use_count bumps to `library_stats.bump_use_count` instead of mutating the library file. New-entry creation initializes stats at 1 in the stats file rather than baking it into library.json
- `library_curator._load_library` and `app/api/library.py::_load_all_entries` overlay stats onto returned entries automatically — readers (browse pagination, match scoring, asset_agent diversity rotation) keep working with no surface changes
- One-shot migration script `backend/scripts/migrate_stats.py` extracts existing counters out of library.json into stats.json. Idempotent. Backs up library.json before mutating

### Changed
- `backend/app/data/asset_library.json` is now gitignored. It's an auto-grown ledger of every fetched asset (`asset_logger.log_asset`) — runtime ledger by design, not curated content. New users get a fresh empty file on first fetch; Brandon's local copy stays useful
- `backend/.gitignore` extended for `library_stats.json`, `library_stats.json.bak_*`, `asset_library.json`, `asset_library.json.bak_*`

### Migration notes
- Run `python backend/scripts/migrate_stats.py` once on existing installs to split historical counters out of library.json. The script writes a `library.json.bak_v146_premigration_<ts>` backup automatically
- Re-running is a no-op once the migration completes (no runtime fields left to strip)

---

## [1.4.3] - 2026-04

### Fixed
- Cast panel viewport sizing — content no longer cut off on standard 13"–14" laptop displays
- Surfaced `.blend` source file export alongside MP4 in the render output panel (previously buried in the file system)

---

## [1.4.2] - 2026-04

### Added
- Curated prompt suggestions surfacing verified-working scenes in the prompt entry empty state
- Scene complexity guardrail — gentle handoff for prompts the V1 single-subject pipeline can't render well, with explicit "this works in V2" messaging
- Empty-state showcase carousel of pre-rendered hero clips so first-touch visitors see what good output looks like before committing to a render

---

## [1.4.1.1] - 2026-04

### Fixed
- **Critical**: duplicate hero asset overlay in vehicle renders. Some `.blend` files (notably `bmw_01.blend`) ship two complete LOD copies under sibling `Sketchfab_model` parents. V1.3.5 transactional dedup correctly merged the parent EMPTYs but the matrix-restore preserved the loser sub-tree's world transforms, leaving identical mesh twins at full authored scale alongside the LAYOUT-scaled keeper. Result was a dual-car render
- Added `[LOD_CLEANUP]` pass post-`[FORCED_HERO_TAG]` that signature-indexes the `is_forced_hero` set `(vert_count, face_count, rounded_world_dims_xyz)` and `hide_render`s any untagged `is_hero` mesh with an exact signature match. Originals preserved (not deleted) for debugging
- Generated `vehicle_lod_audit.json` flagging 13 vehicles in suspicious size band as candidates for the same failure mode

---

## [1.4.1] - 2026-04

### Changed
- Asset scale floor lowered from 0.3m → 0.2m at the HERO_VERIFY gate (`bbox_sane` check). 20cm heroes (small bird, mouse, gem) are legitimate
- `_hero_scale_normalize` inner band: `target * 0.35` → `target * 0.20`. Vehicles in character-scale environments (20–35% band) now render at authored size instead of being force-rescaled up
- `_hero_scale_normalize` outer floor: 0.05m → 0.02m
- `[FORCE_FIX]` trust band: `0.1m..50m` → `0.02m..50m`; TINY trigger likewise
- HERO_VERIFY abort message updated to read `expected 0.2-50m`

### Added
- Library refresh pass — regenerated 14 missing thumbnails, audited 314 entries for empty tags / placeholder subjects (zero found)
- `library_refresh_report.json` and `library_triage_report.json` in `app/data/` documenting state at refresh time
- Triage queue surfaces 14 broken-path entries, 2 unsupported-format HDRIs, 1 heavy-blend timeout for human review

---

## [1.4.0] - 2026-04

### Added
- Frontend "Change cast" library browser with category filters
- Cast panel manual override across hero / environment / prop slots
- ZIP archive ingestion in `tools/downloads_ingestor.py` — Sketchfab and Poly Haven downloads land as `.zip`; the watcher now extracts to `assets/_ingest_staging/`, locates the primary 3D file, delegates to the existing single-file ingest, and quarantines the archive to `_ingest_completed/` or `_ingest_failed/`
- Backfill banner at watcher startup processes pending downloads before steady-state polling
- Nested-archive failure cases surface in `_ingest_failed/` with sibling `.error.txt` traces

### Fixed
- Watcher loop crash on Windows: `glob("*.zip")` and `glob("*.ZIP")` returned the same files (case-insensitive FS), causing the second iteration to crash on `src.stat()` after the first moved the file. Deduped the glob result via `dict.fromkeys` and added a defensive `src.exists()` check pre-stability-probe

---

## [1.3.7] - 2026-04

### Changed
- Library matcher confidence threshold lowered 0.5 → 0.30 (V1.3.6 was over-defensive; legitimate matches were being filtered)
- Subject normalization: 45-entry alias map (plurals → singular, `car` → `vehicle`, `animal` → `character`) plus stopword filter (`a`, `an`, `the`, `of`, …) so `"an elephant"` and `"elephants"` and `"elephant"` all hit the same bucket
- Scoring rubric tightened: 1.0 exact subject (post-normalization) / 0.85 exact tag / 0.40–0.75 partial subject substring / 0.30–0.60 partial tag substring
- Exact-subject short-circuit: top match with score ≥ 0.99 restricts the diversity rotation to exact-only candidates so an *elephant* prompt never falls through to *rhinoceros*
- `[MATCHER]` log line on every pick: `picked=… (score=…, exact_subject) runner_up=… (score=…)` for debug traceability
- BMW orientation overrides updated `[90, 0, 0]` → `[180, 0, 0]` for both `lib_registry_bmw_01` and `lib_bmw_bmw_bmw_m_motorsport_gt_racing` (full flip on X)

### Fixed
- Prompt `"a horse in the desert"` and `"a horse"` now produce identical matches (article stripping)

---

## [1.3.6] - 2026-04

### Added
- Hidden hero-cluster primitive cleanup: post-`[FORCED_HERO_TAG]` sweep of `is_hero=True && !is_forced_hero` MESH objects, hiding low-poly + sphere-like rig-control "orbs" (the `Object_35` chrome sphere in `horse.glb`)
- Per-asset orientation override: `import_rotation_xyz` field in `library.json` applied at import time, with `[ASSET_ORIENT_OVERRIDE]` log
- Two BMW entries flagged with the override
- Library matcher confidence threshold of 0.5 introduced (later lowered in V1.3.7)
- Auto-pick env min-score gate: prompts like *"horse in the mountain"* no longer collapse onto whatever env scores 8 from shape bonus alone

### Fixed
- ENV_PRESET running on top of forced-environment imports caused dual styling (e.g. desert preset color cast over a placed mountain asset). ENV_PRESET now skipped when `forced_environment_id` is set

---

## [1.3.5] - 2026-03

### Fixed
- BLEND_DEDUP triple-write per child invalidated Object refs → StructRNA crash → builder fallback to placeholder scene. Replaced with a 5-phase transactional flow (gather → reparent → settle → restore-matrix → validate → delete) with abort-on-validation-failure
- Vehicle orientation gate: rotate -90°X only when Z is the longest axis. Skip for asset_type `vehicle`. Stops low-and-wide cars getting flipped on import
- Multi-hit raycast for terrain placement: prefers top-facing surface normals (z > 0.1) so heroes don't land on the side of a dune
- Library reclassification: `lib_desert_desert_landscape` shape_class `flat_map` → `3d_terrain`
- HERO_VERIFY gained two structural checks: `oriented_correctly` (hard-fails when bbox.max_axis is wrong for the asset type), `grounded` (warn-only)

---

## [1.3.4] - 2026-03

### Added
- `[FORCED_HERO_TAG]` pre-pass: walks descendants of every `is_hero_root` and stamps `is_forced_hero=True` on mesh descendants within 10m of origin. Replaces fragile per-importer tagging
- `_format_hero_verify_abort` formatter in `app/blender_runner.py` parses `[HERO_VERIFY] ABORT:` and surfaces a structured user-facing error to the API instead of leaking DeprecationWarnings

### Fixed
- CAMERA_DIRECTOR_FINAL static placement was being overridden by tracking keyframes. Now `animation_data_clear()` runs before the director writes, then tracking/orbit re-bakes anchored to the director origin

---

## [1.3.3] - 2026-03

### Added
- HERO_VERIFY render gate: 5 structural checks (`has_hero_tag`, `bbox_sane`, `in_frustum`, `fill_ok`, `not_primitive`) before any frame is rendered
- Closed-loop fill solver in camera director: `distance = hero_h / (2 * target_fill * tan(fov_v/2))`. Subject-fill is now a target, not a guess

---

## [1.3.2] - 2026-03

### Added
- `app/services/camera_director.py` as the single source of truth for hero camera placement
- `_apply_director_to_camera` writer-attempt guard: any post-director write is logged and rejected if it deviates beyond a 0.1m tolerance

---

## [1.3.1] - 2026-03

### Fixed
- Vehicle hero shrink: `_enforce_scale` now skips the shrink path when `_looks_like_vehicle` returns True. Stops BMWs from being scaled from 4.8m to 1.7m when their library `category` happens to be `character/medium`

---

## [1.3.0] - 2026-03

### Added
- Template System v2: 15 named recipes + 16 base/env/comp/lighting/anim/ambient/post layers + weighted dispatcher + executor. Recipes are pure JSON; the executor walks them. Renderer-agnostic by design (Unreal / Godot future possible)
- `app/services/variant_pool.py`: subject-filtered diversity picker that returns None on empty filter (instead of silently picking a wrong-subject random asset)
- Curated injector and prop fetcher gated on `forced_hero_id` so manual cast picks aren't second-guessed

---

## [1.2.0] - 2026-02

### Added
- V1.2 asset healer: `app/services/asset_healer.py` runs once on ingest, computes `orientation_fix_rotation_euler`, `ground_offset_z`, `shape_class`, `provisional_ready`, persists to `library.json`. Originals never modified
- 232 library assets healed and registered in `library.json` at this version

---

## [1.1.0] - 2026-01

### Added
- Recipe-based pipeline foundation
- Asset registry with library matching against subject + tags
- Cycles + Eevee tier selection at render time
- Pipeline trace logging (`[PIPELINE] +N.NNNs STAGE_NAME` markers)
- HDRI library + procedural sky fallback

---

## [1.0.0] - TBD (Mid-May 2026)

- Initial public release under BSL 1.1
- 316-asset curated launch library
- 15 recipes + composable layer system
- Four render tiers (Quick Preview / Polished / High Quality / Final Cinematic)
- Local LLM director (Gemma 3 12B via Ollama) with deterministic fallback
- MP4 + `.blend` + GIF + PNG sequence + `credits.txt` output package
- Frontend cast panel + scene controls + refine panel
- Public docs at github.com/bgrut/fantasy-studio
- Marketing site at fantasylab.ai

[Unreleased]: https://github.com/bgrut/fantasy-studio/compare/v1.4.6...HEAD
[1.4.6]: https://github.com/bgrut/fantasy-studio/releases/tag/v1.4.6
[1.4.3]: https://github.com/bgrut/fantasy-studio/releases/tag/v1.4.3
[1.4.2]: https://github.com/bgrut/fantasy-studio/releases/tag/v1.4.2
[1.4.1.1]: https://github.com/bgrut/fantasy-studio/releases/tag/v1.4.1.1
[1.4.1]: https://github.com/bgrut/fantasy-studio/releases/tag/v1.4.1
[1.4.0]: https://github.com/bgrut/fantasy-studio/releases/tag/v1.4.0
[1.3.7]: https://github.com/bgrut/fantasy-studio/releases/tag/v1.3.7
[1.3.6]: https://github.com/bgrut/fantasy-studio/releases/tag/v1.3.6
[1.3.5]: https://github.com/bgrut/fantasy-studio/releases/tag/v1.3.5
[1.3.4]: https://github.com/bgrut/fantasy-studio/releases/tag/v1.3.4
[1.3.3]: https://github.com/bgrut/fantasy-studio/releases/tag/v1.3.3
[1.3.2]: https://github.com/bgrut/fantasy-studio/releases/tag/v1.3.2
[1.3.1]: https://github.com/bgrut/fantasy-studio/releases/tag/v1.3.1
[1.3.0]: https://github.com/bgrut/fantasy-studio/releases/tag/v1.3.0
[1.2.0]: https://github.com/bgrut/fantasy-studio/releases/tag/v1.2.0
[1.1.0]: https://github.com/bgrut/fantasy-studio/releases/tag/v1.1.0
