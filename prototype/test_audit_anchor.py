import copy
import json
import unittest

from audit_anchor import (
    AuditAnchorSigner,
    verify_signed_anchor,
    verify_unsigned_anchor,
)
from governance_stub import HashChainedAuditLog


class TestSignedAuditAnchor(unittest.TestCase):
    def test_sign_verify_roundtrip(self) -> None:
        log = HashChainedAuditLog()
        for i in range(4):
            log.append({"i": i})
        signer = AuditAnchorSigner.from_seed(11)
        anchor = signer.sign_log(log)
        self.assertTrue(
            verify_signed_anchor(
                log, anchor, operator_public_key_b64=signer.operator_public_key_b64
            )
        )

    def test_unsigned_truncation_detected(self) -> None:
        log = HashChainedAuditLog()
        for i in range(5):
            log.append({"i": i})
        tip = log.tip_hash()
        log.truncate_suffix(2)
        self.assertTrue(log.verify())
        self.assertFalse(verify_unsigned_anchor(log, anchor_tip=tip))

    def test_signed_rehash_tamper_detected(self) -> None:
        log = HashChainedAuditLog()
        for i in range(5):
            log.append({"i": i})
        signer = AuditAnchorSigner.from_seed(22)
        anchor = signer.sign_log(log)
        attacked = copy.deepcopy(log)
        attacked.rehash_tamper(1, {"i": "evil"})
        self.assertTrue(attacked.verify())
        self.assertFalse(
            verify_signed_anchor(
                attacked,
                anchor,
                operator_public_key_b64=signer.operator_public_key_b64,
            )
        )

    def test_deterministic_attack_matrix_shape(self) -> None:
        import sys
        from pathlib import Path

        repo = Path(__file__).resolve().parents[1]
        sys.path.insert(0, str(repo / "eval"))
        from measure_audit_anchor_attacks import run_matrix  # noqa: E402

        a = run_matrix(11)
        b = run_matrix(11)
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))
        self.assertEqual(7, len(a["rows"]))

    def test_key_substitution_detected_only_with_operator_oob_key(self) -> None:
        import sys
        from pathlib import Path

        repo = Path(__file__).resolve().parents[1]
        sys.path.insert(0, str(repo / "eval"))
        from measure_audit_anchor_attacks import run_matrix  # noqa: E402

        m = run_matrix(11)
        row = next(
            r for r in m["rows"] if r["attack"] == "adversary_signed_key_substitution"
        )
        d = row["attack_detected"]
        self.assertTrue(d["signed_operator_oob_key"])
        self.assertFalse(d["signed_trusting_embedded_key_in_anchor"])
        self.assertTrue(d["unsigned_operator_tip"])
        self.assertFalse(d["unsigned_adversary_supplied_tip"])


if __name__ == "__main__":
    unittest.main()