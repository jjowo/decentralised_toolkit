"""Template that every platform adapter is built from.

An adapter does two things, kept separate so the second can be tested offline:
  fetch()       - reads raw data from the platform (chain, API, docs...)
  build_state() - turns that raw data into a PlatformState the checks can read

load() is shared: it fetches and saves the raw data, or reloads a saved copy,
so every platform can get reproducible results
"""
import json
import os

from deaibench.standard_templates.platform_model import PlatformState

# where raw scans are saved, relative to the project root
RAW_DIR = "raw_data"

class Adapter:
    """Base class for every platform adapter.

    Settings specific to platform needs (an RPC url, a docs path) go in that
    adapter's own __init__, so this template stays general.
    """
    name: str = ""

    def fetch(self) -> dict:
        """Read raw data from the platform.
        The dict must include "block_or_date" so the scan can be pinned."""
        raise NotImplementedError

    def build_state(self, raw: dict) -> PlatformState:
        """Turn raw data into a PlatformState to be analysed"""
        raise NotImplementedError

    def load(self, saved_path=None) -> PlatformState:
        """Fetch live data and save it, or reload a saved scan (offline)."""
        if saved_path:
            with open(saved_path) as f:
                raw = json.load(f)
        else:
            raw = self.fetch()
            os.makedirs(RAW_DIR, exist_ok=True)
            path = os.path.join(RAW_DIR, f"{self.name}_{raw['block_or_date']}.json")
            with open(path, "w") as f:
                json.dump(raw, f, indent=2)
            print("Saved raw data to", path)
        return self.build_state(raw)
