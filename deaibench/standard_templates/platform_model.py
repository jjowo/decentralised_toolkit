"""General template for any decentralised platform to be plugged into

Should be able to fit any platform which has decentralised architecture 
Rule: None means the platform which was passed into class could not supply the data
An empty list means the platform which was passed into class supplied data and there is nothing (of what we are looking for).
"""

from dataclasses import dataclass
from typing import Optional

@dataclass
class Node:
    """To resemble participating nodes in decentralised systems"""
    node_id: str
    operator_id: Optional[str] = None     

@dataclass
class Operator:
    """To resemble a real-world controller 
    Fully decentralised systems will each have their own operator"""
    operator_id: str

@dataclass
class Stake:
    """Specific to blockchain-based platforms which have staking mechanisms
    If platform has no staking, PlatformState.stakes is None"""
    operator_id: str
    amount: float
    # the node stake is attached to
    node_id: Optional[str] = None          

@dataclass
class AgreementGroup:
    """Most decentralised platforms make group decisions
    A set of nodes that must agree before the system acts"""
    group_id: str
    member_ids: list[str]
    # votes or signatures needed to act
    threshold: Optional[int] = None
    # on-chain address of the contract that enforces the group (e.g. a Safe multisig),
    # needed to attack it on a local fork (FT3). None = off-chain or unknown
    address: Optional[str] = None

@dataclass
class IdentityIssuer:
    """Decides who may join the system
    (e.g. a staking contract, a certificate authority, an admin allowlist)"""
    issuer_id: str
    # how identities are granted: "stake", "certificate-authority", "allowlist"
    kind: str
    # who controls the issuer (one controller = single point of trust)
    # allows to analyse the extent of trustlessness in platforms
    controllers: Optional[list[str]] = None


@dataclass
class PrivilegedKey:
    """Any key with special powers over the system
    (e.g. an upgrade multisig, an admin key)"""
    key_id: str
    # what the key can do: "upgrade", "pause", "mint", "seize"
    powers: list[str]
    # who can sign with this key
    signers: Optional[list[str]] = None
    threshold: Optional[int] = None
    # days between announcing and applying an upgrade
    upgrade_delay_days: Optional[float] = None

# only applicable to blockchain platforms, will return None for others
@dataclass
class Contract:
    """Code deployed to enforce the platform's rules
    (e.g. a service registry, a staking contract, an escrow contract)."""
    # on-chain address of the contract
    address: str
    # language it is written in: "solidity", "cosmwasm"
    language: str
    # local path to its source code, for static analysis (None = not available)
    source_path: Optional[str] = None

# mostly blockchain platforms; platforms without a token leave the token
# and slashing fields as None (join_cost and value_at_risk_usd apply to any platform)
@dataclass
class EconomicModel:
    """Incentive parameters for a platform"""
    token_price_usd: Optional[float] = None
    # minimum stake or fee to create one identity
    join_cost: Optional[float] = None
    value_at_risk_usd: Optional[float] = None
    # stake taken away for misbehaving
    slashing_enabled: Optional[bool] = None
    max_slash_fraction: Optional[float] = None
    permissionless_slashing: Optional[bool] = None

@dataclass
class Component:
    """A piece of the system users rely on that no smart contract enforces
    (e.g. model inference, a training aggregation server, a relayer, a gateway).
    For blockchain platforms this is the off-chain part; for non-blockchain
    platforms it is the whole system.
    Used to find hidden central points that code cannot enforce."""
    component_id: str
    # what it does: "inference", "training", "aggregation", "gateway"
    role: str
    operators: Optional[list[str]] = None
    # how its output is checked: "zk-proof", "tee", "consensus", "none"
    # None = unknown; "none" = users must simply trust it
    verification: Optional[str] = None
    # can another component take over if this one fails? (FT2: single points of failure)
    # None = unknown; False = no fallback, the system halts without it
    has_fallback: Optional[bool] = None

@dataclass
class CryptoScheme:
    """A cryptographic scheme the platform relies on, blockchain or not
    (e.g. a chain's signatures, TLS certificates, hashes of models or updates)"""
    # scheme name, e.g. "ECDSA-secp256k1", "Ed25519", "SHA-256", "RSA-2048"
    name: str
    # what it is used for: "signature", "hash", "encryption", "tls"
    purpose: Optional[str] = None

@dataclass
class PlatformState:
    """Standard output produced by any platform adapter
    at a pinned point in time"""
    platform: str
    # where the data came from e.g "FLARE docs v2.x"
    source: str
    # block number or date the data was taken at
    block_or_date: str
    # stakes used on the platform (None = no staking or unknown; [] = nobody staked)
    stakes: Optional[list[Stake]] = None
    # incentive and slashing parameters
    economics: Optional[EconomicModel] = None
    # all participants: agents, validators, nodes, clients
    nodes: Optional[list[Node]] = None
    # real-world controllers of those participants
    operators: Optional[list[Operator]] = None
    groups: Optional[list[AgreementGroup]] = None
    issuers: Optional[list[IdentityIssuer]] = None
    privileged_keys: Optional[list[PrivilegedKey]] = None
    contracts: Optional[list[Contract]] = None
    # components users rely on that no smart contract enforces (AI execution, servers, gateways)
    # None = unknown; [] = none, everything is enforced on-chain (blockchain platforms only)
    components: Optional[list[Component]] = None
    # cryptographic schemes the platform relies on
    # None = unknown; [] = looked, and the platform uses no cryptography
    crypto_schemes: Optional[list[CryptoScheme]] = None