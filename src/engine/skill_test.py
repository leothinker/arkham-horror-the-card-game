"""Skill test resolution system with event-driven architecture."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Callable, Protocol
import random


class SkillTestResult(Enum):
    SUCCESS = auto()
    FAILURE = auto()


@dataclass
class SkillTest:
    """
    Represents a skill test with modifiers and chaos bag resolution.
    Uses an event-driven approach for card responses.
    """
    investigator_name: str
    skill_type: str  # combat, agility, intellect, willpower
    difficulty: int = 2  # default difficulty
    base_skill_value: int = 0
    modifiers: list[CardModifier] = field(default_factory=list)
    chaos_token: str | None = None
    result: SkillTestResult | None = None
    total_skill_value: int = 0
    token_value: int = 0

    def add_modifier(self, skill_bonus: int = 0, damage_bonus: int = 0):
        """Add a modifier to the skill test."""
        self.modifiers.append(CardModifier(skill_bonus, damage_bonus))

    def resolve(self, chaos_bag: list[str]) -> SkillTestResult:
        """
        Resolve the skill test by:
        1. Calculating total skill value
        2. Drawing from chaos bag
        3. Comparing against difficulty
        """
        # Calculate total skill value
        self.total_skill_value = self.base_skill_value + sum(m.skill_bonus for m in self.modifiers)

        # Draw chaos token
        token_key = random.choice(chaos_bag)
        token_map = {
            "BLESS": 2, "BLESS_2": 2, "BLESS_3": 3,
            "CURSE": -2, "CURSE_2": -3,
            "SKULL": -2, "CULTIST": -2, "TABLET": -4,
            "ELDER_SIGN": 1, "ELDER_THING": -4, "TENTACLE": -4,
            "AUTOFAIL": -999,
        }
        self.token_value = token_map.get(token_key, -2)
        self.chaos_token = token_key

        # Check for auto-fail
        if self.token_value == -999:
            self.result = SkillTestResult.FAILURE
            return self.result

        # Calculate final value
        final_value = self.total_skill_value + self.token_value
        self.result = SkillTestResult.SUCCESS if final_value >= self.difficulty else SkillTestResult.FAILURE
        return self.result

    def get_damage(self) -> int:
        """Get damage from the test (for combat tests)."""
        if self.result != SkillTestResult.FAILURE:
            return 0
        # On failure, token penalty determines damage
        return max(0, abs(self.token_value)) if self.token_value < 0 else 0


@dataclass
class CardModifier:
    """Represents modifiers from cards during skill tests."""
    skill_bonus: int = 0
    damage_bonus: int = 0


@dataclass
class SkillTestResolver:
    """
    Resolves skill tests with an event bus for card responses.
    This allows future card effects to hook into test resolution.
    """
    def __init__(self):
        self._event_bus: dict[str, list[Callable]] = {
            "before_test": [],
            "after_test": [],
            "on_success": [],
            "on_failure": [],
        }

    def subscribe(self, event: str, callback: Callable):
        """Subscribe a callback to an event."""
        if event in self._event_bus:
            self._event_bus[event].append(callback)

    def _emit(self, event: str, *args, **kwargs):
        """Emit an event to all subscribers."""
        for callback in self._event_bus.get(event, []):
            callback(*args, **kwargs)

    def resolve_test(self, test: SkillTest, chaos_bag: list[str]) -> SkillTestResult:
        """Resolve a skill test with event hooks."""
        self._emit("before_test", test)
        result = test.resolve(chaos_bag)
        self._emit("after_test", test)

        if result == SkillTestResult.SUCCESS:
            self._emit("on_success", test)
        else:
            self._emit("on_failure", test)

        return result
