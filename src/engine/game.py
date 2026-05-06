"""Core game engine for Arkham Horror LCG."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Protocol, Callable
import random


class Phase(Enum):
    MYTHOS = auto()
    INVESTIGATOR = auto()
    ENEMY = auto()
    UPKEEP = auto()


class ActionType(Enum):
    MOVE = auto()
    INVESTIGATE = auto()
    FIGHT = auto()
    EVADE = auto()
    PLAY_CARD = auto()
    SPEND_RESOURCE = auto()
    END_TURN = auto()


@dataclass
class Card:
    """Represents a card in the game."""
    name: str
    code: str
    cost: int = 0
    skill_icon: str | None = None  # combat, agility, intellect, willpower
    traits: list[str] = field(default_factory=list)
    text: str = ""
    card_type: str = ""  # event, asset, skill, etc.

    # For assets
    uses: int = 0  # ammo, supplies, charges

    def __post_init__(self):
        self._effects: list[Callable] = []


@dataclass
class Investigator:
    """Represents an investigator."""
    name: str
    code: str
    health: int
    sanity: int
    resources: int = 4
    actions: int = 3

    # Skills (base values)
    combat: int = 2
    agility: int = 2
    intellect: int = 2
    willpower: int = 2

    # Current state
    current_health: int | None = None
    current_sanity: int | None = None
    location: Location | None = None
    hand: list[Card] = field(default_factory=list)
    deck: list[Card] = field(default_factory=list)
    in_play: list[Card] = field(default_factory=list)
    defeated: bool = False

    def __post_init__(self):
        self.current_health = self.current_health or self.health
        self.current_sanity = self.current_sanity or self.sanity


class ChaosToken(Enum):
    """Chaos bag tokens."""
    BLESS = 1
    BLESS_2 = 2
    BLESS_3 = 3
    CURSE = -1
    CURSE_2 = -2
    SKULL = -2
    CULTIST = -1
    TABLET = -2
    ELDER_SIGN = 1
    ELDER_THING = -2
    AUTOFAIL = -99
    TENTACLE = -3


@dataclass
class ChaosBag:
    """Chaos bag for skill tests."""
    tokens: list[ChaosToken] = field(default_factory=lambda: [
        ChaosToken.BLESS,
        ChaosToken.SKULL,
        ChaosToken.SKULL,
        ChaosToken.CULTIST,
        ChaosToken.TABLET,
        ChaosToken.TENTACLE,
        ChaosToken.TENTACLE,
        ChaosToken.AUTOFAIL,
    ])

    def draw(self) -> ChaosToken:
        """Draw a random token from the bag."""
        return random.choice(self.tokens)


@dataclass
class Location:
    """Represents a location in the game."""
    name: str
    code: str
    clues: int = 0
    connected_locations: list[Location] = field(default_factory=list)
    enemies: list[Enemy] = field(default_factory=list)
    investigated: bool = False

    def add_connection(self, other: Location):
        if other not in self.connected_locations:
            self.connected_locations.append(other)
        if self not in other.connected_locations:
            other.connected_locations.append(self)


@dataclass
class Enemy:
    """Represents an enemy."""
    name: str
    code: str
    health: int
    damage: int = 1
    sanity_damage: int = 0
    willpower: int = 0  # fight requirement
    engaged_investigator: Investigator | None = None

    @property
    def is_active(self) -> bool:
        return self.engaged_investigator is not None


@dataclass
class GameState:
    """
    Core game state for Arkham Horror LCG.
    This is the central state container that gets passed to the AI.
    """
    phase: Phase = Phase.INVESTIGATOR
    round: int = 1
    agenda_advancement: int = 0
    agenda_doom: int = 0
    act_advancement: int = 0

    # Entities
    investigator: Investigator | None = None
    chaos_bag: ChaosBag = field(default_factory=ChaosBag)
    current_location: Location | None = None
    locations: list[Location] = field(default_factory=list)

    # Event log for debugging/AI
    event_log: list[str] = field(default_factory=list)

    def get_obs(self) -> list[float]:
        """
        Vectorize game state for AI consumption.
        Returns a flat array of normalized values.
        """
        obs = []
        if self.investigator:
            inv = self.investigator
            obs.extend([
                inv.current_health / inv.health if inv.current_health else 0,
                inv.current_sanity / inv.sanity if inv.current_sanity else 0,
                inv.resources / 10,  # normalize
                inv.actions / 5,
                inv.combat / 5,
                inv.agility / 5,
                inv.intellect / 5,
                inv.willpower / 5,
                1.0 if inv.defeated else 0.0,
            ])
        else:
            obs.extend([0.0] * 9)

        obs.extend([
            self.agenda_advancement / 20,
            self.agenda_doom / 10,
            self.act_advancement / 20,
            self.round / 20,
        ])

        # Location info
        if self.current_location:
            obs.extend([
                1.0,  # has location
                self.current_location.clues / 5,
                len(self.current_location.enemies) / 5,
            ])
        else:
            obs.extend([0.0, 0.0, 0.0])

        return obs

    def log(self, message: str):
        """Log a game event."""
        self.event_log.append(f"[Round {self.round}] {message}")
