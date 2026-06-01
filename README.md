# Arkham Horror: The Card Game

A full-stack implementation of Arkham Horror LCG with AI agent support.

## 🎯 Goal

Build an immersive, high-fidelity electronic version of Arkham Horror: The Card Game with:

- **Rich UI/UX** — immersive card effects, animations, atmosphere
- **Multiplayer** — play with friends (online/local)
- **AI Investigators** — RL/MCTS-powered AI teammates
- **Full rules** — complete campaign support

## 🔧 Tech Stack

### Frontend

- **Vue 3 + TypeScript** — reactive UI components
- **Phaser/PixiJS** — card animations, particle effects, visual polish
- **Capacitor** — mobile packaging
- **Electron** — desktop packaging

### Backend (Rules Engine)

- **Python (FastAPI)** — game state management, rule enforcement
- **WebSocket** — real-time multiplayer sync
- **Gymnasium interface** — AI agent integration

### AI

- **IS-MCTS** — Information Set Monte Carlo Tree Search for imperfect-information reasoning
- **PyTorch + Stable-Baselines3** — RL training (future)

### Data

- **ArkhamDB API** — card images, text, metadata
- **PostgreSQL** — campaign storage, user accounts

## 📁 Project Structure

```
arkham-horror-the-card-game/
├── src/                    # Python backend (future)
│   ├── engine/            # Core game engine
│   │   ├── game.py        # GameState, entities
│   │   ├── skill_test.py  # Skill test resolution
│   │   └── exceptions.py
│   ├── agent/             # AI agents
│   └── api/               # WebSocket API
├── frontend/              # Vue 3 frontend
│   ├── src/
│   │   ├── components/   # Card, ChaosBag, etc.
│   │   ├── game/         # Game logic
│   │   └── stores/       # Pinia state
│   └── public/           # Static assets
├── reference/             # halogenandtoast/ArkhamHorror (Elixir)
└── noname-reference/      # libnoname/noname (JS) — for UI reference
```

## 🚀 Running the MVP

```bash
# Frontend only (static HTML + Vue via CDN)
cd frontend
python3 server.py
# Open: http://localhost:5173/index.html
```

## 🎮 MVP Features (Current)

- Roland Banks vs. enemies
- Basic attack, investigate, evade, move
- Chaos bag token draw
- Event log
- Card hand display

## 🔜 Roadmap

### Phase 1: Core Engine

- [x] Game state, entities (Investigator, Location, Enemy, Card)
- [x] Skill test resolution with event bus
- [ ] Full card effect DSL parser
- [ ] Phase workflow (Mythos → Investigator → Enemy → Upkeep)
- [ ] ArkhamDB API integration for card data

### Phase 2: Multiplayer

- [ ] WebSocket room system
- [ ] State synchronization
- [ ] Turn validation

### Phase 3: Frontend Polish

- [ ] Card animations (draw, play, hover)
- [ ] Chaos bag visual
- [ ] Location map with drag navigation
- [ ] Background music / SFX

### Phase 4: AI

- [ ] MCTS agent
- [ ] Gymnasium env wrapper
- [ ] RL training loop
- [ ] AI opponent difficulty levels

## 📚 Reference Repositories

| Repo                       | Purpose                      | Notes                                                                       |
| -------------------------- | ---------------------------- | --------------------------------------------------------------------------- |
| `arkham-horror-reference/` | halogenandtoast/ArkhamHorror | Elixir backend, Vue frontend — full implementation, good for rule reference |
| `noname-reference/`        | libnoname/noname             | Pure JS/TS — excellent UI/UX, cross-platform (Electron + Capacitor)         |

## 🤔 Key Design Decisions

1. **Event-driven engine** — Card effects use an event bus so future effects can hook in
2. **State vectorization** — GameState.get_obs() returns float array for AI consumption
3. **Python backend + Vue frontend** — Best for AI integration (PyTorch) while keeping modern UI
4. **Gymnasium-compatible** — AI agents train against the engine without modification
5. **ArkhamDB for card data** — Don't hand-roll 1000+ cards; use the API

## 💡 Architecture Insights (from Gemini)

- **IS-MCTS** for imperfect-information reasoning (like in no-limit poker)
- **RE (Resource Equivalence)** model: convert all decisions to a common currency
- **Event Stack** for nested card triggers (not simple callbacks)
- **Dynamic value learning** via RL instead of hard-coded收益

## LICENSE

GPLv3
