# decentralised_toolkit
Third Year Project

A toolkit for evaluating how trustless decentralised AI platforms really are.
Each platform is read into one standard format (`PlatformState`), and the same
security checks run on every platform, so results can be compared directly.

```
platform  →     adapter  →      PlatformState    →    security checks     →        Results
(E.g Olas)    (get data      (standard format)        (according to           (PASS / FAIL / N/A)
            from platform)                             framework)          
```

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows; on Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest                # check everything works
```

For on-chain platforms, put your RPC URL in a `.env` file in the project root
(it is git-ignored), e.g. `GNOSIS_RPC=https://...`.

## Project layout

| Folder | What's in it |
|---|---|
| `deaibench/standard_templates/` | The shared formats: `PlatformState` (what a platform looks like) and `Result` (what a check returns) |
| `deaibench/platforms/` | Adapters, one per platform, `base.py` is template they all follow |
| `deaibench/security_checks/` | Security checks,  `base.py` is template they all follow |
| `deaibench/sources/` | Reference material adapters need to read platforms live data (ABIs, addresses, doc snapshots) |
| `raw_data/` | Saved raw scans, so results can be reproduced offline |
| `tests/` | Unit tests for the toolkit's own code |
| `docs/decisions.md` | Every design decision and why it was made |

## Adding a new platform

Write **one adapter**; the model and checks stay the same. See
`deaibench/platforms/olas.py` for a full example.

1. **Add sources** to `deaibench/sources/`: ABIs and contract addresses (with
   their origin), or a saved copy of the docs you used.
2. **Write the adapter** in `deaibench/platforms/<platform>.py`. It inherits from
   `Adapter` (`platforms/base.py`), which already saves scans to `raw_data/` and
   reloads them offline. You add the platform-specific parts:

   ```python
   from deaibench.platforms.base import Adapter
   from deaibench.standard_templates.platform_model import AgreementGroup, PlatformState

   class ExampleAdapter(Adapter):
       name = "example"                      # used in saved file names

       def __init__(self, rpc_url=None):     # whatever this platform needs
           self.rpc_url = rpc_url

       def fetch(self):
           """Read raw data (chain, API or docs). Must include "block_or_date"."""
           return {"block_or_date": 12345678,
                   "groups": [{"id": "g1", "members": ["a", "b", "c", "d"], "threshold": 3}]}

       def build_state(self, raw):
           """Turn raw data into a PlatformState. No network calls here."""
           return PlatformState(
               platform="Example", source="contract address or docs version",
               block_or_date=str(raw["block_or_date"]),
               groups=[AgreementGroup(g["id"], g["members"], g["threshold"]) for g in raw["groups"]],
           )
   ```

3. **Fill in only what you can measure.** `None` = couldn't get it (checks give N/A),
   `[]` = looked and there are none (a real finding). Never guess.
4. **Test it** in `tests/test_<platform>.py` with fake data, as in `tests/test_olas.py`.
5. **Record your decisions** in `docs/decisions.md`.
6. **Run it**, and commit the saved scan in `raw_data/` so results can be reproduced:

   ```python
   from deaibench.platforms.example import ExampleAdapter
   from deaibench.security_checks.fault_tolerance import ByzantineMargin

   state = ExampleAdapter(rpc_url="https://...").load()   # or .load("raw_data/<file>.json") offline
   print(ByzantineMargin().run(state))
   ```
