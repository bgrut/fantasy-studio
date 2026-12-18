"""What the library knows by another name (2026-12-14).

The library held some 380 models and eight synonyms, so a sentence that said
"hare", "stag", "sorcerer" or "treasure chest" found nothing and a new mesh was
made on the spot, however close a model already stood on the shelf.

Two tables, kept apart on purpose:

SAME   another word for the very thing the library has (a hare is a rabbit, a
       tome is a spell book). Always applies: `library.resolve` reads it.

KIN    the nearest thing the library has, where the word names something it
       lacks (a miner is played by the engineer in the hard hat, a lion by the
       tiger). A stand-in, said as one in the build notes, and only used where
       the alternative is the fallback mesh engine: once the main engine can
       make the real thing, the real thing is made (`library.stand_in`).

Each value is a tuple of candidates, best first; the first the library can
hand out wins, so a retired or mangled model drops out by itself.
"""
from __future__ import annotations

SAME: dict[str, tuple[str, ...]] = {
    # ── people ──────────────────────────────────────────────────────────────
    "boy": ("kid", "child"), "lad": ("kid",), "youngster": ("kid", "child"), "toddler": ("child",),
    "lady": ("woman",), "gentleman": ("man",), "guy": ("man",), "fellow": ("man",), "villager": ("farmer", "man"),
    "lass": ("girl",), "schoolgirl": ("girl", "anime schoolgirl"),
    "mage": ("wizard",), "sorcerer": ("wizard",), "warlock": ("wizard",), "magician": ("wizard",), "enchanter": ("wizard",),
    "sorceress": ("witch",), "enchantress": ("witch",), "hag": ("witch",),
    "spaceman": ("astronaut",), "cosmonaut": ("astronaut",), "spacewoman": ("astronaut",),
    "woodcutter": ("lumberjack",), "woodsman": ("lumberjack", "ranger"), "logger": ("lumberjack",),
    "fisher": ("fisherman",), "angler": ("fisherman",), "beachcomber": ("hiker", "explorer", "fisherman"), "beach comber": ("hiker", "explorer"), "shell collector": ("hiker", "explorer"),
    "cook": ("chef",), "postie": ("postman",), "mailman": ("postman",), "letter carrier": ("postman",), "mail carrier": ("postman",),
    "shepherdess": ("shepherd",), "herdsman": ("shepherd",), "herder": ("shepherd",),
    "robber": ("bandit", "burglar"), "highwayman": ("bandit",), "brigand": ("bandit",), "thief": ("burglar",), "cat burglar": ("burglar",),
    "alpinist": ("mountaineer", "climber"), "rock climber": ("climber",), "trekker": ("hiker",), "backpacker": ("hiker",),
    "undead": ("zombie", "skeleton"), "walking dead": ("zombie",),
    "norseman": ("viking",), "northman": ("viking",),
    "shinobi": ("ninja",), "lawman": ("sheriff",), "marshal": ("sheriff",),
    "aviator": ("pilot",), "airman": ("pilot",), "friar": ("monk",), "skater": ("skateboarder",),
    "footballer": ("soccer player", "striker"), "goalkeeper": ("robot goalkeeper", "soccer player"),
    "sax player": ("saxophonist",), "android": ("robot",), "droid": ("robot",), "automaton": ("robot",),
    "winemaker": ("vintner",), "apiarist": ("beekeeper",), "smith": ("blacksmith",), "ironsmith": ("blacksmith",),
    "boatman": ("gondolier",), "wayfarer": ("wanderer",), "drifter": ("wanderer",), "vagabond": ("wanderer",),
    "frogman": ("diver",), "scuba diver": ("diver",), "fireman": ("firefighter",),
    "spectre": ("ghost",), "specter": ("ghost",), "phantom": ("ghost",), "spirit": ("ghost",), "apparition": ("ghost",),
    # ── animals ─────────────────────────────────────────────────────────────
    "hare": ("rabbit", "bunny"), "pup": ("dog",), "mutt": ("dog",), "sheepdog": ("border collie", "dog"), "collie": ("border collie",),
    "stag": ("deer", "elk"), "doe": ("deer",), "fawn": ("deer",), "buck": ("deer",),
    "cow": ("cattle",), "cows": ("cattle",), "bull": ("cattle",), "ox": ("cattle",), "oxen": ("cattle",), "steer": ("cattle",), "calf": ("cattle",),
    "lamb": ("sheep",), "ewe": ("sheep",), "ram": ("sheep", "mountain goat"), "billy goat": ("goat",), "kid goat": ("goat",),
    "unicorn": ("horse",), "pegasus": ("horse",), "pony": ("horse",), "mustang": ("horse",), "bronco": ("horse",), "warhorse": ("horse",), "war horse": ("horse",), "destrier": ("horse",),
    "mare": ("horse",), "stallion": ("horse",), "steed": ("horse",), "foal": ("horse",), "colt": ("horse",),
    "tyrannosaurus": ("t-rex",), "tyrannosaur": ("t-rex",), "t rex": ("t-rex",), "trex": ("t-rex",),
    "brown bear": ("grizzly", "bear"), "black bear": ("bear",), "ape": ("gorilla", "monkey"), "chimp": ("monkey",), "chimpanzee": ("monkey",),
    "dromedary": ("camel",), "bat": ("cave bat",), "seagull": ("gull",), "sea gull": ("gull",), "raven": ("crow",),
    "honeybee": ("bee",), "bumblebee": ("bee",), "turtle": ("sea turtle",), "serpent": ("snake",), "viper": ("snake",), "cobra": ("snake",),
    "croc": ("crocodile",), "porpoise": ("dolphin",), "great white": ("shark",), "lightning bug": ("firefly",), "glow worm": ("firefly",),
    # ── things ──────────────────────────────────────────────────────────────
    "treasure chest": ("gold chest", "captain's chest"), "chest": ("gold chest", "captain's chest"), "strongbox": ("gold chest",),
    "chest of gold": ("gold chest",), "treasure": ("gold chest",), "loot": ("gold chest",),
    "gemstone": ("gem", "jewel"), "jewels": ("jewel", "gem"), "precious stone": ("gem",),
    "tome": ("spell book",), "spellbook": ("spell book",), "grimoire": ("spell book",), "book of spells": ("spell book",),
    "parchment": ("scroll",), "manuscript": ("scroll",),
    "keg": ("barrel", "cask"), "boulders": ("boulder",), "stones": ("stone", "rock"),
    "toadstool": ("mushrooms",), "toadstools": ("mushrooms",), "mushroom": ("mushrooms",), "fungus": ("mushrooms",), "fungi": ("mushrooms",),
    "blossom": ("flower",), "bloom": ("flower",), "wildflower": ("wildflowers", "flower"), "daisy": ("flower",), "rose": ("flower",), "tulip": ("flower",),
    "herb": ("healing herb",), "herbs": ("healing herb",), "medicinal herb": ("healing herb",),
    "seashell": ("shell",), "sea shell": ("shell",), "conch": ("shell",),
    "kindling": ("firewood",), "sticks": ("firewood",), "timber": ("logs", "firewood"), "log": ("logs",), "plank": ("wood plank",), "planks": ("wood plank",), "board": ("wood plank",),
    "idol": ("jade idol",), "statuette": ("jade idol",), "figurine": ("jade idol",), "mask": ("golden mask",),
    "painting": ("the painting", "stolen painting"), "canvas": ("the painting",),
    "bone": ("bone fragment",), "bones": ("bone fragment",), "fossil": ("bone fragment",),
    "can": ("tin can",), "cans": ("tin can",), "candy": ("sweet", "gumdrop"), "candies": ("sweet", "gumdrop"), "sweets": ("sweet",), "bonbon": ("sweet",),
    "cake": ("cupcake",), "muffin": ("cupcake",), "pastry": ("cupcake",),
    "berries": ("berry",), "blueberry": ("berry",), "strawberry": ("berry",), "raspberry": ("berry",), "grapes": ("grape",),
    "grain": ("wheat", "grain sack"), "banner": ("flag",), "pennant": ("flag",),
    "bonfire": ("campfire",), "camp fire": ("campfire",), "fir tree": ("fir",), "pine tree": ("conifer", "fir"), "pine": ("conifer", "fir"),
    "oak tree": ("oak",), "palm tree": ("palm",), "cactuses": ("cacti", "cactus"), "tree stump": ("stump",),
    "candle": ("candlestick",), "candles": ("candlestick",), "candelabra": ("candlestick",),
    "ruby": ("the ruby", "gem"), "emerald": ("gem",), "sapphire": ("gem",), "opal": ("gem",), "amethyst": ("crystal", "gem"), "quartz": ("crystal",),
    "blade": ("sword",), "broadsword": ("sword",), "longsword": ("sword",), "sabre": ("sword",), "saber": ("sword",),
    "lorry": ("truck",), "pickup truck": ("ford f-150", "truck"), "pickup": ("ford f-150", "truck"), "cab": ("taxi",),
    "sloop": ("sailboat",), "yacht": ("sailboat",), "dinghy": ("boat",), "rowboat": ("boat",), "skiff": ("boat",),
    "aeroplane": ("plane",), "airplane": ("plane",), "aircraft": ("plane",), "biplane": ("crop duster", "plane"),
    "wagon": ("carriage", "handcart"), "stagecoach": ("carriage",), "coach": ("carriage",), "barrow": ("handcart",), "wheelbarrow": ("handcart",),
}

KIN: dict[str, tuple[str, ...]] = {
    # ── people: trades ──────────────────────────────────────────────────────
    "miner": ("engineer",), "gold miner": ("engineer",), "coal miner": ("engineer",), "prospector": ("engineer", "explorer"),
    "tunneller": ("engineer",), "tunneler": ("engineer",), "builder": ("engineer",), "construction worker": ("engineer",),
    "mechanic": ("engineer",), "electrician": ("engineer",), "plumber": ("engineer",), "welder": ("engineer",), "worker": ("engineer",),
    "technician": ("engineer", "scientist"), "inventor": ("scientist", "engineer"),
    "sailor": ("fisherman",), "seaman": ("fisherman",), "deckhand": ("fisherman",), "mariner": ("fisherman",), "whaler": ("fisherman",),
    "pirate": ("pirate captain",), "buccaneer": ("pirate captain",), "corsair": ("pirate captain",), "privateer": ("pirate captain",),
    "swashbuckler": ("pirate captain",), "sea captain": ("pirate captain", "fisherman"), "smuggler": ("pirate captain", "bandit"),
    "doctor": ("scientist",), "nurse": ("scientist",), "surgeon": ("scientist",), "medic": ("scientist",), "vet": ("scientist",),
    "chemist": ("scientist",), "professor": ("scientist",), "researcher": ("scientist",), "biologist": ("botanist", "scientist"),
    "geologist": ("explorer", "scientist"), "archaeologist": ("explorer",), "archeologist": ("explorer",), "adventurer": ("explorer",),
    "treasure hunter": ("explorer",), "tomb raider": ("explorer",), "surveyor": ("explorer",), "naturalist": ("botanist", "explorer"),
    "merchant": ("vendor",), "shopkeeper": ("vendor",), "trader": ("vendor", "caravan leader"), "peddler": ("vendor",), "stallholder": ("vendor",),
    "innkeeper": ("barista", "vendor"), "bartender": ("barista",), "waiter": ("barista",), "waitress": ("barista",), "tavern keeper": ("barista",),
    "butcher": ("chef",), "pastry chef": ("baker", "chef"), "confectioner": ("baker",),
    "peasant": ("farmer",), "farmhand": ("farmer",), "rancher": ("cowboy", "farmer"), "cowgirl": ("cowboy",), "wrangler": ("cowboy",),
    "gunslinger": ("cowboy", "outlaw"), "trapper": ("hunter",), "poacher": ("hunter",), "tracker": ("ranger", "hunter"),
    "forester": ("ranger", "lumberjack"), "gamekeeper": ("ranger",), "zookeeper": ("ranger", "keeper"), "zoo keeper": ("ranger", "keeper"), "animal keeper": ("ranger",), "warden": ("ranger",), "park ranger": ("ranger",), "scout": ("ranger", "hiker"),
    "tourist": ("photographer", "hiker"), "reporter": ("photographer",), "journalist": ("photographer",), "cameraman": ("photographer",),
    "spy": ("detective",), "secret agent": ("detective",), "agent": ("detective",), "inspector": ("detective",), "investigator": ("detective", "paranormal investigator"),
    "policeman": ("sheriff",), "police officer": ("sheriff",), "cop": ("sheriff",), "constable": ("sheriff",), "deputy": ("sheriff",),
    "trooper": ("soldier",), "marine": ("soldier",),
    "commando": ("soldier",), "mercenary": ("soldier", "bandit"), "rebel": ("soldier", "bandit"),
    "gangster": ("thug",), "mobster": ("thug",), "hoodlum": ("thug",), "henchman": ("thug",), "bully": ("thug",), "kidnapper": ("thug", "burglar"),
    "musician": ("saxophonist",), "busker": ("saxophonist",), "trumpeter": ("saxophonist",), "jazzman": ("saxophonist",),
    "priest": ("monk", "pilgrim"), "nun": ("pilgrim",), "abbot": ("monk",), "hermit": ("pilgrim", "monk"), "prophet": ("pilgrim",),
    "bedouin": ("nomad", "caravan leader"), "camel driver": ("caravan leader",), "desert trader": ("caravan leader",),
    "racer": ("street racer",), "racing driver": ("street racer",), "biker": ("street racer", "courier"), "motorcyclist": ("courier", "street racer"),
    "delivery driver": ("courier",), "messenger": ("courier",), "paperboy": ("kid", "courier"),
    "student": ("kid", "girl"), "schoolboy": ("kid",), "orphan": ("child", "kid"), "urchin": ("kid",),
    "athlete": ("soccer player",), "sprinter": ("soccer player",), "jogger": ("soccer player", "hiker"),
    "hostage": ("man", "woman", "wanderer"), "prisoner": ("wanderer", "farmer", "man"), "captive": ("wanderer", "man"), "civilian": ("man", "woman"), "victim": ("man", "woman"), "bystander": ("man", "woman"),
    "castaway": ("castaway", "wanderer"), "survivor": ("castaway", "wanderer"), "refugee": ("wanderer",), "traveller": ("wanderer",), "traveler": ("wanderer",),
    "gardener": ("gardener",), "florist": ("gardener", "botanist"), "herbalist": ("botanist",),
    "vigilante": ("superhero",), "caped crusader": ("superhero",),
    # ── people: of story and legend ─────────────────────────────────────────
    "king": ("prince",), "emperor": ("prince",), "lord": ("prince",), "duke": ("prince",), "nobleman": ("prince",), "sultan": ("prince",),
    "queen": ("princess",), "empress": ("princess",), "duchess": ("princess",), "noblewoman": ("princess",), "maiden": ("princess", "girl"),
    "warrior": ("knight", "viking"), "paladin": ("knight",), "crusader": ("knight",), "templar": ("knight",), "champion": ("knight", "gladiator"),
    "squire": ("knight",), "cavalier": ("knight",), "man-at-arms": ("knight",), "swordsman": ("knight", "samurai"),
    "barbarian": ("viking",), "raider": ("viking",), "berserker": ("viking",), "chieftain": ("viking",),
    "legionary": ("gladiator",), "centurion": ("gladiator",), "roman soldier": ("gladiator",), "spartan": ("gladiator",),
    "assassin": ("ninja",), "rogue": ("ninja", "burglar"), "shogun": ("samurai",), "daimyo": ("samurai",),
    "elf": ("archer",), "bowman": ("archer",), "marksman": ("archer",), "robin hood": ("archer",),
    "dwarf": ("blacksmith",), "druid": ("wizard",), "alchemist": ("wizard", "scientist"), "necromancer": ("wizard",), "shaman": ("wizard",),
    "orc": ("goblin",), "troll": ("goblin",), "ogre": ("goblin",), "imp": ("goblin",), "gremlin": ("goblin",), "kobold": ("goblin",),
    "mummy": ("zombie", "skeleton"), "ghoul": ("zombie",), "lich": ("skeleton",), "revenant": ("skeleton", "zombie"),
    "cyborg": ("robot",), "mech": ("robot",),
    # ── animals ─────────────────────────────────────────────────────────────
    "lion": ("tiger",), "lioness": ("tiger",), "panther": ("snow leopard", "tiger"), "leopard": ("snow leopard", "cheetah"),
    "jaguar": ("snow leopard", "cheetah"), "cougar": ("snow leopard", "tiger"), "puma": ("snow leopard",), "lynx": ("snow leopard", "cat"),
    "bobcat": ("snow leopard", "cat"), "wildcat": ("cat",), "big cat": ("tiger",),
    "coyote": ("wolf", "fox"), "jackal": ("fox", "wolf"), "hyena": ("wolf",), "dingo": ("wolf", "dog"), "husky": ("wolf", "dog"), "sled dog": ("wolf", "dog"),
    "donkey": ("horse",), "mule": ("horse",), "zebra": ("horse",), "llama": ("camel", "goat"), "alpaca": ("goat", "sheep"),
    "bison": ("cattle",), "buffalo": ("cattle",), "yak": ("cattle",), "musk ox": ("cattle",),
    "reindeer": ("elk", "deer"), "caribou": ("elk",), "antelope": ("gazelle",), "impala": ("gazelle",), "springbok": ("gazelle",), "ibex": ("mountain goat",),
    "rat": ("mouse",), "hamster": ("mouse",), "vole": ("mouse",), "shrew": ("mouse",), "gerbil": ("mouse",),
    "badger": ("otter", "beaver"), "weasel": ("otter",), "ferret": ("otter",), "stoat": ("otter",), "mink": ("otter",), "marten": ("otter",),
    "raccoon": ("otter", "fox"), "muskrat": ("beaver",), "porcupine": ("hedgehog",),
    # (2026-12-17) a squirrel was played by a wolf: red, bushy-tailed and quick is the fox, drawn at a squirrel's size
    "squirrel": ("fox", "rabbit"), "chipmunk": ("mouse", "fox"), "giraffe": ("horse", "deer"),
    "skunk": ("otter", "fox", "cat"), "mole": ("mouse", "hedgehog"), "mongoose": ("otter", "fox"), "meerkat": ("otter", "fox"),
    "orangutan": ("gorilla", "monkey"), "baboon": ("monkey",), "lemur": ("monkey",),
    "dinosaur": ("t-rex",), "raptor": ("t-rex",), "velociraptor": ("t-rex",), "allosaurus": ("t-rex",),
    "alligator": ("crocodile",), "caiman": ("crocodile",), "lizard": ("crocodile",), "iguana": ("crocodile",), "komodo dragon": ("crocodile",),
    "eagle": ("hawk",), "falcon": ("hawk",), "kestrel": ("hawk",), "buzzard": ("hawk",), "vulture": ("hawk", "crow"),
    "osprey": ("hawk",), "magpie": ("crow",), "blackbird": ("crow",), "jackdaw": ("crow",), "rook": ("crow",),
    "albatross": ("gull",), "tern": ("gull",), "pelican": ("gull",), "macaw": ("parrot",), "cockatoo": ("parrot",), "toucan": ("parrot",),
    "moth": ("butterfly",), "wasp": ("bee",), "hornet": ("bee",), "dragonfly": ("firefly", "butterfly"),
    "tortoise": ("sea turtle",), "orca": ("dolphin", "whale"), "killer whale": ("dolphin", "whale"), "sea lion": ("seal",), "walrus": ("seal",),
    "eel": ("snake",), "toad": ("frog",), "salmon": ("fish",), "trout": ("fish",), "tuna": ("fish",), "carp": ("fish",), "koi": ("fish",),
    "cod": ("fish",), "piranha": ("fish",), "goldfish": ("fish",), "kraken": ("sea monster",), "leviathan": ("sea monster", "whale"),
    "wyvern": ("dragon",), "drake": ("dragon",), "wyrm": ("dragon",), "hydra": ("dragon", "sea monster"),
    # ── things ──────────────────────────────────────────────────────────────
    "lantern": ("lamp",), "torch": ("lamp",), "oil lamp": ("lamp",), "crate": ("barrel",), "box": ("barrel",),
    "letter": ("scroll",), "note": ("scroll",), "document": ("scroll",), "diary": ("spell book", "scroll"), "journal": ("spell book", "scroll"),
    "book": ("spell book",), "ledger": ("spell book",), "bible": ("spell book",),
    "artifact": ("jade idol", "golden mask"), "artefact": ("jade idol", "golden mask"), "trophy": ("jade idol",), "totem": ("jade idol",),
    "crown": ("golden mask", "jewel"), "necklace": ("jewel",), "ring": ("jewel",), "amulet": ("jewel", "gem"), "pendant": ("jewel",),
    "orb": ("glowing crystal", "crystal"), "shard": ("glass shard", "crystal"),
    "fruit": ("apple",), "pear": ("apple",), "peach": ("apple",), "orange": ("apple",), "vegetable": ("carrot", "turnip"),
    "potato": ("turnip",), "beet": ("turnip",), "radish": ("turnip", "carrot"), "squash": ("pumpkin",), "melon": ("pumpkin",),
    "nut": ("acorn",), "chestnut": ("acorn",), "hazelnut": ("acorn",), "pinecone": ("acorn",),
    "supplies": ("supply cache",), "provisions": ("supply cache",), "rations": ("supply cache",), "backpack": ("supply cache",), "satchel": ("purse", "supply cache"),
    "wallet": ("purse",), "pouch": ("purse",), "handbag": ("purse",),
    "medicine": ("cure", "healing herb"), "antidote": ("cure", "healing herb"), "remedy": ("cure", "healing herb"),
    "tool": ("repair tool",), "wrench": ("repair tool",), "spanner": ("repair tool",), "hammer": ("repair tool",), "toolbox": ("repair tool",),
    "spare part": ("repair part",), "gear": ("repair part",), "cog": ("repair part",), "component": ("repair part",),
    "van": ("truck",), "jeep": ("truck", "car"), "suv": ("car",), "limousine": ("car",), "buggy": ("go-kart",),
    "canoe": ("boat",), "kayak": ("boat",), "raft": ("boat",), "ferry": ("ship", "boat"), "frigate": ("galleon", "ship"), "schooner": ("sailboat", "ship"),
    "jet": ("space fighter", "plane"), "fighter jet": ("space fighter", "plane"), "glider": ("plane",), "spaceship": ("space fighter",), "starship": ("space fighter",),
    "cart": ("handcart",), "trolley": ("handcart",), "sled": ("handcart",),
}


def _forms(word: str):
    """the word, then its singular: 'hares' asks as 'hare', 'berries' as 'berry', 'wolves' as 'wolf'."""
    w = (word or "").strip().lower()
    yield w
    if w.endswith("ies") and len(w) > 4:
        yield w[:-3] + "y"
    if w.endswith("ves") and len(w) > 4:
        yield w[:-3] + "f"
    if w.endswith("es") and len(w) > 3:
        yield w[:-2]
    if w.endswith("s") and not w.endswith("ss") and len(w) > 3:
        yield w[:-1]
    if w.endswith("men") and len(w) > 4:
        yield w[:-3] + "man"


def same(word: str) -> tuple[str, ...]:
    """Library kinds that ARE this word, best first; () when the table has none."""
    for f in _forms(word):
        if f in SAME:
            return SAME[f]
    return ()


def kin(word: str) -> tuple[str, ...]:
    """Library kinds that could stand in for this word, best first; () when the table has none."""
    for f in _forms(word):
        if f in KIN:
            return KIN[f]
    return ()


# ── (2026-12-14, night) the CC0 props from tools/cc0_library.py, by their other names ──────────
SAME.update({
    "spade": ("shovel",), "pick": ("pickaxe",), "pickax": ("pickaxe",), "mattock": ("pickaxe",), "hand axe": ("hatchet", "axe"),
    "woodcutter's axe": ("axe",), "battle axe": ("axe",), "battleaxe": ("axe",),
    "spanner": ("wrench", "repair tool"), "saw": ("handsaw",), "hammer": ("sledgehammer", "repair tool"), "mallet": ("sledgehammer",),
    "power drill": ("drill",), "tool box": ("toolbox",), "tool kit": ("toolbox",), "toolkit": ("toolbox",),
    "fuel can": ("jerrycan",), "petrol can": ("jerrycan",), "gas can": ("jerrycan",), "jerry can": ("jerrycan",),
    "fuel": ("jerrycan",), "petrol": ("jerrycan",), "gasoline": ("jerrycan",), "diesel": ("jerrycan",), "canister": ("jerrycan",),
    "gas cylinder": ("propane tank",), "gas bottle": ("propane tank",), "gas tank": ("propane tank",),
    "luggage": ("suitcase",), "trunk": ("suitcase",), "tire": ("tyre",), "wheel": ("tyre",),
    "torch": ("flashlight", "lamp"), "field glasses": ("binoculars",), "watch": ("pocket watch",), "stopwatch": ("pocket watch",),
    "transmitter": ("radio",), "wireless": ("radio",), "walkie-talkie": ("radio",), "stereo": ("boombox",), "ghetto blaster": ("boombox",),
    "loudhailer": ("megaphone",), "bullhorn": ("megaphone",), "magnifier": ("magnifying glass",),
    "first aid kit": ("medkit",), "first-aid kit": ("medkit",), "medical kit": ("medkit",), "med kit": ("medkit",), "medicine": ("medkit",),
    "bandages": ("medkit",), "flask": ("thermos",), "wellies": ("boots",), "wellingtons": ("boots",), "galoshes": ("boots",),
    "life ring": ("lifebuoy",), "lifebelt": ("lifebuoy",), "life preserver": ("lifebuoy",),
    "warhammer": ("war hammer",), "samurai sword": ("katana",), "handgun": ("pistol",), "gun": ("pistol", "rifle"),
    "hand grenade": ("grenade",), "pastry": ("croissant",), "bananas": ("banana",), "wine bottle": ("bottle",), "wine": ("bottle",),
    "chalice": ("goblet",), "teapot": ("tea set",), "tea pot": ("tea set",), "teacup": ("tea set",), "urn": ("vase",), "pitcher": ("jug",),
    "cooking pot": ("pot",), "soccer ball": ("football",), "ball": ("football",), "american football": ("rugby ball",),
    "chessboard": ("chess set",), "chess board": ("chess set",), "controller": ("gamepad",), "joystick": ("gamepad",),
    "gnome": ("garden gnome",), "toy duck": ("rubber duck",), "seat": ("chair",), "couch": ("sofa",), "settee": ("sofa",),
    "cupboard": ("cabinet",), "dresser": ("cabinet",), "wardrobe": ("cabinet",), "bed": ("four-poster bed",),
    "tv": ("television",), "telly": ("television",), "computer": ("laptop",), "box": ("crate", "barrel"), "wooden crate": ("crate",),
    "hydrant": ("fire hydrant",), "bin": ("trash can",), "dustbin": ("trash can",), "garbage can": ("trash can",), "rubbish bin": ("trash can",),
    "lamp post": ("street lamp",), "lamppost": ("street lamp",), "streetlight": ("street lamp",), "streetlamp": ("street lamp",),
    "barrier": ("road barrier",), "roadblock": ("road barrier",), "bust": ("marble bust",), "potato": ("sweet potato", "turnip"),
    "cake": ("chocolate cake", "cupcake"),
})
KIN.update({
    "bag": ("sack",), "backpack": ("sack", "suitcase"), "rucksack": ("sack",), "briefcase": ("suitcase",),
    "bread": ("croissant",), "loaf": ("croissant",), "bun": ("croissant",), "tomahawk": ("hatchet",), "cleaver": ("hatchet",),
    "club": ("mace",), "flail": ("mace",), "morning star": ("mace",), "knife": ("dagger",), "blade": ("dagger", "sword"),
    "revolver": ("pistol",), "musket": ("rifle",), "shotgun": ("rifle",), "blunderbuss": ("rifle",), "bomb": ("grenade",),
    "dynamite": ("grenade",), "spyglass": ("binoculars",), "telescope": ("binoculars",), "guitar": ("ukulele",), "lute": ("ukulele",),
    "banjo": ("ukulele",), "violin": ("ukulele",), "cup": ("goblet",), "mug": ("goblet",), "ladle": ("spoon",),
    "armchair": ("chair",), "throne": ("chair",), "desk": ("table",), "workbench": ("table",), "counter": ("table",),
    "wine glass": ("goblet",), "lime": ("lemon",), "orange": ("lemon", "apple"), "mango": ("pear",), "peach": ("pear", "apple"),
    "garlic": ("onion",), "sword and shield": ("shield",), "buckler": ("shield",), "phone": ("radio",), "telephone": ("radio",),
    "walkie talkie": ("radio",), "clipboard": ("laptop",), "bollard": ("road barrier",), "statue": ("gothic statue",),
    "monument": ("gothic statue", "horse statue"), "water bottle": ("thermos",), "canteen": ("thermos",),
})
