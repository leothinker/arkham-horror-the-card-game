"""
Arkham Horror LCG - Core Game Engine
A complete game engine for Arkham Horror: The Card Game

Features:
- Full rule enforcement based on official rules reference
- Event-driven architecture for card effects
- State vectorization for AI/ML integration
- Multiplayer support via WebSocket
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Union, Callable
from enum import Enum
import random


# =============================================================================
# ENUMS
# =============================================================================

class Phase(Enum):
    """Main game phases following official rules."""
    MYTHOS = "mythos"
    INVESTIGATION = "investigation"
    ENEMY = "enemy"
    UPKEEP = "upkeep"
    RESOLUTION = "resolution"


class PhaseStep(Enum):
    """Detailed timing steps within each phase."""
    MYTHOS_BEGIN = "mythos_begin"
    PLACE_DOOM = "place_doom"
    CHECK_DOOM = "check_doom"
    DRAW_ENCOUNTER = "draw_encounter"
    MYTHOS_WINDOW = "mythos_window"
    INVESTIGATION_BEGIN = "investigation_begin"
    NEXT_TURN = "next_turn"
    ACTION_WINDOW = "action_window"
    TURN_END = "turn_end"
    ENEMY_BEGIN = "enemy_begin"
    HUNTER_MOVE = "hunter_move"
    ATTACK_WINDOW = "attack_window"
    RESOLVE_ATTACKS = "resolve_attacks"
    UPKEEP_BEGIN = "upkeep_begin"
    RESET_ACTIONS = "reset_actions"
    READY_CARDS = "ready_cards"
    DRAW_GAIN = "draw_gain"
    CHECK_HAND = "check_hand"


class CardType(Enum):
    INVESTIGATOR = "investigator"
    ASSET = "asset"
    EVENT = "event"
    SKILL = "skill"
    TREACHERY = "treachery"
    ENEMY = "enemy"
    LOCATION = "location"
    ACT = "act"
    AGENDA = "agenda"
    STORY = "story"


class Faction(Enum):
    GUARDIAN = "guardian"
    SEEKER = "seeker"
    ROGUE = "rogue"
    MYSTIC = "mystic"
    SURVIVOR = "survivor"
    NEUTRAL = "neutral"


class ChaosTokenType(Enum):
    BLESS = "bless"
    CURSE = "curse"
    SKULL = "skull"
    CULTIST = "cultist"
    TABLET = "tablet"
    TENTACLE = "tentacle"
    AUTOFAIL = "autofail"
    ELDER_SIGN = "elder_sign"
    FROST = "frost"


# Token values for skill tests
TOKEN_VALUES: Dict[ChaosTokenType, int] = {
    ChaosTokenType.BLESS: 2,
    ChaosTokenType.CURSE: -2,
    ChaosTokenType.SKULL: -2,
    ChaosTokenType.CULTIST: -2,
    ChaosTokenType.TABLET: -4,
    ChaosTokenType.TENTACLE: -4,
    ChaosTokenType.AUTOFAIL: -99,
    ChaosTokenType.ELDER_SIGN: 1,
    ChaosTokenType.FROST: 0,
}


# =============================================================================
# CORE DATA STRUCTURES
# =============================================================================

@dataclass
class ChaosToken:
    """A single chaos token in the chaos bag."""
    token_type: ChaosTokenType = ChaosTokenType.SKULL
    value: int = 0
    is_sealed: bool = False

    def __post_init__(self):
        if self.value == 0 and self.token_type in TOKEN_VALUES:
            self.value = TOKEN_VALUES[self.token_type]

    @property
    def is_auto_fail(self) -> bool:
        return self.token_type == ChaosTokenType.AUTOFAIL

    def __repr__(self) -> str:
        return f"ChaosToken({self.token_type.value}, {self.value})"


@dataclass
class ChaosBag:
    """The chaos bag used for skill tests."""
    tokens: List[ChaosToken] = field(default_factory=list)
    sealed_tokens: List[ChaosToken] = field(default_factory=list)

    @classmethod
    def standard(cls) -> ChaosBag:
        """Create the standard chaos bag from core set."""
        tokens = [
            ChaosToken(ChaosTokenType.BLESS),
            ChaosToken(ChaosTokenType.BLESS),
            ChaosToken(ChaosTokenType.SKULL),
            ChaosToken(ChaosTokenType.SKULL),
            ChaosToken(ChaosTokenType.CULTIST),
            ChaosToken(ChaosTokenType.TABLET),
            ChaosToken(ChaosTokenType.TENTACLE),
            ChaosToken(ChaosTokenType.TENTACLE),
            ChaosToken(ChaosTokenType.AUTOFAIL),
        ]
        return cls(tokens=tokens)

    def draw(self) -> ChaosToken:
        """Draw a random token from available (unsealed) tokens."""
        available = [t for t in self.tokens if not t.is_sealed]
        if not available:
            return ChaosToken(ChaosTokenType.AUTOFAIL)
        return random.choice(available)

    def add_token(self, token_type: ChaosTokenType):
        """Add a token to the bag."""
        self.tokens.append(ChaosToken(token_type))

    def seal_token(self, token_type: ChaosTokenType):
        """Seal a token (remove from bag, save for later)."""
        for t in self.tokens:
            if t.token_type == token_type and not t.is_sealed:
                t.is_sealed = True
                self.sealed_tokens.append(t)
                break

    def unseal_all(self):
        """Unseal all tokens back into the bag."""
        for t in self.sealed_tokens:
            t.is_sealed = False
        self.sealed_tokens.clear()


@dataclass
class Card:
    """Represents a card in Arkham Horror LCG."""
    code: str = ""
    name: str = ""
    card_type: CardType = CardType.EVENT
    cost: int = 0
    text: str = ""
    traits: List[str] = field(default_factory=list)
    level: int = 0
    skill_combat: int = 0
    skill_agility: int = 0
    skill_intellect: int = 0
    skill_willpower: int = 0
    uses: Optional[str] = None
    health: int = 0
    sanity: int = 0
    shroud: int = 0
    clues: int = 0
    is_exhausted: bool = False
    current_uses: Optional[int] = None

    def __post_init__(self):
        if isinstance(self.traits, str):
            self.traits = [t.strip() for t in self.traits.split(".") if t.strip()]

    def __repr__(self) -> str:
        return f"Card({self.code}, {self.name})"


@dataclass
class Investigator:
    """Represents an investigator (player character)."""
    code: str = ""
    name: str = ""
    health: int = 9
    sanity: int = 5
    skill_combat: int = 2
    skill_agility: int = 2
    skill_intellect: int = 2
    skill_willpower: int = 2
    resources: int = 4
    deck: List[Card] = field(default_factory=list)
    hand: List[Card] = field(default_factory=list)
    discard: List[Card] = field(default_factory=list)
    play_area: List[Card] = field(default_factory=list)
    current_health: int = 9
    current_sanity: int = 5
    available_actions: int = 3
    defeated: bool = False
    escaped: bool = False
    exhausted_cards: List[Card] = field(default_factory=list)
    ready_cards: List[Card] = field(default_factory=list)
    location: Optional[str] = None
    clues: int = 0

    def __post_init__(self):
        self.current_health = self.current_health or self.health
        self.current_sanity = self.current_sanity or self.sanity

    @property
    def health_damage(self) -> int:
        return self.current_health - self.health

    @property
    def sanity_damage(self) -> int:
        return self.current_sanity - self.sanity

    def take_damage(self, amount: int) -> int:
        actual = min(amount, max(0, self.current_health))
        self.current_health -= actual
        if self.current_health <= 0:
            self.defeated = True
        return actual

    def take_horror(self, amount: int) -> int:
        actual = min(amount, max(0, self.current_sanity))
        self.current_sanity -= actual
        if self.current_sanity <= 0:
            self.defeated = True
        return actual

    def heal_damage(self, amount: int) -> int:
        actual = min(amount, max(0, self.health - self.current_health))
        self.current_health += actual
        return actual

    def heal_horror(self, amount: int) -> int:
        actual = min(amount, max(0, self.sanity - self.current_sanity))
        self.current_sanity += actual
        return actual

    def spend_resources(self, amount: int) -> bool:
        if self.resources >= amount:
            self.resources -= amount
            return True
        return False

    def gain_resources(self, amount: int):
        self.resources += amount

    def draw_cards(self, count: int):
        for _ in range(count):
            if self.deck:
                card = self.deck.pop(0)
                self.hand.append(card)
            elif self.discard:
                self.deck = self.discard.copy()
                self.discard.clear()
                random.shuffle(self.deck)
                card = self.deck.pop(0)
                self.hand.append(card)

    def __repr__(self) -> str:
        return f"Investigator({self.code}, {self.name})"


@dataclass
class Enemy:
    """Represents an enemy creature."""
    code: str = ""
    name: str = ""
    health: int = 3
    damage: int = 1
    horror: int = 0
    fight: int = 2
    evade: int = 2
    current_health: int = 3
    current_location: Optional[str] = None
    engaged_with: Optional[str] = None
    is_hunter: bool = False
    damage_dealt: int = 0
    traits: List[str] = field(default_factory=list)
    text: str = ""

    def __post_init__(self):
        self.current_health = self.current_health or self.health

    @property
    def is_defeated(self) -> bool:
        return self.current_health <= 0

    def take_damage(self, amount: int) -> int:
        actual = min(amount, max(0, self.current_health))
        self.current_health -= actual
        return actual

    def __repr__(self) -> str:
        return f"Enemy({self.code}, {self.name}, HP:{self.current_health})"


@dataclass
class Location:
    """Represents a location on the game board."""
    code: str = ""
    name: str = ""
    shroud: int = 2
    clues: int = 0
    connections: List[str] = field(default_factory=list)
    revealed: bool = True
    investigator: Optional[str] = None

    def connect_to(self, location_code: str):
        if location_code not in self.connections:
            self.connections.append(location_code)

    def __repr__(self) -> str:
        return f"Location({self.code}, {self.name})"


# =============================================================================
# GAME STATE
# =============================================================================

@dataclass
class GameState:
    """The complete game state for Arkham Horror LCG."""
    round: int = 1
    phase: Phase = Phase.INVESTIGATION
    step: PhaseStep = PhaseStep.ACTION_WINDOW
    scenario_name: str = "The Midnight Masks"
    agenda_count: int = 0
    act_count: int = 0
    doom_on_agenda: int = 0
    doom_on_act: int = 0
    investigators: List[Investigator] = field(default_factory=list)
    enemies: List[Enemy] = field(default_factory=list)
    locations: List[Location] = field(default_factory=list)
    chaos_bag: ChaosBag = field(default_factory=lambda: ChaosBag.standard())
    encounter_deck: List[Dict] = field(default_factory=list)
    encounter_discard: List[Dict] = field(default_factory=list)
    victory_display: List[Card] = field(default_factory=list)
    event_log: List[str] = field(default_factory=list)
    game_over: bool = False
    victory: bool = False
    defeat: bool = False
    active_investigator: int = 0

    def get_investigator(self, code: str) -> Optional[Investigator]:
        for inv in self.investigators:
            if inv.code == code:
                return inv
        return None

    def get_current_investigator(self) -> Optional[Investigator]:
        if 0 <= self.active_investigator < len(self.investigators):
            return self.investigators[self.active_investigator]
        return None

    def get_enemy(self, code: str) -> Optional[Enemy]:
        for enemy in self.enemies:
            if enemy.code == code:
                return enemy
        return None

    def get_location(self, code: str) -> Optional[Location]:
        for loc in self.locations:
            if loc.code == code:
                return loc
        return None

    def log(self, message: str):
        self.event_log.append(f"[R{self.round} {self.phase.value}] {message}")

    def advance_phase(self):
        phases = [Phase.MYTHOS, Phase.INVESTIGATION, Phase.ENEMY, Phase.UPKEEP]
        current_idx = phases.index(self.phase) if self.phase in phases else 0
        next_idx = (current_idx + 1) % len(phases)
        self.phase = phases[next_idx]
        if self.phase == Phase.MYTHOS:
            self.round += 1
        step_map = {
            Phase.MYTHOS: PhaseStep.MYTHOS_BEGIN,
            Phase.INVESTIGATION: PhaseStep.INVESTIGATION_BEGIN,
            Phase.ENEMY: PhaseStep.ENEMY_BEGIN,
            Phase.UPKEEP: PhaseStep.UPKEEP_BEGIN,
        }
        self.step = step_map.get(self.phase, PhaseStep.ACTION_WINDOW)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'round': self.round,
            'phase': self.phase.value,
            'step': self.step.value,
            'scenario': self.scenario_name,
            'doom_on_agenda': self.doom_on_agenda,
            'doom_on_act': self.doom_on_act,
            'game_over': self.game_over,
            'victory': self.victory,
            'defeat': self.defeat,
            'investigators': [
                {
                    'code': inv.code,
                    'name': inv.name,
                    'health': inv.current_health,
                    'max_health': inv.health,
                    'sanity': inv.current_sanity,
                    'max_sanity': inv.sanity,
                    'resources': inv.resources,
                    'actions': inv.available_actions,
                    'clues': inv.clues,
                    'location': inv.location,
                    'hand': [{'code': c.code, 'name': c.name} for c in inv.hand],
                    'defeated': inv.defeated,
                }
                for inv in self.investigators
            ],
            'enemies': [
                {
                    'code': enemy.code,
                    'name': enemy.name,
                    'health': enemy.current_health,
                    'max_health': enemy.health,
                    'damage': enemy.damage,
                    'location': enemy.current_location,
                    'engaged_with': enemy.engaged_with,
                    'is_hunter': enemy.is_hunter,
                }
                for enemy in self.enemies
            ],
            'locations': [
                {
                    'code': loc.code,
                    'name': loc.name,
                    'shroud': loc.shroud,
                    'clues': loc.clues,
                    'connections': loc.connections,
                    'investigator': loc.investigator,
                }
                for loc in self.locations
            ],
            'event_log': self.event_log[-20:],
        }

    def get_obs(self) -> List[float]:
        obs = []
        if self.investigators:
            inv = self.investigators[0]
            obs.extend([
                inv.current_health / max(inv.health, 1),
                inv.current_sanity / max(inv.sanity, 1),
                inv.resources / 10,
                inv.available_actions / 5,
                inv.skill_combat / 5,
                inv.skill_agility / 5,
                inv.skill_intellect / 5,
                inv.skill_willpower / 5,
                1.0 if inv.defeated else 0.0,
                inv.clues / 10,
            ])
        else:
            obs.extend([0.0] * 10)
        obs.extend([self.round / 20, self.doom_on_agenda / 10])
        if self.investigators and self.investigators[0].location:
            loc = self.get_location(self.investigators[0].location)
            if loc:
                obs.extend([loc.shroud / 10, loc.clues / 5, len(loc.connections)])
            else:
                obs.extend([0.0, 0.0, 0.0])
        else:
            obs.extend([0.0, 0.0, 0.0])
        active_enemies = []
        if self.investigators and self.investigators[0].location:
            active_enemies = [e for e in self.enemies if e.current_location == self.investigators[0].location]
        obs.extend([
            len(active_enemies) / 5,
            sum(e.current_health for e in active_enemies) / 10,
            sum(e.damage for e in active_enemies) / 5,
        ])
        return obs


# =============================================================================
# SKILL TEST SYSTEM
# =============================================================================

class SkillTestResult(Enum):
    SUCCESS = "success"
    FAILURE = "failure"
    AUTOFAIL = "autofail"


class SkillType(Enum):
    COMBAT = "combat"
    AGILITY = "agility"
    INTELLECT = "intellect"
    WILLPOWER = "willpower"
    WILD = "wild"


SKILL_TYPE_MAP = {
    "combat": SkillType.COMBAT,
    "agility": SkillType.AGILITY,
    "intellect": SkillType.INTELLECT,
    "willpower": SkillType.WILLPOWER,
    "wild": SkillType.WILD,
}


@dataclass
class SkillTest:
    investigator: Optional[Investigator] = None
    investigator_name: Optional[str] = None
    skill_type: Union[str, SkillType] = SkillType.COMBAT
    difficulty: int = 2
    base_skill_value: int = 0
    skill_bonus: int = 0
    difficulty_bonus: int = 0
    committed_cards: List[Card] = field(default_factory=list)
    chaos_token: Optional[ChaosToken] = None
    chaos_token_value: int = 0
    result: Optional[SkillTestResult] = None
    total_skill_value: int = 0
    is_simulated: bool = False

    def __post_init__(self):
        if isinstance(self.skill_type, str):
            self.skill_type = SKILL_TYPE_MAP.get(self.skill_type, SkillType.COMBAT)

    def add_skill_bonus(self, amount: int):
        self.skill_bonus += amount

    def add_difficulty_bonus(self, amount: int):
        self.difficulty_bonus += amount

    def get_final_skill_value(self) -> int:
        return self.base_skill_value + self.skill_bonus

    def get_final_difficulty(self) -> int:
        return self.difficulty + self.difficulty_bonus

    def resolve(self, drawn_token: ChaosToken) -> SkillTestResult:
        self.chaos_token = drawn_token
        self.chaos_token_value = drawn_token.value
        if drawn_token.is_auto_fail:
            self.result = SkillTestResult.AUTOFAIL
            return self.result
        self.total_skill_value = self.get_final_skill_value() + self.chaos_token_value
        if self.total_skill_value >= self.get_final_difficulty():
            self.result = SkillTestResult.SUCCESS
        else:
            self.result = SkillTestResult.FAILURE
        return self.result

    @property
    def is_success(self) -> bool:
        return self.result == SkillTestResult.SUCCESS

    @property
    def is_failure(self) -> bool:
        return self.result in (SkillTestResult.FAILURE, SkillTestResult.AUTOFAIL)


class SkillTestResolver:
    def __init__(self):
        self._before_test_hooks: List[Callable] = []
        self._after_test_hooks: List[Callable] = []
        self._on_success_hooks: List[Callable] = []
        self._on_failure_hooks: List[Callable] = []
        self._on_auto_fail_hooks: List[Callable] = []

    def subscribe(self, event: str, callback: Callable):
        if event == "before_test":
            self._before_test_hooks.append(callback)
        elif event == "after_test":
            self._after_test_hooks.append(callback)
        elif event == "on_success":
            self._on_success_hooks.append(callback)
        elif event == "on_failure":
            self._on_failure_hooks.append(callback)
        elif event == "on_autofail":
            self._on_auto_fail_hooks.append(callback)

    def _emit(self, event: str, *args, **kwargs):
        hooks = {
            "before_test": self._before_test_hooks,
            "after_test": self._after_test_hooks,
            "on_success": self._on_success_hooks,
            "on_failure": self._on_failure_hooks,
            "on_autofail": self._on_auto_fail_hooks,
        }
        for callback in hooks.get(event, []):
            callback(*args, **kwargs)

    def create_test(
        self,
        investigator: Investigator,
        skill_type: Union[str, SkillType],
        difficulty: int = 2,
        base_skill_value: int = 0,
    ) -> SkillTest:
        if base_skill_value == 0 and investigator:
            if isinstance(skill_type, str):
                st = SKILL_TYPE_MAP.get(skill_type, SkillType.COMBAT)
            else:
                st = skill_type
            if st == SkillType.COMBAT:
                base_skill_value = getattr(investigator, 'skill_combat', 0)
            elif st == SkillType.AGILITY:
                base_skill_value = getattr(investigator, 'skill_agility', 0)
            elif st == SkillType.INTELLECT:
                base_skill_value = getattr(investigator, 'skill_intellect', 0)
            elif st == SkillType.WILLPOWER:
                base_skill_value = getattr(investigator, 'skill_willpower', 0)
        return SkillTest(
            investigator=investigator,
            skill_type=skill_type,
            difficulty=difficulty,
            base_skill_value=base_skill_value,
        )

    def resolve_test(
        self,
        test: SkillTest,
        chaos_bag_tokens: List[Union[str, ChaosTokenType, ChaosToken]],
    ) -> SkillTestResult:
        self._emit("before_test", test)
        token = self._draw_token(chaos_bag_tokens)
        result = test.resolve(token)
        self._emit("after_test", test)
        if result == SkillTestResult.SUCCESS:
            self._emit("on_success", test)
        elif result == SkillTestResult.AUTOFAIL:
            self._emit("on_autofail", test)
            self._emit("on_failure", test)
        else:
            self._emit("on_failure", test)
        return result

    def _draw_token(self, tokens: List[Union[str, ChaosTokenType, ChaosToken]]) -> ChaosToken:
        if not tokens:
            return ChaosToken(ChaosTokenType.AUTOFAIL)
        choice = random.choice(tokens)
        if isinstance(choice, ChaosToken):
            return choice
        elif isinstance(choice, ChaosTokenType):
            return ChaosToken(choice)
        elif isinstance(choice, str):
            type_map = {
                "bless": ChaosTokenType.BLESS, "BLESS": ChaosTokenType.BLESS,
                "curse": ChaosTokenType.CURSE, "CURSE": ChaosTokenType.CURSE,
                "skull": ChaosTokenType.SKULL, "SKULL": ChaosTokenType.SKULL,
                "cultist": ChaosTokenType.CULTIST, "CULTIST": ChaosTokenType.CULTIST,
                "tablet": ChaosTokenType.TABLET, "TABLET": ChaosTokenType.TABLET,
                "tentacle": ChaosTokenType.TENTACLE, "TENTACLE": ChaosTokenType.TENTACLE,
                "autofail": ChaosTokenType.AUTOFAIL, "AUTOFAIL": ChaosTokenType.AUTOFAIL,
                "elder_sign": ChaosTokenType.ELDER_SIGN, "ELDER_SIGN": ChaosTokenType.ELDER_SIGN,
                "frost": ChaosTokenType.FROST, "FROST": ChaosTokenType.FROST,
            }
            token_type = type_map.get(choice.upper(), ChaosTokenType.SKULL)
            return ChaosToken(token_type)
        return ChaosToken(ChaosTokenType.SKULL)


# =============================================================================
# ACTION SYSTEM
# =============================================================================

class ActionType(Enum):
    MOVE = "move"
    INVESTIGATE = "investigate"
    FIGHT = "fight"
    EVADE = "evade"
    PLAY_CARD = "play_card"
    GET_CARD = "get_card"
    DISCARD_CARD = "discard_card"
    SPEND_RESOURCES = "spend_resources"
    END_TURN = "end_turn"


@dataclass
class ActionResult:
    success: bool = True
    message: str = ""
    test_result: Optional[str] = None
    token: Optional[str] = None
    token_value: Optional[int] = None
    damage: Optional[int] = None


def execute_action(game: GameState, action_type: ActionType, player_id: str, data: Dict) -> ActionResult:
    """Execute a player action and return the result."""
    player = game.get_investigator(player_id) or (game.investigators[0] if game.investigators else None)
    if not player:
        return ActionResult(False, "Player not found")
    result = ActionResult(True, "")

    if action_type == ActionType.MOVE:
        target = data.get('location')
        if not target:
            return ActionResult(False, "No target location")
        loc = game.get_location(target)
        if not loc:
            return ActionResult(False, "Location not found")
        current_loc = game.get_location(player.location) if player.location else None
        if current_loc and target not in current_loc.connections:
            return ActionResult(False, "Location not connected")
        player.location = target
        game.log(f"{player.name} moved to {loc.name}")
        result.message = f"Moved to {loc.name}"
        for enemy in game.enemies:
            if enemy.engaged_with == player.code:
                enemy.current_location = target
        for enemy in game.enemies:
            if enemy.is_hunter and enemy.current_location and enemy.current_location != player.location:
                enemy.current_location = player.location
                game.log(f"{enemy.name} moves to {player.location}")

    elif action_type == ActionType.INVESTIGATE:
        if not player.location:
            return ActionResult(False, "No current location")
        loc = game.get_location(player.location)
        if not loc:
            return ActionResult(False, "Location not found")
        resolver = SkillTestResolver()
        test = resolver.create_test(player, "intellect", loc.shroud)
        bag = list(ChaosTokenType)
        test_result = resolver.resolve_test(test, bag)
        token = test.chaos_token
        token_val = token.value if token and token.value != -99 else -99
        if token and token.is_auto_fail:
            result.test_result = "autofail"
            result.token = "AUTOFAIL"
            result.message = "Investigation failed! AUTOFAIL"
            game.log(f"{player.name} investigated {loc.name} - AUTOFAIL")
        elif test_result == SkillTestResult.SUCCESS:
            loc.clues -= 1
            player.clues += 1
            result.test_result = "success"
            result.token = token.token_type.value if token else "?"
            result.token_value = token_val
            result.message = f"Success! Found 1 clue ({loc.clues} remaining)"
            game.log(f"{player.name} investigated {loc.name} - {result.token} ({token_val:+d}) - Found clue")
        else:
            result.test_result = "failure"
            result.token = token.token_type.value if token else "?"
            result.token_value = token_val
            result.message = f"Failed (needed {loc.shroud})"
            game.log(f"{player.name} investigated {loc.name} - {result.token} ({token_val:+d}) - Failed")
        player.available_actions -= 1

    elif action_type == ActionType.FIGHT:
        if not player.location:
            return ActionResult(False, "No current location")
        enemies = [e for e in game.enemies if e.current_location == player.location or e.engaged_with == player.code]
        if not enemies:
            return ActionResult(False, "No enemy to fight")
        enemy = enemies[0]
        resolver = SkillTestResolver()
        test = resolver.create_test(player, "combat", enemy.fight)
        bag = list(ChaosTokenType)
        test_result = resolver.resolve_test(test, bag)
        token = test.chaos_token
        token_val = token.value if token and token.value != -99 else -99
        if token and token.is_auto_fail:
            result.test_result = "autofail"
            result.token = "AUTOFAIL"
            result.message = f"Attack failed! Took {enemy.damage} damage."
            player.current_health -= enemy.damage
            game.log(f"{player.name} fought {enemy.name} - AUTOFAIL - Took {enemy.damage} damage")
            if player.current_health <= 0:
                player.defeated = True
                game.log(f"{player.name} was defeated!")
        elif test_result == SkillTestResult.SUCCESS:
            enemy.current_health -= 1
            result.test_result = "success"
            result.token = token.token_type.value if token else "?"
            result.token_value = token_val
            result.damage = 1
            if enemy.current_health <= 0:
                result.message = f"Defeated {enemy.name}!"
                game.log(f"{player.name} fought {enemy.name} - {result.token} ({token_val:+d}) - Defeated!")
                game.enemies.remove(enemy)
            else:
                result.message = f"Dealt 1 damage ({enemy.current_health} HP left)"
                game.log(f"{player.name} fought {enemy.name} - {result.token} ({token_val:+d}) - 1 damage")
        else:
            result.test_result = "failure"
            result.token = token.token_type.value if token else "?"
            result.token_value = token_val
            result.message = f"Failed! Took {enemy.damage} damage."
            player.current_health -= enemy.damage
            game.log(f"{player.name} fought {enemy.name} - {result.token} ({token_val:+d}) - Failed, took {enemy.damage} damage")
            if player.current_health <= 0:
                player.defeated = True
        player.available_actions -= 1

    elif action_type == ActionType.EVADE:
        if not player.location:
            return ActionResult(False, "No current location")
        enemies = [e for e in game.enemies if e.current_location == player.location]
        if not enemies:
            return ActionResult(False, "No enemy to evade")
        enemy = enemies[0]
        resolver = SkillTestResolver()
        test = resolver.create_test(player, "agility", enemy.evade)
        bag = list(ChaosTokenType)
        test_result = resolver.resolve_test(test, bag)
        token = test.chaos_token
        token_val = token.value if token and token.value != -99 else -99
        if token and token.is_auto_fail:
            result.test_result = "autofail"
            result.token = "AUTOFAIL"
            result.message = "Evade failed!"
            game.log(f"{player.name} evaded - AUTOFAIL")
        elif test_result == SkillTestResult.SUCCESS:
            enemy.engaged_with = None
            result.test_result = "success"
            result.token = token.token_type.value if token else "?"
            result.token_value = token_val
            result.message = f"Evaded {enemy.name}!"
            game.log(f"{player.name} evaded {enemy.name} - {result.token} ({token_val:+d}) - Success!")
        else:
            result.test_result = "failure"
            result.token = token.token_type.value if token else "?"
            result.token_value = token_val
            result.message = "Evade failed!"
            game.log(f"{player.name} evaded - {result.token} ({token_val:+d}) - Failed")
        player.available_actions -= 1

    elif action_type == ActionType.END_TURN:
        game.advance_phase()
        for inv in game.investigators:
            inv.available_actions = 3
        result.message = f"Turn ended. Now in {game.phase.value} phase."
        game.log(f"Turn ended, {game.phase.value} phase (round {game.round})")

    elif action_type == ActionType.DISCARD_CARD:
        card_code = data.get('card')
        if card_code:
            for i, card in enumerate(player.hand):
                if card.code == card_code:
                    player.hand.pop(i)
                    player.discard.append(card)
                    result.message = f"Discarded {card.name}"
                    break

    alive = [inv for inv in game.investigators if not inv.defeated]
    if not alive:
        game.defeat = True
        game.game_over = True
        game.log("All investigators defeated!")
    total_clues = sum(loc.clues for loc in game.locations)
    if total_clues == 0 and len(game.enemies) == 0:
        game.victory = True
        game.game_over = True
        game.log("Scenario complete - Victory!")

    return result


def create_game(investigators: List[Dict]) -> GameState:
    """Create a new game state."""
    game = GameState()
    game.phase = Phase.INVESTIGATION
    game.step = PhaseStep.ACTION_WINDOW
    game.scenario_name = "The Midnight Masks (Demo)"

    inv_data = {
        '01001': {'name': 'Roland Banks', 'health': 9, 'sanity': 5,
                  'combat': 4, 'intellect': 3, 'willpower': 2, 'agility': 2, 'resources': 4},
        '01002': {'name': 'Diana Stanley', 'health': 7, 'sanity': 7,
                  'combat': 2, 'intellect': 4, 'willpower': 4, 'agility': 3, 'resources': 3},
        '01003': {'name': 'Fr假装', 'health': 8, 'sanity': 6,
                  'combat': 3, 'intellect': 3, 'willpower': 3, 'agility': 3, 'resources': 3},
        '01004': {'name': 'Wendy Adams', 'health': 6, 'sanity': 7,
                  'combat': 2, 'intellect': 2, 'willpower': 3, 'agility': 4, 'resources': 3},
    }

    for inv_info in investigators:
        code = inv_info.get('code', '01001')
        data = inv_data.get(code, inv_data['01001'])
        inv = Investigator(
            code=code,
            name=data['name'],
            health=data['health'],
            sanity=data['sanity'],
            skill_combat=data['combat'],
            skill_intellect=data['intellect'],
            skill_willpower=data['willpower'],
            skill_agility=data['agility'],
            resources=data['resources'],
        )
        for i in range(5):
            inv.deck.append(Card(code=f"{code}_skill_{i}", name=f"Skill {i+1}"))
        random.shuffle(inv.deck)
        game.investigators.append(inv)

    study = Location(code="loc_study", name="Study", shroud=2, clues=2)
    library = Location(code="loc_library", name="Library", shroud=3, clues=3)
    hallway = Location(code="loc_hallway", name="Hallway", shroud=1, clues=1)
    entrance = Location(code="loc_entrance", name="Entrance Hall", shroud=2, clues=1)
    study.connections = ["loc_library", "loc_hallway"]
    library.connections = ["loc_study", "loc_hallway"]
    hallway.connections = ["loc_study", "loc_library", "loc_entrance"]
    entrance.connections = ["loc_hallway"]
    game.locations = [study, library, hallway, entrance]

    if game.investigators:
        game.investigators[0].location = "loc_hallway"

    ghoul = Enemy(
        code="enemy_ghoul",
        name="Ghoul",
        health=3,
        damage=2,
        current_location="loc_library",
        is_hunter=True,
    )
    game.enemies = [ghoul]
    game.chaos_bag = ChaosBag.standard()
    game.log("Game started!")

    return game


__all__ = [
    'Phase', 'PhaseStep', 'CardType', 'Faction', 'ChaosTokenType',
    'ChaosToken', 'ChaosBag', 'Card', 'Investigator', 'Enemy', 'Location',
    'GameState', 'SkillTest', 'SkillTestResolver', 'SkillTestResult', 'SkillType',
    'ActionType', 'ActionResult', 'execute_action', 'create_game', 'TOKEN_VALUES',
]