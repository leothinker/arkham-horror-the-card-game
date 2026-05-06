"""Minimal playable MVP: Roland Banks vs. Library Study (1 enemy)."""

from __future__ import annotations

from src.engine.game import (
    GameState, Investigator, Location, Enemy, Card, ChaosBag,
    Phase, ActionType
)
from src.engine.skill_test import SkillTest, SkillTestResolver, SkillTestResult
from src.engine.exceptions import InvalidActionError


def create_mvp_game() -> GameState:
    """Create the MVP: Roland Banks vs. Library Study with 1 Ghoul."""
    # Create investigator - Roland Banks
    roland = Investigator(
        name="Roland Banks",
        code="01001",
        health=9,
        sanity=5,
        resources=4,
        actions=3,
        combat=3,
        intellect=3,
        willpower=2,
        agility=2,
    )

    # Create location
    library = Location(
        name="Library",
        code="core_l01",
        clues=3,
    )
    study = Location(
        name="Study",
        code="core_l02",
        clues=2,
    )
    hallway = Location(
        name="Hallway",
        code="core_l03",
        clues=1,
    )

    # Connect locations (library is starting location)
    library.add_connection(hallway)
    hallway.add_connection(study)

    # Create enemy - 2-health Ghoul
    ghoul = Enemy(
        name="Ghoul",
        code="core_e01",
        health=2,
        damage=1,
        sanity_damage=1,
        willpower=2,
    )

    # Place ghoul in library
    library.enemies.append(ghoul)
    ghoul.engaged_investigator = roland

    # Create simple deck (just for MVP, 30 cards for playability)
    machete = Card(
        name="Machete",
        code="core_x01",
        cost=3,
        card_type="asset",
        traits=["Weapon", "Melee"],
        text="Fight: +1 combat. Deals +1 damage.",
        uses=3,
    )
    emergency = Card(
        name="Emergency Aid",
        code="core_x02",
        cost=2,
        card_type="event",
        text="Heal 2 damage.",
    )
    flashlight = Card(
        name="Flashlight",
        code="core_x03",
        cost=1,
        card_type="asset",
        traits=["Item"],
        text="Investigate: +2 intellect.",
        uses=2,
    )

    # Build a simple deck
    deck = [machete, machete, emergency, emergency, flashlight, flashlight]
    for _ in range(5):
        deck.append(Card(name="Insight", code="core_s01", cost=1, card_type="skill", text="+1 intellect"))
        deck.append(Card(name="Vicious Blow", code="core_s02", cost=1, card_type="skill", text="+2 combat during fight"))
        deck.append(Card(name="Courage", code="core_s03", cost=1, card_type="skill", text="+1 willpower"))

    roland.deck = deck.copy()
    roland.hand = deck[:5]  # Draw starting hand
    roland.deck = deck[5:]
    roland.location = library
    roland.in_play = []

    # Create game state
    game = GameState(
        phase=Phase.INVESTIGATOR,
        investigator=roland,
        current_location=library,
        locations=[library, hallway, study],
        chaos_bag=ChaosBag(),
    )

    return game


def print_game_state(game: GameState):
    """Print current game state for CLI."""
    inv = game.investigator
    loc = game.current_location

    print("\n" + "=" * 50)
    print(f"ROUND {game.round} - {game.phase.name} PHASE")
    print("=" * 50)

    print(f"\nInvestigator: {inv.name}")
    print(f"  Health: {inv.current_health}/{inv.health}  Sanity: {inv.current_sanity}/{inv.sanity}")
    print(f"  Resources: {inv.resources}  Actions: {inv.actions}")
    print(f"  Skills: Combat {inv.combat}  Agility {inv.agility}  Intellect {inv.intellect}  Willpower {inv.willpower}")

    print(f"\nLocation: {loc.name}")
    print(f"  Clues: {loc.clues}")
    print(f"  Connected: {[l.name for l in loc.connected_locations]}")

    if loc.enemies:
        print("\nENEMIES:")
        for e in loc.enemies:
            eng = " (ENGAGED)" if e.engaged_investigator else ""
            print(f"  - {e.name} [HP:{e.health} DMG:{e.damage}]{eng}")
    else:
        print("\nNo enemies here.")

    print(f"\nHand ({len(inv.hand)} cards):")
    for i, card in enumerate(inv.hand):
        print(f"  {i+1}. {card.name} [{card.card_type}] - {card.text[:50]}...")


def cmd_attack(game: GameState, target_idx: int, card_idx: int | None = None):
    """Execute an attack action."""
    inv = game.investigator
    loc = game.current_location

    if not loc.enemies or target_idx >= len(loc.enemies):
        raise InvalidActionError("Invalid target", "attack")

    enemy = loc.enemies[target_idx]
    skill_value = inv.combat

    # Apply card modifiers if playing a card
    card_used = None
    if card_idx is not None and card_idx < len(inv.hand):
        card_used = inv.hand[card_idx]
        if "Weapon" in card_used.traits:
            skill_value += 1
        if card_used.uses > 0:
            card_used.uses -= 1

    # Create skill test
    resolver = SkillTestResolver()
    test = SkillTest(
        investigator_name=inv.name,
        skill_type="combat",
        difficulty=enemy.willpower,
        base_skill_value=skill_value,
    )

    # Convert chaos bag to string tokens for resolver
    token_map = {
        "BLESS": "BLESS", "BLESS_2": "BLESS", "BLESS_3": "BLESS",
        "CURSE": "CURSE", "CURSE_2": "CURSE",
        "SKULL": "SKULL", "CULTIST": "CULTIST", "TABLET": "TABLET",
        "ELDER_SIGN": "ELDER_SIGN", "ELDER_THING": "ELDER_THING",
        "TENTACLE": "TENTACLE", "AUTOFAIL": "AUTOFAIL",
    }
    bag = list(token_map.values())

    result = resolver.resolve_test(test, bag)

    if result == SkillTestResult.SUCCESS:
        damage = 1
        if card_used and "damage" in card_used.text.lower():
            damage += 1
        enemy.health -= damage
        game.log(f"Attack success! Dealt {damage} damage to {enemy.name} (remaining HP: {enemy.health})")
        if enemy.health <= 0:
            loc.enemies.remove(enemy)
            game.log(f"{enemy.name} defeated!")
    else:
        game.log(f"Attack failed! Took {enemy.damage} damage from {enemy.name}")
        inv.current_health = (inv.current_health or inv.health) - enemy.damage
        if inv.current_health <= 0:
            inv.defeated = True
            game.log("INVESTIGATOR DEFEATED!")

    inv.actions -= 1
    if card_used:
        inv.hand.remove(card_used)
        inv.in_play.append(card_used)

    return result


def cmd_investigate(game: GameState):
    """Execute an investigate action."""
    inv = game.investigator
    loc = game.current_location

    if loc.clues <= 0:
        raise InvalidActionError("No clues at this location", "investigate")

    resolver = SkillTestResolver()
    test = SkillTest(
        investigator_name=inv.name,
        skill_type="intellect",
        difficulty=2,
        base_skill_value=inv.intellect,
    )

    bag = ["SKULL", "SKULL", "CULTIST", "TABLET", "TENTACLE", "AUTOFAIL", "BLESS", "BLESS"]
    result = resolver.resolve_test(test, bag)

    if result == SkillTestResult.SUCCESS:
        clues_found = 1
        loc.clues -= clues_found
        game.log(f"Investigate success! Found {clues_found} clue (remaining: {loc.clues})")
    else:
        game.log("Investigate failed!")

    inv.actions -= 1
    return result


def cmd_move(game: GameState, destination_idx: int):
    """Move to a connected location."""
    inv = game.investigator
    loc = game.current_location

    if destination_idx >= len(loc.connected_locations):
        raise InvalidActionError("Invalid destination", "move")

    dest = loc.connected_locations[destination_idx]

    # Check for engage attacks from enemies at current location
    if loc.enemies and any(e.engaged_investigator for e in loc.enemies):
        game.log("Cannot move while engaged with enemies! Must evade or kill first.")

    inv.location = dest
    game.current_location = dest
    game.log(f"Moved to {dest.name}")
    inv.actions -= 1


def cmd_end_turn(game: GameState):
    """End the investigator's turn."""
    game.round += 1
    game.phase = Phase.MYTHOS
    game.log("Turn ended, mythos phase next")
    inv = game.investigator
    inv.actions = 3
    # Draw cards
    if inv.deck:
        card = inv.deck.pop(0)
        inv.hand.append(card)
        game.log(f"Drew {card.name}")


if __name__ == "__main__":
    game = create_mvp_game()
    print("Arkham Horror LCG - MVP")
    print("Goal: Defeat the Ghoul and find 3 clues to advance the Act")
    print("Commands: attack [enemy_idx] [card_idx], investigate, move [dest_idx], end, quit")
    print()

    print_game_state(game)

    while not game.investigator.defeated and game.round < 10:
        try:
            cmd = input("\n> ").strip().split()
            if not cmd:
                continue

            if cmd[0] == "quit":
                break
            elif cmd[0] == "attack":
                target = int(cmd[1]) - 1 if len(cmd) > 1 else 0
                card = int(cmd[2]) - 1 if len(cmd) > 2 else None
                cmd_attack(game, target, card)
            elif cmd[0] == "investigate":
                cmd_investigate(game)
            elif cmd[0] == "move":
                dest = int(cmd[1]) - 1 if len(cmd) > 1 else 0
                cmd_move(game, dest)
            elif cmd[0] == "end":
                cmd_end_turn(game)
            elif cmd[0] == "state":
                print_game_state(game)
                continue

            print_game_state(game)

            # Simple win condition for MVP
            loc = game.current_location
            if loc.clues == 0 and not loc.enemies:
                print("\n*** MISSION ACCOMPLISHED! ***")
                break

        except (InvalidActionError, IndexError) as e:
            print(f"Error: {e}")

    print("\nEvent log:")
    for event in game.event_log:
        print(f"  {event}")
