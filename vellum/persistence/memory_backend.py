"""
In-Memory Persistence Backend
=============================

Reference implementation of the ``PersistenceBackend`` Protocol.

Pure stdlib — a nested dict store, no database, no external
dependencies.  Suitable for testing, prototyping, and single-process
applications.  Production deployments should use a persistent backend
(SQL, document store, graph database).
"""

import threading
from typing import Any, Dict, List, Optional

from .types import PersistResult


class InMemoryBackend:
    """Dict-backed ``PersistenceBackend`` for testing and prototyping.

    Thread-safe.  Records are stored in memory keyed by model name and
    record ID, and are lost when the instance is garbage collected.
    Pure storage — no validation or normalization.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        # model_name -> record_id -> data
        self._store: Dict[str, Dict[str, Dict[str, Any]]] = {}

    def persist(
        self,
        record_id: str,
        model_name: str,
        data: Dict[str, Any],
        operation: str,
    ) -> PersistResult:
        """Store a record under (model_name, record_id)."""
        with self._lock:
            if model_name not in self._store:
                self._store[model_name] = {}
            self._store[model_name][record_id] = dict(data)
        return PersistResult(success=True, record_id=record_id)

    def fetch(
        self, record_id: str, model_name: str
    ) -> Optional[Dict[str, Any]]:
        """Fetch a record by ID.  Returns ``None`` if not found."""
        with self._lock:
            records = self._store.get(model_name, {})
            data = records.get(record_id)
            return dict(data) if data is not None else None

    def query(
        self, model_name: str, filters: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Return records of a type matching all filter key/value pairs."""
        with self._lock:
            records = list(self._store.get(model_name, {}).values())
        return [
            dict(data)
            for data in records
            if all(data.get(k) == v for k, v in filters.items())
        ]
