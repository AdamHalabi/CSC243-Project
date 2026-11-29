import json
import os
import random

from monster_data import ABILITIES, MONSTERS, TRAINERS, STARTER


MAX_TEAM_SIZE = 4          # most monsters allowed on a team
TAME_THRESHOLD = 0.30      # enemy HP must be at or below 30% to tame
TAME_BASE_CHANCE = 1    # tame chance at exactly 30% HP
DAMAGE_SCALE = 3           # bigger number = less damage in every fight
ENEMY_DAMAGE_MULTIPLIER = 0.7   # enemies deal 70% damage
SAVE_FILE = "save_data.json"

class Ability:
    def __init__(self, name, power, description):
        self.name = name
        self.power = power
        self.description = description

    def calculate_damage(self, attacker, defender, multiplier=1.0):
        raw = self.power * attacker.attack / (defender.defense * DAMAGE_SCALE) * multiplier
        return max(1, int(raw))


class Monster:
    def __init__(self, name, max_hp, attack, defense, description, abilities):
        self.name = name
        self.max_hp = max_hp
        self.hp = max_hp
        self.attack = attack
        self.defense = defense
        self.description = description
        self.abilities = abilities

    def is_fainted(self):
        return self.hp <= 0

    def hp_fraction(self):
        return self.hp / self.max_hp

    def take_damage(self, amount):
        if amount < 0:
            return 0
        dealt = min(amount, self.hp)
        self.hp -= dealt
        return dealt

    def heal_full(self):
        self.hp = self.max_hp

    def can_be_tamed(self):
        return (not self.is_fainted()) and self.hp_fraction() <= TAME_THRESHOLD

    def use_ability(self, ability_index, target, multiplier=1.0):
        if ability_index < 0 or ability_index >= len(self.abilities):
            raise IndexError("No ability at that position.")
        ability = self.abilities[ability_index]
        damage = target.take_damage(ability.calculate_damage(self, target, multiplier))
        return ability, damage


class Trainer:
    def __init__(self, name, monster_names):
        self.name = name
        self.monsters = [create_monster(n) for n in monster_names]


class Player:
    def __init__(self):
        self.collection = {}
        self.team = []
        self.reset()

    def reset(self):
        starter = create_monster(STARTER)
        self.collection = {starter.name: starter}
        self.team = [starter]

    def add_to_collection(self, monster):
        if monster.name in self.collection:
            return False
        self.collection[monster.name] = monster
        return True

    def add_to_team(self, name):
        if name not in self.collection:
            return False, "You don't own that monster."
        monster = self.collection[name]
        if monster in self.team:
            return False, f"{name} is already on your team."
        if len(self.team) >= MAX_TEAM_SIZE:
            return False, f"Your team is full ({MAX_TEAM_SIZE} max). Remove someone first."
        self.team.append(monster)
        return True, f"{name} joined your team."

    def remove_from_team(self, name):
        for monster in self.team:
            if monster.name == name:
                self.team.remove(monster)
                return True, f"{name} was removed from your team."
        return False, f"{name} is not on your team."

    def has_usable_monster(self):
        return any(not m.is_fainted() for m in self.team)

    def heal_all(self):
        for monster in self.collection.values():
            monster.heal_full()

    def sorted_collection_names(self):
        return sorted(self.collection)


class Battle:
    
    def __init__(self, player, enemies, is_trainer):
        self.player = player
        self.enemies = enemies
        self.is_trainer = is_trainer
        self.enemy_index = 0
        self.active = next(m for m in player.team if not m.is_fainted())
        self.needs_forced_switch = False
        self.over = False
        self.result = None

    @property
    def enemy(self):
        return self.enemies[self.enemy_index]

    def player_attack(self, ability_index):
        if self.over:
            return False, ["The battle is already over."]
        try:
            ability, damage = self.active.use_ability(ability_index, self.enemy)
        except IndexError:
            return False, ["That ability doesn't exist."]
        messages = [f"{self.active.name} used {ability.name}! "
                    f"{self.enemy.name} took {damage} damage."]
        messages += self._after_player_move()
        return True, messages

    def switch(self, team_index, forced=False):
        if team_index < 0 or team_index >= len(self.player.team):
            return False, ["That team slot doesn't exist."]
        chosen = self.player.team[team_index]
        if chosen.is_fainted():
            return False, [f"{chosen.name} has fainted and can't fight."]
        if chosen is self.active and not forced:
            return False, [f"{chosen.name} is already in battle."]
        self.active = chosen
        self.needs_forced_switch = False
        messages = [f"Go, {chosen.name}!"]
        if not forced:
            messages += self._enemy_turn()
        return True, messages

    def can_tame(self):
        return (not self.is_trainer) and self.enemy.can_be_tamed()

    def tame(self):
        if self.is_trainer:
            return False, ["You can't tame a trainer's monster!"]
        if not self.enemy.can_be_tamed():
            return False, [f"{self.enemy.name} is too healthy to tame. "
                           f"Weaken it to {int(TAME_THRESHOLD * 100)}% HP or less first."]
        chance = TAME_BASE_CHANCE + (TAME_THRESHOLD - self.enemy.hp_fraction())
        if random.random() < chance:
            is_new = self.player.add_to_collection(self.enemy)
            self.over = True
            self.result = "tamed"
            if is_new:
                return True, [f"You tamed {self.enemy.name}! It was added to your collection."]
            return True, [f"{self.enemy.name} calmed down, but you already have one in your collection."]
        messages = [f"{self.enemy.name} broke free!"]
        messages += self._enemy_turn()
        return True, messages

    def escape(self):
        self.over = True
        self.result = "escaped"
        return True, ["You got away safely."]

    def _after_player_move(self):
        messages = []
        if self.enemy.is_fainted():
            messages.append(f"{self.enemy.name} fainted!")
            if self.enemy_index + 1 < len(self.enemies):
                self.enemy_index += 1
                messages.append(f"The trainer sent out {self.enemy.name}!")
            else:
                self.over = True
                self.result = "win"
                messages.append("You won the battle!")
            return messages
        return self._enemy_turn()

    def _enemy_turn(self):
        enemy = self.enemy
        ability, damage = enemy.use_ability(random.randrange(len(enemy.abilities)), self.active, ENEMY_DAMAGE_MULTIPLIER)
        messages = [f"{enemy.name} used {ability.name}! "
                    f"{self.active.name} took {damage} damage."]
        if self.active.is_fainted():
            messages.append(f"{self.active.name} fainted!")
            if self.player.has_usable_monster():
                self.needs_forced_switch = True
            else:
                self.over = True
                self.result = "lose"
                messages.append("All your monsters have fainted. You lost the battle...")
        return messages



def create_monster(name):
    data = MONSTERS[name]
    abilities = [Ability(a, ABILITIES[a]["power"], ABILITIES[a]["description"])
                 for a in data["abilities"]]
    return Monster(name, data["max_hp"], data["attack"], data["defense"],
                    data["description"], abilities)


def create_random_monster():
    return create_monster(random.choice(list(MONSTERS)))


def create_random_trainer():
    info = random.choice(TRAINERS)
    return Trainer(info["name"], info["monsters"])


def validation():
    problems = []
    if not MONSTERS:
        problems.append("MONSTERS is empty.")
    if STARTER not in MONSTERS:
        problems.append(f"STARTER '{STARTER}' is not in MONSTERS.")
    for name, data in MONSTERS.items():
        for stat in ("max_hp", "attack", "defense"):
            value = data.get(stat)
            if not isinstance(value, int) or value <= 0:
                problems.append(f"Monster '{name}': {stat} must be a positive whole number.")
        if not data.get("abilities"):
            problems.append(f"Monster '{name}' has no abilities.")
        for ability in data.get("abilities", []):
            if ability not in ABILITIES:
                problems.append(f"Monster '{name}' uses unknown ability '{ability}'.")
    for trainer in TRAINERS:
        if not trainer["monsters"]:
            problems.append(f"Trainer '{trainer['name']}' has no monsters.")
        for m in trainer["monsters"]:
            if m not in MONSTERS:
                problems.append(f"Trainer '{trainer['name']}' uses unknown monster '{m}'.")
    return problems

def save_game(player, path=SAVE_FILE):
    data = {
        "collection": player.sorted_collection_names(),
        "team": [m.name for m in player.team],
    }
    try:
        with open(path, "w") as f:
            json.dump(data, f, indent=2)
    except OSError as error:
        return False, f"Could not save the game: {error}"
    return True, f"Game saved to {path}."


def load_game(player, path=SAVE_FILE):

    if not os.path.exists(path):
        return False, f"No save file found ({path}). Starting with current progress."
    try:
        with open(path) as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return False, "The save file is damaged or unreadable. Progress was not changed."

    if not isinstance(data, dict):
        return False, "The save file has the wrong format. Progress was not changed."
    collection_names = data.get("collection")
    team_names = data.get("team")
    if not isinstance(collection_names, list) or not isinstance(team_names, list):
        return False, "The save file is missing data. Progress was not changed."
    for name in collection_names:
        if name not in MONSTERS:
            return False, f"The save file contains an unknown monster '{name}'. Progress was not changed."
    if len(set(team_names)) != len(team_names) or len(team_names) > MAX_TEAM_SIZE:
        return False, "The save file has an invalid team. Progress was not changed."
    for name in team_names:
        if name not in collection_names:
            return False, "The save file has a team monster that isn't in the collection. Progress was not changed."

    player.collection = {name: create_monster(name) for name in collection_names}
    player.team = [player.collection[name] for name in team_names]
    return True, "Game loaded."


def delete_save(path=SAVE_FILE):
    if os.path.exists(path):
        os.remove(path)
