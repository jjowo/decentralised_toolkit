"""Olas adapter: reads services from 
the Gnosis ServiceRegistryL2 which is platfroms raw data 
and turns them into a PlatformState that results are produced from.
"""
import json
import time
from pathlib import Path
from web3 import Web3
from web3.exceptions import ContractLogicError
from deaibench.platforms.base import Adapter
from deaibench.standard_templates.platform_model import AgreementGroup, PlatformState

# ServiceRegistryL2 on Gnosis
# source: github.com/valory-xyz/autonolas-registries/blob/main/scripts/deployment/l2/globals_gnosis_mainnet.json
REGISTRY = "0x9338b5153AE39BB89f50468E608eD9d764B755fD"
# built from this file's location
ABI_PATH = Path(__file__).parent.parent / "sources" / "abis" / "olas_service_registry.json"

# Every Olas Service has states defined as an enum, 
# Adapter focuses only on 'deployed' with this enum
DEPLOYED = 4

# Minimal ABI for a 'Safe' multisig (the smart contract for Olas services)
# Read the Safe to see who actually controls each service, 
# and how agents must agree before it can act. 
SAFE_ABI = [
    {"name": "getThreshold", "type": "function", "stateMutability": "view",
     "inputs": [], "outputs": [{"name": "", "type": "uint256"}]},
    {"name": "getOwners", "type": "function", "stateMutability": "view",
     "inputs": [], "outputs": [{"name": "", "type": "address[]"}]},
]

# adress of a deployed service if it has no multisig
ZERO_ADDRESS = "0x0000000000000000000000000000000000000000"

def call_with_retry(fn, block, attempts=4):
    """Call a contract function and retry if the RPC times out or rate-limits.
    Waits 1s, 2s, 4s between tries"""
    for attempt in range(attempts):
        try:
            return fn.call(block_identifier=block)
        except ContractLogicError:
            raise
        except Exception:
            if attempt == attempts - 1:
                raise
            time.sleep(2 ** attempt)


def read_safe(w3, multisig, block):
    """Read a service's Safe. Returns (owners, threshold, problem).
    If it can't be read, owners and threshold are None and problem says why,
    so one odd service doesn't stop the whole scan."""
    if multisig == ZERO_ADDRESS:
        return None, None, "no multisig"
    safe = w3.eth.contract(address=multisig, abi=SAFE_ABI)
    try:
        owners = call_with_retry(safe.functions.getOwners(), block)
        threshold = call_with_retry(safe.functions.getThreshold(), block)
    except ContractLogicError:
        # Olas allows other multisig types; this one isn't a standard Safe
        return None, None, "not a Safe"
    return owners, threshold, None


class OlasAdapter(Adapter):
    name = "olas_gnosis"

    def __init__(self, rpc_url=None, block=None):
        # url of node where chain is being read
        # only fetch() needs it, so tests can leave it as None
        self.rpc_url = rpc_url
        self.block = block

    def fetch(self):
        """Read every deployed service at one block (timestamp)"""
        # 30s timeout so a slow RPC fails (and gets retried) instead of hanging
        w3 = Web3(Web3.HTTPProvider(self.rpc_url, request_kwargs={"timeout": 30}))
        # pin the block so every call reads the same moment
        block = self.block if self.block is not None else w3.eth.block_number

        with open(ABI_PATH) as f:
            registry = w3.eth.contract(address=REGISTRY, abi=json.load(f))

        services = []
        total = call_with_retry(registry.functions.totalSupply(), block)
        for service_id in range(1, total + 1):
            if service_id % 250 == 0:
                print(f"  read {service_id}/{total} services...")
            service = call_with_retry(registry.functions.getService(service_id), block)
            multisig, registry_threshold, state = service[1], service[3], service[6]
            # skip services that were registered but never launched
            if state != DEPLOYED:
                continue

            # the Safe is what actually enforces decisions, so read members from it
            owners, threshold, problem = read_safe(w3, multisig, block)
            services.append({
                "service_id": service_id,
                "multisig": multisig,
                "owners": owners,
                "threshold": threshold,
                # kept so we can spot a Safe that was changed after registration
                "registry_threshold": registry_threshold,
                # why the Safe couldn't be read (None = read fine)
                "problem": problem,
            })
        return {"block_or_date": block, "services": services}

    def build_state(self, raw):
        """Turn raw data into a PlatformState"""
        groups = [
            AgreementGroup(
                group_id=f"olas-gnosis-{s['service_id']}",
                # Safe couldn't be read: no members known, and threshold None
                # means FT1 skips this group rather than guessing
                member_ids=s["owners"] or [],
                threshold=s["threshold"],
                # the service's Safe, so FT3 can test it on a local fork
                address=s["multisig"],
            )
            for s in raw["services"]
        ]
        return PlatformState(
            platform="Olas",
            source=f"Gnosis ServiceRegistryL2 {REGISTRY}",
            block_or_date=str(raw["block_or_date"]),
            groups=groups,
        )
