"""Standardised template on how results should be returned"""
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
    # framework criteria
    check_id: str
    # platform name, e.g. "Olas"
    platform: str
    outcome: Outcome
    # what was measured, in words
    measured: Optional[str]
    # the pass condition
    threshold: str
    block_or_date: str
    evidence: dict = field(default_factory=dict)
