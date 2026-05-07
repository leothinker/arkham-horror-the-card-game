"""
CLI for Arkham Horror LCG - Test the game engine.
Run with: PYTHONPATH=. python3 src/cli.py
"""

from src.engine import (
    Phase, PhaseStep, GameState, Investigator, Location, Enemy,
    ChaosBag, ChaosToken, ChaosTokenType, Card,
    ActionType, ActionResult, execute_action, create_game, TOKEN_VALUES
)


def print_game_state(game: GameState):
    """Print current game state for CLI."""
    inv = game.investigators[0] if game.investigators else None
    loc = game.get_location(inv.location) if inv and inv.location else None

    print("\n" + "=" * 50)
    print(f"ROUND {game.round} - {game.phase.value.upper()} PHASE")
    print("=" * 50)

    if inv:
        print(f"\nInvestigator: {inv.name}")
        print(f"  Health: {inv.current_health}/{inv.health}  Sanity: {inv.current_sanity}/{inv.sanity}")
        print(f"  Resources: {inv.resources}  Actions: {inv.available_actions}")
        print(f"  Skills: Combat {inv.skill_combat}  Agility {inv.skill_agility}  Intellect {inv.skill_intellect}  Willpower {inv.skill_willpower}")
        print(f"  Clues: {inv.clues}  Location: {inv.location}")

    if loc:
        print(f"\nLocation: {loc.name} (shroud: {loc.shroud})")
        print(f"  Clues here: {loc.clues}")
        print(f"  Connected: {loc.connections}")

        # Show enemies at this location
        local_enemies = [e for e in game.enemies if e.current_location == inv.location]
        if local_enemies:
            print("\nENEMIES HERE:")
            for e in local_enemies:
                eng_status = " (ENGAGED)" if e.engaged_with else ""
                print(f"  - {e.name} [HP:{e.current_health}/{e.health} DMG:{e.damage} EVADE:{e.evade}]{eng_status}")
        else:
            print("\nNo enemies at this location.")

    print(f"\nEvent log (last 5):")
    for event in game.event_log[-5:]:
        print(f"  {event}")


def run_cli():
    """Run the CLI interface."""
    print("🎴 Arkham Horror: The Card Game")
    print("=" * 50)
    print("Creating new game...")

    game = create_game([{'code': '01001'}])

    print(f"\nGame created: {game.scenario_name}")
    print(f"You are playing as {game.investigators[0].name}")
    print("\nGoal: Find all clues and defeat all enemies to win.")
    print("Commands:")
    print("  move <location_code>  - Move to a connected location")
    print("  investigate           - Investigate current location for clues")
    print("  fight                 - Attack an enemy at your location")
    print("  evade                 - Attempt to evade enemies")
    print("  end                   - End your turn")
    print("  state                 - Show game state")
    print("  quit                  - Exit game")
    print()

    print_game_state(game)

    while not game.game_over:
        inv = game.investigators[0]
        if inv.defeated:
            print("\n💀 You have been defeated!")
            break

        try:
            print(f"\n[{inv.available_actions} actions remaining]")
            cmd = input("\n> ").strip().split()
            if not cmd:
                continue

            action = cmd[0].lower()
            args = cmd[1:] if len(cmd) > 1 else []

            if action == "quit":
                print("Thanks for playing!")
                break

            elif action == "state":
                print_game_state(game)
                continue

            elif action == "move":
                if not args:
                    cur_loc = game.get_location(inv.location)
                    print("Usage: move <location_code>")
                    print(f"Connected locations: {cur_loc.connections if cur_loc else 'None'}")
                    continue
                target = args[0]
                result = execute_action(game, ActionType.MOVE, inv.code, {'location': target})
                print(result.message)

            elif action == "investigate":
                result = execute_action(game, ActionType.INVESTIGATE, inv.code, {})
                print(result.message)
                if result.token:
                    print(f"  Chaos token: {result.token} ({result.token_value:+d})")

            elif action == "fight":
                result = execute_action(game, ActionType.FIGHT, inv.code, {})
                print(result.message)
                if result.token:
                    print(f"  Chaos token: {result.token} ({result.token_value:+d})")

            elif action == "evade":
                result = execute_action(game, ActionType.EVADE, inv.code, {})
                print(result.message)
                if result.token:
                    print(f"  Chaos token: {result.token} ({result.token_value:+d})")

            elif action == "end":
                result = execute_action(game, ActionType.END_TURN, inv.code, {})
                print(result.message)

            elif action == "help":
                print("Commands: move, investigate, fight, evade, end, state, quit")
                continue

            else:
                print(f"Unknown command: {action}")
                print("Type 'help' for available commands.")
                continue

            print_game_state(game)

            if game.victory:
                print("\n🎉 VICTORY! You completed the scenario!")
                break

        except KeyboardInterrupt:
            print("\n\nGame interrupted.")
            break
        except Exception as e:
            print(f"Error: {e}")

    print("\nFinal event log:")
    for event in game.event_log:
        print(f"  {event}")


if __name__ == "__main__":
    run_cli()