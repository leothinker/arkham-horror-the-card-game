"""
Tests for Card Effect DSL.
Run with: PYTHONPATH=. pytest tests/test_effects.py -v
"""

import pytest
from src.engine import (
    GameState, Investigator, Location, Enemy, Card, CardType, create_game
)
from src.engine.effects import (
    CardEffect, EffectWindow, EffectTarget, EffectResult, EffectOp,
    Effects, CardRegistry, Cost, DealDamage, GainResources, DrawCards,
    DiscoverClues, HealDamage, AddAction, Sequence, Conditional, IfSkillTestSucceeds, Repeat,
)


class TestCost:
    """Tests for Cost structure."""
    
    def test_cost_can_pay(self):
        """Test cost payment validation."""
        inv = Investigator(code="01001", name="Test Investigator")
        inv.available_actions = 2
        inv.resources = 5
        inv.current_health = 5
        
        cost = Cost(actions=1, resources=2)
        assert cost.can_pay(inv) is True
        
        cost2 = Cost(actions=5)
        assert cost2.can_pay(inv) is False
        
        cost3 = Cost(resources=10)
        assert cost3.can_pay(inv) is False


class TestEffectOps:
    """Tests for effect operations."""
    
    def test_deal_damage(self):
        """Test damage dealing."""
        game = create_game([{'code': '01001'}])
        enemy = Enemy(code="enemy01", name="Ghoul", health=3)
        game.enemies.append(enemy)
        
        effect = DealDamage(amount=2)
        result = effect.resolve(game, None, enemy, {})
        
        assert result.success is True
        assert result.damage_dealt == 2
        assert enemy.current_health == 1
    
    def test_gain_resources(self):
        """Test resource gaining."""
        game = create_game([{'code': '01001'}])
        inv = game.investigators[0]
        initial = inv.resources
        
        effect = GainResources(amount=3)
        result = effect.resolve(game, None, inv, {})
        
        assert result.success is True
        assert result.resources_gained == 3
        assert inv.resources == initial + 3
    
    def test_draw_cards(self):
        """Test card drawing."""
        game = create_game([{'code': '01001'}])
        inv = game.investigators[0]
        inv.deck = [Card(code=f"card{i}", name=f"Card {i}") for i in range(10)]
        initial_hand = len(inv.hand)
        
        effect = DrawCards(amount=2)
        result = effect.resolve(game, None, inv, {})
        
        assert result.success is True
        assert result.cards_drawn == 2
        assert len(inv.hand) == initial_hand + 2
    
    def test_heal_damage(self):
        """Test healing."""
        game = create_game([{'code': '01001'}])
        inv = game.investigators[0]
        inv.take_damage(3)  # Take some damage
        
        effect = HealDamage(amount=2, heal_type="damage")
        result = effect.resolve(game, None, inv, {})
        
        assert result.success is True
    
    def test_extra_action(self):
        """Test gaining extra actions."""
        game = create_game([{'code': '01001'}])
        inv = game.investigators[0]
        initial_actions = inv.available_actions
        
        effect = AddAction(amount=1)
        result = effect.resolve(game, None, inv, {})
        
        assert result.success is True
        assert inv.available_actions == initial_actions + 1


class TestCombinators:
    """Tests for effect combinators."""
    
    def test_sequence(self):
        """Test sequence of effects."""
        game = create_game([{'code': '01001'}])
        inv = game.investigators[0]
        
        seq = Sequence([
            GainResources(amount=1),
            AddAction(amount=1)
        ])
        result = seq.resolve(game, None, inv, {})
        
        assert result.success is True
        assert result.resources_gained == 1
        assert "Gained 1 resources; Gained 1 actions" == result.message
    
    def test_conditional_true(self):
        """Test conditional with true condition."""
        game = create_game([{'code': '01001'}])
        inv = game.investigators[0]
        
        cond = Conditional(
            condition=lambda g, s, t, c: True,
            if_true=GainResources(amount=1),
            if_false=GainResources(amount=0)
        )
        result = cond.resolve(game, None, inv, {})
        
        assert result.success is True
        assert result.resources_gained == 1
    
    def test_conditional_false(self):
        """Test conditional with false condition."""
        game = create_game([{'code': '01001'}])
        inv = game.investigators[0]
        
        cond = Conditional(
            condition=lambda g, s, t, c: False,
            if_true=GainResources(amount=1),
            if_false=GainResources(amount=2)
        )
        result = cond.resolve(game, None, inv, {})
        
        assert result.success is True
        assert result.resources_gained == 2
    
    def test_if_skill_test_succeeds_true(self):
        """Test skill test success trigger."""
        game = create_game([{'code': '01001'}])
        inv = game.investigators[0]
        
        effect = IfSkillTestSucceeds(
            then_effect=GainResources(amount=3),
            else_effect=GainResources(amount=1)
        )
        result = effect.resolve(game, None, inv, {"skill_test_success": True})
        
        assert result.success is True
        assert result.resources_gained == 3
    
    def test_if_skill_test_succeeds_false(self):
        """Test skill test failure trigger."""
        game = create_game([{'code': '01001'}])
        inv = game.investigators[0]
        
        effect = IfSkillTestSucceeds(
            then_effect=GainResources(amount=3),
            else_effect=GainResources(amount=1)
        )
        result = effect.resolve(game, None, inv, {"skill_test_success": False})
        
        assert result.success is True
        assert result.resources_gained == 1
    
    def test_repeat(self):
        """Test repeating effect."""
        game = create_game([{'code': '01001'}])
        inv = game.investigators[0]
        
        effect = Repeat(GainResources(amount=1), times=3)
        result = effect.resolve(game, None, inv, {})
        
        assert result.success is True
        assert result.resources_gained == 3


class TestCardRegistry:
    """Tests for card registry."""
    
    def test_register_and_get(self):
        """Test registering and retrieving card effects."""
        CardRegistry.clear()
        
        effect = CardEffect(
            window=EffectWindow.FAST,
            description="Test effect"
        )
        CardRegistry.register("test_card", effect)
        
        retrieved = CardRegistry.get("test_card")
        assert retrieved is not None
        assert retrieved.description == "Test effect"
    
    def test_get_nonexistent(self):
        """Test getting a card that doesn't exist."""
        CardRegistry.clear()
        
        result = CardRegistry.get("nonexistent")
        assert result is None
    
    def test_card_effect_activation(self):
        """Test activating a card effect."""
        CardRegistry.clear()
        
        game = create_game([{'code': '01001'}])
        inv = game.investigators[0]
        inv.resources = 5
        inv.available_actions = 2
        
        effect = CardEffect(
            window=EffectWindow.FAST,
            cost=Cost(resources=2),
            operation=GainResources(amount=3)
        )
        
        result = effect.activate(game, inv, None)
        
        assert result.success is True
        assert result.resources_gained == 3
        assert inv.resources == 6  # 5 - 2 cost + 3 gained


class TestEffectsLibrary:
    """Tests for the Effects helper library."""
    
    def test_sequence_builder(self):
        """Test building sequences with Effects helper."""
        game = create_game([{'code': '01001'}])
        inv = game.investigators[0]
        
        seq = Effects.sequence(
            Effects.gain_resources(2),
            Effects.draw_cards(1)
        )
        result = seq.resolve(game, None, inv, {})
        
        assert result.success is True
        assert result.resources_gained == 2
        assert result.cards_drawn == 1
    
    def test_on_succeed_builder(self):
        """Test building conditional effects."""
        game = create_game([{'code': '01001'}])
        inv = game.investigators[0]
        
        effect = Effects.on_succeed(
            Effects.gain_resources(5),
            Effects.gain_resources(1)
        )
        result = effect.resolve(game, None, inv, {"skill_test_success": True})
        
        assert result.success is True
        assert result.resources_gained == 5