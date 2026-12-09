import random

from web3.exceptions import ContractLogicError

from deaibench.security_checks.base import Check
from deaibench.standard_templates.platform_model import PlatformState
from deaibench.standard_templates.result_model import Outcome, Result


class ByzantineMargin(Check):
    """FT1: every agreement group can survive at least one faulty member.
    Level L1 (live measurement). Full definition in the framework document.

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
        # groups with an unknown threshold: not judged, but listed so they aren't hidden
        skipped = []
        for group in state.groups:
            if group.threshold is None:
                skipped.append(group.group_id)
                continue

            n = len(group.member_ids)
            t = group.threshold
            # faults tolerated
            f = (n - 1) // 3 

            if f >= 1 and 3 * t > 2 * n and t <= n - f:
                passed.append(group.group_id)
            else:
                failed.append(group.group_id)

        total = len(passed) + len(failed)
        if total == 0:
            return self.make_result(state, Outcome.NA, None,
                                    {"reason": "no thresholds known", "skipped": skipped})

        outcome = Outcome.PASS if not failed else Outcome.FAIL
        measured = f"{len(passed)}/{total} groups pass"
        if skipped:
            measured += f" ({len(skipped)} skipped, threshold unknown)"
        return self.make_result(state, outcome, measured,
                                {"failed": failed, "skipped": skipped})


class SinglePointsOfFailure(Check):
    """FT2: no component can halt the whole system by failing.
    Level L1 (live measurement, from docs and config). Full definition in the
    framework document.

    A single point of failure is a component the system relies on (a sole
    server, relayer, oracle or gateway) with no fallback to take over if it
    goes down. Works for any platform, blockchain or not. Passes if there are none.
    """
    check_id = "FT2"
    threshold = "0 components without a fallback"
    requires = ("components",)

    def evaluate(self, state: PlatformState) -> Result:
        if not state.components:
            # everything is enforced on-chain: no component that could halt it
            return self.make_result(state, Outcome.PASS, "no components outside the chain", {})

        single_points = []
        covered = []
        # components where we don't know if a fallback exists: listed, not judged
        skipped = []
        for component in state.components:
            if component.has_fallback is None:
                skipped.append(component.component_id)
            elif component.has_fallback:
                covered.append(component.component_id)
            else:
                single_points.append(component.component_id)

        total = len(single_points) + len(covered)
        if total == 0:
            return self.make_result(state, Outcome.NA, None,
                                    {"reason": "no fallbacks known", "skipped": skipped})

        outcome = Outcome.PASS if not single_points else Outcome.FAIL
        measured = f"{len(single_points)}/{total} components are single points of failure"
        if skipped:
            measured += f" ({len(skipped)} skipped, fallback unknown)"
        return self.make_result(state, outcome, measured,
                                {"single_points": single_points, "skipped": skipped})

# Just the Safe functions FT3 needs to send a transaction on a fork
SAFE_TX_ABI = [
    {"name": "nonce", "type": "function", "stateMutability": "view",
     "inputs": [], "outputs": [{"name": "", "type": "uint256"}]},
    {"name": "approveHash", "type": "function", "stateMutability": "nonpayable",
     "inputs": [{"name": "hashToApprove", "type": "bytes32"}], "outputs": []},
    {"name": "getTransactionHash", "type": "function", "stateMutability": "view",
     "inputs": [{"name": "to", "type": "address"}, {"name": "value", "type": "uint256"},
                {"name": "data", "type": "bytes"}, {"name": "operation", "type": "uint8"},
                {"name": "safeTxGas", "type": "uint256"}, {"name": "baseGas", "type": "uint256"},
                {"name": "gasPrice", "type": "uint256"}, {"name": "gasToken", "type": "address"},
                {"name": "refundReceiver", "type": "address"}, {"name": "_nonce", "type": "uint256"}],
     "outputs": [{"name": "", "type": "bytes32"}]},
    {"name": "execTransaction", "type": "function", "stateMutability": "payable",
     "inputs": [{"name": "to", "type": "address"}, {"name": "value", "type": "uint256"},
                {"name": "data", "type": "bytes"}, {"name": "operation", "type": "uint8"},
                {"name": "safeTxGas", "type": "uint256"}, {"name": "baseGas", "type": "uint256"},
                {"name": "gasPrice", "type": "uint256"}, {"name": "gasToken", "type": "address"},
                {"name": "refundReceiver", "type": "address"}, {"name": "signatures", "type": "bytes"}],
     "outputs": [{"name": "success", "type": "bool"}]},
]
ZERO = "0x0000000000000000000000000000000000000000"


class LivenessUnderFaults(Check):
    """FT3: the system keeps working with f members taken offline.
    Level L3 (attack on a local fork). Full definition in the framework document.

    BLOCKCHAIN ONLY, and only for groups enforced by a Safe multisig.
    Unlike FT1 and FT2, this check attacks a real contract, so it needs a chain
    to fork and a Safe address on each group (AgreementGroup.address).
    Non-blockchain platforms, and groups enforced some other way (e.g. a
    validator set), have no address, so they are skipped and the result is N/A.
    Testing those would need a different try_execute() for their mechanism.

    For a random sample of groups, takes k = max(f, 1) members offline and has the
    rest try to send a harmless empty transaction through the group's Safe on a
    local fork of the chain. If it goes through, the group stayed live.
    This tests in practice what FT1 predicts from the numbers (t <= n - f).

    Needs a local fork running at the scan's block, e.g.:
      anvil --fork-url <RPC_URL> --fork-block-number <block>
    """
    check_id = "FT3"
    threshold = "every sampled group still acts with max(f, 1) members offline"
    requires = ("groups",)

    def __init__(self, fork_url="http://127.0.0.1:8545", sample_size=20, seed=0):
        self.fork_url = fork_url
        # testing every group is slow; a fixed seed keeps the sample reproducible
        self.sample_size = sample_size
        self.seed = seed

    def evaluate(self, state: PlatformState) -> Result:
        # can only attack groups whose contract address and threshold are known
        testable = [g for g in state.groups if g.address and g.threshold is not None]
        skipped = [g.group_id for g in state.groups if g not in testable]
        if not testable:
            return self.make_result(state, Outcome.NA, None,
                                    {"reason": "no testable groups", "skipped": skipped})

        sample = random.Random(self.seed).sample(testable, min(self.sample_size, len(testable)))
        live = []
        halted = []
        for group in sample:
            n = len(group.member_ids)
            # take at least one member offline: a group that can't survive
            # one fault is not live under faults (matches FT1's f >= 1)
            k = max((n - 1) // 3, 1)
            online = group.member_ids[:n - k]
            if online and self.try_execute(group.address, online):
                live.append(group.group_id)
            else:
                halted.append(group.group_id)

        outcome = Outcome.PASS if not halted else Outcome.FAIL
        measured = f"{len(live)}/{len(sample)} sampled groups stayed live with members offline"
        return self.make_result(state, outcome, measured,
                                {"halted": halted, "tested": len(sample), "skipped": skipped})

    def try_execute(self, safe_address, online):
        """On the fork, have the online members approve and send an empty
        transaction from the Safe. Returns True if it executed.
        Every change is undone afterwards, so each test starts from the same state."""
        from web3 import Web3
        w3 = Web3(Web3.HTTPProvider(self.fork_url))
        safe = w3.eth.contract(address=Web3.to_checksum_address(safe_address), abi=SAFE_TX_ABI)

        snapshot = w3.provider.make_request("evm_snapshot", [])["result"]
        try:
            # empty call from the Safe to itself: changes nothing except the nonce
            tx = (safe.address, 0, b"", 0, 0, 0, 0, ZERO, ZERO)
            nonce = safe.functions.nonce().call()
            tx_hash = safe.functions.getTransactionHash(*tx, nonce).call()

            for member in online:
                # act as this member without their key, and give them gas money
                w3.provider.make_request("anvil_impersonateAccount", [member])
                w3.provider.make_request("anvil_setBalance", [member, hex(10**18)])
                safe.functions.approveHash(tx_hash).transact({"from": member})

            # Safe's "approved hash" signature for each member: r = owner, s = 0, v = 1,
            # sorted by address as the Safe requires
            signatures = b"".join(
                bytes.fromhex(m[2:].lower().rjust(64, "0")) + bytes(32) + bytes([1])
                for m in sorted(online, key=lambda a: int(a, 16))
            )
            sent = safe.functions.execTransaction(*tx, signatures).transact({"from": online[0]})
            receipt = w3.eth.wait_for_transaction_receipt(sent)
            return receipt.status == 1 and safe.functions.nonce().call() == nonce + 1
        except ContractLogicError:
            # the Safe refused it (not enough signatures): the group is halted.
            # Other errors (e.g. fork not running) are raised, not counted as halted
            return False
        finally:
            w3.provider.make_request("evm_revert", [snapshot])
