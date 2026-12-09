from deaibench.standard_templates.platform_model import PlatformState
from deaibench.standard_templates.result_model import Outcome, Result

class Check:
    """
    Base class for every trust-layer security check.
    Each check tests one security dimension criteria from the framework
    against a PlatformState and returns a Result of PASS, FAIL or N/A.
      - check_id:  the criterion ID, e.g. "FT1"
      - threshold: the pass condition, in words
      - requires:  the PlatformState fields the check needs

    run() returns N/A automatically if any required field is missing.
    Checks only read PlatformState and never name a specific platform.
    """

    # criterion ID from the framework, e.g. "FT1"
    check_id: str = ""
    # the pass condition, in words
    threshold: str = ""
    # PlatformState fields this check needs; if any is None the result is N/A
    requires: tuple[str, ...] = ()

    def run(self, state: PlatformState) -> Result:
        """Entry point: returns N/A automatically if required data is missing."""
        missing = [name for name in self.requires if getattr(state, name) is None]
        if missing:
            return self.make_result(state, Outcome.NA, None, {"missing": missing})
        return self.evaluate(state)

    def evaluate(self, state: PlatformState) -> Result:
        """The check's own logic. Each subclass must write this."""
        raise NotImplementedError

    def make_result(self, state: PlatformState, outcome: Outcome,
                    measured: str | None, evidence: dict) -> Result:
        """Builds a Result with this check's ID, threshold and the state's details."""
        return Result(self.check_id, state.platform, outcome, measured,
                      self.threshold, state.block_or_date, evidence)