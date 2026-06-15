"""
Tests for vellum.negotiation — InMemoryProposalStore reference impl.

Covers ProposalStore protocol conformance plus persist/fetch/update/
cancel/query roundtrips against the dict-backed reference store.
"""

from vellum.negotiation import (
    FieldProposal,
    InMemoryProposalStore,
    ProposalStatus,
    ProposalStore,
)


def make_proposal(
    proposal_id: str,
    entity_id: str = "ent-1",
    field_path: str = "amount",
    party_id: str = "party-A",
    status: str = ProposalStatus.PENDING,
    proposed_at: str = "2026-01-01T00:00:00Z",
) -> FieldProposal:
    return FieldProposal(
        proposal_id=proposal_id,
        entity_id=entity_id,
        field_path=field_path,
        proposed_value=100,
        proposer_party_id=party_id,
        proposer_collaborator_id="collab-1",
        proposer_role="party_a",
        status=status,
        proposed_at=proposed_at,
    )


class TestProtocolConformance:

    def test_in_memory_store_is_proposal_store(self):
        assert isinstance(InMemoryProposalStore(), ProposalStore)


class TestRoundtrip:

    def test_persist_then_fetch(self):
        store = InMemoryProposalStore()
        p = make_proposal("p1")
        assert store.persist_proposal(p) is True
        assert store.fetch_proposal("p1") is p

    def test_fetch_missing_returns_none(self):
        store = InMemoryProposalStore()
        assert store.fetch_proposal("nope") is None

    def test_update_existing(self):
        store = InMemoryProposalStore()
        p = make_proposal("p1")
        store.persist_proposal(p)
        p.proposed_value = 250
        assert store.update_proposal(p) is True
        assert store.fetch_proposal("p1").proposed_value == 250

    def test_update_missing_returns_false(self):
        store = InMemoryProposalStore()
        assert store.update_proposal(make_proposal("ghost")) is False

    def test_cancel_sets_status_and_reason(self):
        store = InMemoryProposalStore()
        store.persist_proposal(make_proposal("p1"))
        assert store.cancel_proposal("p1", "field locked") is True
        fetched = store.fetch_proposal("p1")
        assert fetched.status == ProposalStatus.CANCELLED
        assert fetched.response_comment == "field locked"

    def test_cancel_missing_returns_false(self):
        store = InMemoryProposalStore()
        assert store.cancel_proposal("nope", "x") is False


class TestQueries:

    def test_get_pending_proposals(self):
        store = InMemoryProposalStore()
        store.persist_proposal(make_proposal("p1"))
        store.persist_proposal(make_proposal("p2", status=ProposalStatus.ACCEPTED))
        pending = store.get_pending_proposals("ent-1")
        assert {p.proposal_id for p in pending} == {"p1"}

    def test_get_pending_proposals_for_field(self):
        store = InMemoryProposalStore()
        store.persist_proposal(make_proposal("p1", field_path="amount"))
        store.persist_proposal(make_proposal("p2", field_path="term.length"))
        result = store.get_pending_proposals_for_field("ent-1", "amount")
        assert {p.proposal_id for p in result} == {"p1"}

    def test_get_pending_proposals_by_party(self):
        store = InMemoryProposalStore()
        store.persist_proposal(make_proposal("p1", party_id="party-A"))
        store.persist_proposal(make_proposal("p2", party_id="party-B"))
        result = store.get_pending_proposals_by_party("ent-1", "party-B")
        assert {p.proposal_id for p in result} == {"p2"}

    def test_get_proposal_history_is_chronological(self):
        store = InMemoryProposalStore()
        store.persist_proposal(
            make_proposal("p2", proposed_at="2026-01-02T00:00:00Z")
        )
        store.persist_proposal(
            make_proposal("p1", proposed_at="2026-01-01T00:00:00Z")
        )
        history = store.get_proposal_history("ent-1", "amount")
        assert [p.proposal_id for p in history] == ["p1", "p2"]
