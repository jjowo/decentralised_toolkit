"""Generalised decentralised template.

Rule: None means the platform adapter could not supply the data (check -> N/A).
An empty list means the data was supplied and there are none (a real finding).
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class Party:
    """Particiapting nodes"""
    party_id: str
    # who controls it -> Sybil, concentration
    operator_id: Optional[str] = None     


@dataclass
class Operator:
    """A real-world controller of one or more parties."""
    operator_id: str
    # If platform has no staking, defualt to None
    # Check for blockchain-based platforms
    stake: Optional[float] = None          

@dataclass
class AgreementGroup:
    """A set of parties that must agree before the system acts
    (e.g. an Olas service, a validator set, a FLARE server and its clients).
    Used to test fault tolerance."""
    group_id: str
    # parties that vote or sign in this group
    member_ids: list[str]
    # votes or signatures needed to act
    threshold: Optional[int] = None
    # faults the platform says it tolerates
    claimed_f: Optional[int] = None    


@dataclass
class IdentityIssuer:
    """Whoever decides who may join the system
    (e.g. a staking contract, a certificate authority, an admin allowlist).
    Used to test Sybil resistance and cryptographic assumptions."""
    issuer_id: str
    # how identities are granted: "stake", "certificate-authority", "allowlist"
    kind: str
    # who controls the issuer (one controller = single point of trust)
    controllers: list[str]


@dataclass
class PrivilegedKey:
    """Any key with special powers over the system
    (e.g. an upgrade multisig, an admin key, a FLARE server's root key).
    Used to test cryptographic assumptions and smart contract safety."""
    key_id: str
    # what the key can do: "upgrade", "pause", "mint", "seize"
    powers: list[str]
    # who can sign with this key
    signers: list[str]
    # signatures needed to use the key
    threshold: int
    # days between announcing and applying an upgrade (None = unknown)
    upgrade_delay_days: Optional[float] = None


@dataclass
class Contract:
    """Code deployed to enforce the platform's rules
    (e.g. a service registry, a staking contract, an escrow contract).
    Used to test smart contract vulnerabilities."""
    # on-chain address of the contract
    address: str
    # language it is written in: "solidity", "cosmwasm"
    language: str
    # local path to its source code, for static analysis (None = not available)
    source_path: Optional[str] = None

@dataclass
class PlatformState:
    """Information from a platform at a particular moment'
    Adapters specify platform to use, and checks read it"""
    # platform name, e.g. "Olas", "FLARE"
    platform: str
    # where the data came from e.g "FLARE docs v2.x"
    source: str
    # block number or date the data was taken at (pins it for reproducibility)
    block_or_date: str
    # token price at that moment, to convert stake to USD (None = no token)
    token_price_usd: Optional[float] = None
    # minimum stake or fee to create one identity (Sybil resistance)
    join_cost: Optional[float] = None
    # all participants: agents, validators, nodes, clients
    parties: Optional[list[Party]] = None
    # real-world controllers of those participants
    operators: Optional[list[Operator]] = None
    groups: Optional[list[AgreementGroup]] = None
    issuers: Optional[list[IdentityIssuer]] = None
    # keys with special powers (cryptographic assumptions, upgrades)
    privileged_keys: Optional[list[PrivilegedKey]] = None
    # deployed rule-enforcing code (smart contract checks)
    contracts: Optional[list[Contract]] = None