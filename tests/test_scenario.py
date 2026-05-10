"""
Tests for Scenario System (Act/Agenda decks).
Run with: PYTHONPATH=. pytest tests/test_scenario.py -v
"""

import pytest
from src.engine import (
    GameState, Investigator, Location, create_game,
    EncounterSet, ScenarioState, ActCard, ActDeck, AgendaCard, AgendaDeck,
    ScenarioDefinition, Scenario, EncounterCard, EncounterDeck, create_scenario,
)


class TestActDeck:
    """Tests for Act deck mechanics."""
    
    def test_act_deck_initialization(self):
        """Test that an act deck initializes correctly."""
        acts = [
            ActCard(code="a1", name="Act 1", stage=1, encounter_set=EncounterSet.THE_GATHERING),
            ActCard(code="a2", name="Act 2", stage=2, encounter_set=EncounterSet.THE_GATHERING),
            ActCard(code="a3", name="Act 3", stage=3, encounter_set=EncounterSet.THE_GATHERING),
        ]
        deck = ActDeck(cards=acts)
        
        assert deck.current_index == 0
        assert deck.current_act.code == "a1"
        assert deck.current_act.stage == 1
    
    def test_act_deck_advance(self):
        """Test advancing through act deck."""
        acts = [
            ActCard(code="a1", name="Act 1", stage=1, encounter_set=EncounterSet.THE_GATHERING),
            ActCard(code="a2", name="Act 2", stage=2, encounter_set=EncounterSet.THE_GATHERING),
        ]
        deck = ActDeck(cards=acts)
        
        assert deck.current_act.code == "a1"
        deck.advance()
        assert deck.current_act.code == "a2"
        assert deck.advance() is False  # Can't advance past end
    
    def test_act_deck_can_advance_default(self):
        """Test can_advance with no condition (default)."""
        game = create_game([{'code': '01001'}])
        acts = [
            ActCard(code="a1", name="Act 1", stage=1, encounter_set=EncounterSet.THE_GATHERING),
        ]
        deck = ActDeck(cards=acts)
        
        assert deck.can_advance(game) is True


class TestAgendaDeck:
    """Tests for Agenda deck mechanics."""
    
    def test_agenda_deck_initialization(self):
        """Test that an agenda deck initializes correctly."""
        agendas = [
            AgendaCard(code="ag1", name="Agenda 1", stage=1, encounter_set=EncounterSet.THE_GATHERING, doom=2),
            AgendaCard(code="ag2", name="Agenda 2", stage=2, encounter_set=EncounterSet.THE_GATHERING, doom=3),
        ]
        deck = AgendaDeck(cards=agendas)
        
        assert deck.current_index == 0
        assert deck.current_agenda.code == "ag1"
        assert deck.doom_on_current == 2
    
    def test_agenda_deck_advance(self):
        """Test advancing through agenda deck."""
        agendas = [
            AgendaCard(code="ag1", name="Agenda 1", stage=1, encounter_set=EncounterSet.THE_GATHERING, doom=2),
            AgendaCard(code="ag2", name="Agenda 2", stage=2, encounter_set=EncounterSet.THE_GATHERING, doom=3),
        ]
        deck = AgendaDeck(cards=agendas)
        
        assert deck.current_agenda.code == "ag1"
        deck.advance()
        assert deck.current_agenda.code == "ag2"
    
    def test_add_remove_doom(self):
        """Test adding and removing doom."""
        agendas = [
            AgendaCard(code="ag1", name="Agenda 1", stage=1, encounter_set=EncounterSet.THE_GATHERING, doom=2),
        ]
        deck = AgendaDeck(cards=agendas)
        
        assert deck.doom_on_current == 2
        deck.add_doom(1)
        assert deck.doom_on_current == 3
        removed = deck.remove_doom(2)
        assert removed == 2
        assert deck.doom_on_current == 1


class TestScenarioDefinition:
    """Tests for scenario definitions."""
    
    def test_the_gathering_scenario(self):
        """Test The Gathering scenario definition."""
        scenario = ScenarioDefinition.the_gathering()
        
        assert scenario.name == "The Gathering"
        assert scenario.encounter_set == EncounterSet.THE_GATHERING
        assert len(scenario.acts) == 3
        assert len(scenario.agendas) == 2
        assert len(scenario.starting_locations) > 0
    
    def test_the_midnight_masks_scenario(self):
        """Test The Midnight Masks scenario definition."""
        scenario = ScenarioDefinition.the_midnight_masks()
        
        assert scenario.name == "The Midnight Masks"
        assert scenario.encounter_set == EncounterSet.THE_MIDNIGHT_MASKS
    
    def test_the_devourer_below_scenario(self):
        """Test The Devourer Below scenario definition."""
        scenario = ScenarioDefinition.the_devourer_below()
        
        assert scenario.name == "The Devourer Below"
        assert scenario.encounter_set == EncounterSet.THE_DEVOURER_BELOW
        assert len(scenario.acts) == 3


class TestScenario:
    """Tests for active scenario instances."""
    
    def test_create_scenario_from_definition(self):
        """Test creating a scenario instance from a definition."""
        definition = ScenarioDefinition.the_gathering()
        scenario = Scenario.from_definition(definition)
        
        assert scenario.state == ScenarioState.SETUP
        assert scenario.act_deck.current_act.code == "01108"
        assert scenario.agenda_deck.current_agenda.code == "01111"
    
    def test_scenario_setup(self):
        """Test setting up a scenario."""
        definition = ScenarioDefinition.the_gathering()
        scenario = Scenario.from_definition(definition)
        game = create_game([{'code': '01001'}])
        
        scenario.setup(game)
        
        assert scenario.state == ScenarioState.PLAYING
        assert game.investigators[0].location is not None
    
    def test_advance_agenda(self):
        """Test advancing the agenda."""
        definition = ScenarioDefinition.the_gathering()
        scenario = Scenario.from_definition(definition)
        scenario.state = ScenarioState.PLAYING
        game = create_game([{'code': '01001'}])
        
        scenario.advance_agenda(game)
        
        assert scenario.agenda_deck.current_index == 1
    
    def test_advance_act(self):
        """Test advancing the act."""
        definition = ScenarioDefinition.the_gathering()
        scenario = Scenario.from_definition(definition)
        scenario.state = ScenarioState.PLAYING
        game = create_game([{'code': '01001'}])
        
        scenario.advance_act(game)
        
        assert scenario.act_deck.current_index == 1
    
    def test_scenario_victory(self):
        """Test scenario victory condition."""
        definition = ScenarioDefinition.the_gathering()
        scenario = Scenario.from_definition(definition)
        scenario.state = ScenarioState.PLAYING
        game = create_game([{'code': '01001'}])
        
        # Advance to final act
        for _ in range(len(scenario.act_deck.cards) - 1):
            scenario.advance_act(game)
        
        assert game.victory is True
        assert game.game_over is True
    
    def test_scenario_defeat(self):
        """Test scenario defeat condition."""
        definition = ScenarioDefinition.the_gathering()
        scenario = Scenario.from_definition(definition)
        scenario.state = ScenarioState.PLAYING
        game = create_game([{'code': '01001'}])
        
        # Advance to final agenda
        for _ in range(len(scenario.agenda_deck.cards) - 1):
            scenario.advance_agenda(game)
        
        assert game.defeat is True
        assert game.game_over is True


class TestEncounterDeck:
    """Tests for encounter deck."""
    
    def test_encounter_deck_creation(self):
        """Test creating an encounter deck."""
        deck = EncounterDeck()
        deck.cards = [
            EncounterCard(code="e1", name="Enemy 1", card_type="enemy", encounter_set=EncounterSet.THE_GATHERING),
            EncounterCard(code="e2", name="Enemy 2", card_type="enemy", encounter_set=EncounterSet.THE_GATHERING),
        ]
        
        assert len(deck.cards) == 2
    
    def test_draw_card(self):
        """Test drawing from the encounter deck."""
        deck = EncounterDeck()
        deck.cards = [
            EncounterCard(code="e1", name="Enemy 1", card_type="enemy", encounter_set=EncounterSet.THE_GATHERING),
            EncounterCard(code="e2", name="Enemy 2", card_type="enemy", encounter_set=EncounterSet.THE_GATHERING),
        ]
        
        card = deck.draw()
        assert card is not None
        assert card.code == "e1"
        assert len(deck.cards) == 1
    
    def test_discard_card(self):
        """Test discarding a card."""
        deck = EncounterDeck()
        card = EncounterCard(code="e1", name="Enemy 1", card_type="enemy", encounter_set=EncounterSet.THE_GATHERING)
        deck.discard_card(card)
        
        assert len(deck.discard) == 1
    
    def test_setup_from_scenario(self):
        """Test setting up encounter deck from scenario."""
        definition = ScenarioDefinition.the_gathering()
        deck = EncounterDeck()
        deck.setup_from_scenario(definition)
        
        assert len(deck.cards) > 0


class TestCreateScenario:
    """Tests for create_scenario helper."""
    
    def test_create_gathering_scenario(self):
        """Test creating The Gathering scenario."""
        scenario = create_scenario("the_gathering")
        
        assert scenario.definition.name == "The Gathering"
        assert scenario.definition.encounter_set == EncounterSet.THE_GATHERING
    
    def test_create_default_scenario(self):
        """Test that unknown scenario type defaults to The Gathering."""
        scenario = create_scenario("unknown")
        
        assert scenario.definition.name == "The Gathering"
    
    def test_create_midnight_masks_scenario(self):
        """Test creating The Midnight Masks scenario."""
        scenario = create_scenario("midnight_masks")
        
        assert scenario.definition.name == "The Midnight Masks"