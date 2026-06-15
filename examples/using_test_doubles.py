"""
Using the Vellum test doubles
=============================

A minimal, semantically neutral smoke that exercises the public
contracts through their in-memory reference doubles. It demonstrates
nothing about Vellum's coordination behaviour — it only shows that the
published types, protocols, and doubles import and round-trip.

The real coordination engines (consensus evaluation, negotiation
runtime, threshold sealing workflow, persistence pipeline, federation
sync) ship under commercial license. Implement the protocols here
against your own runtime, or use these doubles for unit tests.

Run:  python3 examples/using_test_doubles.py
"""

from vellum.persistence import InMemoryBackend
from vellum.negotiation import FieldProposal, InMemoryProposalStore, ProposalStatus
from vellum.identity import RoleBasedPolicy, RoleBinding, ActorContext
from vellum.sealing import SHA256Hasher


def main() -> None:
    # 1. Persistence double — store and fetch a generic record.
    backend = InMemoryBackend()
    backend.persist("rec-1", "Widget", {"size": 10, "colour": "blue"}, "CREATE")
    assert backend.fetch("rec-1", "Widget") == {"size": 10, "colour": "blue"}

    # 2. Proposal store double — round-trip a generic proposal.
    store = InMemoryProposalStore()
    store.persist_proposal(
        FieldProposal(
            proposal_id="p-1",
            entity_id="rec-1",
            field_path="size",
            proposed_value=12,
            proposer_party_id="party_a",
            proposer_collaborator_id="c-1",
            proposer_role="party_a",
            status=ProposalStatus.PENDING,
            proposed_at="2026-01-01T00:00:00Z",
        )
    )
    assert store.fetch_proposal("p-1") is not None

    # 3. RBAC primitive — a generic allow/deny decision.
    policy = RoleBasedPolicy([RoleBinding(role="editor", permissions=frozenset({"write"}))])
    actor = ActorContext(actor_id="u-1", org_id="org-1", roles=frozenset({"editor"}))
    assert policy.check(actor, action="write", resource="rec-1").allowed

    # 4. Content hash — canonical digest of raw data.
    digest = SHA256Hasher().compute_hash({"size": 12}).digest
    assert isinstance(digest, str) and len(digest) == 64

    print("Test doubles exercised.")


if __name__ == "__main__":
    main()
