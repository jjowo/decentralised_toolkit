"""What a check returns: the outcome plus the evidence behind it."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class Outcome(Enum):
    """The three possible results of a check."""
    PASS = "PASS"
    FAIL = "FAIL"
    # data unavailable: the adapter could not supply what the check needs
    NA = "N/A"


@dataclass
class Result:
    """One check's verdict on one platform at one moment."""
    # criterion ID from the framework, e.g. "FT1"
    check_id: str
    # platform name, e.g. "Olas"
    platform: str
    outcome: Outcome
    # what was measured, in words (None when the outcome is N/A)
    measured: Optional[str]
    # the pass condition, copied from the check
    threshold: str
    # block number or date the data was taken at
    block_or_date: str
    # the data behind the verdict, e.g. {"missing": ["groups"]}
    evidence: dict = field(default_factory=dict)
