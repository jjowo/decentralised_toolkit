"""Scan Olas on Gnosis, save the raw data, then run FT1 on it.

Run from the project root, with -m so Python can find the deaibench package:
  python -m scripts.run_olas                                  # scan the chain (slow)
  python -m scripts.run_olas raw_data\\olas_gnosis_<block>.json  # rerun on saved data (offline)
"""
import json
import os
import sys

from dotenv import load_dotenv

from deaibench.criteria.fault_tolerance import ByzantineMargin
from deaibench.platforms.olas import build_state, fetch_services

if len(sys.argv) > 1:
    # rerun on a saved scan, no network needed
    with open(sys.argv[1]) as f:
        saved = json.load(f)
    block, services = saved["block"], saved["services"]
else:
    load_dotenv()
    rpc = os.environ.get("GNOSIS_RPC", "https://rpc.gnosischain.com")
    block, services = fetch_services(rpc)
    path = f"raw_data/olas_gnosis_{block}.json"
    with open(path, "w") as f:
        json.dump({"block": block, "services": services}, f, indent=2)
    print("Saved raw data to", path)

print("Deployed services:", len(services), "| block:", block)
result = ByzantineMargin().run(build_state(services, block))
print(result.check_id, result.outcome.value, "-", result.measured)
print("Failed groups:", len(result.evidence.get("failed", [])))
