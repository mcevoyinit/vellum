"""
Vellum State Machine
====================

Config-driven finite state machine — public protocol surface.

Define states and valid transitions declaratively with
``StateMachineConfig``.  Add domain-specific rules (access control,
prerequisite checks) by implementing the ``TransitionValidator``
Protocol.

Quickstart::

    from vellum.statemachine import (
        StateMachineConfig,
        TransitionResult,
        TransitionValidator,
    )

    config = StateMachineConfig.from_dict(
        states={"DRAFT", "REVIEW", "APPROVED", "REJECTED"},
        transitions={
            "DRAFT": {"REVIEW"},
            "REVIEW": {"APPROVED", "REJECTED"},
            "REJECTED": {"DRAFT"},
        },
        initial_states={"DRAFT"},
        terminal_states={"APPROVED"},
    )

    # Implement TransitionValidator to add domain rules:
    class ActorMustBeReviewer:
        def validate(self, from_state, to_state, context) -> TransitionResult:
            ...

The ``StateMachineConfig`` schema and the ``TransitionValidator``
Protocol are the public surface.  The engine that interprets the
config and drives transitions ships separately under commercial
license — implement it against this protocol, or contact the
maintainer.

Public surface:

- ``StateMachineConfig`` — declarative states/transitions schema
- ``TransitionResult`` — transition outcome type
- ``TransitionValidator`` — domain-specific transition validation
"""

# Protocol
from .protocols import TransitionValidator

# Types
from .types import StateMachineConfig, TransitionResult

__all__ = [
    # Protocol
    "TransitionValidator",
    # Types
    "StateMachineConfig",
    "TransitionResult",
]
