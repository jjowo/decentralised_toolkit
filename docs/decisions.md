## Fault Tolerance Criteria
# FT1: Byzantine margin
- Rule: n >= 3f+1 (Lamport). Threshold must be more than 2/3 of n (safety)
  and at most n - f (liveness). The "more than 2/3" rule is conservative: it never
  passes an unsafe group.
- groups = None means data unavailable, giving N/A. groups = [] means the platform
  has no agreement groups (parties act alone, f = 0), giving FAIL.
- Groups with an unknown threshold are skipped and not counted.
- A group must tolerate at least one fault (f >= 1, so n >= 4) to pass. Single-agent
  groups (n = 1, e.g. many Olas services) and groups of 2-3 tolerate f = 0 and FAIL:
  one faulty or compromised member is enough to control them.
- Over-claimed tolerance FAILS: if the platform claims a group tolerates more faults
  than n >= 3f+1 allows (claimed_f > f), the group fails even if its threshold is valid.
  If no claim is made (claimed_f = None), only the threshold rules apply.