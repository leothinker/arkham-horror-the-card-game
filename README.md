# Arkham Horror: The Card Game

A Python implementation of Arkham Horror LCG with AI agent support.

## Project Status

**Early Development** - MVP in progress

## Architecture

```
src/
├── engine/           # Core game engine
│   ├── game.py      # Game state, entities (Investigator, Location, Enemy, Card)
│   ├── skill_test.py # Skill test resolution with event bus
│   └── exceptions.py # Custom exceptions
├── agent/            # AI agents (MCTS/RL future)
├── api/             # WebSocket API for multiplayer
└── cli.py           # Command-line MVP demo
```

## Current MVP

- Roland Banks vs. 1 Ghoul in Library
- Basic attack, investigate, move commands
- Skill test resolution with chaos bag
- Event logging for debugging

## Running the MVP

```bash
cd src
python cli.py
```

## Design Principles

1. **Event-driven**: Card effects and responses use an event bus
2. **State vectorization**: Game state converts to float arrays for AI
3. **Gymnasium-compatible**: Designed for RL training integration
4. **No hard-coded value judgment**: AI learns dynamic RE (resource equivalence) model

## Reference Repository

- `../arkham-horror-reference/` - halogenandtoast/ArkhamHorror (Elixir/Elm) for study

## Roadmap

- [ ] MVP: Basic combat/investigation loop
- [ ] Full card engine with event triggering
- [ ] WebSocket multiplayer
- [ ] ArkhamDB API integration
- [ ] MCTS-based AI agent
- [ ] Deep RL training with PyTorch
