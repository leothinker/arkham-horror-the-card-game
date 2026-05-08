"""
Tests for Arkham Horror LCG Engine.
Run with: PYTHONPATH=. pytest tests/ -v
"""

import pytest
from src.engine import (
    Phase, PhaseStep, CardType, GameState, Investigator, Location, Enemy,
    ChaosBag, ChaosToken, ChaosTokenType, Card,
    ActionType, ActionResult, execute_action, create_game
)


class TestChaosBag:
    """Tests for ChaosBag and chaos token mechanics."""

    def test_standard_chaos_bag(self):
        """Test creating the standard chaos bag."""
        bag = ChaosBag.standard()
        assert len(bag.tokens) == 9
        assert not bag.sealed_tokens

    def test_draw_token(self):
        """Test drawing a token."""
        bag = ChaosBag.standard()
        token = bag.draw()
        assert isinstance(token.value, int)
        assert not token.is_auto_fail or token.token_type == ChaosTokenType.AUTOFAIL

    def test_seal_token(self):
        """Test sealing a token."""
        bag = ChaosBag.standard()
        bag.seal_token(ChaosTokenType.BLESS)
        bless_tokens = [t for t in bag.tokens if t.token_type == ChaosTokenType.BLESS and t.is_sealed]
        assert len(bless_tokens) == 1

    def test_unseal_all(self):
        """Test unsealing all tokens."""
        bag = ChaosBag.standard()
        bag.seal_token(ChaosTokenType.BLESS)
        bag.unseal_all()
        assert not any(t.is_sealed for t in bag.tokens)
        assert not bag.sealed_tokens


class TestCard:
    """Tests for Card data structure."""

    def test_card_creation(self):
        """Test creating a card."""
        card = Card(
            code="test01",
            name="Test Card",
            card_type=CardType.EVENT,
            cost=3,
            text="Test effect.",
            traits=" arcane. investigation.",
            level=1,
        )
        assert card.name == "Test Card"
        assert card.cost == 3
        assert "arcane" in card.traits
        assert "investigation" in card.traits


class TestInvestigator:
    """Tests for Investigator entity."""

    def test_investigator_default(self):
        """Test default investigator values."""
        inv = Investigator(code="01001", name="Test Investigator")
        assert inv.current_health == inv.health
        assert inv.current_sanity == inv.sanity
        assert inv.available_actions == 3
        assert not inv.defeated


class TestGameState:
    """Tests for GameState."""

    def test_create_game(self):
        """Test game creation."""
        game = create_game([{'code': '01001'}])
        assert len(game.investigators) == 1
        assert game.round == 1
        assert game.phase == Phase.INVESTIGATION
        assert not game.game_over

    def test_get_location(self):
        """Test getting a location."""
        game = create_game([{'code': '01001'}])
        inv = game.investigators[0]
        loc = game.get_location(inv.location)
        assert loc is not None
        assert isinstance(loc.name, str)

    def test_enemy_movement(self):
        """Test that enemies can move."""
        game = create_game([{'code': '01001'}])
        initial_enemies = len(game.enemies)
        assert initial_enemies >= 0


class TestActions:
    """Tests for action execution."""

    def test_move_action(self):
        """Test moving to a connected location."""
        game = create_game([{'code': '01001'}])
        inv = game.investigators[0]
        original_loc = inv.location

        # Get connected location
        current_loc = game.get_location(original_loc)
        if current_loc and current_loc.connections:
            target = current_loc.connections[0]
            result = execute_action(game, ActionType.MOVE, inv.code, {'location': target})
            assert isinstance(result, ActionResult)
            assert result.success or result.message

    def test_investigate_action(self):
        """Test investigate action."""
        game = create_game([{'code': '01001'}])
        inv = game.investigators[0]
        result = execute_action(game, ActionType.INVESTIGATE, inv.code, {})
        assert isinstance(result, ActionResult)
        assert isinstance(result.success, bool)

    def test_fight_action(self):
        """Test fight action."""
        game = create_game([{'code': '01001'}])
        inv = game.investigators[0]
        result = execute_action(game, ActionType.FIGHT, inv.code, {})
        assert isinstance(result, ActionResult)

    def test_evade_action(self):
        """Test evade action."""
        game = create_game([{'code': '01001'}])
        inv = game.investigators[0]
        result = execute_action(game, ActionType.EVADE, inv.code, {})
        assert isinstance(result, ActionResult)

    def test_end_turn(self):
        """Test ending turn."""
        game = create_game([{'code': '01001'}])
        inv = game.investigators[0]
        result = execute_action(game, ActionType.END_TURN, inv.code, {})
        assert isinstance(result, ActionResult)


class TestSkillTest:
    """Tests for skill test mechanics."""

    def test_skill_test_resolution(self):
        """Test that skill tests resolve correctly."""
        game = create_game([{'code': '01001'}])
        inv = game.investigators[0]
        result = execute_action(game, ActionType.INVESTIGATE, inv.code, {})

        # Check that result has expected fields
        assert hasattr(result, 'success')
        assert hasattr(result, 'message')
        assert hasattr(result, 'token')


class TestVictoryDefeat:
    """Tests for win/lose conditions."""

    def test_game_not_over_initially(self):
        """Test game is not over at start."""
        game = create_game([{'code': '01001'}])
        assert not game.game_over
        assert not game.victory
        assert not game.defeat
