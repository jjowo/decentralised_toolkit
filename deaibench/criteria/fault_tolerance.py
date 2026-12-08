from deaibench.criteria.base import Check
from deaibench.model import PlatformState
from deaibench.result import Outcome, Result


class ByzantineMargin(Check):
    """FT1: every agreement group can survive at least one faulty member.

    Rule (Lamport / PBFT): a group of n members tolerates f faults if n >= 3f + 1.
    Its threshold t must also be:
      - more than 2/3 of n, so two conflicting decisions cannot both pass (safety)
      - at most n - f, so f offline members cannot stall it (liveness)
    """
    check_id = "FT1"
    threshold = "n >= 4 and 2/3 n < t <= n - f"
    requires = ("groups",)

    def evaluate(self, state: PlatformState) -> Result:
        if not state.groups:
            return self.make_result(state, Outcome.FAIL, "no agreement groups", {})

        passed = []
        failed = []
        for group in state.groups:
            if group.threshold is None:
                # can't assess this group
                continue  

            n = len(group.member_ids)
            t = group.threshold
            # faults tolerated
            f = (n - 1) // 3 

            if (f >= 1 and 3 * t > 2 * n and t <= n - f and (group.claimed_f is None or group.claimed_f <= f)):
                passed.append(group.group_id)
            else:
                failed.append(group.group_id)

        total = len(passed) + len(failed)
        if total == 0:
            return self.make_result(state, Outcome.NA, None, {"reason": "no thresholds known"})

        outcome = Outcome.PASS if not failed else Outcome.FAIL
        return self.make_result(state, outcome, f"{len(passed)}/{total} groups pass",
                                {"failed": failed})