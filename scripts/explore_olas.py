"""Look at real Olas service data on Gnosis before writing the adapter.

Not part of the toolkit: a one-off script to see what the data looks like.
Run from the project root:  python scripts\\explore_olas.py
"""
import json
import os

from dotenv import load_dotenv
from web3 import Web3

load_dotenv()
# Use your own RPC from .env if set; otherwise fall back to Gnosis's free public one
RPC = os.environ.get("GNOSIS_RPC", "https://rpc.gnosischain.com")
w3 = Web3(Web3.HTTPProvider(RPC))
print("Connected:", w3.is_connected(), "| block:", w3.eth.block_number)

# ServiceRegistryL2 on Gnosis, from valory-xyz/autonolas-registries
# scripts/deployment/l2/globals_gnosis_mainnet.json
REGISTRY = "0x9338b5153AE39BB89f50468E608eD9d764B755fD"
with open("deaibench/sources/abis/olas_service_registry.json") as f:
    abi = json.load(f)
registry = w3.eth.contract(address=Web3.to_checksum_address(REGISTRY), abi=abi)

# ServiceState enum from the contract source
STATES = ["NonExistent", "PreRegistration", "ActiveRegistration",
          "FinishedRegistration", "Deployed", "TerminatedBonded"]

print("Number of services:", registry.functions.totalSupply().call())

for service_id in (1, 2, 3):
    (deposit, multisig, config_hash, threshold, max_agents,
     num_agents, state, agent_ids) = registry.functions.getService(service_id).call()
    _, instances = registry.functions.getAgentInstances(service_id).call()
    print(f"\n--- Service {service_id} ---")
    print("  owner:          ", registry.functions.ownerOf(service_id).call())
    print("  state:          ", STATES[state])
    print("  multisig:       ", multisig)
    print("  threshold:      ", threshold)
    print("  agent instances:", f"{num_agents} of max {max_agents}")
    print("  instance addrs: ", instances)
    print("  agent ids:      ", agent_ids)
    print("  security deposit (wei):", deposit)
