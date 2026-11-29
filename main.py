from monster_data import MONSTERS, TRAINERS
import game_logic as gl

BACK = "back"

def choose_from_menu(title, options, allow_back=True, keys=None):
    keys = keys if keys is not None else options
    while True:
        print(f"\n=== {title} ===")
        for number, option in enumerate(options, start=1):
            print(f"{number}. {option}")
        if allow_back:
            print("(type 'back' to go back)")
        choice = input("> ").strip()
        if allow_back and choice.lower() == BACK:
            return None
        if choice.isdigit() and 1 <= int(choice) <= len(options):
            return int(choice) - 1
        for index, key in enumerate(keys):
            if choice.lower() == key.lower():
                return index
        print("Invalid choice. Type one of the numbers or names shown.")

def confirm(question):
    """Ask a yes/no question. Returns True for yes, False for no."""
    while True:
        answer = input(f"{question} (y/n): ").strip().lower()
        if answer in ("y"):
            return True
        if answer in ("n"):
            return False
        print("Please type yes or no.")


def print_lines(lines):
    for line in lines:
        print(line)


def hp_bar(monster, width=20):
    filled = int(round(monster.hp_fraction() * width))
    return "[" + "#" * filled + "-" * (width - filled) + f"] {monster.hp}/{monster.max_hp}"

def show_monster_details(monster):
    print(f"\n--- {monster.name} ---")
    print(monster.description)
    print(f"HP: {monster.max_hp}   Attack: {monster.attack}   "
          f"Defense: {monster.defense}")
    print("Abilities:")
    for ability in monster.abilities:
        print(f"  - {ability.name} (power {ability.power}): {ability.description}")


def collection_menu(player):
    while True:
        all_names = sorted(MONSTERS)
        print(f"\n=== Collection ({len(player.collection)}/{len(all_names)} collected) ===")
        for number, name in enumerate(all_names, start=1):
            shown = name if name in player.collection else "???"
            print(f"{number}. {shown}")
        choice = input("Type a monster's name to read about it (or 'back'): ").strip()
        if choice.lower() == BACK:
            return

        match = next((n for n in player.collection if n.lower() == choice.lower()), None)
        if match is None:
            print("You haven't collected a monster with that name.")
        else:
            show_monster_details(player.collection[match])

def show_team(player):
    print(f"\nYour team ({len(player.team)}/{gl.MAX_TEAM_SIZE}):")
    if not player.team:
        print("  (empty)")
    for number, monster in enumerate(player.team, start=1):
        print(f"  {number}. {monster.name}  HP {monster.hp}/{monster.max_hp}")


def team_menu(player):
    while True:
        show_team(player)
        choice = choose_from_menu("Team", ["Add a monster", "Remove a monster"])
        if choice is None:
            return
        if choice == 0:
            available = [n for n in player.sorted_collection_names()
                         if player.collection[n] not in player.team]
            if not available:
                print("You have no other monsters to add.")
                continue
            picked = choose_from_menu("Add which monster?", available)
            if picked is not None:
                print(player.add_to_team(available[picked])[1])
        else:
            if not player.team:
                print("Your team is empty.")
                continue
            names = [m.name for m in player.team]
            picked = choose_from_menu("Remove which monster?", names)
            if picked is not None:
                print(player.remove_from_team(names[picked])[1])


def show_battle_status(battle):
    print("\n" + "-" * 40)
    print(f"Enemy:  {battle.enemy.name}  {hp_bar(battle.enemy)}")
    print(f"You:    {battle.active.name}  {hp_bar(battle.active)}")
    if battle.can_tame():
        print(f"** {battle.enemy.name} is weak enough to tame! **")
    print("-" * 40)


def attack_menu(battle):
    """Returns True if an attack was used (turn taken), False if player went back."""
    names = [f"{a.name} (power {a.power})" for a in battle.active.abilities]
    keys = [a.name for a in battle.active.abilities]
    choice = choose_from_menu("Choose an ability", names, keys=keys)
    if choice is None:
        return False
    print_lines(battle.player_attack(choice)[1])
    return True


def switch_menu(battle, forced=False):
    """Pick a team monster to switch to. When forced, the player can't go back."""
    team = battle.player.team
    labels = [f"{m.name}  HP {m.hp}/{m.max_hp}" + ("  (fainted)" if m.is_fainted() else "")
              for m in team]
    keys = [m.name for m in team]
    while True:
        choice = choose_from_menu("Switch to which monster?", labels,
                                  allow_back=not forced, keys=keys)
        if choice is None:
            return False
        took_turn, messages = battle.switch(choice, forced=forced)
        print_lines(messages)
        if took_turn:
            return True


def run_battle(player, enemies, is_trainer, intro):
    if not player.has_usable_monster():
        print("You have no usable monsters on your team. Add one in the Team menu.")
        return
    battle = gl.Battle(player, enemies, is_trainer)
    print(f"\n{intro}")
    print(f"Go, {battle.active.name}!")

    while not battle.over:
        if battle.needs_forced_switch:
            switch_menu(battle, forced=True)
            continue
        show_battle_status(battle)
        choice = choose_from_menu("Battle", ["Attack", "Switch", "Tame", "Escape"])
        if choice is None:
            if confirm("Leave the battle?"):
                print_lines(battle.escape()[1])
            continue
        if choice == 0:
            attack_menu(battle)
        elif choice == 1:
            switch_menu(battle)
        elif choice == 2:
            print_lines(battle.tame()[1])
        else:
            print_lines(battle.escape()[1])

    if battle.result == "lose":
        print("You blacked out and return to the main menu.")
    player.heal_all()


def battle_menu(player):
    choice = choose_from_menu("Battle", ["Fight a random monster", "Fight a trainer"])
    if choice is None:
        return
    if choice == 0:
        wild = gl.create_random_monster()
        run_battle(player, [wild], False, f"A wild {wild.name} appeared!")
    else:
        trainer = gl.create_random_trainer()
        run_battle(player, trainer.monsters, True,
                   f"{trainer.name} wants to battle! They send out {trainer.monsters[0].name}!")


def show_help():
    print(f"""
=== Help ===
Battle   : Fight a random monster or a trainer. In a fight you can:
             Attack - use one of your monster's abilities
             Switch - swap to another monster on your team (uses your turn)
             Tame   - try to tame a random monster once its HP is at or
                      below {int(gl.TAME_THRESHOLD * 100)}% (random monsters only)
             Escape - leave the battle
Team     : Choose up to {gl.MAX_TEAM_SIZE} collected monsters to fight with.
Collection: See every monster. Only collected ones can be read about;
            the rest show as ???. Type a name to read its stats and abilities.
Save/Load: Save your collection and team to a file, or load them back.
Reset    : Erase all progress and start over.
Tip      : Type 'back' in any menu to go back. You lose a battle when all
           your team's monsters reach 0 HP. Everyone is healed after a battle.""")


def reset_progress(player):
    if confirm("This erases ALL progress and deletes your save file. Are you sure?"):
        player.reset()
        gl.delete_save()
        print("Progress reset. You start again with your starter monster.")
    else:
        print("Reset cancelled. Nothing was changed.")


def main():
    problems = gl.validation()
    if problems:
        print("There are problems in monster_data.py:")
        print_lines(f"  - {p}" for p in problems)
        return

    player = gl.Player()
    print("Welcome to the Monster Game!")
    print(gl.load_game(player)[1])

    options = ["Battle", "Team", "Collection", "Help",
               "Save Game", "Load Game", "Reset Progress", "Quit"]
    while True:
        choice = choose_from_menu("Main Menu", options, allow_back=False)
        name = options[choice]
        if name == "Battle":
            battle_menu(player)
        elif name == "Team":
            team_menu(player)
        elif name == "Collection":
            collection_menu(player)
        elif name == "Help":
            show_help()
        elif name == "Save Game":
            print(gl.save_game(player)[1])
        elif name == "Load Game":
            print(gl.load_game(player)[1])
        elif name == "Reset Progress":
            reset_progress(player)
        else:  # Quit
            if confirm("Save before quitting?"):
                print(gl.save_game(player)[1])
            print("Goodbye!")
            return


if __name__ == "__main__":
    main()
