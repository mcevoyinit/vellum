"""
Consensus Configuration — Schema
================================

Domain-agnostic schema for declaring multi-party consensus.

This module is the PUBLIC GRAMMAR: the data shapes a host uses to
declare who must approve a field and who is authoritative. The engine
that EVALUATES these rules (quorum computation, force/override logic,
pattern resolution) ships separately under commercial license.

This module is types only — no evaluation logic.

Roles are plain strings; any domain defines its own:
- Bilateral agreements (party_a/party_b)
- Multi-party agreements (originator/approver/guarantor)
- Workflows with arbitrary, host-defined party roles

Example:
    config = ConsensusConfig(
        party_roles={"party_a", "party_b"},
        default_required_approvers={"party_a", "party_b"},
        default_authoritative_role="party_a",
    )
"""

from typing import Dict, Set, List, Any
from dataclasses import dataclass, field


@dataclass
class ConsensusRule:
    """Declarative rule for field-level consensus (schema only).

    Defines who must approve a field and who is authoritative. All
    roles are strings; the domain defines their meaning. The commercial
    engine interprets ``field_pattern`` (exact / wildcard) at runtime.
    """

    field_pattern: str  # Field path pattern (the engine supports * wildcards)
    required_approvers: Set[str]  # Roles that MUST approve
    authoritative_role: str  # Role that is "source of truth"
    optional_approvers: Set[str] = field(default_factory=set)  # May approve, not required


@dataclass
class ConsensusResult:
    """Shape of a consensus check result (schema only).

    Produced by the commercial evaluator; declared here so integrators
    can type against the return shape.
    """

    is_reached: bool  # Whether all required approvers have approved
    approved_by: Set[str]  # Roles that have approved
    pending_approvers: Set[str]  # Roles still needed
    can_force: bool = False  # Whether the authoritative role may force


@dataclass
class PartyApproval:
    """An approval from a party (schema only, domain-neutral).

    Uses ``party_id`` rather than any domain entity id; the consuming
    code maps its own entities onto it.
    """

    party_id: str  # Unique identifier for the approving party
    role: str  # String role (e.g. "party_a", "originator", "approver")
    approved_at: str  # ISO timestamp
    proposal_id: str  # Reference to the proposal being approved


@dataclass
class ConsensusConfig:
    """Declarative multi-party consensus configuration (schema only).

    The data a host supplies to the commercial consensus evaluator:
    the valid party roles, the per-field rules, and the defaults. This
    class carries no evaluation behaviour — see the commercial runtime
    for ``check_consensus`` and rule resolution.

    Attributes:
        party_roles: Valid party role strings for this domain
        default_required_approvers: Default approvers if no rule matches
        default_authoritative_role: Default authority if no rule matches
        rules: Field-pattern -> ConsensusRule
    """

    party_roles: Set[str]
    default_required_approvers: Set[str]
    default_authoritative_role: str
    rules: Dict[str, ConsensusRule] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, config_dict: Dict[str, Any]) -> "ConsensusConfig":
        """Build a ConsensusConfig from a plain dict (JSON/YAML loading).

        Pure deserialization — no validation or evaluation.

        Expected format:
        {
            "party_roles": ["party_a", "party_b", "agent"],
            "default_required_approvers": ["party_a", "party_b"],
            "default_authoritative_role": "party_a",
            "rules": {
                "amount.*": {
                    "required_approvers": ["party_a", "party_b"],
                    "authoritative_role": "party_a"
                }
            }
        }
        """
        rules = {}
        for pattern, rule_dict in config_dict.get("rules", {}).items():
            rules[pattern] = ConsensusRule(
                field_pattern=pattern,
                required_approvers=set(rule_dict.get("required_approvers", [])),
                authoritative_role=rule_dict.get("authoritative_role", ""),
                optional_approvers=set(rule_dict.get("optional_approvers", [])),
            )
        return cls(
            party_roles=set(config_dict.get("party_roles", [])),
            default_required_approvers=set(
                config_dict.get("default_required_approvers", [])
            ),
            default_authoritative_role=config_dict.get(
                "default_authoritative_role", ""
            ),
            rules=rules,
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to a plain dict. Pure serialization."""
        return {
            "party_roles": list(self.party_roles),
            "default_required_approvers": list(self.default_required_approvers),
            "default_authoritative_role": self.default_authoritative_role,
            "rules": {
                pattern: {
                    "required_approvers": list(rule.required_approvers),
                    "authoritative_role": rule.authoritative_role,
                    "optional_approvers": list(rule.optional_approvers),
                }
                for pattern, rule in self.rules.items()
            },
        }


# ---------------------------------------------------------------------------
# Convenience constructors (pure construction — no evaluation)
# ---------------------------------------------------------------------------


def create_bilateral_config(
    party_a: str = "party_a",
    party_b: str = "party_b",
    authoritative_party: str = None,
) -> ConsensusConfig:
    """Construct a simple two-party config. Both parties approve all fields."""
    auth = authoritative_party or party_a
    return ConsensusConfig(
        party_roles={party_a, party_b},
        default_required_approvers={party_a, party_b},
        default_authoritative_role=auth,
    )


def create_multiparty_config(
    party_roles: Set[str],
    required_approvers: Set[str],
    authoritative_role: str,
    optional_parties: Set[str] = None,
) -> ConsensusConfig:
    """Construct a multi-party config with an optional default rule."""
    all_roles = party_roles | (optional_parties or set())
    rules: Dict[str, ConsensusRule] = {}
    if optional_parties:
        rules["*"] = ConsensusRule(
            field_pattern="*",
            required_approvers=set(required_approvers),
            authoritative_role=authoritative_role,
            optional_approvers=set(optional_parties),
        )
    return ConsensusConfig(
        party_roles=all_roles,
        default_required_approvers=set(required_approvers),
        default_authoritative_role=authoritative_role,
        rules=rules,
    )
