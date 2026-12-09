"""Olas adapter: reads services from the Gnosis ServiceRegistryL2 and turns
them into a PlatformState that the checks can read.

Two steps, kept separate so the second can be tested without the network:
  fetch_services() - reads raw service data from the chain
  build_state()    - turns that raw data into a PlatformState
"""
import json
from web3 import Web3
from deaibench.standard_templates.platform_model import AgreementGroup, PlatformState

# ServiceRegistryL2 on Gnosis, from valory-xyz/autonolas-registries
# scripts/deployment/l2/globals_gnosis_mainnet.json
REGISTRY = "0x9338b5153AE39BB89f50468E608eD9d764B755fD"
ABI_PATH = "deaibench/sources/abis/olas_service_registry.json"

# ServiceState enum from the contract; only "Deployed" services are running
DEPLOYED = 4

# just the two Safe functions we need
SAFE_ABI = [
    {"name": "getThreshold", "type": "function", "stateMutability": "view",
     "inputs": [], "outputs": [{"name": "", "type": "uint256"}]},
    {"name": "getOwners", "type": "function", "stateMutability": "view",
     "inputs": [], "outputs": [{"name": "", "type": "address[]"}]},
]


def fetch_services(rpc_url, block=None):
    """Read every Deployed service at one block. Returns (block, list of dicts)."""
    w3 = Web3(Web3.HTTPProvider(rpc_url))
    # pin the block so every call reads the same moment (reproducibility)
    if block is None:
        block = w3.eth.block_number

    with open(ABI_PATH) as f:
        registry = w3.eth.contract(address=REGISTRY, abi=json.load(f))

    services = []
    total = registry.functions.totalSupply().call(block_identifier=block)
    for service_id in range(1, total + 1):
        if service_id % 250 == 0:
            print(f"  read {service_id}/{total} services...")
        service = registry.functions.getService(service_id).call(block_identifier=block)
        multisig, registry_threshold, state = service[1], service[3], service[6]
        # skip services that were registered but never launched
        if state != DEPLOYED:
            continue

        # the Safe is what actually enforces decisions, so read members from it
        safe = w3.eth.contract(address=multisig, abi=SAFE_ABI)
        services.append({
            "service_id": service_id,
            "multisig": multisig,
            "owners": safe.functions.getOwners().call(block_identifier=block),
            "threshold": safe.functions.getThreshold().call(block_identifier=block),
            # kept so we can spot a Safe that was changed after registration
            "registry_threshold": registry_threshold,
        })
    return block, services


def build_state(services, block):
    """Turn raw service data into a PlatformState. No network needed."""
    groups = [
        AgreementGroup(
            group_id=f"olas-gnosis-{s['service_id']}",
            member_ids=s["owners"],
            threshold=s["threshold"],
        )
        for s in services
    ]
    return PlatformState(
        platform="Olas",
        source=f"Gnosis ServiceRegistryL2 {REGISTRY}",
        block_or_date=str(block),
        groups=groups,
    )
