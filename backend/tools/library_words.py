"""How much of an everyday game vocabulary the library can cast (read-only).

For each word: is it in the library under its own name, under another name
(thesaurus.SAME), by a stand-in (thesaurus.KIN), built in code by the runtime,
or would it have to be made on the spot.

    venv/Scripts/python.exe tools/library_words.py [--missing]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.game_export import library, thesaurus  # noqa: E402

WORDS = """
man woman boy girl child kid baby king queen prince princess knight wizard witch sorcerer mage elf dwarf orc goblin troll ogre
giant fairy angel demon vampire werewolf zombie skeleton ghost mummy pirate sailor captain viking samurai ninja ronin monk priest nun
soldier guard policeman detective spy thief burglar bandit outlaw cowboy sheriff farmer shepherd fisherman hunter ranger lumberjack
miner blacksmith baker chef cook waiter merchant shopkeeper doctor nurse scientist engineer mechanic pilot astronaut diver climber
hiker explorer archaeologist photographer reporter teacher student musician dancer clown acrobat ringmaster athlete boxer wrestler
racer courier postman firefighter lifeguard surfer skier snowboarder skateboarder gardener beekeeper botanist alchemist druid
gladiator archer warrior barbarian assassin paladin necromancer robot alien cyborg superhero villain hero princess peasant nomad
dog cat horse cow pig sheep goat chicken duck goose rabbit hare mouse rat squirrel fox wolf bear deer elk moose boar badger otter
beaver hedgehog bat owl eagle hawk falcon crow raven parrot gull pigeon swan penguin lion tiger leopard cheetah panther elephant
giraffe zebra rhino hippo monkey gorilla camel donkey llama kangaroo koala panda crocodile snake lizard frog turtle tortoise fish
shark whale dolphin seal octopus crab jellyfish bee butterfly ant spider beetle dragonfly firefly dragon unicorn griffin phoenix
dinosaur mammoth yeti kraken
car truck bus van taxi motorbike bicycle tractor train tram boat ship sailboat canoe raft submarine plane helicopter balloon rocket
spaceship ufo cart wagon carriage sled skateboard tank
coin key gem ruby emerald diamond crystal pearl crown ring necklace chest treasure map scroll book letter potion bottle feather
flower mushroom apple berry carrot pumpkin egg cheese bread cake fish bone shell stone rock log plank barrel crate sack lantern
torch candle lamp sword shield bow arrow axe hammer pickaxe shovel rope ladder bucket basket bag box flag banner tent campfire
star heart orb rune relic idol mask statue painting battery fuel tool part wrench gear medicine herb seed nut acorn honey
"""

PROC = re.compile(r"^(coins?|potions?|feathers?|hearts?|stars?|pearls?|arrows?|bows?|batter(?:y|ies)|ropes?|maps?|nuggets?|gold|train|motorbike|campfire)$")


def main() -> int:
    words = sorted(set(WORDS.split()))
    lib = json.loads(library.LIBRARY_JSON.read_text(encoding="utf-8"))
    rows = {"own": [], "same": [], "kin": [], "code": [], "none": []}
    for w in words:
        if w in lib and library.resolve(w):
            rows["own"].append(w)
        elif str(library.resolve(w) or "").startswith("proc:"):
            rows["code"].append(w)              # a train, a roadster, a helicopter: built by the runtime
        elif library.resolve(w):
            rows["same"].append(f"{w}>{Path(library.resolve(w)).stem}" if not str(library.resolve(w)).startswith("proc:") else f"{w}>code")
        elif PROC.match(w):
            rows["code"].append(w)
        else:
            import os
            os.environ["FS_STANDINS"] = "1"
            k = library.stand_in(w)
            (rows["kin"].append(f"{w}>{k}") if k else rows["none"].append(w))
    n = len(words)
    print(f"{n} everyday words; library {len(lib)} entries; thesaurus {len(thesaurus.SAME)} same + {len(thesaurus.KIN)} kin")
    print(f"  under its own name      {len(rows['own']):4d}  ({100 * len(rows['own']) // n}%)")
    print(f"  under another name      {len(rows['same']):4d}")
    print(f"  built in code           {len(rows['code']):4d}")
    print(f"  by a stand-in           {len(rows['kin']):4d}")
    print(f"  would be made on the spot {len(rows['none']):3d}  ({100 * len(rows['none']) // n}%)")
    if "--missing" in sys.argv:
        print("made on the spot:", ", ".join(rows["none"]))
    else:
        print("another name:", ", ".join(rows["same"]))
        print("stand-in:", ", ".join(rows["kin"]))
        print("made on the spot:", ", ".join(rows["none"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
