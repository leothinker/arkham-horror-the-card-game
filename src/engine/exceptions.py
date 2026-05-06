"""Custom exceptions for the game engine."""

from typing import Optional


class InvalidActionError(Exception):
    """Raised when an action is not valid in the current game state."""
    def __init__(self, message: str, action: Optional[str] = None):
        self.action = action
        super().__init__(message)


class GameError(Exception):
    """Base exception for game-related errors."""
    pass


class InsufficientResourcesError(GameError):
    """Raised when a player doesn't have enough resources."""
    pass


class InvalidLocationError(GameError):
    """Raised when trying to move to an invalid location."""
    pass
