
ABILITIES = {
    "Tackle": {
        "power": 40,
        "description": "A basic full-body charge.",
    },
    "Scratch": {
        "power": 40,
        "description": "A qucik swipe using claws.",
    },
    "Spark": {
        "power": 55,
        "description": "A small jolt of electricity.",
    },
    "Needle Throw": {
        "power": 50,
        "description": "Expels several needles from its body.",
    },
    "Rock Toss": {
        "power": 60,
        "description": "Hurls a chunk of stone.",
    },
    "Ground pound": {
        "power": 70,
        "description": "Strikes at the ground, causing a massive shockwave.",
    }
}

MONSTERS = {
    "Shockat": {
        "max_hp": 35,
        "attack": 12,
        "defense": 8,
        "description": "A tiny charged feline.",
        "abilities": ["Scratch", "Spark"],
    },
    "Hedgehag": {
        "max_hp": 40,
        "attack": 10,
        "defense": 11,
        "description": "Small, four-legged creature with dark grey skin and a back covered in brown spines.",
        "abilities": ["Tackle", "Needle Throw"],
    },
    "Pebblor": {
        "max_hp": 45,
        "attack": 11,
        "defense": 13,
        "description": "A sturdy walking pile of rocks.",
        "abilities": ["Tackle", "Rock Toss"],
    },
    "Bearbot": {
        "max_hp": 60,
        "attack": 12,
        "defense": 13,
        "description": "A massive, terrifying robotic bear.",
        "abilities": ["Tackle", "Ground pound", "Rock Toss"],
    }
}


TRAINERS = [
    {"name": "Trainer Zahi", "monsters": ["Shockat", "Pebblor"]},
    {"name": "Trainer Rasha", "monsters": ["Pebblor", "Shockat", "Hedgehag"]},
    {"name": "Trainer Zahraa", "monsters": ["Pebblor", "Shockat", "Hedgehag", "Bearbot"]}
]

STARTER = "Shockat"
