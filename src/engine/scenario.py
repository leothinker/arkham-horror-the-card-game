"""
Scenario System - Act/Agenda decks and scenario flow.
Inspired by arkham-horror-reference's Act/Agenda implementation.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Callable
from enum import Enum


# =============================================================================
# ENUMS
# =============================================================================

class EncounterSet(Enum):
    """Encounter sets for scenarios."""
    THE_GATHERING = "the_gathering"
    THE_MIDNIGHT_MASKS = "the_midnight_masks"
    THE_DEVOURER_BELOW = "the_devourer_below"
    EXTRACURRICULAR_ACTIVITY = "extracurricular_activity"
    THE_HOUSE_ALWAYS_WINS = "the_house_always_wins"
    THE_MISKATONIC_MUSEUM = "the_miskatonic_museum"
    THE_ESSEX_COUNTY_EXPRESS = "the_essex_county_express"
    BLOOD_ON_THE_ALTAR = "blood_on_the_altar"
    UNDIMENSIONED_AND_UNSEEN = "undimensioned_and_unseen"
    WHERE_DOOM_AWAITS = "where_doom_awaits"
    LOST_IN_TIME_AND_SPACE = "lost_in_time_and_space"


class ScenarioState(Enum):
    """State of a scenario."""
    SETUP = "setup"
    PLAYING = "playing"
    ACT_ADVANCE = "act_advance"
    AGENDA_ADVANCE = "agenda_advance"
    COMPLETED = "completed"
    FAILED = "failed"


# =============================================================================
# ACT CARDS
# =============================================================================

@dataclass
class ActCard:
    """An Act card (stage in the scenario)."""
    code: str
    name: str
    stage: int  # 1, 2, 3, etc.
    encounter_set: EncounterSet
    text: str = ""
    advance_condition: Optional[Callable[['GameState'], bool]] = None
    
    def __repr__(self) -> str:
        return f"Act({self.code}, {self.name}, stage {self.stage})"


@dataclass
class ActDeck:
    """The Act deck for a scenario."""
    cards: List[ActCard] = field(default_factory=list)
    current_index: int = 0
    
    @property
    def current_act(self) -> Optional[ActCard]:
        if 0 <= self.current_index < len(self.cards):
            return self.cards[self.current_index]
        return None
    
    def advance(self) -> bool:
        """Advance to the next act card."""
        if self.current_index < len(self.cards) - 1:
            self.current_index += 1
            return True
        return False
    
    def can_advance(self, game: 'GameState') -> bool:
        """Check if the current act can be advanced."""
        act = self.current_act
        if act and act.advance_condition:
            return act.advance_condition(game)
        return True  # Default: can always advance if no condition


# =============================================================================
# AGENDA CARDS
# =============================================================================

@dataclass
class AgendaCard:
    """An Agenda card (doom track)."""
    code: str
    name: str
    stage: int  # Usually 1, 2, 3 (a, b, c variants)
    encounter_set: EncounterSet
    doom: int = 1  # Doom on this agenda
    text: str = ""
    advancement_threshold: Optional[int] = None  # Doom needed to advance
    
    def __repr__(self) -> str:
        return f"Agenda({self.code}, {self.name}, stage {self.stage}, doom={self.doom})"


@dataclass
class AgendaDeck:
    """The Agenda deck for a scenario."""
    cards: List[AgendaCard] = field(default_factory=list)
    current_index: int = 0
    
    @property
    def current_agenda(self) -> Optional[AgendaCard]:
        if 0 <= self.current_index < len(self.cards):
            return self.cards[self.current_index]
        return None
    
    @property
    def doom_on_current(self) -> int:
        return self.current_agenda.doom if self.current_agenda else 0
    
    def advance(self) -> bool:
        """Advance to the next agenda card."""
        if self.current_index < len(self.cards) - 1:
            self.current_index += 1
            return True
        return False
    
    def add_doom(self, amount: int = 1):
        """Add doom to the current agenda."""
        if self.current_agenda:
            self.current_agenda.doom += amount
    
    def remove_doom(self, amount: int = 1) -> int:
        """Remove doom from current agenda. Returns actual amount removed."""
        if not self.current_agenda:
            return 0
        removed = min(amount, self.current_agenda.doom)
        self.current_agenda.doom -= removed
        return removed


# =============================================================================
# SCENARIO DEFINITION
# =============================================================================

@dataclass
class ScenarioDefinition:
    """Definition of a complete scenario."""
    name: str
    scenario_code: str
    encounter_set: EncounterSet
    acts: List[ActCard]
    agendas: List[AgendaCard]
    starting_locations: List[str]  # Location codes
    deck_build_options: Optional[Dict[str, Any]] = None
    
    @classmethod
    def the_gathering(cls) -> 'ScenarioDefinition':
        """Night of the Zealot - The Gathering (first scenario)."""
        acts = [
            ActCard(
                code="01108",
                name="Trapped",
                stage=1,
                encounter_set=EncounterSet.THE_GATHERING,
                text="Each investigator loses 1 resource."
            ),
            ActCard(
                code="01109",
                name="The Barrier",
                stage=2,
                encounter_set=EncounterSet.THE_GATHERING,
                text="Each investigator must test willpower."
            ),
            ActCard(
                code="01110",
                name="What Have You Done?",
                stage=3,
                encounter_set=EncounterSet.THE_GATHERING,
                text="Advance to The Devourer Below."
            ),
        ]
        agendas = [
            AgendaCard(
                code="01111",
                name="The Gathering",
                stage=1,
                doom=2,
                encounter_set=EncounterSet.THE_GATHERING,
                text="Spawn 1 set of Ghouls at the Entrance Hall."
            ),
            AgendaCard(
                code="01112",
                name="The Gathering",
                stage=2,
                doom=3,
                encounter_set=EncounterSet.THE_GATHERING,
                text="Check for lead investigator."
            ),
        ]
        return cls(
            name="The Gathering",
            scenario_code="notz_gathering",
            encounter_set=EncounterSet.THE_GATHERING,
            acts=acts,
            agendas=agendas,
            starting_locations=["00101", "00102", "00103", "00104"]
        )
    
    @classmethod
    def the_midnight_masks(cls) -> 'ScenarioDefinition':
        """Night of the Zealot - The Midnight Masks."""
        acts = [
            ActCard(
                code="01123",
                name="Uncovering the Conspiracy",
                stage=1,
                encounter_set=EncounterSet.THE_MIDNIGHT_MASKS,
                text="Investigators may spend clues."
            ),
        ]
        agendas = [
            AgendaCard(
                code="01124",
                name="The Midnight Masks",
                stage=1,
                doom=6,
                encounter_set=EncounterSet.THE_MIDNIGHT_MASKS,
            ),
        ]
        return cls(
            name="The Midnight Masks",
            scenario_code="notz_masks",
            encounter_set=EncounterSet.THE_MIDNIGHT_MASKS,
            acts=acts,
            agendas=agendas,
            starting_locations=["00105", "00106", "00107", "00108"]
        )
    
    @classmethod
    def the_devourer_below(cls) -> 'ScenarioDefinition':
        """Night of the Zealot - The Devourer Below."""
        acts = [
            ActCard(
                code="01146",
                name="Investigating the Trail",
                stage=1,
                encounter_set=EncounterSet.THE_DEVOURER_BELOW,
            ),
            ActCard(
                code="01147",
                name="Into the Darkness",
                stage=2,
                encounter_set=EncounterSet.THE_DEVOURER_BELOW,
            ),
            ActCard(
                code="01148",
                name="Disrupting the Ritual",
                stage=3,
                encounter_set=EncounterSet.THE_DEVOURER_BELOW,
            ),
        ]
        agendas = [
            AgendaCard(
                code="01149",
                name="The Devourer Below",
                stage=1,
                doom=8,
                encounter_set=EncounterSet.THE_DEVOURER_BELOW,
            ),
        ]
        return cls(
            name="The Devourer Below",
            scenario_code="notz_devourer",
            encounter_set=EncounterSet.THE_DEVOURER_BELOW,
            acts=acts,
            agendas=agendas,
            starting_locations=["00109"]
        )


# =============================================================================
# SCENARIO INSTANCE
# =============================================================================

@dataclass
class Scenario:
    """An active scenario instance."""
    definition: ScenarioDefinition
    act_deck: ActDeck
    agenda_deck: AgendaDeck
    state: ScenarioState = ScenarioState.SETUP
    
    @classmethod
    def from_definition(cls, definition: ScenarioDefinition) -> 'Scenario':
        """Create a scenario from a definition."""
        return cls(
            definition=definition,
            act_deck=ActDeck(cards=definition.acts.copy()),
            agenda_deck=AgendaDeck(cards=definition.agendas.copy()),
            state=ScenarioState.SETUP
        )
    
    def setup(self, game: 'GameState'):
        """Set up the scenario (called when game starts)."""
        # Place investigators at starting locations
        for i, inv in enumerate(game.investigators):
            if i < len(self.definition.starting_locations):
                inv.location = self.definition.starting_locations[i]
        
        self.state = ScenarioState.PLAYING
        game.log(f"Scenario setup: {self.definition.name}")
    
    def check_agenda_advance(self, game: 'GameState') -> bool:
        """Check if doom threshold causes agenda advance."""
        current = self.agenda_deck.current_agenda
        if current and current.advancement_threshold:
            if game.doom_on_agenda >= current.advancement_threshold:
                return self.advance_agenda(game)
        return False
    
    def advance_agenda(self, game: 'GameState') -> bool:
        """Advance to the next agenda."""
        if self.agenda_deck.advance():
            game.doom_on_agenda = 0
            game.log(f"Agenda advanced to: {self.agenda_deck.current_agenda}")
            if self.agenda_deck.current_index >= len(self.agenda_deck.cards) - 1:
                # Final agenda reached - scenario failed
                self.state = ScenarioState.FAILED
                game.defeat = True
                game.game_over = True
                game.log("Scenario failed!")
                return True
            return True
        return False
    
    def check_act_advance(self, game: 'GameState') -> bool:
        """Check if act advancement condition is met."""
        if self.act_deck.can_advance(game):
            return self.advance_act(game)
        return False
    
    def advance_act(self, game: 'GameState') -> bool:
        """Advance to the next act."""
        if self.act_deck.advance():
            game.act_count += 1
            game.log(f"Act advanced to: {self.act_deck.current_act}")
            if self.act_deck.current_index >= len(self.act_deck.cards) - 1:
                # Final act reached - check victory
                self.state = ScenarioState.COMPLETED
                game.victory = True
                game.game_over = True
                game.log("Scenario completed!")
                return True
            return True
        return False
    
    def place_doom(self, amount: int = 1):
        """Place doom on the current agenda."""
        self.agenda_deck.add_doom(amount)
    
    def remove_doom(self, amount: int = 1) -> int:
        """Remove doom from the current agenda."""
        return self.agenda_deck.remove_doom(amount)


# =============================================================================
# GAME INTEGRATION
# =============================================================================

def create_scenario(scenario_type: str) -> Scenario:
    """Create a scenario by type name."""
    scenarios = {
        "the_gathering": ScenarioDefinition.the_gathering,
        "midnight_masks": ScenarioDefinition.the_midnight_masks,
        "devourer_below": ScenarioDefinition.the_devourer_below,
    }
    
    creator = scenarios.get(scenario_type)
    if not creator:
        # Default to The Gathering
        creator = ScenarioDefinition.the_gathering
    
    definition = creator()
    return Scenario.from_definition(definition)


# =============================================================================
# ENCOUNTER DECK
# =============================================================================

@dataclass
class EncounterCard:
    """An encounter card (enemy, treachery, etc.)."""
    code: str
    name: str
    card_type: str  # "enemy", "treachery", "location"
    encounter_set: EncounterSet
    
    # For enemies
    health: Optional[int] = None
    damage: Optional[int] = None
    fight: Optional[int] = None
    evade: Optional[int] = None
    hunter: bool = False
    
    # For locations
    shroud: Optional[int] = None
    clues: Optional[int] = None
    connections: List[str] = field(default_factory=list)
    
    text: str = ""
    traits: List[str] = field(default_factory=list)


@dataclass  
class EncounterDeck:
    """The encounter deck for a scenario."""
    cards: List[EncounterCard] = field(default_factory=list)
    discard: List[EncounterCard] = field(default_factory=list)
    
    def shuffle(self):
        """Shuffle the encounter deck."""
        import random
        random.shuffle(self.cards)
    
    def draw(self) -> Optional[EncounterCard]:
        """Draw the top card of the encounter deck."""
        if self.cards:
            return self.cards.pop(0)
        return None
    
    def discard_card(self, card: EncounterCard):
        """Add a card to the discard pile."""
        self.discard.append(card)
    
    def setup_from_scenario(self, scenario: ScenarioDefinition):
        """Set up the encounter deck from a scenario's encounter set."""
        # For now, create default encounter cards based on the scenario
        # In a full implementation, this would load from ArkhamDB
        self.cards = self._generate_encounter_cards(scenario.encounter_set)
        self.shuffle()
    
    def _generate_encounter_cards(self, encounter_set: EncounterSet) -> List[EncounterCard]:
        """Generate encounter cards for a given encounter set."""
        # This is a placeholder - full implementation would use real card data
        cards = []
        
        if encounter_set == EncounterSet.THE_GATHERING:
            # Ghoul enemy
            cards.append(EncounterCard(
                code="01113",
                name="Ghoul",
                card_type="enemy",
                encounter_set=encounter_set,
                health=3,
                damage=1,
                fight=3,
                evade=2,
                hunter=False,
                traits=["creature", "ghoul"]
            ))
            cards.append(EncounterCard(
                code="01114",
                name="Ghoul",
                card_type="enemy",
                encounter_set=encounter_set,
                health=3,
                damage=1,
                fight=3,
                evade=2,
                hunter=False,
                traits=["creature", "ghoul"]
            ))
            # Location - Entrance Hall
            cards.append(EncounterCard(
                code="00101",
                name="Entrance Hall",
                card_type="location",
                encounter_set=encounter_set,
                shroud=2,
                clues=1,
                connections=["00102", "00103"]
            ))
            cards.append(EncounterCard(
                code="00102",
                name="Parlor",
                card_type="location",
                encounter_set=encounter_set,
                shroud=2,
                clues=1,
                connections=["00101", "00104"]
            ))
            cards.append(EncounterCard(
                code="00103",
                name="Kitchen",
                card_type="location",
                encounter_set=encounter_set,
                shroud=1,
                clues=1,
                connections=["00101", "00104"]
            ))
            cards.append(EncounterCard(
                code="00104",
                name="Hallway",
                card_type="location",
                encounter_set=encounter_set,
                shroud=1,
                clues=0,
                connections=["00102", "00103"]
            ))
        
        return cards