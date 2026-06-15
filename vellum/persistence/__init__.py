"""
Vellum Persistence
==================

Domain-agnostic dynamic persistence — public protocol surface.

Define how your application stores and retrieves records by implementing
the Protocol interfaces.  The orchestration flow is:
extract → resolve type → normalize → generate ID → validate → persist.

Quickstart::

    from vellum.persistence import (
        SimpleTypeResolver,
        InMemoryBackend,
        PersistenceBackend,
    )

    resolver = SimpleTypeResolver()
    resolver.register("Invoice", {"amount", "currency", "vendor"})
    resolver.register("Order", {"items", "customer", "total"})

    backend = InMemoryBackend()
    backend.persist("INV-1", "Invoice", {"amount": 100}, "CREATE")
    assert backend.fetch("INV-1", "Invoice") == {"amount": 100}

Protocols:

- ``TypeResolver`` — resolve payloads to registered model types
- ``IDGenerator`` — generate unique record identifiers
- ``ValidationHook`` — domain-specific pre-persist validation
- ``PersistenceBackend`` — actual record storage and retrieval

Reference implementations:

- ``SimpleTypeResolver`` — field-set matching, no external dependencies
- ``InMemoryBackend`` — dict-backed ``PersistenceBackend`` for testing

The pipeline orchestrator that wires these together ships separately
under commercial license — implement it against these protocols, or
contact the maintainer.
"""

# Protocols
from .protocols import (
    IDGenerator,
    PersistenceBackend,
    TypeResolver,
    ValidationHook,
)

# Reference implementations
from .simple_resolver import SimpleTypeResolver
from .memory_backend import InMemoryBackend

# Types
from .types import (
    BatchResult,
    PersistResult,
    PipelineResult,
    TypeResolution,
    ValidationResult,
)

__all__ = [
    # Protocols
    "IDGenerator",
    "PersistenceBackend",
    "TypeResolver",
    "ValidationHook",
    # Reference implementations
    "SimpleTypeResolver",
    "InMemoryBackend",
    # Types
    "BatchResult",
    "PersistResult",
    "PipelineResult",
    "TypeResolution",
    "ValidationResult",
]
