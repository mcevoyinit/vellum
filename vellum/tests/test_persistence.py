"""
Tests for vellum.persistence — protocol surface + reference doubles.

Covers: protocol conformance, SimpleTypeResolver, the InMemoryBackend
reference implementation, and the result dataclasses.

All tests use in-memory reference implementations — no external
dependencies.
"""

from typing import Any, Dict, List, Optional

from vellum.persistence import (
    BatchResult,
    IDGenerator,
    InMemoryBackend,
    PersistenceBackend,
    PersistResult,
    PipelineResult,
    SimpleTypeResolver,
    TypeResolution,
    TypeResolver,
    ValidationHook,
    ValidationResult,
)

import pytest


# ======================================================================
# Test doubles (for protocol conformance only)
# ======================================================================


class CountingIDGenerator:
    """Deterministic ID generator — IDGenerator conformance double."""

    def __init__(self, prefix: str = "TEST"):
        self._counter = 0
        self._prefix = prefix

    def generate(self, model_name: str, payload: Dict[str, Any]) -> str:
        self._counter += 1
        return f"{self._prefix}-{model_name}-{self._counter:04d}"


class PassingHook:
    """ValidationHook that always passes — conformance double."""

    def validate(
        self, record_id: str, model_name: str, payload: Dict[str, Any],
        operation: str, context: Dict[str, Any],
    ) -> ValidationResult:
        return ValidationResult(valid=True)


# ======================================================================
# Fixtures
# ======================================================================


@pytest.fixture
def resolver():
    """Pre-configured SimpleTypeResolver with 3 types."""
    r = SimpleTypeResolver()
    r.register("Invoice", {"amount", "currency", "vendor"})
    r.register("Order", {"items", "customer", "total"}, optional_fields={"notes"})
    r.register("Member", {"name", "email"})
    return r


# ======================================================================
# Protocol conformance
# ======================================================================


class TestProtocolConformance:
    """Verify Protocol runtime checking works."""

    def test_simple_resolver_is_type_resolver(self):
        assert isinstance(SimpleTypeResolver(), TypeResolver)

    def test_in_memory_backend_is_persistence_backend(self):
        assert isinstance(InMemoryBackend(), PersistenceBackend)

    def test_counting_id_generator_is_id_generator(self):
        assert isinstance(CountingIDGenerator(), IDGenerator)

    def test_passing_hook_is_validation_hook(self):
        assert isinstance(PassingHook(), ValidationHook)


# ======================================================================
# SimpleTypeResolver
# ======================================================================


class TestSimpleTypeResolver:

    def test_resolve_by_field_matching(self, resolver):
        result = resolver.resolve({"amount": 100, "currency": "USD", "vendor": "Acme"})
        assert result.success
        assert result.model_name == "Invoice"

    def test_resolve_by_explicit_type_field(self, resolver):
        result = resolver.resolve({"type": "Order", "items": [], "customer": "X", "total": 0})
        assert result.model_name == "Order"
        assert result.confidence == 1.0

    def test_resolve_by_model_type_field(self, resolver):
        result = resolver.resolve({"model_type": "Member", "name": "A", "email": "a@b.com"})
        assert result.model_name == "Member"

    def test_resolve_unknown_payload(self, resolver):
        result = resolver.resolve({"foo": "bar", "baz": 42})
        assert not result.success
        assert result.error is not None

    def test_resolve_empty_payload(self, resolver):
        result = resolver.resolve({})
        assert not result.success

    def test_validate_passes(self, resolver):
        v = resolver.validate({"amount": 1, "currency": "X", "vendor": "Y"}, "Invoice")
        assert v.valid

    def test_validate_missing_field(self, resolver):
        v = resolver.validate({"amount": 1, "currency": "X"}, "Invoice")
        assert not v.valid
        assert "vendor" in str(v.errors)

    def test_validate_unknown_type(self, resolver):
        v = resolver.validate({"a": 1}, "NonExistent")
        assert not v.valid

    def test_list_types(self, resolver):
        types = resolver.list_types()
        assert types == ["Invoice", "Member", "Order"]

    def test_resolve_with_optional_fields(self, resolver):
        # Should match Order even with optional "notes" field present
        result = resolver.resolve(
            {"items": ["a"], "customer": "X", "total": 50, "notes": "rush"}
        )
        assert result.model_name == "Order"

    def test_resolve_prefers_explicit_type_over_fields(self, resolver):
        # Explicit type field wins even if fields match another type
        result = resolver.resolve(
            {"type": "Member", "name": "A", "email": "a@b.com", "amount": 1, "currency": "X", "vendor": "Y"}
        )
        assert result.model_name == "Member"


# ======================================================================
# InMemoryBackend — reference implementation
# ======================================================================


class TestInMemoryBackend:

    def test_persist_returns_success(self):
        backend = InMemoryBackend()
        result = backend.persist("INV-1", "Invoice", {"amount": 100}, "CREATE")
        assert isinstance(result, PersistResult)
        assert result.success
        assert result.record_id == "INV-1"

    def test_persist_then_fetch_roundtrip(self):
        backend = InMemoryBackend()
        backend.persist("INV-1", "Invoice", {"amount": 100, "currency": "USD"}, "CREATE")
        fetched = backend.fetch("INV-1", "Invoice")
        assert fetched == {"amount": 100, "currency": "USD"}

    def test_fetch_missing_returns_none(self):
        backend = InMemoryBackend()
        assert backend.fetch("nope", "Invoice") is None

    def test_fetch_wrong_model_returns_none(self):
        backend = InMemoryBackend()
        backend.persist("X-1", "Invoice", {"amount": 1}, "CREATE")
        assert backend.fetch("X-1", "Order") is None

    def test_update_overwrites(self):
        backend = InMemoryBackend()
        backend.persist("INV-1", "Invoice", {"amount": 100}, "CREATE")
        backend.persist("INV-1", "Invoice", {"amount": 200}, "UPDATE")
        assert backend.fetch("INV-1", "Invoice") == {"amount": 200}

    def test_query_by_model(self):
        backend = InMemoryBackend()
        backend.persist("INV-1", "Invoice", {"amount": 100}, "CREATE")
        backend.persist("INV-2", "Invoice", {"amount": 200}, "CREATE")
        backend.persist("ORD-1", "Order", {"total": 5}, "CREATE")
        results = backend.query("Invoice", {})
        assert len(results) == 2

    def test_query_with_filter(self):
        backend = InMemoryBackend()
        backend.persist("INV-1", "Invoice", {"amount": 100, "currency": "USD"}, "CREATE")
        backend.persist("INV-2", "Invoice", {"amount": 200, "currency": "EUR"}, "CREATE")
        results = backend.query("Invoice", {"currency": "EUR"})
        assert len(results) == 1
        assert results[0]["amount"] == 200

    def test_query_unknown_model_returns_empty(self):
        backend = InMemoryBackend()
        assert backend.query("Nothing", {}) == []

    def test_fetch_returns_copy(self):
        """Mutating a fetched record must not corrupt the store."""
        backend = InMemoryBackend()
        backend.persist("INV-1", "Invoice", {"amount": 100}, "CREATE")
        fetched = backend.fetch("INV-1", "Invoice")
        fetched["amount"] = 999
        assert backend.fetch("INV-1", "Invoice") == {"amount": 100}


# ======================================================================
# Result dataclasses
# ======================================================================


class TestTypes:

    def test_type_resolution_success_property(self):
        r = TypeResolution(model_name="X", confidence=0.9)
        assert r.success

    def test_type_resolution_failure_property(self):
        r = TypeResolution(error="no match")
        assert not r.success

    def test_validation_result_success_property(self):
        assert ValidationResult(valid=True).success
        assert not ValidationResult(valid=False).success

    def test_pipeline_result_fields(self):
        r = PipelineResult(success=True, record_id="R1", model_name="M")
        assert r.record_id == "R1"
        assert r.duration_ms == 0.0

    def test_persist_result_fields(self):
        r = PersistResult(success=True, record_id="R1")
        assert r.success
        assert r.record_id == "R1"

    def test_batch_result_defaults(self):
        b = BatchResult()
        assert b.total == 0
        assert b.results == []
