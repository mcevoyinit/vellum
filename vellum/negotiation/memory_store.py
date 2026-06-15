"""
In-Memory Proposal Store
========================

Reference implementation of the ``ProposalStore`` Protocol.

Pure stdlib — a dict keyed by proposal ID, no database, no external
dependencies.  Suitable for testing, prototyping, and single-process
applications.  Production deployments should use a persistent store.
"""

import threading
from typing import Dict, List, Optional

from .proposal_types import FieldProposal, ProposalStatus


class InMemoryProposalStore:
    """Dict-backed ``ProposalStore`` for testing and prototyping.

    Thread-safe.  Proposals are stored in memory keyed by proposal ID
    and are lost when the instance is garbage collected.  Pure storage —
    no consensus, validation, or state-machine logic.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        # proposal_id -> FieldProposal
        self._proposals: Dict[str, FieldProposal] = {}

    def fetch_proposal(self, proposal_id: str) -> Optional[FieldProposal]:
        """Fetch a single proposal by ID."""
        with self._lock:
            return self._proposals.get(proposal_id)

    def persist_proposal(self, proposal: FieldProposal) -> bool:
        """Persist a new proposal."""
        with self._lock:
            self._proposals[proposal.proposal_id] = proposal
        return True

    def update_proposal(self, proposal: FieldProposal) -> bool:
        """Update an existing proposal."""
        with self._lock:
            if proposal.proposal_id not in self._proposals:
                return False
            self._proposals[proposal.proposal_id] = proposal
        return True

    def cancel_proposal(self, proposal_id: str, reason: str) -> bool:
        """Cancel a proposal with a reason."""
        with self._lock:
            proposal = self._proposals.get(proposal_id)
            if proposal is None:
                return False
            proposal.status = ProposalStatus.CANCELLED
            proposal.response_comment = reason
        return True

    def get_pending_proposals(self, entity_id: str) -> List[FieldProposal]:
        """Get all pending proposals for an entity."""
        with self._lock:
            return [
                p
                for p in self._proposals.values()
                if p.entity_id == entity_id
                and p.status == ProposalStatus.PENDING
            ]

    def get_pending_proposals_for_field(
        self, entity_id: str, field_path: str
    ) -> List[FieldProposal]:
        """Get pending proposals for a specific field."""
        with self._lock:
            return [
                p
                for p in self._proposals.values()
                if p.entity_id == entity_id
                and p.field_path == field_path
                and p.status == ProposalStatus.PENDING
            ]

    def get_pending_proposals_by_party(
        self, entity_id: str, party_id: str
    ) -> List[FieldProposal]:
        """Get pending proposals submitted by a specific party."""
        with self._lock:
            return [
                p
                for p in self._proposals.values()
                if p.entity_id == entity_id
                and p.proposer_party_id == party_id
                and p.status == ProposalStatus.PENDING
            ]

    def get_proposal_history(
        self, entity_id: str, field_path: str
    ) -> List[FieldProposal]:
        """Get all proposals for a field in chronological order."""
        with self._lock:
            matches = [
                p
                for p in self._proposals.values()
                if p.entity_id == entity_id and p.field_path == field_path
            ]
        return sorted(matches, key=lambda p: p.proposed_at)
