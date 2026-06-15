"""
Tests for vellum.statemachine — public protocol surface.

Generic finite state machine schema and protocol: StateMachineConfig,
TransitionResult, and TransitionValidator protocol conformance.

The engine that interprets the config ships under commercial license,
so these tests cover only the public types and protocol.
"""

from typing import Any, Dict

from vellum.statemachine import (
    StateMachineConfig,
    TransitionResult,
    TransitionValidator,
)


# ======================================================================
# Test doubles
# ======================================================================


class BlockingValidator:
    """Validator that always blocks transitions."""

    def __init__(self, reason: str = "Blocked by validator") -> None:
        self._reason = reason

    def validate(
        self, from_state: str, to_state: str, context: Dict[str, Any]
    ) -> TransitionResult:
        return TransitionResult(
            allowed=False,
            from_state=from_state,
            to_state=to_state,
            error=self._reason,
        )


class PassingValidator:
    """Validator that always allows transitions."""

    def validate(
        self, from_state: str, to_state: str, context: Dict[str, Any]
    ) -> TransitionResult:
        return TransitionResult(
            allowed=True,
            from_state=from_state,
            to_state=to_state,
        )


class ContextCheckingValidator:
    """Validator that checks for a required context key."""

    def __init__(self, required_key: str) -> None:
        self._required_key = required_key

    def validate(
        self, from_state: str, to_state: str, context: Dict[str, Any]
    ) -> TransitionResult:
        if self._required_key not in context:
            return TransitionResult(
                allowed=False,
                from_state=from_state,
                to_state=to_state,
                error=f"Missing required context: {self._required_key}",
            )
        return TransitionResult(
            allowed=True,
            from_state=from_state,
            to_state=to_state,
        )


# ======================================================================
# Protocol conformance
# ======================================================================


class TestProtocolConformance:

    def test_blocking_validator_is_transition_validator(self) -> None:
        assert isinstance(BlockingValidator(), TransitionValidator)

    def test_passing_validator_is_transition_validator(self) -> None:
        assert isinstance(PassingValidator(), TransitionValidator)

    def test_context_validator_is_transition_validator(self) -> None:
        assert isinstance(ContextCheckingValidator("key"), TransitionValidator)


# ======================================================================
# StateMachineConfig
# ======================================================================


class TestStateMachineConfig:

    def test_from_dict_converts_to_frozensets(self) -> None:
        config = StateMachineConfig.from_dict(
            states={"A", "B"},
            transitions={"A": {"B"}},
        )
        assert isinstance(config.states, frozenset)
        assert isinstance(config.transitions["A"], frozenset)

    def test_from_dict_defaults(self) -> None:
        config = StateMachineConfig.from_dict(
            states={"A", "B"},
            transitions={"A": {"B"}},
        )
        assert config.initial_states == frozenset()
        assert config.terminal_states == frozenset()

    def test_from_dict_with_initial_and_terminal(self) -> None:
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
        assert "DRAFT" in config.initial_states
        assert "APPROVED" in config.terminal_states


# ======================================================================
# TransitionResult
# ======================================================================


class TestTransitionResult:

    def test_success_alias(self) -> None:
        r = TransitionResult(allowed=True, from_state="A", to_state="B")
        assert r.success is True

    def test_success_alias_false(self) -> None:
        r = TransitionResult(allowed=False, from_state="A", to_state="B", error="No")
        assert r.success is False

    def test_error_default_none(self) -> None:
        r = TransitionResult(allowed=True, from_state="A", to_state="B")
        assert r.error is None
