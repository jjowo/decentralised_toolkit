from deaibench.security_checks.base import Check
from deaibench.standard_templates.platform_model import PlatformState
from deaibench.standard_templates.result_model import Outcome, Result

# Cryptography schemes considered safe and commonly used
# Based on NIST FIPS 186-5 and SP 800-131A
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

class StandardSchemeCheck(Check):
    """CA1 (L1): check the platform only relies on verified cryptography that hasn't been broken"""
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


class PrivilegedKeyDist(Check):
    """CA2 (L1): no admin or upgrade key is held by too few people.
    L2BEAT's Security Council rule: at least 8 signers, at least 75% must sign."""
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


# Ways of joining where anyone who follows a public rule gets in, no one approves them
PUBLIC_RULE = {"stake", "open"}
# Ways of joining where someone decides who gets in
GATEKEEPER = {"allowlist", "certificate-authority"}

class IdentityRoot(Check):
    """CA3 (L1): participants admit themselves under a public rule, and no one party can admit or remove others.
    If one party controls who takes part, the system is only as trustworthy as that party."""
    check_id = "CA3"
    threshold = "public rule and 0 controllers for every issuer"
    requires = ("issuers",)

    def evaluate(self, state: PlatformState) -> Result:
        # no issuer at all: anyone can make an identity (e.g. a key pair) and no one can remove it
        if not state.issuers:
            return self.make_result(state, Outcome.PASS, "no identity issuer", {})

        passed = []
        failed = []
        # issuers with unknown controllers or an unknown kind: listed, not judged
        skipped = []
        for issuer in state.issuers:
            if issuer.controllers is None:
                skipped.append(issuer.issuer_id)
            elif issuer.kind in GATEKEEPER:
                failed.append(issuer.issuer_id)
            elif issuer.kind in PUBLIC_RULE:
                # anyone who can admit or remove others on their own breaks the public rule
                if issuer.controllers:
                    failed.append(issuer.issuer_id)
                else:
                    passed.append(issuer.issuer_id)
            else:
                skipped.append(issuer.issuer_id)

        total = len(passed) + len(failed)
        if total == 0:
            return self.make_result(state, Outcome.NA, None,
                                    {"reason": "no controllers or kinds known", "skipped": skipped})

        outcome = Outcome.PASS if not failed else Outcome.FAIL
        measured = f"{len(passed)}/{total} issuers pass"
        if skipped:
            measured += f" ({len(skipped)} skipped, controllers or kind unknown)"
        return self.make_result(state, outcome, measured,
                                {"failed": failed, "skipped": skipped})
