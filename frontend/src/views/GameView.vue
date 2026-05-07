<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import type { Ref } from 'vue'

// Types
interface Card {
  code: string
  name: string
  type_code: string
  type_name: string
  text: string
  cost: number
  skill_combat?: number
  skill_agility?: number
  skill_intellect?: number
  skill_willpower?: number
  traits?: string[]
  health?: number
  sanity?: number
  imagesrc?: string
}

interface Enemy {
  code: string
  name: string
  health: number
  maxHealth: number
  damage: number
  location: string
  engaged_with: string | null
  is_hunter: boolean
}

interface Location {
  code: string
  name: string
  shroud: number
  clues: number
  connections: string[]
  investigator: string | null
}

interface InvestigatorState {
  code: string
  name: string
  health: number
  max_health: number
  sanity: number
  max_sanity: number
  resources: number
  actions: number
  clues: number
  location: string
  hand: Card[]
  defeated: boolean
}

interface GameState {
  round: number
  phase: string
  step: string
  scenario: string
  game_over: boolean
  victory: boolean
  defeat: boolean
  investigators: InvestigatorState[]
  enemies: Enemy[]
  locations: Location[]
  event_log: string[]
}

// WebSocket connection
let ws: WebSocket | null = null
let playerId: string | null = null

const gameState: Ref<GameState> = ref({
  round: 1,
  phase: 'investigation',
  step: 'action_window',
  scenario: 'Loading...',
  game_over: false,
  victory: false,
  defeat: false,
  investigators: [],
  enemies: [],
  locations: [],
  event_log: []
})

const allCards = ref<Card[]>([])
const selectedCard = ref<Card | null>(null)
const lastChaosToken = ref<{ token: string; value: number } | null>(null)
const lastActionResult = ref<{ success: boolean; message: string } | null>(null)
const connected = ref(false)
const roomId = ref<string | null>(null)
const isHost = ref(false)
const showRoomMenu = ref(true)
const roomName = ref('Arkham Horror Game')

// Methods
function connectWebSocket() {
  const wsUrl = 'ws://localhost:8765/ws'
  ws = new WebSocket(wsUrl)

  ws.onopen = () => {
    console.log('WebSocket connected')
    connected.value = true
  }

  ws.onclose = () => {
    console.log('WebSocket disconnected')
    connected.value = false
    // Try to reconnect after 3 seconds
    setTimeout(connectWebSocket, 3000)
  }

  ws.onerror = (e) => {
    console.error('WebSocket error:', e)
  }

  ws.onmessage = (event) => {
    const msg = JSON.parse(event.data)
    handleMessage(msg)
  }
}

function handleMessage(msg: any) {
  switch (msg.type) {
    case 'connected':
      playerId = msg.player_id
      console.log('Connected as', playerId)
      break

    case 'room_created':
    case 'room_joined':
      roomId.value = msg.room.id
      showRoomMenu.value = false
      break

    case 'game_started':
      gameState.value = msg.game_state
      showRoomMenu.value = false
      break

    case 'game_state':
      gameState.value = msg.game_state
      break

    case 'action_result':
      lastActionResult.value = msg.result
      if (msg.result.token) {
        lastChaosToken.value = {
          token: msg.result.token,
          value: msg.result.token_value || 0
        }
      }
      if (msg.game_state) {
        gameState.value = msg.game_state
      }
      break

    case 'error':
      console.error('Server error:', msg.message)
      break
  }
}

function sendMessage(type: string, data: any = {}) {
  if (ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({ type, data }))
  }
}

function createRoom() {
  sendMessage('create_room', {
    room_name: roomName.value,
    player_name: 'Player'
  })
}

function startGame() {
  sendMessage('start_game', {})
}

function performAction(actionType: string, data: any = {}) {
  sendMessage('action', {
    action: {
      type: actionType,
      data
    }
  })
}

// Game actions
function investigate() {
  performAction('investigate')
}

function fight() {
  performAction('fight')
}

function evade() {
  performAction('evade')
}

function move(locationCode: string) {
  performAction('move', { location: locationCode })
}

function endTurn() {
  performAction('end_turn')
}

function resetGame() {
  location.reload()
}

// Computed
const currentInvestigator = computed(() => {
  return gameState.value.investigators[0] || null
})

const currentLocation = computed(() => {
  if (!currentInvestigator.value?.location) return null
  return gameState.value.locations.find(
    l => l.code === currentInvestigator.value?.location
  ) || null
})

const connectedLocations = computed(() => {
  if (!currentLocation.value) return []
  return gameState.value.locations.filter(
    l => currentLocation.value?.connections.includes(l.code)
  )
})

const enemiesHere = computed(() => {
  if (!currentInvestigator.value?.location) return []
  return gameState.value.enemies.filter(
    e => e.location === currentInvestigator.value?.location && !e.engaged_with
  )
})

const engagedEnemies = computed(() => {
  if (!currentInvestigator.value) return []
  return gameState.value.enemies.filter(
    e => e.engaged_with === currentInvestigator.value?.code
  )
})

// Utility functions
function getHealthColor(health: number, maxHealth: number): string {
  const ratio = health / maxHealth
  if (ratio > 0.6) return '#4fc3f7'
  if (ratio > 0.3) return '#ffb74d'
  return '#ef5350'
}

function getCardTypeIcon(type: string): string {
  const icons: Record<string, string> = {
    'event': '⚡',
    'asset': '🗡️',
    'skill': '★',
    'treachery': '💀',
    'enemy': '👹'
  }
  return icons[type?.toLowerCase()] || '🎴'
}

function formatTokenDisplay(token: string): string {
  const icons: Record<string, string> = {
    'bless': '✨',
    'curse': '💜',
    'skull': '💀',
    'cultist': '👤',
    'tablet': '📜',
    'tentacle': '🐙',
    'autofail': '⛔',
    'elder_sign': '⭐',
    'elder_thing': '🌀'
  }
  return icons[token?.toLowerCase()] || token || '?'
}

function getBaseSkill(skill: string): number {
  const skills: Record<string, number> = {
    combat: 4,
    agility: 2,
    intellect: 3,
    willpower: 2
  }
  return skills[skill] || 2
}

// Lifecycle
onMounted(async () => {
  try {
    const res = await fetch('/cards-core.json')
    allCards.value = await res.json()
  } catch (e) {
    console.error('Failed to load cards:', e)
  }

  // Try to connect to WebSocket server
  connectWebSocket()
})

onUnmounted(() => {
  if (ws) {
    ws.close()
  }
})
</script>

<template>
  <div class="game-container">
    <!-- Room Menu (before game starts) -->
    <div v-if="showRoomMenu" class="room-menu">
      <div class="room-card">
        <h1>🎴 Arkham Horror: The Card Game</h1>
        <p class="subtitle">A Digital Implementation</p>

        <div v-if="!connected" class="connection-status">
          <span class="dot error"></span>
          Connecting to server...
        </div>
        <div v-else class="connection-status">
          <span class="dot success"></span>
          Connected to server
        </div>

        <div class="room-form">
          <h3>Create Game</h3>
          <input
            v-model="roomName"
            type="text"
            placeholder="Room name"
            class="room-input"
          />
          <button @click="createRoom" :disabled="!connected" class="create-btn">
            Create Room
          </button>
        </div>

        <div class="rules-hint">
          <h4>How to Play</h4>
          <ul>
            <li><strong>Investigate:</strong> Find clues at locations (Shroud = difficulty)</li>
            <li><strong>Fight:</strong> Attack enemies engaged with you</li>
            <li><strong>Evade:</strong> Escape from enemies</li>
            <li><strong>Move:</strong> Travel between connected locations</li>
            <li><strong>End Turn:</strong> Pass to next phase</li>
          </ul>
          <p>Find all clues and defeat all enemies to win!</p>
        </div>
      </div>
    </div>

    <!-- Game Over Overlay -->
    <div v-if="gameState.game_over" class="overlay">
      <div class="overlay-content" :class="{ victory: gameState.victory, defeat: gameState.defeat }">
        <h1>{{ gameState.victory ? '🎉 VICTORY!' : '💀 DEFEATED!' }}</h1>
        <p>{{ gameState.victory ? 'You survived the scenario!' : 'Your investigator has fallen...' }}</p>
        <button @click="resetGame" class="reset-btn">Play Again</button>
      </div>
    </div>

    <!-- Header -->
    <header class="game-header">
      <h1>🎴 Arkham Horror: {{ gameState.scenario }}</h1>
      <div class="round-info">
        <span>Round {{ gameState.round }}</span>
        <span class="phase">{{ gameState.phase }} Phase</span>
      </div>
    </header>

    <!-- Main Game Area -->
    <div class="game-table">
      <!-- Left: Hand Panel -->
      <section class="panel hand-panel">
        <h2>🎒 Hand <span class="card-count">({{ currentInvestigator?.hand?.length || 0 }})</span></h2>
        <div class="hand-cards">
          <div
            v-for="card in (currentInvestigator?.hand || [])"
            :key="card.code"
            class="card"
            :class="{ selected: selectedCard?.code === card.code }"
            @click="selectedCard = selectedCard?.code === card.code ? null : card"
          >
            <div class="card-header">
              <span class="card-name">{{ card.name }}</span>
              <span v-if="card.cost" class="card-cost">{{ card.cost }}</span>
            </div>
            <div class="card-type">{{ getCardTypeIcon(card.type_code) }} {{ card.type_name }}</div>
            <div class="card-text">{{ card.text?.slice(0, 60) }}{{ card.text?.length > 60 ? '...' : '' }}</div>
          </div>
          <div v-if="!currentInvestigator?.hand?.length" class="empty-hand">No cards in hand</div>
        </div>
      </section>

      <!-- Center: Location & Actions -->
      <section class="panel location-panel">
        <h2>📍 {{ currentLocation?.name || 'Unknown' }}</h2>

        <div v-if="currentLocation" class="location-stats">
          <div class="stat">
            <span class="stat-label">Shroud</span>
            <span class="stat-value">{{ currentLocation.shroud }}</span>
          </div>
          <div class="stat">
            <span class="stat-label">Clues</span>
            <span class="stat-value clues">{{ currentLocation.clues }}</span>
          </div>
        </div>

        <!-- Connected Locations -->
        <div class="connections">
          <span class="conn-label">Connected:</span>
          <button
            v-for="loc in connectedLocations"
            :key="loc.code"
            @click="move(loc.code)"
            class="conn-btn"
            :disabled="!currentInvestigator?.actions"
          >
            {{ loc.name }}
          </button>
        </div>

        <!-- Chaos Bag -->
        <div class="chaos-section">
          <h3>Chaos Bag</h3>
          <div class="chaos-tokens">
            <span class="token bless">✨</span>
            <span class="token curse">💜</span>
            <span class="token skull">💀</span>
            <span class="token cultist">👤</span>
            <span class="token tablet">📜</span>
            <span class="token tentacle">🐙</span>
            <span class="token autofail">⛔</span>
          </div>

          <div v-if="lastChaosToken" class="last-token" :class="lastChaosToken.value >= 0 ? 'bless' : 'curse'">
            {{ formatTokenDisplay(lastChaosToken.token) }} {{ lastChaosToken.value >= 0 ? '+' : '' }}{{ lastChaosToken.value }}
          </div>
        </div>

        <!-- Action Buttons -->
        <div class="action-buttons">
          <button
            @click="investigate"
            :disabled="!currentInvestigator?.actions || !currentLocation?.clues"
            class="action-btn investigate"
          >
            🔍 Investigate ({{ currentInvestigator?.clues || 0 }})
          </button>
          <button
            @click="fight"
            :disabled="!currentInvestigator?.actions || (enemiesHere.length === 0 && engagedEnemies.length === 0)"
            class="action-btn fight"
          >
            ⚔️ Fight {{ enemiesHere.length + engagedEnemies.length > 0 ? `(${enemiesHere.length + engagedEnemies.length})` : '' }}
          </button>
          <button
            @click="evade"
            :disabled="!currentInvestigator?.actions || enemiesHere.length === 0"
            class="action-btn evade"
          >
            🏃 Evade ({{ enemiesHere.length }})
          </button>
          <button
            @click="endTurn"
            class="action-btn end-turn"
          >
            🔄 End Turn
          </button>
        </div>

        <div v-if="lastActionResult" class="action-result" :class="lastActionResult.success ? 'success' : 'failure'">
          {{ lastActionResult.message }}
        </div>
      </section>

      <!-- Right: Investigator Stats -->
      <section class="panel stats-panel">
        <h2>🧙 {{ currentInvestigator?.name || 'Investigator' }}</h2>

        <div class="inv-stats">
          <div class="inv-health">
            <span class="health-label">❤️ Health</span>
            <div class="health-bar">
              <div
                class="health-fill"
                :style="{
                  width: `${(currentInvestigator?.health || 0) / (currentInvestigator?.max_health || 1) * 100}%`,
                  background: getHealthColor(currentInvestigator?.health || 0, currentInvestigator?.max_health || 1)
                }"
              ></div>
            </div>
            <span class="health-value">{{ currentInvestigator?.health }}/{{ currentInvestigator?.max_health }}</span>
          </div>

          <div class="inv-sanity">
            <span class="sanity-label">🧠 Sanity</span>
            <div class="sanity-bar">
              <div
                class="sanity-fill"
                :style="{
                  width: `${(currentInvestigator?.sanity || 0) / (currentInvestigator?.max_sanity || 1) * 100}%`
                }"
              ></div>
            </div>
            <span class="sanity-value">{{ currentInvestigator?.sanity }}/{{ currentInvestigator?.max_sanity }}</span>
          </div>

          <div class="inv-resources">
            <span>💰 {{ currentInvestigator?.resources || 0 }}</span>
            <span>⚡ {{ currentInvestigator?.actions || 0 }} actions</span>
            <span>🔍 {{ currentInvestigator?.clues || 0 }} clues</span>
          </div>
        </div>

        <div class="skills-display">
          <h4>Skills</h4>
          <div class="skills">
            <span class="skill-item combat">⚔️ {{ currentInvestigator ? getBaseSkill('combat') : '-' }}</span>
            <span class="skill-item agility">🥋 {{ currentInvestigator ? getBaseSkill('agility') : '-' }}</span>
            <span class="skill-item intellect">🔍 {{ currentInvestigator ? getBaseSkill('intellect') : '-' }}</span>
            <span class="skill-item willpower">💜 {{ currentInvestigator ? getBaseSkill('willpower') : '-' }}</span>
          </div>
        </div>
      </section>
    </div>

    <!-- Enemies Section -->
    <section class="panel enemies-panel">
      <h2>👹 Enemies</h2>
      <div class="enemy-list">
        <div v-for="enemy in gameState.enemies" :key="enemy.code" class="enemy-card">
          <div class="enemy-info">
            <span class="enemy-name">{{ enemy.name }}</span>
            <span v-if="enemy.engaged_with" class="engaged-tag">⚔️ Engaged</span>
            <span v-if="enemy.is_hunter" class="hunter-tag">👁️ Hunter</span>
          </div>
          <div class="enemy-stats">
            <span class="enemy-hp">❤️ {{ enemy.health }}/{{ enemy.maxHealth }}</span>
            <span class="enemy-dmg">💥 {{ enemy.damage }}</span>
          </div>
          <div class="enemy-health-bar">
            <div
              class="enemy-health-fill"
              :style="{
                width: `${(enemy.health / enemy.maxHealth) * 100}%`,
                background: getHealthColor(enemy.health, enemy.maxHealth)
              }"
            ></div>
          </div>
        </div>
        <div v-if="!gameState.enemies.length" class="no-enemies">No enemies present</div>
      </div>
    </section>

    <!-- Locations Map -->
    <section class="panel locations-panel">
      <h2>🗺️ Locations</h2>
      <div class="locations-grid">
        <div
          v-for="loc in gameState.locations"
          :key="loc.code"
          class="location-card"
          :class="{
            current: currentInvestigator?.location === loc.code,
            has_clues: loc.clues > 0
          }"
        >
          <span class="loc-name">{{ loc.name }}</span>
          <span class="loc-shroud"> shroud: {{ loc.shroud }} </span>
          <span class="loc-clues">🔍 {{ loc.clues }}</span>
          <div class="loc-connections">
            <span v-for="conn in loc.connections" :key="conn" class="conn-dot"></span>
          </div>
        </div>
      </div>
    </section>

    <!-- Event Log -->
    <section class="panel event-log-panel">
      <h2>📜 Event Log</h2>
      <div class="event-log">
        <p v-for="(event, i) in (gameState.event_log || []).slice(-15).reverse()" :key="i" class="event">
          {{ event }}
        </p>
        <div v-if="!gameState.event_log?.length" class="no-events">No events yet</div>
      </div>
    </section>
  </div>
</template>

<style scoped>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

.game-container {
  min-height: 100vh;
  background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f0f23 100%);
  color: #e0e0e0;
  padding: 20px;
  font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
}

/* Room Menu */
.room-menu {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
  z-index: 100;
}

.room-card {
  background: linear-gradient(135deg, #252540 0%, #1a1a35 100%);
  border-radius: 20px;
  padding: 40px;
  border: 2px solid #c9a227;
  box-shadow: 0 0 40px rgba(201, 162, 39, 0.3);
  max-width: 500px;
  text-align: center;
}

.room-card h1 {
  color: #c9a227;
  margin-bottom: 10px;
}

.subtitle {
  color: #888;
  margin-bottom: 20px;
}

.connection-status {
  margin-bottom: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
}

.dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
}

.dot.success { background: #4caf50; }
.dot.error { background: #ef5350; }

.room-form h3 {
  color: #aaa;
  margin-bottom: 15px;
}

.room-input {
  width: 100%;
  padding: 12px;
  border-radius: 10px;
  border: 1px solid #3a3a5c;
  background: #1a1a2e;
  color: #e0e0e0;
  margin-bottom: 15px;
  font-size: 1em;
}

.create-btn {
  width: 100%;
  padding: 15px;
  background: linear-gradient(135deg, #c9a227, #8a6d1b);
  border: none;
  border-radius: 10px;
  color: #1a1a2e;
  font-weight: bold;
  font-size: 1.1em;
  cursor: pointer;
  transition: transform 0.2s;
}

.create-btn:hover:not(:disabled) {
  transform: scale(1.02);
}

.create-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.rules-hint {
  margin-top: 30px;
  text-align: left;
  background: rgba(0,0,0,0.2);
  padding: 20px;
  border-radius: 10px;
}

.rules-hint h4 {
  color: #c9a227;
  margin-bottom: 10px;
}

.rules-hint ul {
  list-style: none;
  padding: 0;
}

.rules-hint li {
  padding: 5px 0;
  color: #aaa;
  font-size: 0.9em;
}

.rules-hint p {
  margin-top: 15px;
  color: #888;
  font-size: 0.85em;
}

/* Overlay */
.overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.85);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  backdrop-filter: blur(5px);
}

.overlay-content {
  text-align: center;
  padding: 40px 60px;
  border-radius: 20px;
  border: 2px solid;
}

.overlay-content.victory {
  background: linear-gradient(135deg, #1a3a2a, #0d2818);
  border-color: #4fc3f7;
  box-shadow: 0 0 40px rgba(79, 195, 247, 0.3);
}

.overlay-content.defeat {
  background: linear-gradient(135deg, #3a1a1a, #280d0d);
  border-color: #ef5350;
  box-shadow: 0 0 40px rgba(239, 83, 80, 0.3);
}

.overlay-content h1 {
  font-size: 3em;
  margin-bottom: 20px;
}

.reset-btn {
  margin-top: 20px;
  padding: 15px 40px;
  font-size: 1.2em;
  background: linear-gradient(135deg, #c9a227, #8a6d1b);
  border: none;
  border-radius: 10px;
  color: #1a1a2e;
  font-weight: bold;
  cursor: pointer;
  transition: transform 0.2s;
}

.reset-btn:hover {
  transform: scale(1.05);
}

/* Header */
.game-header {
  text-align: center;
  padding: 20px;
  margin-bottom: 20px;
}

.game-header h1 {
  color: #c9a227;
  font-size: 1.8em;
}

.round-info {
  display: flex;
  justify-content: center;
  gap: 30px;
  color: #888;
}

.phase {
  color: #c9a227;
  font-weight: bold;
}

/* Panels */
.panel {
  background: linear-gradient(135deg, #252540 0%, #1a1a35 100%);
  border-radius: 15px;
  padding: 20px;
  border: 1px solid #3a3a5c;
}

.panel h2 {
  color: #c9a227;
  margin-bottom: 15px;
  font-size: 1.1em;
  border-bottom: 1px solid #3a3a5c;
  padding-bottom: 10px;
}

.panel h3 {
  color: #aaa;
  font-size: 0.9em;
  margin: 15px 0 10px;
}

.panel h4 {
  color: #888;
  font-size: 0.85em;
  margin-bottom: 10px;
}

/* Game Table */
.game-table {
  display: grid;
  grid-template-columns: 1fr 280px 1fr;
  gap: 20px;
  margin-bottom: 20px;
}

/* Hand Panel */
.hand-panel { grid-column: 1; }
.location-panel { grid-column: 2; }
.stats-panel { grid-column: 3; }

.card-count { color: #888; font-weight: normal; }

.hand-cards {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  justify-content: center;
  max-height: 350px;
  overflow-y: auto;
  padding: 10px 0;
}

.card {
  background: linear-gradient(135deg, #2a2a4a 0%, #1a1a3e 100%);
  border-radius: 8px;
  padding: 10px;
  width: 120px;
  cursor: pointer;
  transition: all 0.3s ease;
  border: 2px solid transparent;
}

.card:hover {
  transform: translateY(-5px);
  border-color: #c9a227;
  box-shadow: 0 5px 20px rgba(201, 162, 39, 0.3);
}

.card.selected {
  border-color: #4fc3f7;
  box-shadow: 0 0 15px rgba(79, 195, 247, 0.4);
}

.card-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 5px;
}

.card-name {
  font-size: 0.75em;
  font-weight: bold;
  color: #fff;
  flex: 1;
}

.card-cost {
  background: #c9a227;
  color: #1a1a2e;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
  font-size: 0.7em;
}

.card-type {
  font-size: 0.65em;
  color: #888;
  margin-bottom: 5px;
}

.card-text {
  font-size: 0.6em;
  color: #aaa;
  line-height: 1.3;
}

.empty-hand {
  color: #666;
  padding: 40px;
}

/* Location Panel */
.location-stats {
  display: flex;
  justify-content: center;
  gap: 30px;
  margin: 15px 0;
}

.stat { text-align: center; }
.stat-label { font-size: 0.8em; color: #888; display: block; }
.stat-value { font-size: 1.4em; font-weight: bold; }
.stat-value.clues { color: #4fc3f7; }

.connections {
  margin: 15px 0;
  padding-top: 15px;
  border-top: 1px solid #3a3a5c;
}

.conn-label { font-size: 0.8em; color: #888; display: block; margin-bottom: 8px; }

.conn-btn {
  display: inline-block;
  background: #3a3a5c;
  padding: 6px 12px;
  border-radius: 15px;
  font-size: 0.8em;
  margin: 3px;
  border: none;
  color: #e0e0e0;
  cursor: pointer;
  transition: all 0.2s;
}

.conn-btn:hover:not(:disabled) {
  background: #4a4a6c;
  transform: scale(1.05);
}

.conn-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

/* Chaos Section */
.chaos-section {
  margin-top: 15px;
  padding-top: 15px;
  border-top: 1px solid #3a3a5c;
}

.chaos-tokens {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
  margin: 10px 0;
}

.token {
  font-size: 1.2em;
}

.last-token {
  margin-top: 10px;
  padding: 10px;
  border-radius: 8px;
  font-weight: bold;
  font-size: 1.1em;
  text-align: center;
}

.last-token.bless {
  background: rgba(79, 195, 247, 0.2);
  color: #4fc3f7;
  border: 1px solid #4fc3f7;
}

.last-token.curse {
  background: rgba(239, 83, 80, 0.2);
  color: #ef5350;
  border: 1px solid #ef5350;
}

/* Action Buttons */
.action-buttons {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 15px;
}

.action-btn {
  padding: 12px 20px;
  border: none;
  border-radius: 10px;
  font-weight: bold;
  font-size: 0.95em;
  cursor: pointer;
  transition: all 0.2s;
}

.action-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
  transform: none !important;
}

.action-btn:not(:disabled):hover {
  transform: translateX(5px);
}

.action-btn.investigate { background: linear-gradient(135deg, #1976d2, #0d47a1); color: white; }
.action-btn.fight { background: linear-gradient(135deg, #d32f2f, #b71c1c); color: white; }
.action-btn.evade { background: linear-gradient(135deg, #388e3c, #1b5e20); color: white; }
.action-btn.end-turn { background: linear-gradient(135deg, #c9a227, #8a6d1b); color: #1a1a2e; }

.action-result {
  margin-top: 15px;
  padding: 12px;
  border-radius: 8px;
  text-align: center;
  font-weight: bold;
}

.action-result.success {
  background: rgba(79, 195, 247, 0.2);
  color: #4fc3f7;
  border: 1px solid #4fc3f7;
}

.action-result.failure {
  background: rgba(239, 83, 80, 0.2);
  color: #ef5350;
  border: 1px solid #ef5350;
}

/* Stats Panel */
.inv-stats { margin-bottom: 20px; }

.inv-health, .inv-sanity { margin-bottom: 12px; }

.health-label, .sanity-label {
  display: block;
  font-size: 0.8em;
  color: #888;
  margin-bottom: 5px;
}

.health-bar, .sanity-bar {
  height: 8px;
  background: #1a1a2e;
  border-radius: 4px;
  overflow: hidden;
}

.health-fill, .sanity-fill {
  height: 100%;
  transition: width 0.3s ease;
  border-radius: 4px;
}

.health-value, .sanity-value {
  display: block;
  font-size: 0.8em;
  color: #aaa;
  margin-top: 3px;
}

.inv-resources {
  display: flex;
  justify-content: space-between;
  padding: 10px;
  background: #1a1a2e;
  border-radius: 8px;
  color: #c9a227;
  font-weight: bold;
  margin-top: 15px;
}

.skills { display: flex; flex-wrap: wrap; gap: 10px; }

.skill-item {
  padding: 6px 12px;
  border-radius: 8px;
  font-weight: bold;
  font-size: 0.9em;
}

.skill-item.combat { background: rgba(211, 47, 47, 0.2); border: 1px solid #d32f2f; }
.skill-item.agility { background: rgba(56, 142, 60, 0.2); border: 1px solid #388e3c; }
.skill-item.intellect { background: rgba(25, 118, 210, 0.2); border: 1px solid #1976d2; }
.skill-item.willpower { background: rgba(123, 31, 162, 0.2); border: 1px solid #7b1fa2; }

/* Enemies Panel */
.enemies-panel { margin-bottom: 20px; }

.enemy-list {
  display: flex;
  flex-wrap: wrap;
  gap: 15px;
}

.enemy-card {
  background: linear-gradient(135deg, #3a2a2a, #2a1a1a);
  border-radius: 10px;
  padding: 15px;
  min-width: 160px;
  border: 1px solid #5a3a3a;
  flex: 1;
}

.enemy-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.enemy-name { font-weight: bold; color: #ef5350; }

.engaged-tag, .hunter-tag {
  padding: 3px 8px;
  border-radius: 5px;
  font-size: 0.7em;
  color: white;
}

.engaged-tag { background: #d32f2f; }
.hunter-tag { background: #ff9800; }

.enemy-stats {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
  font-size: 0.9em;
}

.enemy-hp { color: #ef5350; }
.enemy-dmg { color: #ffb74d; }

.enemy-health-bar {
  height: 6px;
  background: #1a1a1a;
  border-radius: 3px;
  overflow: hidden;
}

.enemy-health-fill {
  height: 100%;
  transition: width 0.3s ease;
}

.no-enemies {
  color: #4fc3f7;
  padding: 20px;
  text-align: center;
  width: 100%;
}

/* Locations Panel */
.locations-panel { margin-bottom: 20px; }

.locations-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 15px;
}

.location-card {
  background: linear-gradient(135deg, #2a2a3a, #1a1a2a);
  border-radius: 10px;
  padding: 15px;
  border: 2px solid #3a3a5c;
  text-align: center;
  transition: all 0.2s;
}

.location-card.current {
  border-color: #c9a227;
  box-shadow: 0 0 15px rgba(201, 162, 39, 0.3);
}

.location-card.has_clues {
  background: linear-gradient(135deg, #1a2a3a, #0a1a2a);
}

.loc-name { font-weight: bold; color: #fff; display: block; margin-bottom: 5px; }
.loc-shroud { font-size: 0.8em; color: #888; }
.loc-clues { color: #4fc3f7; font-weight: bold; }

.loc-connections {
  display: flex;
  justify-content: center;
  gap: 5px;
  margin-top: 8px;
}

.conn-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #5a5a7a;
}

/* Event Log */
.event-log-panel { max-height: 180px; }

.event-log {
  max-height: 130px;
  overflow-y: auto;
  font-size: 0.85em;
}

.event {
  padding: 4px 0;
  border-bottom: 1px solid #2a2a4a;
  color: #aaa;
}

.event:last-child { color: #c9a227; }

.no-events { color: #666; text-align: center; }

/* Scrollbar */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: #1a1a2e; }
::-webkit-scrollbar-thumb { background: #3a3a5c; border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #5a5a7c; }
</style>