"""
Card Effect DSL - Declarative card effect definitions.
Inspired by arkham-horror-reference's Effect.Builder pattern.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List, Callable, Dict, Any, Union
from enum import Enum
from abc import ABC, abstractmethod


# =============================================================================
# EFFECT DSL TYPES
# =============================================================================

class EffectWindow(Enum):
    """When an effect can trigger."""
    FAST = "fast"
    DURING_COMBAT = "during_combat"
    DURING_INVESTIGATION = "during_investigation"
    AFTER_SKILL_TEST = "after_skill_test"
    AFTER_SKILL_TEST_FAIL = "after_skill_test_fail"
    AFTER_SKILL_TEST_SUCC = "after_skill_test_succ"
    ON_DAMAGE = "on_damage"
    ON_HORROR = "on_horror"
    WHEN_REVEALED = "when_revealed"
    WHEN_DRAW_ENCOUNTER = "when_draw_encounter"
    ALWAYS = "always"
    ON_SPAWN = "on_spawn"
    ON_DEFEAT = "on_defeat"
    ON_ELIMINATED = "on_eliminated"


class EffectTarget(Enum):
    """What the effect targets."""
    SELF = "self"
    INVESTIGATOR = "investigator"
    INVESTIGATOR_SKILL = "investigator_skill"
    ENEMY = "enemy"
    ENEMY_ATTACK = "enemy_attack"
    LOCATION = "location"
    LOCATION_CONNECTED = "location_connected"
    RESOURCES = "resources"
    CLUES = "clues"
    CARD = "card"
    ATTACHMENT = "attachment"
    CHAOS_BAG = "chaos_bag"
    GAME = "game"


@dataclass
class Cost:
    """Cost to activate an effect."""
    actions: int = 0
    resources: int = 0
    health: int = 0
    sanity: int = 0
    discard_card: bool = False
    use_charges: int = 0

    def can_pay(self, investigator: 'Investigator') -> bool:
        if self.actions > investigator.available_actions:
            return False
        if self.resources > investigator.resources:
            return False
        if self.health > investigator.current_health:
            return False
        if self.sanity > investigator.current_sanity:
            return False
        return True

    def pay(self, investigator: 'Investigator') -> bool:
        if not self.can_pay(investigator):
            return False
        investigator.available_actions -= self.actions
        investigator.resources -= self.resources
        return True


@dataclass
class EffectResult:
    """Result of an effect execution."""
    success: bool
    message: str
    damage_dealt: int = 0
    horror_dealt: int = 0
    resources_gained: int = 0
    clues_gained: int = 0
    cards_drawn: int = 0
    tokens_sealed: List[Any] = field(default_factory=list)
    side_effects: List[Any] = field(default_factory=list)


# =============================================================================
# EFFECT OPERATIONS
# =============================================================================

class EffectOp(ABC):
    """Base class for effect operations."""
    
    @abstractmethod
    def resolve(self, game: 'GameState', source: Any, target: Any, context: Dict[str, Any]) -> EffectResult:
        pass


@dataclass
class DealDamage(EffectOp):
    """Deal damage to a target."""
    amount: Union[int, str] = 1
    damage_type: str = "damage"
    
    def resolve(self, game: 'GameState', source: Any, target: Any, context: Dict[str, Any]) -> EffectResult:
        amount = context.get("skill_test_value", self.amount) if isinstance(self.amount, str) else self.amount
        
        if hasattr(target, 'take_damage'):
            actual = target.take_damage(amount)
            return EffectResult(
                success=True,
                message=f"Dealt {actual} damage",
                damage_dealt=actual
            )
        return EffectResult(success=False, message="Invalid target for damage")


@dataclass
class GainResources(EffectOp):
    """Gain resources."""
    amount: int = 1
    
    def resolve(self, game: 'GameState', source: Any, target: Any, context: Dict[str, Any]) -> EffectResult:
        if hasattr(target, 'gain_resources'):
            target.gain_resources(self.amount)
            return EffectResult(
                success=True,
                message=f"Gained {self.amount} resources",
                resources_gained=self.amount
            )
        return EffectResult(success=False, message="Invalid target for resources")


@dataclass
class DrawCards(EffectOp):
    """Draw cards."""
    amount: int = 1
    
    def resolve(self, game: 'GameState', source: Any, target: Any, context: Dict[str, Any]) -> EffectResult:
        if hasattr(target, 'draw_cards'):
            target.draw_cards(self.amount)
            return EffectResult(
                success=True,
                message=f"Drew {self.amount} cards",
                cards_drawn=self.amount
            )
        return EffectResult(success=False, message="Invalid target for drawing cards")


@dataclass
class DiscoverClues(EffectOp):
    """Discover clues at a location."""
    amount: int = 1
    
    def resolve(self, game: 'GameState', source: Any, target: Any, context: Dict[str, Any]) -> EffectResult:
        if hasattr(target, 'clues') and hasattr(source, 'clues'):
            target.clues += self.amount
            source.clues += self.amount
            return EffectResult(
                success=True,
                message=f"Discovered {self.amount} clues",
                clues_gained=self.amount
            )
        return EffectResult(success=False, message="Invalid target for discovering clues")


@dataclass
class SealToken(EffectOp):
    """Seal a chaos token."""
    token_type: str = "skull"
    
    def resolve(self, game: 'GameState', source: Any, target: Any, context: Dict[str, Any]) -> EffectResult:
        from src.engine.core import ChaosTokenType
        try:
            token_enum = ChaosTokenType(self.token_type)
            game.chaos_bag.seal_token(token_enum)
            return EffectResult(
                success=True,
                message=f"Sealed {self.token_type}",
                tokens_sealed=[self.token_type]
            )
        except ValueError:
            return EffectResult(success=False, message=f"Invalid token type: {self.token_type}")


@dataclass
class ModifySkill(EffectOp):
    """Modify skill value for a test."""
    skill_type: str
    amount: int
    during_test: bool = True
    
    def resolve(self, game: 'GameState', source: Any, target: Any, context: Dict[str, Any]) -> EffectResult:
        return EffectResult(success=True, message=f"Modified {self.skill_type} by {self.amount}")


@dataclass
class HealDamage(EffectOp):
    """Heal damage or horror."""
    amount: int = 1
    heal_type: str = "damage"
    
    def resolve(self, game: 'GameState', source: Any, target: Any, context: Dict[str, Any]) -> EffectResult:
        if self.heal_type == "damage" and hasattr(target, 'heal_damage'):
            healed = target.heal_damage(self.amount)
            return EffectResult(success=True, message=f"Healed {healed} damage", damage_dealt=-healed)
        elif self.heal_type == "horror" and hasattr(target, 'heal_horror'):
            healed = target.heal_horror(self.amount)
            return EffectResult(success=True, message=f"Healed {healed} horror", horror_dealt=-healed)
        return EffectResult(success=False, message="Invalid target for healing")


@dataclass
class AddAction(EffectOp):
    """Add extra actions."""
    amount: int = 1
    
    def resolve(self, game: 'GameState', source: Any, target: Any, context: Dict[str, Any]) -> EffectResult:
        if hasattr(target, 'available_actions'):
            target.available_actions += self.amount
            return EffectResult(success=True, message=f"Gained {self.amount} actions")
        return EffectResult(success=False, message="Invalid target for actions")


@dataclass
class RevealLocation(EffectOp):
    """Reveal a location."""
    def resolve(self, game: 'GameState', source: Any, target: Any, context: Dict[str, Any]) -> EffectResult:
        if hasattr(target, 'revealed'):
            target.revealed = True
            return EffectResult(success=True, message=f"Revealed {target.name}")
        return EffectResult(success=False, message="Invalid target for reveal")


# =============================================================================
# EFFECT COMBINATORS
# =============================================================================

@dataclass
class Sequence(EffectOp):
    """Execute multiple effects in sequence."""
    effects: List[EffectOp]
    
    def resolve(self, game: 'GameState', source: Any, target: Any, context: Dict[str, Any]) -> EffectResult:
        results = []
        for effect in self.effects:
            result = effect.resolve(game, source, target, context)
            results.append(result)
            if not result.success:
                return result
        
        return EffectResult(
            success=True,
            message="; ".join(r.message for r in results),
            damage_dealt=sum(r.damage_dealt for r in results),
            horror_dealt=sum(r.horror_dealt for r in results),
            resources_gained=sum(r.resources_gained for r in results),
            clues_gained=sum(r.clues_gained for r in results),
            cards_drawn=sum(r.cards_drawn for r in results),
        )


@dataclass
class Conditional(EffectOp):
    """Conditional effect based on game state."""
    condition: Callable[['GameState', Any, Any, Dict], bool]
    if_true: EffectOp
    if_false: Optional[EffectOp] = None
    
    def resolve(self, game: 'GameState', source: Any, target: Any, context: Dict[str, Any]) -> EffectResult:
        if self.condition(game, source, target, context):
            return self.if_true.resolve(game, source, target, context)
        elif self.if_false:
            return self.if_false.resolve(game, source, target, context)
        return EffectResult(success=True, message="Condition not met")


@dataclass
class IfSkillTestSucceeds(EffectOp):
    """Effect that only triggers on skill test success."""
    then_effect: EffectOp
    else_effect: Optional[EffectOp] = None
    
    def resolve(self, game: 'GameState', source: Any, target: Any, context: Dict[str, Any]) -> EffectResult:
        test_success = context.get("skill_test_success", False)
        if test_success:
            return self.then_effect.resolve(game, source, target, context)
        elif self.else_effect:
            return self.else_effect.resolve(game, source, target, context)
        return EffectResult(success=True, message="Skill test did not succeed")


@dataclass
class Repeat(EffectOp):
    """Repeat an effect multiple times."""
    effect: EffectOp
    times: Union[int, str] = 2
    
    def resolve(self, game: 'GameState', source: Any, target: Any, context: Dict[str, Any]) -> EffectResult:
        n = context.get("repeat_count", self.times) if isinstance(self.times, str) else self.times
        results = []
        for _ in range(n):
            result = self.effect.resolve(game, source, target, context)
            results.append(result)
            if not result.success:
                break
        
        return EffectResult(
            success=all(r.success for r in results),
            message=f"Repeated {len(results)} times: {results[-1].message if results else 'no effect'}",
            damage_dealt=sum(r.damage_dealt for r in results),
            horror_dealt=sum(r.horror_dealt for r in results),
            resources_gained=sum(r.resources_gained for r in results),
            clues_gained=sum(r.clues_gained for r in results),
        )


# =============================================================================
# CARD EFFECT DEFINITION
# =============================================================================

@dataclass
class CardEffect:
    """A card effect definition using the DSL."""
    window: EffectWindow = EffectWindow.FAST
    cost: Optional[Cost] = None
    target: EffectTarget = EffectTarget.SELF
    operation: Optional[EffectOp] = None
    criteria: Optional[Callable[['GameState', Any, Any], bool]] = None
    description: str = ""
    
    def can_activate(self, game: 'GameState', investigator: 'Investigator', card: 'Card') -> bool:
        if self.cost and not self.cost.can_pay(investigator):
            return False
        if self.criteria and not self.criteria(game, investigator, card):
            return False
        return True
    
    def activate(self, game: 'GameState', investigator: 'Investigator', card: 'Card', target: Any = None) -> EffectResult:
        if not self.can_activate(game, investigator, card):
            return EffectResult(success=False, message="Cannot activate effect")
        
        if self.cost:
            self.cost.pay(investigator)
        
        if self.operation:
            ctx = {"investigator": investigator, "card": card}
            return self.operation.resolve(game, card, target or investigator, ctx)
        
        return EffectResult(success=True, message="Effect resolved")


# =============================================================================
# EFFECT LIBRARY - Common effects as reusable builders
# =============================================================================

class Effects:
    """Library of common effect operations."""
    
    @staticmethod
    def deal_damage(amount: Union[int, str] = 1, damage_type: str = "damage") -> DealDamage:
        return DealDamage(amount=amount, damage_type=damage_type)
    
    @staticmethod
    def gain_resources(amount: int = 1) -> GainResources:
        return GainResources(amount=amount)
    
    @staticmethod
    def draw_cards(amount: int = 1) -> DrawCards:
        return DrawCards(amount=amount)
    
    @staticmethod
    def discover_clues(amount: int = 1) -> DiscoverClues:
        return DiscoverClues(amount=amount)
    
    @staticmethod
    def seal_token(token_type: str = "skull") -> SealToken:
        return SealToken(token_type=token_type)
    
    @staticmethod
    def heal(amount: int = 1, heal_type: str = "damage") -> HealDamage:
        return HealDamage(amount=amount, heal_type=heal_type)
    
    @staticmethod
    def extra_action(amount: int = 1) -> AddAction:
        return AddAction(amount=amount)
    
    @staticmethod
    def sequence(*ops: EffectOp) -> Sequence:
        return Sequence(list(ops))
    
    @staticmethod
    def on_succeed(then_op: EffectOp, else_op: Optional[EffectOp] = None) -> IfSkillTestSucceeds:
        return IfSkillTestSucceeds(then_effect=then_op, else_effect=else_op)
    
    @staticmethod
    def repeat(op: EffectOp, times: Union[int, str] = 2) -> Repeat:
        return Repeat(effect=op, times=times)


# =============================================================================
# CARD REGISTRY
# =============================================================================

class CardRegistry:
    """Registry of cards with their effects."""
    
    _cards: Dict[str, CardEffect] = {}
    
    @classmethod
    def register(cls, card_code: str, effect: CardEffect):
        cls._cards[card_code] = effect
    
    @classmethod
    def get(cls, card_code: str) -> Optional[CardEffect]:
        return cls._cards.get(card_code)
    
    @classmethod
    def clear(cls):
        cls._cards.clear()


# =============================================================================
# EXAMPLE CARD DEFINITIONS
# =============================================================================

def register_core_cards():
    """Register effects for core set cards."""
    # Beat Cop - Asset: +1 combat, +1 willpower
    CardRegistry.register("core_001", CardEffect(
        window=EffectWindow.FAST,
        description="+1 combat. +1 willpower."
    ))
    
    # Flashlight - Asset: +1 intellect
    CardRegistry.register("core_002", CardEffect(
        window=EffectWindow.FAST,
        description="+1 intellect"
    ))
    
    # Roland's .38 Revolver - Asset: +2 combat
    CardRegistry.register("core_010", CardEffect(
        window=EffectWindow.FAST,
        description="+2 combat"
    ))