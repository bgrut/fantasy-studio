<div align="center">

<img src=".github/assets/logo.png" alt="Fantasy Studio" width="160"/>

# Fantasy Studio

### The AI game engine that runs on your own computer.

**Type a sentence. Play the game it describes, in about a minute. Then keep shaping it by pointing at the world.**

<a href="https://github.com/bgrut/fantasy-studio/releases/latest"><img src="https://img.shields.io/badge/Download%20for%20Windows-FantasyStudio--Setup.exe-8b5cf6?style=for-the-badge&logo=windows&logoColor=white" alt="Download Fantasy Studio for Windows"/></a>

*Windows 10/11 · Run the installer, open Fantasy Studio, pick **Game mode** · No graphics card needed · Nothing to install first*

<sub>Every download is checked against published SHA-256 checksums · installs for your user only, no admin prompt · [Is it safe?](#is-it-safe) · Developers: [install from source](#install-from-source)</sub>

<br/>

[![License: BSL 1.1](https://img.shields.io/badge/License-BSL%201.1-blue.svg)](LICENSE)
[![Latest release](https://img.shields.io/github/v/release/bgrut/fantasy-studio?label=release)](https://github.com/bgrut/fantasy-studio/releases/latest)
[![TikTok](https://img.shields.io/badge/TikTok-%40Fantasylab.ai-000000?logo=tiktok&logoColor=white)](https://www.tiktok.com/@fantasylab.ai)
[![YouTube](https://img.shields.io/badge/YouTube-%40Fantasy__lab__ai-FF0000?logo=youtube&logoColor=white)](https://youtube.com/@Fantasy_lab_ai)
[![GitHub stars](https://img.shields.io/github/stars/bgrut/fantasy-studio?style=social)](https://github.com/bgrut/fantasy-studio)

[Play now](#play-one-now-in-your-browser) · [What it makes](#what-it-makes-real-builds-unedited) · [Crystal Works](#crystal-works-the-flagship) · [The engine](#whats-inside-the-engine) · [Get started](#get-started) · [Install guide](INSTALL.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md)

</div>

---

<div align="center">
<img src=".github/assets/games/v29/hero-collage.jpg" alt="Six of the newest games made by Fantasy Studio from one sentence each" width="900"/>

<sub>The newest (December): a castle stormed to free the king · a samurai's duel in a snowy temple court · a robbery along the roofs of a moving train · a crewed buggy on the Moon · a mine cart through an abandoned gold mine · a courier on a motorbike in a rainy neon city. In-game captures of real builds.</sub>

<br/>

<img src=".github/assets/games/v25/hero-collage.jpg" alt="Six recent games made by Fantasy Studio from one sentence each" width="900"/>

<sub>From the autumn: a blacksmith at the anvil in a mountain smithy · a camel caravan crossing the dunes at sunset · a Taipei night-market alley · kids on the line for a soapbox race down a village hill · wildflowers and crystal in Crystal Works' meadow · Crystal Works at dusk under its nebula. In-game captures of real builds.</sub>

<br/>

<img src=".github/assets/games/v17/hero-collage.jpg" alt="Six games made by Fantasy Studio from one sentence each" width="900"/>

<sub>Six more: a knight in a red cape in a castle courtyard · a ringmaster under the big top · a monk at a rope bridge over a misty gorge · a sumo tournament at a Tokyo shrine · a weather balloon launch from an Antarctic station · a tea picker on Darjeeling's hills.</sub>

<br/>

<img src=".github/assets/games/classics/classics-collage.jpg" alt="Twelve more games made by Fantasy Studio, one sentence each" width="900"/>

<sub>Twelve more: neon Tokyo street racing · a samurai's shrine under cherry blossom · a gladiator in the Colosseum · the pyramids of Giza at sunrise · a Himalayan monastery · a frontier town at high noon · a kawaii candy land · a smoking volcano · a glowing crystal cave · Venice's canals by gondola · a Scottish lighthouse in a storm · a medieval joust. [See them all with their sentences.](#more-games)</sub>
</div>

---

## What is Fantasy Studio?

Fantasy Studio is a desktop app that turns a plain sentence into a **playable 3D game**: the world the sentence names, the hero it is about, the things to do in it, the weather and the hour, built and running locally in about a minute. No code, no cloud, no account, no per-game fee.

*"a tiny ant explores a giant kitchen to carry a sugar cube home"* builds a kitchen seen from the floor, with table legs like towers and a tipped sugar bowl. *"a surfer rides huge waves off a hawaiian beach at sunset"* rolls swells in that break white in the shallows and carry your board to the sand. *"a train driver takes a steam train through snowy mountain passes"* puts you on the footplate of a locomotive on its line. Every game is its own: its own maker's typefaces, minimap and title card, so a thousand games do not look like one.

A local AI (Gemma 3 via Ollama) reads the sentence and plans the game; the engine builds what it plans, and when a character the library has never had is needed, local image-to-3D (SDXL → Microsoft TRELLIS.2) makes it once, rigs it, and keeps it for every game after. Nothing you make leaves your machine unless you publish it.

The same studio still renders **cinematic video** in Blender (see [Video mode](#video-mode)), but the game engine is the heart of it now.

---

## Measured, not claimed

Thirty fixed sentences, each built twice and driven in a browser by script: **30 of 30 built, in a median of 27 seconds; the same sentence and seed gave the same game byte for byte, 30 of 30; 86 of 87 things the sentences named were in the game; 25 of 25 missions the script can play could be finished.** What it missed is listed next to what it got right: [the sentence benchmark](docs/BENCHMARK.md).

## Play one now, in your browser

Seven games, each built from one sentence and published from the studio as it built them. Nothing to install: a desktop browser, 20 to 55 MB to load, keyboard and mouse.

[**Desert Tank Assault**](https://fantasy-studio-share.fantasy-labai.workers.dev/g/ce99760b/levels/lvl_1/dist/) (a tank destroys three enemy tanks) · [**Canyon Fury**](https://fantasy-studio-share.fantasy-labai.workers.dev/g/e5dc5bce/levels/lvl_1/dist/) (a gunship against three helicopters) · [**Deep Hunter**](https://fantasy-studio-share.fantasy-labai.workers.dev/g/2e5db1ca/levels/lvl_1/dist/) (a submarine hunts three submarines) · [**Clay Pumpkin Harvest**](https://fantasy-studio-share.fantasy-labai.workers.dev/g/c6a7dd61/levels/lvl_1/dist/) (a clay farmer on a tractor) · [**Pixel Pumpkin Harvest**](https://fantasy-studio-share.fantasy-labai.workers.dev/g/03fc896f/levels/lvl_1/dist/) (a pixel-art farm) · [**Knight's Night**](https://fantasy-studio-share.fantasy-labai.workers.dev/g/ea77bdad/levels/lvl_1/dist/) (a pixel-art castle stormed at night) · [**Autumn Orchard**](https://fantasy-studio-share.fantasy-labai.workers.dev/g/fddd0666/levels/lvl_1/dist/) (an 8-bit fox in an orchard)

## What it makes (real builds, unedited)

Every picture below is an unedited in-game capture of a build made from the sentence under it, on one machine, with the HUD hidden.

### Newest builds

The last week of December: places built for their sentence and games that read differently from each other. A rooftop over a lit city; an iceberg with a sheer side of blue ice, and pack ice in floes; a castle and drawbridge for a duel with a fire dragon; a haunting played as the ghost, indoors; riders on dragons and a winged horse; a tomb under the desert; and eight ways a game can lay out its own HUD.

<div align="center">

| | |
|---|---|
| <img src=".github/assets/games/v31/rooftop-night.jpg" width="430"/><br/><sub>*"a superhero stops three robbers on a city rooftop at night"*<br/>A place built for the sentence: one flat roof with its parapet, stair head, water tank and vents, the street forty-six metres below and the city's lit towers on every side. Nobody leaves by the edge.</sub> | <img src=".github/assets/games/v31/rooftop-sunset.jpg" width="430"/><br/><sub>*"a cat burglar chases a pigeon across the roof of a skyscraper at sunset"*<br/>The same roof in a low sun. A script played this one to a win.</sub> |
| <img src=".github/assets/games/v31/iceberg-side.jpg" width="430"/><br/><sub>*"a penguin slides down an iceberg collecting six fish"*<br/>The iceberg has a high end, a low end and a sheer side of banded blue ice into deep water; other bergs stand in the sea. The penguin is built in code.</sub> | <img src=".github/assets/games/v31/pack-ice.jpg" width="430"/><br/><sub>*"a polar bear hunts three seals on the ice floes"*<br/>Pack ice is many floes with leads of open water between them. A seal that slips into a lead swims; the bear wades across.</sub> |
| <img src=".github/assets/games/v31/fire-dragon.jpg" width="430"/><br/><sub>*"a cel shaded wizard duels a fire dragon on a castle bridge"*<br/>A fight on a castle's bridge gets the castle, its moat and its drawbridge, and the word before a dragon colours it: fire, ice, black, gold.</sub> | <img src=".github/assets/games/v31/castle-bridge.jpg" width="430"/><br/><sub>*"a knight holds the castle drawbridge against four orcs"*<br/>The same place in the realistic look, the orcs at the bridge's end.</sub> |
| <img src=".github/assets/games/v31/ghost-mansion.jpg" width="430"/><br/><sub>*"a ghost haunts a victorian mansion scaring four guests at midnight"*<br/>You are the ghost, translucent, inside the house. The step reads "Scare off 4 guests", and they run.</sub> | <img src=".github/assets/games/v31/dragon-flight.jpg" width="430"/><br/><sub>*"a wizard rides a dragon over a volcano"*<br/>A rider sits a flying mount as they would a walking one, and the dragon leans into its flight head first.</sub> |
| <img src=".github/assets/games/v31/pegasus-wings.jpg" width="430"/><br/><sub>*"a knight rides a pegasus between floating islands"*<br/>The pegasus is the horse with two feathered wings that beat.</sub> | <img src=".github/assets/games/v31/desert-tomb.jpg" width="430"/><br/><sub>*"an archaeologist explores a desert tomb and finds four golden idols"*<br/>A tomb somebody explores is the painted tomb under the ground, with its painted columns, braziers and sarcophagus.</sub> |
| <img src=".github/assets/games/v31/camp-fire.jpg" width="430"/><br/><sub>*"a ranger sneaks into a goblin camp to steal three gems"*<br/>A fire is a mass of flame: tongues born at the bed that climb, narrow and go out, one after another.</sub> | <img src=".github/assets/games/v31/hud-layouts.jpg" width="430"/><br/><sub>One game in the eight arrangements a game can draw for its objective, hearts and level bar: a crown at the top, a plaque at the foot, a rail down either side, a ticker, a tag, a headline, a slate. Each game takes one from its seed, with its own faces and accent, so no two games read alike.</sub> |

</div>

December: games with more in them to do. A castle you storm from the road, over the drawbridge and past four armed guards to the gaol; a duel in a walled temple court under snow; a steam train that runs its circuit while you leap its roofs for the gold; the Moon with craters, a lander and a buggy you drive; a gold mine with its track, timbers and lamps, ridden in a mine cart; a motorbike with its rider in a rainy city; fires you lay and light before nightfall; a wizard who carries a staff; an enemy ship boarded and fought on its deck. Every person in the library can now walk, and whoever fights for a living is armed.

<div align="center">

| | |
|---|---|
| <img src=".github/assets/games/v29/castle-ward.jpg" width="430"/><br/><sub>*"a knight storms a castle gatehouse, fights four guards and frees the king from the dungeon"*<br/>You start on the road outside. The moat is water and drowns, the drawbridge is down on its chains, and the guards hold the bridge and the ward with sword, mace and crossbow. The king waits behind bars at the foot of the keep.</sub> | <img src=".github/assets/games/v29/temple-duel.jpg" width="430"/><br/><sub>*"a samurai duels three ronin in a snowy temple courtyard at dusk"*<br/>Plastered walls, the hall at the head of its steps, stone lanterns lit down the way, a bronze bell, snow on every roof and swept from the duelling ground. The ronin carry katanas.</sub> |
| <img src=".github/assets/games/v29/train-roofs.jpg" width="430"/><br/><sub>*"a train robber leaps between the carriages of a steam train in a canyon"*<br/>The train pulls away when play begins and keeps running round its line. The roofs are decks that move and carry you; the gold lies ahead, the gaps are running jumps.</sub> | <img src=".github/assets/games/v29/moon-buggy.jpg" width="430"/><br/><sub>*"an astronaut drives a rover across the moon"*<br/>Dust pocked with craterlets, craters cut into the ground, scanned moon rocks, and a crewed buggy built in code with the astronaut in its seat: three rock samples to bring back.</sub> |
| <img src=".github/assets/games/v29/moon-lander.jpg" width="430"/><br/><sub>Same game, where the drive ends: the lander on its four legs in gold foil, the flag, the instruments set out on the plain.</sub> | <img src=".github/assets/games/v29/mine-cart.jpg" width="430"/><br/><sub>*"a miner rides a mine cart through an abandoned gold mine collecting five nuggets before the tunnel collapses"*<br/>A narrow track on its sleepers, timber sets holding the roof, a lamp on every other cap, ore heaps by the rails, gold in the walls.</sub> |
| <img src=".github/assets/games/v29/mine-miner.jpg" width="430"/><br/><sub>Same game, the cart: iron-bound planks on four flanged wheels, ore heaped behind the miner, the cap lamp lit. A script drove it to all five nuggets and the way out in 103 seconds.</sub> | <img src=".github/assets/games/v29/courier.jpg" width="430"/><br/><sub>*"a courier on a motorbike outruns two police cars through a rainy cyberpunk city to deliver a package before midnight"*<br/>The bike is built in code with its rider on it and the delivery box on the rack; it leans into its turns. Midnight is a clock on the screen.</sub> |
| <img src=".github/assets/games/v29/campfire.jpg" width="430"/><br/><sub>*"a park ranger tracks a wounded bear through an autumn forest and lights three campfires before nightfall"*<br/>Each fire is laid cold in its own clearing; hold E and it catches, burns and lights the ground round it.</sub> | <img src=".github/assets/games/v29/wizard-staff.jpg" width="430"/><br/><sub>*"a wizard defends a library tower from a dragon at midnight"*<br/>A wizard carries a staff with a lit crystal at its head, not a knight's sword.</sub> |
| <img src=".github/assets/games/v29/boarding-ships.jpg" width="430"/><br/><sub>*"a pirate captain boards an enemy galleon, fights five sailors and steals the treasure map"*<br/>Two ships lashed side by side in open water, topsails set, the black flag over one and an ensign over the other. To board is to fight on a deck, on foot.</sub> | <img src=".github/assets/games/v29/boarding-deck.jpg" width="430"/><br/><sub>Same game, from your own deck: the rails are open amidships with planks across, the crew holds its stretches of the other deck with cutlasses, and the chart lies on the table before their cabin. The sea takes a heart.</sub> |
| <img src=".github/assets/games/v29/prop-jerrycan.jpg" width="430"/><br/><sub>*"a mechanic gathers five fuel cans in a desert junkyard"*<br/>The fuel can is a photoscanned jerrycan, one of 98 CC0 props from Poly Haven now in the library at their true sizes. The junkyard came out a pine wood.</sub> | <img src=".github/assets/games/v29/prop-pearl.jpg" width="430"/><br/><sub>*"a fisherman collects six pearls on a rocky shore"*<br/>A pearl in its open shell, built in code like the coin, the potion, the star and the arrow: nothing generated.</sub> |
| <img src=".github/assets/games/v29/veh-tank.jpg" width="430"/><br/><sub>*"a tank crosses a desert battlefield to destroy three enemy tanks"*<br/>The tank is built in code, in metres: tracks of linked shoes that run round the wheels, a turret with its gun, hatches, aerials and stowage, painted for the desert. The three it hunts are built the same way.</sub> | <img src=".github/assets/games/v29/veh-saucer.jpg" width="430"/><br/><sub>*"an alien in a flying saucer flies over a farm at night to collect five cows"*<br/>One of seven vehicles built in code in December (bicycle, bus, tank, helicopter, rocket, saucer, submarine): the pilot under the dome, rim lamps that chase, the beam on while it flies.</sub> |
| <img src=".github/assets/games/v29/veh-cyclists.jpg" width="430"/><br/><sub>*"a cyclist races three rival cyclists along a coastal road"*<br/>Every rider pedals: the legs follow the cranks, and the cranks turn with the ground covered.</sub> | <img src=".github/assets/games/v29/veh-submarine.jpg" width="430"/><br/><sub>*"a yellow submarine explores a coral reef to find three treasure chests"*<br/>A research submersible with a glass bow, floodlights, two arms and a propeller that turns.</sub> |
| <img src=".github/assets/games/v29/tank-fire.jpg" width="430"/><br/><sub>Same tank game, the gun: the turret lays itself on the nearest enemy and F fires. A flash at the muzzle, the barrel back on its recoil, a shell that flies its arc.</sub> | <img src=".github/assets/games/v29/tank-wrecks.jpg" width="430"/><br/><sub>Two of the three it was sent to destroy. A tank that is killed stays where it died, burnt black, turret askew, burning. The enemy stands off and fires back; its rounds can be seen coming.</sub> |
| <img src=".github/assets/games/v29/heli-rockets.jpg" width="430"/><br/><sub>*"an attack helicopter shoots down three enemy helicopters over a desert canyon"*<br/>F fires a rocket from the pods on the stub wings, left and right in turn. It steers a little for what is ahead of the nose and trails smoke. The enemy fires back; one shot down spins into the ground and burns.</sub> | <img src=".github/assets/games/v29/sub-torpedo.jpg" width="430"/><br/><sub>*"a navy submarine hunts three enemy submarines in the deep ocean"*<br/>A torpedo leaving the tube under the bow. It runs over the seabed trailing bubbles and turns toward what it was fired at.</sub> |
| <img src=".github/assets/games/v29/sub-sunk.jpg" width="430"/><br/><sub>One of the three, holed: it sank to the bed where it was hit and lies there streaming air.</sub> | <img src=".github/assets/games/v29/veh-tractor.jpg" width="430"/><br/><sub>*"a claymation farmer on a tractor harvests six pumpkins before the storm arrives"*<br/>The tractor is the eighth vehicle built in code: lugged rear tyres that turn with the ground covered, an exhaust stack, a farmer in a straw hat at the wheel.</sub> |
| <img src=".github/assets/games/v29/pixel-before-after.jpg" width="430"/><br/><sub>*"a pixel art knight storms a castle at night and defeats three skeletons"*, before and after. Pixel art was drawn from straight overhead at half the intended resolution: fourteen metres of speckled ground with the castle out of frame. It is now 180 rows of blocks from the chase camera, each block decided with its neighbours, tones dithered in a pattern, and a night that is blue.</sub> | <img src=".github/assets/games/v29/pixel-farm.jpg" width="430"/><br/><sub>*"pixel art: a farmer collects eight pumpkins in a village with a windmill"*<br/>Fields fill with one colour and the detail is kept for edges. (This sentence used to build a factory, because it has a windmill in it.)</sub> |
| <img src=".github/assets/games/v29/pixel-castle.jpg" width="430"/><br/><sub>The castle from that sentence at its gate: torches, lit windows, skeletons in the ward.</sub> | <img src=".github/assets/games/v29/pixel-orchard.jpg" width="430"/><br/><sub>*"an 8-bit fox collects apples in an autumn orchard"*<br/>Pixel worlds grow their forests now; before, a pixel bamboo forest had no bamboo.</sub> |

</div>

November: fog that is a grey day and swallows the far forest; heroes the sentence names (a pirate captain, a botanist); a drowned city with things floating in it; in Crystal Works a smelter wears its site; stations worth defending; in Crystal Works a smelter by the water or over the heat works faster; creeks you can see into, with stepping stones a foot can find; broken bridges you walk up to, mend and cross; levels that hold to their sentence (a sea stack you climb, a village on land); five new things a game can make you do; faces with three times the detail; and Crystal Works' ground rebuilt grass blade by grass blade.

<div align="center">

| | |
|---|---|
| <img src=".github/assets/games/v27/sunken-fog.jpg" width="430"/><br/><sub>Fog that is fog. *"... a sunken city ... in the fog"* was planned at night: stars over a white bank with pale cut-out pines above it. Now it is a grey day, the far forest goes into the fog, and the flood carries planks, barrels and rafts of weed.</sub> | <img src=".github/assets/games/v27/smelter-quench.jpg" width="430"/><br/><sub>Crystal Works: a smelter by the water wears a riveted quench tank with its spout and tongs; one over a fissure stands on a glowing grate. Where it stands is now something you can see.</sub> |
| <img src=".github/assets/games/v27/lavender.jpg" width="430"/><br/><sub>*"a botanist gathers five seeds in a lavender farm at midday"*: the botanist is made for the game (it was the forest ranger), and the track between the rows is the farm's, not a meadow's.</sub> | |
| <img src=".github/assets/games/v26/station-storm.jpg" width="430"/><br/><sub>A station worth defending. *"a retired astronaut defends the station from goblins in a storm"* was ten goblins on a bare plain; now it is a defence of a field station: a radio mast, a generator, floodlights and sandbagged emplacements, with waves to hold off.</sub> | <img src=".github/assets/games/v26/station-forest.jpg" width="430"/><br/><sub>*"a ranger defends the research station from wolves at dusk"*: the same kind of station in a forest clearing, its own windsock and fuel drums.</sub> |
| <img src=".github/assets/games/v24/creek.jpg" width="430"/><br/><sub>A creek you can see into: "a kid splashes through a shallow creek catching frogs" has clear water over a pebble bed, bends along its banks, and stepping stones a foot can find.</sub> | <img src=".github/assets/games/v24/bridge.jpg" width="430"/><br/><sub>The bridge game's creek on a fair day: the bed shows through the water under the broken bridge.</sub> |
| <img src=".github/assets/games/v23/bridge.jpg" width="430"/><br/><sub>A bridge crosses something now. "A samurai repairs three broken bridges" brings a creek through the land, with cattails and lily pads. You walk up the ramp to the gap, hold E to lay the planks, and cross.</sub> | <img src=".github/assets/games/v23/cw-meadow-fixed.jpg" width="430"/><br/><sub>Crystal Works at eye level, before and after: grass with the shape of grass and twice the blades for the same cost, a brook that holds the night sky, mossed stones.</sub> |
| <img src=".github/assets/games/v22/levels-fixed.jpg" width="430"/><br/><sub>Levels that match their sentence. The fishing village's cottages stood in the sea; a hidden shrine in the redwoods was a Maya pyramid; "climbs to the top of a sea stack" walked a flat sandbar and now winds up a ledge round the rock; a salt marsh was bare ground (the marsh's before is a snowboarder, whose name also made it snow; the after is a warden).</sub> | <img src=".github/assets/games/v22/escape.jpg" width="430"/><br/><sub>Games that play differently. Five new mechanics chosen from the sentence: run short of breath on a climb, carry a heavy basket when gathering, follow a hum to what is hidden, slip past sweeping lights on an escape, and answer smoke on a patrol. Here a knight leaves the castle behind them, past the watchmen's lanterns.</sub> |
| <img src=".github/assets/games/v21/faces-fixed.jpg" width="430"/><br/><sub>Faces repainted again after a fix. A generated head is often two skins a centimetre apart, and the face-first layout had given the hidden one the face's pixels, so some faces came back shattered (the sheriff's, top left, never shipped). Now only the surface you see is painted as the face, and clothes keep their own texture.</sub> | <img src=".github/assets/games/v21/cw-closeup.jpg" width="430"/><br/><sub>Crystal Works up close: wildflowers in the grass with five petals round a gold eye, and ore growing out of the rock as six-sided crystal points.</sub> |

</div>

### Earlier this season

Crowds of real people, children at the rope of their soapbox carts, a night market packed into its alley, a camel caravan, a working forge, and physics you can feel: cloth capes, smashing barrels, rope bridges that sway.

<div align="center">

| | |
|---|---|
| <img src=".github/assets/games/v20/faces-before-after.jpg" width="430"/><br/><sub>Every generated person, before and after. The face used to get about a hundred pixels of its texture; the sheet is now laid out face first, packed by shape, and a face gets three times the detail in the same file.</sub> | <img src=".github/assets/games/v20/hero-face.jpg" width="430"/><br/><sub>The same explorer in the Taipei night market, close enough to see the stubble, with the market crowd around him.</sub> |
| <img src=".github/assets/games/v20/taipei-crowd.jpg" width="430"/><br/><sub>*"a night market in Taipei, squeeze down the crowded alley of food stalls to find the stinky tofu stand"*<br/>The crowd is everyday people now, each with a real texture: a detective in a trench coat, a photographer, a man and a woman.</sub> | <img src=".github/assets/games/v20/soapbox-drivers.jpg" width="430"/><br/><sub>*"kids race soapbox carts down a steep village hill"*<br/>Each cart is driven by the game's own generated child, seated with knees up and hands on the rope.</sub> |
| <img src=".github/assets/games/v19/soapbox-grid.jpg" width="430"/><br/><sub>*"kids race soapbox carts down a steep village hill, first to the hay bales at the bottom wins"*<br/>Four carts on the line under the START banner: plank and crate, pram wheels, a number on the cowl, a kid in a leather helmet holding the steering rope.</sub> | <img src=".github/assets/games/v19/soapbox-street.jpg" width="430"/><br/><sub>Same game, on the way down: no engine, the hill does the work. A cobbled street winds between cottages on stone plinths to the hay bales and the chequered finish.</sub> |
| <img src=".github/assets/games/v19/taipei-alley.jpg" width="430"/><br/><sub>*"a night market in Taipei, squeeze down the crowded alley of food stalls to find the stinky tofu stand"*<br/>Shophouses either side, neon signs standing out over the aisle, red lanterns, and a crowd between the stalls.</sub> | <img src=".github/assets/games/v19/taipei-stalls.jpg" width="430"/><br/><sub>Same game, looking back up the market: woks steaming on the counters, shop signboards lit under the awnings, cables strung across overhead.</sub> |
| <img src=".github/assets/games/v18/caravan.jpg" width="430"/><br/><sub>*"a desert caravan leads camels across the dunes to an oasis at sunset"*<br/>You lead a string of laden camels, roped nose to tail, which slow and close up behind you. Blankets, rolls, sacks and water skins ride on the humps.</sub> | <img src=".github/assets/games/v18/oasis.jpg" width="430"/><br/><sub>Same game, the end of the road: a pool in a hollow of the dunes catching the low sun, date palms, a green fringe and a goat-hair tent with its hearth.</sub> |
| <img src=".github/assets/games/v18/forge.jpg" width="430"/><br/><sub>*"a blacksmith forges a sword at the anvil in a mountain village smithy"*<br/>Three heats at the anvil: the blade glows from the coals, sparks fly on every hammer blow, and it goes into the barrel with a hiss of steam. Tongs, hammers and horseshoes on the walls.</sub> | <img src=".github/assets/games/v18/smithy.jpg" width="430"/><br/><sub>Same game, the smithy among the pines: the forge under its stone hood, anvil on its stump, quench barrel, grindstone, tools racked along the boards.</sub> |
| <img src=".github/assets/games/v17/knight-cape.jpg" width="430"/><br/><sub>*"a knight in a red cape smashes barrels in a castle courtyard looking for the hidden key"*<br/>The cape is cloth: it streams behind a run and swings round a turn. Barrels and crates break into real pieces, and one of them holds the key.</sub> | <img src=".github/assets/games/v17/castle-courtyard.jpg" width="430"/><br/><sub>Same game, the courtyard: curtain walls with a wall-walk, round towers, the keep and its steps, stables, a smithy, a well, banners moving in the wind.</sub> |
| <img src=".github/assets/games/v17/rope-bridge.jpg" width="430"/><br/><sub>*"a monk crosses a swaying rope bridge over a misty gorge to reach a cliff temple"*<br/>The bridge hangs like rope: it sags where you stand, bounces with each step and sways in the wind. Mist lies in the gorge below.</sub> | <img src=".github/assets/games/v17/creek-wading.jpg" width="430"/><br/><sub>*"a kid splashes through a shallow creek catching frogs on a summer afternoon"*<br/>The water slows the walk and rings round your legs; stepping stones, reeds, lily pads, and frogs that hop away if you rush them.</sub> |
| <img src=".github/assets/games/v17/sumo.jpg" width="430"/><br/><sub>*"a sumo wrestler pushes rivals out of the ring at a tokyo tournament"*<br/>A shrine tournament: the clay ring under its hanging roof, a packed crowd, banners. A bout is a real pushing match; whoever leaves the straw loses.</sub> | <img src=".github/assets/games/v17/can-alley.jpg" width="430"/><br/><sub>*"a kid knocks down tin cans at a fairground stall to win a giant teddy bear"*<br/>Throw real balls at pyramids of real cans. Clear three stands and the giant bear is yours to carry.</sub> |
| <img src=".github/assets/games/v17/big-top.jpg" width="430"/><br/><sub>*"a ringmaster opening the show under a striped circus big top"*<br/>Sawdust ring, packed stands, trapeze and fairy lights; take the star and the spotlight finds you.</sub> | <img src=".github/assets/games/v17/clock-tower.jpg" width="430"/><br/><sub>*"a clockmaker climbing inside a great clock tower to mend the gears before midnight"*<br/>A stair up the inside of the tower past the swinging pendulum to the gears and the backlit dials.</sub> |
| <img src=".github/assets/games/v17/treehouses.jpg" width="430"/><br/><sub>*"a girl crossing rope bridges between treehouses in a rainforest canopy"*<br/>Thatched decks round kapok giants a dozen metres up, rope bridges between them.</sub> | <img src=".github/assets/games/v17/polar-station.jpg" width="430"/><br/><sub>*"a scientist launching a weather balloon from an Antarctic research station"*<br/>A base on the ice under the aurora; fill the balloon and watch it climb away.</sub> |
| <img src=".github/assets/games/v17/tea-estate.jpg" width="430"/><br/><sub>*"a tea picker on misty terraced hills in Darjeeling at dawn"*<br/>Clipped tea hedges on every contour, a red road up to the factory on the crest.</sub> | <img src=".github/assets/games/v17/sawmill.jpg" width="430"/><br/><sub>*"a lumberjack fells pine trees in a snowy forest and hauls the logs to the sawmill"*<br/>Trees fall as trees fall and land in the snow; the logs ride a sled to the mill with its saw and steam engine.</sub> |

</div>

### Places built for the sentence

<div align="center">

| | |
|---|---|
| <img src=".github/assets/games/v13/ant-kitchen.jpg" width="430"/><br/><sub>*"a tiny ant explores a giant kitchen to carry a sugar cube home"*<br/>The room is built at the hero's scale: chair legs tower, crumbs are boulders, the sugar cube sits by a tipped bowl.</sub> | <img src=".github/assets/games/v13/surf.jpg" width="430"/><br/><sub>*"a surfer rides huge waves off a hawaiian beach at sunset"*<br/>Swells roll in, steepen and break; a board on the water rides them in. Goal: ride five waves.</sub> |
| <img src=".github/assets/games/v13/sky-islands.jpg" width="430"/><br/><sub>*"a dragon rider flies between floating islands above the clouds"*<br/>You fly the dragon; a chain of turf-and-rock islands hangs over a sea of cloud, waterfalls spilling off them.</sub> | <img src=".github/assets/games/v13/steam-train.jpg" width="430"/><br/><sub>*"a train driver takes a steam train through snowy mountain passes"*<br/>The locomotive and its carriages on their line; the line does the steering.</sub> |
| <img src=".github/assets/games/v13/balloon.jpg" width="430"/><br/><sub>*"a hot air balloon pilot floats over cappadocia at sunrise"*<br/>Burner to climb, vent to sink, the wind carries you over fairy chimneys, the sky full of other balloons.</sub> | <img src=".github/assets/games/v13/sea-floor.jpg" width="430"/><br/><sub>*"a glowing jellyfish drifts through an underwater cave collecting pearls"*<br/>The sea floor under caustic light: corals, kelp, pearls to gather.</sub> |
| <img src=".github/assets/games/v13/backyard-snow.jpg" width="430"/><br/><sub>*"two kids have a snowball fight in a snowy backyard"*<br/>The back of the house, the deck, a fenced yard with a shed, a swing set and a snowman; you throw snowballs.</sub> | <img src=".github/assets/games/v13/park.jpg" width="430"/><br/><sub>*"a dog fetches a frisbee in a sunny park"*<br/>Gravel walks round a fountain, benches and lamps, a playground and a duck pond on mown lawns.</sub> |
| <img src=".github/assets/games/v13/lighthouse-hurricane.jpg" width="430"/><br/><sub>*"a lighthouse keeper keeps the light burning through a hurricane"*<br/>Driving rain, a storm sea breaking on the rocks, the light lit at the end of the path.</sub> | <img src=".github/assets/games/v13/spacewalk.jpg" width="430"/><br/><sub>*"an astronaut repairs a broken satellite in orbit above the earth"*<br/>A spacewalk: you float beside the station, the planet below.</sub> |
| <img src=".github/assets/games/v13/giant-robot.jpg" width="430"/><br/><sub>*"a giant robot stomps through tokyo at night fighting a sea monster"*<br/>A ten-metre hero in a neon street grid; the cars at its feet.</sub> | <img src=".github/assets/games/v13/mars-rover.jpg" width="430"/><br/><sub>*"a mars rover drives across red dunes looking for signs of water"*<br/>A six-wheeled rover on a rocker-bogie, built in code and driven nose first.</sub> |

</div>

### More games

Earlier builds, rebuilt on today's engine and captured the same way.

<div align="center">

| | | |
|---|---|---|
| <img src=".github/assets/games/classics/tokyo-drift.jpg" width="290"/><br/><sub>*"a tokyo drift racing game through neon streets at night"*<br/>Wet asphalt, neon fronts and a pack of rivals; the car slides when you throw it.</sub> | <img src=".github/assets/games/classics/samurai-shrine.jpg" width="290"/><br/><sub>*"a samurai walks through a bamboo forest to a mountain shrine as the sun sets over the cherry blossoms"*<br/>Blossom over the path, wildflowers in the grass, a torii gate at the climb.</sub> | <img src=".github/assets/games/classics/colosseum.jpg" width="290"/><br/><sub>*"a gladiator fights three opponents in the colosseum"*<br/>The arena floor inside tiers of a packed crowd; three opponents to beat.</sub> |
| <img src=".github/assets/games/classics/giza.jpg" width="290"/><br/><sub>*"an explorer reaches the pyramids of giza at sunrise"*<br/>Limestone pyramids course by course over the dunes, the goal at their feet.</sub> | <img src=".github/assets/games/classics/monastery.jpg" width="290"/><br/><sub>*"a monk climbs a himalayan monastery at dawn"*<br/>Chortens, prayer flags and stone stairs up a red mountain ridge.</sub> | <img src=".github/assets/games/classics/frontier-town.jpg" width="290"/><br/><sub>*"a sheriff hunts three outlaws in a wild west frontier town at high noon"*<br/>A boardwalk main street, false fronts and a telegraph office in the desert.</sub> |
| <img src=".github/assets/games/classics/candy-land.jpg" width="290"/><br/><sub>*"a kawaii candy land: hop across giant cupcakes and collect 20 sweets"*<br/>Frosting ground, sprinkles, donuts and lollipops, cupcakes to hop across.</sub> | <img src=".github/assets/games/classics/volcano.jpg" width="290"/><br/><sub>*"climb a smoking volcano and escape the lava flows"*<br/>Lava channels glow across the route to a smoking cone.</sub> | <img src=".github/assets/games/classics/crystal-cave.jpg" width="290"/><br/><sub>*"explore a glowing crystal cave deep underground"*<br/>Crystal clusters light a cavern far underground.</sub> |
| <img src=".github/assets/games/classics/venice.jpg" width="290"/><br/><sub>*"a gondolier delivers letters through the canals of venice"*<br/>Canals between palazzi, gondolas at their moorings, letters to deliver.</sub> | <img src=".github/assets/games/classics/scottish-lighthouse.jpg" width="290"/><br/><sub>*"a lighthouse keeper crosses a stormy scottish island at dusk"*<br/>Heather, rain and a storm sea on the rocks; the light at the end of the island.</sub> | <img src=".github/assets/games/classics/joust.jpg" width="290"/><br/><sub>*"a knight jousts at a medieval tournament in front of the castle"*<br/>The lists, striped pavilions and pennants before the castle.</sub> |

</div>

### Crystal Works, the flagship

A factory-building game made in Fantasy Studio and developed alongside it ([`flagship/`](flagship/)), to show how far one game from the engine can be taken.

<div align="center">
<img src=".github/assets/games/v23/cw-orbit.jpg" width="430"/> <img src=".github/assets/games/v23/cw-low.jpg" width="430"/>
<img src=".github/assets/games/v18/cw-ember.jpg" width="430"/> <img src=".github/assets/games/v18/cw-stones.jpg" width="430"/>

<sub>A worldlet you can walk all the way round, each face its own country with its own ore: a meadow of tapering grass with copses of oak and birch, brooks that run and hold the night sky, mossed stones and wildflowers; an ember heath split by fissures that glow and pulse; a salt flat of cracked crust, brine and low saltbush; a mossy shade side. Build lines of rigs, belts, smelters and hubs across it, sell to the market, take contracts, and walk over an edge onto the next face, under a violet nebula.</sub>
</div>

---

## What's inside the engine

**Worlds built to the sentence.** A general open world (terrain, forests that grow by biome, rivers, lakes and seas with real shorelines, caves, volcanoes, fjords) plus purpose-built places for the things people actually ask for:
giant rooms seen by a tiny hero · the sea floor · islands in the sky · surfing beaches · backyards · parks · harbours and fishing villages · frontier towns · villages · monasteries on their mountains · gorges with rope bridges · creeks with stepping stones · graveyards · castles with curtain walls, and their courtyards · jungle temples · sunken cities · Venice's canals · a Colosseum · jousting lists · sumo rings · circus big tops · fairground stalls · treehouse villages in the canopy · tea estates · vineyards · polar research stations · sawmills · desert oases · smithies with working forges · hill villages with a soapbox course down the cobbles · night-market alleys · football pitches · skateparks · railway lines · candy lands · Cappadocia · space stations in orbit, the Moon and Mars · and real cities from OpenStreetMap (name New York, Tokyo or London and you drive its actual streets).
Interiors are generated as real rooms you walk into: manors, malls, hospitals, prisons, libraries, restaurants, castle halls, attics, the inside of a clock tower.

**Heroes and casts.** The sentence's subject is the hero. People and animals are generated once (SDXL reference → TRELLIS.2 mesh), auto-rigged, and moved by motion matching over real motion capture (CMU and 100STYLE); four-legged animals get measured walk, trot and gallop gaits; insects stand on six legs. Vehicles are built in code with real proportions: cars, go-karts, a planetary rover, a steam locomotive, sailing ships, hot-air balloons, boards (snowboard, skis, surfboard, skateboard, sled). Riders ride their mounts; flyers fly; swimmers swim; boats float. Supporting characters wear the period and the place (Vikings' villagers are fishermen and shepherds, not men in hoodies), and drawn styles get drawn characters.

**Games, not just walks.** Objectives combine freely: collect · defeat · reach · race · survive · hunt · capture · escort · defend · eliminate · score · serve · repair · deliver · ride · accuse. A sentence that names a genre gets that genre: tower defence, side-scrolling platformer, murder mystery with suspects and a casebook, sea battles, snowball fights, ghost hunts (or playing the ghost), city builder, and a full factory game on a living worldlet.

**Weather, light and physics.** Rain that splashes, snowstorms, fog that swallows the distance, hurricanes, mist in the hollows; any hour from dawn to night; real-time shadows, ambient occlusion and 4× multisampling; 2K photo-scanned ground and building materials (Poly Haven, CC0). Rapier physics: collisions, climbing, swimming, buoyancy, ragdolls, and more that you can feel:
- capes, cloaks, banners and flags are cloth that hangs, swings and catches the wind;
- water slows you as you wade, rings round your legs and splashes at every step;
- barrels, crates and pots smash into real pieces;
- rope bridges sag under you and sway;
- felled trees topple and crash;
- thrown balls knock real cans off their stands;
- a sumo bout is an actual pushing match.

**Every game has its own maker.** Each build is given a maker's voice: one of 95 open-licence typeface families for its title and text, its own colour scheme and frame, its own minimap style (radar, paper map, chart, blueprint, neon, pixel and more), a maker's mark on its title card, and an opening written for that game by the narrator. Two games from similar sentences still look and read differently.

**Styles and views you pick.** Photoreal, cartoon, anime, horror, noir, watercolour, storybook, pixel, low-poly and more; third-person 3D, top-down, or side-on.

---

## Shape it after it's built

- **Inspect mode: point at the world and change it.** Hover anything to identify it (`wolf · hostile · speed 3`), click a spot, type: *"place a campfire here," "put a sign that says stay near the fire," "fence off this pass."* It appears in seconds, and the rules are real: a campfire marked safe is a place hostiles will not enter.
- **Edit in words.** *"Make it night," "make it harder," "add two wolves."* The same seed keeps the same world; only what you asked for changes.
- **The Truth Table.** One panel lists every rule the game actually enforces, read from the live game.
- **Levels and projects.** Stack levels into one game and export it with a hub menu.

## Share it

Every game is a self-contained web build (three.js and Rapier vendored, no CDN, runs offline):

- **Community Marketplace (in-app):** publish to your own free Cloudflare worker and anyone can play from a link, on a phone too. Shared work is CC-BY-4.0 ([privacy & sharing](PRIVACY.md)).
- **Zip it** for itch.io or any static host.
- **Export to Godot 4:** a real Godot project that plays on F5, with a `STEAM_GUIDE.md` for the road to a store release.

---

## Get started

1. **[Download the installer](https://github.com/bgrut/fantasy-studio/releases/latest)** (`FantasyStudio-Setup-<version>.exe`, about 2 MB) and run it.
2. Open **Fantasy Studio** from the Start menu and pick **Game mode** (no graphics card needed) or **Full studio** (adds image and 3D generation on an NVIDIA card).
3. The first start sets everything up with a progress bar: its own Python, the engine, the 3D model library and Ollama with its local model (about 13 GB to download in Game mode). After that it opens straight into the studio.

Then type a sentence. Some to try:

- *a tiny mouse sneaks through an old library at night to steal a piece of cheese*
- *a kid flies a red kite on a windy hill above the sea*
- *a ghost haunts a victorian mansion scaring the guests at midnight*
- *a skier races down a steep black run through the trees*
- *a knight explores a redwood forest to find a hidden shrine at night*

### Is it safe?

The installer and everything it downloads are built from this repository at the release's tag, and every file carries a published SHA-256 checksum that the setup verifies before using it (Ollama's installer runs only if its digital signature is valid). Check the installer yourself with `Get-FileHash .\FantasyStudio-Setup-1.3.0.exe` against the release's `SHA256SUMS.txt`. Until code signing is in place, Windows may show "Windows protected your PC": choose **More info → Run anyway**.

### Install from source

For developers, or to run from a clone (needs Git, Python 3.11+, Node 20+ and Ollama):

```powershell
git clone https://github.com/bgrut/fantasy-studio
cd fantasy-studio
.\bootstrap.ps1             # read it first: it sets up the venv, npm packages, models and skies
.\desktop\launch.ps1        # opens the native Fantasy Studio desktop app
```

A clone does not download the 3D model library from Git LFS; `bootstrap.ps1` (or `python backend/tools/fetch_assets.py`) fills it in from the newest `assets-*` release. Full prerequisites and troubleshooting: **[INSTALL.md](INSTALL.md)**.

- 🕹️ **Game mode needs no GPU.** Building and playing work on any recent laptop; a graphics card makes worlds smoother.
- 🧬 **New characters need an NVIDIA GPU** (8 GB+) the first time a noun appears; after that they are cached in your library and cost nothing.
- 🎲 **Every build is a new world.** The seed is shown in the app; reuse it to rebuild a favourite.

---

## How it works

```mermaid
flowchart TB
    A["Your sentence"] --> B["Local planner<br/>Gemma 3 via Ollama"]
    B --> D["Design + spec<br/>hero · world · places · objectives · weather · maker"]
    D --> R["Readers that hold it to the sentence<br/>(the subject is the hero, a beach has a sea, a ski run is snow…)"]
    R --> C{"Cast"}
    C -->|in the library| L["Cached model"]
    C -->|new noun| G["SDXL → TRELLIS.2 → rig<br/>(once, then cached)"]
    L --> E["three.js + Rapier runtime<br/>world builders · motion matching · weather · post"]
    G --> E
    E --> P["Play · Inspect & edit · share link · Godot export"]
```

The planner proposes; the engine decides. A sentence's own words outrank the AI's guesses (a snowboarder's run is snow, a hurricane rains, a train driver drives the train), and every world type that the generic open world cannot express has a builder of its own. Same sentence and seed, same world.

Deep dives: [docs/USER_GUIDE.md](docs/USER_GUIDE.md) · [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · [backend/LOCOMOTION.md](backend/LOCOMOTION.md) (the biomechanics the characters are held to) · [CHANGELOG.md](CHANGELOG.md).

---

## Video mode

The same studio renders **cinematic video** in Blender: real frames, no diffusion. The local planner picks cast, camera, light and mood; characters come from the same library; you get an MP4 plus the `.blend` file to re-light and re-render forever, from a 30-second Eevee preview up to a 4K Cycles final. Story Director turns one prompt into a multi-scene film. Video mode wants an NVIDIA GPU. See [docs/PIPELINE_V2.md](docs/PIPELINE_V2.md) and the [render gallery](docs/GALLERY.md).

---

## Honest state of things

Fantasy Studio is built in public, solo, and measured rather than hoped about.

- **How close is the first build?** A benchmark builds 24 everyday sentences, plays each, and has a local vision model judge it against its sentence (strictly). October's runs averaged about **3 of 5 for matching the sentence** and **2.2 of 5 for looks**, with 12 to 30 percent of games passing every check. (A run on 4 November broke down when the development machine's disk filled and is not counted; the next clean run will be posted here.) Familiar settings land close; a sentence that asks for a kind of place, vehicle or scale the engine has no builder for yet comes out plausible but wrong, and each of those becomes a builder (the giant kitchen, the surf and the sky islands above were all fixed that way this month).
- **Sentences nobody has tried** still show faults on their first build. Five new ones were built on 14 December (a motorbike courier, a wizard's library, a gold mine, a pirate boarding, a ranger's campfires) and every one needed work: the courier walked, the mine was a crystal cave on a green floor, the ranger had no fires to light. All five were mended that day. Each round of these goes into the [changelog](CHANGELOG.md) with what was and was not fixed.
- **What the library can cast.** Asked for 315 everyday game words (people, animals, vehicles, things), the library has 44% under their own names. A thesaurus added in December lets it cast 77%: a hare is the rabbit it already has, and where it lacks the thing the nearest model stands in and the build says so (a sailor is played by the fisherman, a lion by the tiger). Ninety-eight photoscanned CC0 props from Poly Haven (an axe, a shield, a jerrycan, a pocket watch, a cannon) and a dozen pickups built in code (coins, potions, hearts, stars, pearls, arrows) took that to 83%. Seven vehicles built in code (a bicycle, a bus, a tank, a helicopter, a rocket, a flying saucer, a submarine) made it 85%. A tractor is built the same way now. What is left is mostly animals and people (a pig, a giraffe, a clown), which are still made on the spot. `backend/tools/library_words.py` prints the count and the gaps; `backend/assets/library/CC0_SOURCES.md` lists where each borrowed model came from.
- **The last week of test sentences.** From 18 to 19 December about forty new sentences were built and looked at. Roughly half were right as built. The rest each showed a fault: an iceberg that was a flat snowfield, a castle bridge with no castle, a haunted mansion that was a pine wood, a side-view delivery game that could not be won because four of its five doors stood off the lane, a mouse too small to see. Those were mended and are in the changelog with their before and after; what was seen and left is listed there too (a pixel art kitchen that is still pale, a low poly astronaut who is a chrome figure).
- **Characters** generated for the first time vary in quality; a character check scores each one and retries poor ones, but faces and hands can still be soft.
- **Performance:** the first seconds of a new world can stutter while its shaders compile. The long freezes seen in testing were traced in November to Chrome's sandboxed GPU process on the development machine, which took about 1.7 s per shader where Edge, the engine the desktop app runs on, took about 7 ms. Shared games played in Chrome on an affected machine can still freeze at the start. After loading, worlds hold 60 fps on the development machine (an RTX 5070 Ti).
- **Code signing** for the installer is being set up.

Detail: **[ROADMAP.md](ROADMAP.md)** and **[CHANGELOG.md](CHANGELOG.md)**.

## How it compares

| | Fantasy Studio | Cloud AI game makers | Diffusion video (Sora, Runway…) |
|---|---|---|---|
| Playable 3D games | ✅ from a sentence, editable live | ✅ (varies) | ❌ |
| Runs locally | ✅ fully, no account | ⚠️ mostly cloud | ❌ cloud |
| Edit after generating | ✅ point at the world, type | ⚠️ limited | ❌ new roll |
| Same prompt, same result | ✅ seeded | ⚠️ partly | ❌ |
| Export to a real engine | ✅ Godot 4 project | ⚠️ varies | ❌ |
| You own the output | ✅ | ⚠️ per terms | ⚠️ per terms |
| Cost | $0 after install | credits or subscription | $10–$95 a month |

---

## FAQ

**Do I need to know how to code?** No. You describe the game and edit it by pointing and typing. If you do code, export to Godot and take it anywhere.

**Do I need a graphics card?** Not for Game mode. A new character (a noun the library has never had) needs an NVIDIA GPU the first time it is generated; after that it is cached.

**Can I sell what I make?** Every model and tool the pipeline calls is listed in [backend/PIPELINE_LICENSES.md](backend/PIPELINE_LICENSES.md), and every one in use allows it. The app itself is BSL 1.1 (below).

**Is it really local?** Yes. No API keys, no cloud, no telemetry. Nothing leaves your machine unless you press Publish.

**Mac or Linux?** Windows 10/11 is the only supported platform today.

---

## License

**Business Source License 1.1**: free for personal and non-commercial use, source visible, converts to Apache 2.0 four years after first commit. Commercial licensing from FantasyLab AI. Full terms in **[LICENSE](LICENSE)**.

## Acknowledgments

- [**three.js**](https://threejs.org) (MIT) and [**Rapier**](https://rapier.rs) (Apache-2.0): the game runtime
- [**Ollama**](https://ollama.com) and [**Google Gemma**](https://ai.google.dev/gemma): the local planner
- [**Microsoft TRELLIS.2**](https://github.com/microsoft/TRELLIS) (MIT) and SDXL: image-to-3D characters (DINOv3 inside TRELLIS.2 under its own licence)
- [**CMU Motion Capture Database**](http://mocap.cs.cmu.edu) and [**100STYLE**](https://www.ianxmason.com/100style/): real motion
- [**Poly Haven**](https://polyhaven.com) (CC0): ground, building and sky scans
- [**Kenney**](https://kenney.nl) (CC0): stylised asset kits
- The open-licence type designers behind the 95 font families (SIL OFL)
- [**OpenStreetMap**](https://www.openstreetmap.org) contributors: real cities
- [**Godot**](https://godotengine.org) (MIT): the export target · [**Blender**](https://blender.org): video mode

---

<div align="center">

⭐ **If this looks interesting, star the repo to follow the build.**

Built by **Brandon Grutkowski** · [FantasyLab AI](https://fantasylab.ai) · 2026

[TikTok](https://www.tiktok.com/@fantasylab.ai) · [YouTube](https://youtube.com/@Fantasy_lab_ai) · [Waitlist](https://fantasylab.ai)

</div>
