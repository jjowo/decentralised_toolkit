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
- Checks measure only; they do not compare against what a platform claims. Most
  platforms publish no fault-tolerance claims, so a claims field would almost always
  be empty. Where claims exist, they are recorded separately (claims/) and compared
  with the measured results afterwards. This keeps the toolkit general.

## Platform adapters
# Olas
- Source: ServiceRegistryL2 on Gnosis (0x9338b5153AE39BB89f50468E608eD9d764B755fD),
  address from valory-xyz/autonolas-registries. Other chains (Ethereum, Base) to follow.
- Only services in the Deployed state are counted. In a 60-service sample, ~60% were
  PreRegistration (created but never launched, no agents or multisig), so counting
  them would say nothing about how running services are secured.
- Each Deployed service is one AgreementGroup. Members and threshold are read from the
  service's Safe multisig (getOwners, getThreshold), not the registry, because the Safe
  is what actually enforces decisions and its owners can change after registration.
  The registry threshold is kept in the raw data to spot such changes (0 mismatches
  in the sample).
- Every call is pinned to one block number, and the raw scan is saved to raw_data/,
  so results can be reproduced and rerun offline.