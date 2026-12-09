from deaibench.security_checks.base import Check
from deaibench.standard_templates.platform_model import PlatformState
from deaibench.standard_templates.result_model import Outcome, Result

# Schemes still considered safe (no known practical attack)
# Based on NIST FIPS 186-5 and SP 800-131A, plus schemes blockchains commonly use
STANDARD = {
    # signatures: prove who sent something
    "ecdsa-secp256k1", "ecdsa-p256", "ecdsa-p384", "ed25519", "bls12-381",
    "rsa-2048", "rsa-3072", "rsa-4096",
    # hashes: prove data hasn't been changed
    "sha-256", "sha-384", "sha-512", "sha3-256", "keccak-256", "blake2b",
    # encryption: keep data private
    "aes-128-gcm", "aes-256-gcm", "chacha20-poly1305", "x25519",
}

# Schemes that have been broken or are no longer allowed by NIST (SP 800-131A)
DEPRECATED = {"md5", "sha-1", "rsa-512", "rsa-1024", "des", "3des", "rc4"}


class StandardPrimitives(Check):
    """CA1: the platform only relies on cryptography that hasn't been broken.
    Level L1. Full definition in the framework document.

    If the signatures or hashes a platform uses are broken, an attacker could
    fake messages or tamper with data, so the platform can't be trustless
    no matter how decentralised it is.
    Applies to any platform, since all of them sign or hash something.
    """
    check_id = "CA1"
    threshold = "0 deprecated or broken schemes"
    requires = ("crypto_schemes",)

    def evaluate(self, state: PlatformState) -> Result:
        # platform uses no cryptography, so nothing proves who sent what
        if not state.crypto_schemes:
            return self.make_result(state, Outcome.FAIL, "no cryptography used", {})

        safe = []
        deprecated = []
        # schemes not in either list: listed so they can be checked by hand
        skipped = []
        for scheme in state.crypto_schemes:
            name = scheme.name.lower()
            if name in DEPRECATED:
                deprecated.append(scheme.name)
            elif name in STANDARD:
                safe.append(scheme.name)
            else:
                skipped.append(scheme.name)

        total = len(safe) + len(deprecated)
        if total == 0:
            return self.make_result(state, Outcome.NA, None,
                                    {"reason": "no known schemes", "skipped": skipped})

        outcome = Outcome.PASS if not deprecated else Outcome.FAIL
        measured = f"{len(deprecated)}/{total} schemes deprecated or broken"
        if skipped:
            measured += f" ({len(skipped)} skipped, not in either list)"
        return self.make_result(state, outcome, measured,
                                {"deprecated": deprecated, "skipped": skipped})


class PrivilegedKeyCustody(Check):
    """CA2: no admin or upgrade key is held by too few people.

    A privileged key can change the rules so whoever holds it is trusted
    and sos hould be spreadacross many signers who must mostly agree.
    L2BEAT's Security Council: at least 8 signers, at least 75% must sign.
    Works for any platform: a single admin account is just 1 signer, threshold 1.
    """
    check_id = "CA2"
    threshold = ">= 8 signers and >= 75% threshold"
    requires = ("privileged_keys",)

    def evaluate(self, state: PlatformState) -> Result:
        # no privileged keys: nobody can change the rules, the most trustless case
        if not state.privileged_keys:
            return self.make_result(state, Outcome.PASS, "no privileged keys", {})

        passed = []
        failed = []
        # keys where we don't know the signers or threshold: listed, not judged
        skipped = []
        for key in state.privileged_keys:
            if key.signers is None or key.threshold is None:
                skipped.append(key.key_id)
                continue

            n = len(key.signers)
            t = key.threshold
            # t/n >= 75%, written as 4t >= 3n to avoid decimals
            if n >= 8 and 4 * t >= 3 * n:
                passed.append(key.key_id)
            else:
                failed.append(key.key_id)

        total = len(passed) + len(failed)
        if total == 0:
            return self.make_result(state, Outcome.NA, None,
                                    {"reason": "no signers or thresholds known", "skipped": skipped})

        outcome = Outcome.PASS if not failed else Outcome.FAIL
        measured = f"{len(passed)}/{total} keys pass"
        if skipped:
            measured += f" ({len(skipped)} skipped, signers unknown)"
        return self.make_result(state, outcome, measured,
                                {"failed": failed, "skipped": skipped})
