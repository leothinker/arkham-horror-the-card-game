"""
Arkham Horror LCG - Python Game Engine

Import from this module for all engine functionality.
Example:
    from src.engine import GameState, Phase, ActionType
"""

from src.engine.core import (
    Phase, PhaseStep, CardType, Faction, ChaosTokenType,
    ChaosToken, ChaosBag, Card, Investigator, Enemy, Location,
    GameState, SkillTest, SkillTestResolver, SkillTestResult, SkillType,
    ActionType, ActionResult, execute_action, create_game, TOKEN_VALUES,
)

from src.engine.effects import (
    CardEffect, EffectWindow, EffectTarget, EffectResult, EffectOp,
    Effects, CardRegistry, Cost, DealDamage, GainResources, DrawCards,
    DiscoverClues, HealDamage, AddAction, SealToken, ModifySkill,
    Sequence, Conditional, IfSkillTestSucceeds, Repeat,
)

from src.engine.scenario import (
    EncounterSet, ScenarioState, ActCard, ActDeck, AgendaCard, AgendaDeck,
    ScenarioDefinition, Scenario, EncounterCard, EncounterDeck, create_scenario,
)

__all__ = [
    'Phase', 'PhaseStep', 'CardType', 'Faction', 'ChaosTokenType',
    'ChaosToken', 'ChaosBag', 'Card', 'Investigator', 'Enemy', 'Location',
    'GameState', 'SkillTest', 'SkillTestResolver', 'SkillTestResult', 'SkillType',
    'ActionType', 'ActionResult', 'execute_action', 'create_game', 'TOKEN_VALUES',
    # Effects DSL
    'CardEffect', 'EffectWindow', 'EffectTarget', 'EffectResult', 'EffectOp',
    'Effects', 'CardRegistry', 'Cost',
    'DealDamage', 'GainResources', 'DrawCards', 'DiscoverClues',
    'HealDamage', 'AddAction', 'SealToken', 'ModifySkill',
    'Sequence', 'Conditional', 'IfSkillTestSucceeds', 'Repeat',
    # Scenario System
    'EncounterSet', 'ScenarioState', 'ActCard', 'ActDeck', 'AgendaCard', 'AgendaDeck',
    'ScenarioDefinition', 'Scenario', 'EncounterCard', 'EncounterDeck', 'create_scenario',
]