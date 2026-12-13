import hashlib
import hmac
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

# Ensure backend directory is importable
BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

# Use an isolated temporary SQLite database for tests
_TEST_DB_FD, _TEST_DB_PATH = tempfile.mkstemp(prefix="razorguard_test_", suffix=".db")
os.close(_TEST_DB_FD)
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH}"
os.environ["RAZORPAY_WEBHOOK_SECRET"] = "test_webhook_secret_123"
os.environ["RAZORPAY_KEY_ID"] = "rzp_test_key"
os.environ["RAZORPAY_KEY_SECRET"] = "rzp_test_secret"

from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402
from ai_investigator import InvestigationResult  # noqa: E402
from database import Base, engine  # noqa: E402


def _sign_payload(body_bytes: bytes, secret: str = "test_webhook_secret_123") -> str:
    return hmac.new(secret.encode("utf-8"), body_bytes, hashlib.sha256).hexdigest()


def _mock_agent(db, transaction_data):
    from risk_agent import collect_risk_evidence

    evidence = collect_risk_evidence(db=db, transaction_data=transaction_data)
    return {
        "tool_calls": [
            {
                "tool": "get_customer_history",
                "arguments": {"customer_id": transaction_data.get("customer_id")},
                "result": evidence["customer_history"],
            },
            {
                "tool": "check_device",
                "arguments": {
                    "device_id": transaction_data.get("device_id"),
                    "customer_id": transaction_data.get("customer_id"),
                },
                "result": evidence["device"],
            },
        ],
        "evidence": evidence,
        "agent_response": "Verified internal signals collected via risk tools.",
    }


def _mock_investigate(transaction_data, intelligence, risk_result):
    rec = "BLOCK" if risk_result["risk_score"] >= 75 else risk_result["recommendation"]
    return InvestigationResult(
        summary=f"Risk score {risk_result['risk_score']} ({risk_result['risk_level']}).",
        evidence=[
            f"Amount: ₹{transaction_data['amount']}.",
            f"Risk score: {risk_result['risk_score']}.",
        ],
        reasoning="Investigation completed using verified backend tool evidence.",
        recommendation=rec,
    )


class RazorGuardEndToEndTests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        engine.dispose()
        if os.path.exists(_TEST_DB_PATH):
            os.remove(_TEST_DB_PATH)

    def setUp(self):
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        main._rate_limit_buckets.clear()
        self.client = TestClient(main.app)

    def _post_webhook(self, payload: dict, signature: str | None = None):
        raw = json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if signature is not None:
            headers["X-Razorpay-Signature"] = signature
        return self.client.post("/webhooks/razorpay", content=raw, headers=headers)

    @patch("main.investigate_risk", side_effect=_mock_investigate)
    @patch("main.run_risk_agent", side_effect=_mock_agent)
    def test_01_normal_low_value_and_new_customer(self, _agent, _inv):
        # First payment for customer: new customer (+15) -> LOW / ALLOW
        res1 = self.client.post(
            "/transactions/analyze",
            json={
                "transaction_id": "TX_NORMAL_1",
                "amount": 500,
                "customer_id": "normal@example.com",
                "device_id": "dev_normal_1",
                "location": "Bengaluru, IN",
            },
        )
        self.assertEqual(res1.status_code, 200)
        data1 = res1.json()
        self.assertEqual(data1["risk_score"], 15)
        self.assertEqual(data1["risk_level"], "LOW")
        self.assertEqual(data1["decision"]["decision"], "ALLOW")
        self.assertIn("New customer account", data1["risk_factors"])

        # Returning customer with older account age via explicit analyze -> score 0
        res2 = self.client.post(
            "/transactions/analyze",
            json={
                "transaction_id": "TX_NORMAL_2",
                "amount": 500,
                "customer_id": "veteran@example.com",
                "device_id": "dev_vet_1",
                "location": "Bengaluru, IN",
                "account_age_days": 90,
            },
        )
        self.assertEqual(res2.status_code, 200)
        data2 = res2.json()
        self.assertEqual(data2["risk_score"], 0)
        self.assertEqual(data2["risk_level"], "LOW")
        self.assertEqual(data2["decision"]["decision"], "ALLOW")

    @patch("main.investigate_risk", side_effect=_mock_investigate)
    @patch("main.run_risk_agent", side_effect=_mock_agent)
    def test_02_large_transaction(self, _agent, _inv):
        res = self.client.post(
            "/transactions/analyze",
            json={
                "transaction_id": "TX_LARGE_1",
                "amount": 60000,
                "customer_id": "whale@example.com",
                "device_id": "dev_whale",
                "account_age_days": 60,
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        # Large amount (+20)
        self.assertEqual(data["risk_score"], 20)
        self.assertIn("Very large transaction amount", data["risk_factors"])

    @patch("main.investigate_risk", side_effect=_mock_investigate)
    @patch("main.run_risk_agent", side_effect=_mock_agent)
    def test_03_velocity_and_amount_anomaly(self, _agent, _inv):
        for i in range(3):
            res = self.client.post(
                "/transactions/analyze",
                json={
                    "transaction_id": f"TX_VEL_{i+1}",
                    "amount": 500,
                    "customer_id": "rapid@example.com",
                    "device_id": "dev_rapid",
                    "location": "Pune, IN",
                },
            )
            self.assertEqual(res.status_code, 200)
            if i == 2:
                # 3rd transaction in 10 minutes triggers velocity (+20)
                self.assertTrue(res.json()["structured_evidence"]["velocity"]["velocity_risk"])
                self.assertIn("High transaction velocity", res.json()["risk_factors"])

        # 4th transaction with 10x amount triggers amount anomaly (+20) + velocity (+20) + new customer (+15)
        res4 = self.client.post(
            "/transactions/analyze",
            json={
                "transaction_id": "TX_VEL_4",
                "amount": 5000,
                "customer_id": "rapid@example.com",
                "device_id": "dev_rapid",
                "location": "Pune, IN",
            },
        )
        self.assertEqual(res4.status_code, 200)
        data4 = res4.json()
        self.assertTrue(data4["structured_evidence"]["amount_analysis"]["amount_anomaly"])
        self.assertIn(
            "Transaction amount is unusual for this customer",
            data4["risk_factors"],
        )
        self.assertEqual(data4["decision"]["decision"], "REVIEW")

    @patch("main.investigate_risk", side_effect=_mock_investigate)
    @patch("main.run_risk_agent", side_effect=_mock_agent)
    def test_04_shared_device_across_multiple_accounts(self, _agent, _inv):
        # Payment 1: Alice on device_001
        payload1 = {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_alice_001",
                        "order_id": "order_alice_001",
                        "amount": 50000,
                        "currency": "INR",
                        "notes": {
                            "customer_id": "alice@example.com",
                            "device_id": "device_001",
                        },
                    }
                }
            },
        }
        raw1 = json.dumps(payload1).encode("utf-8")
        res1 = self._post_webhook(payload1, _sign_payload(raw1))
        self.assertEqual(res1.status_code, 200)
        self.assertFalse(res1.json()["structured_evidence"]["device"]["device_reused"])

        # Payment 2: Bob on device_001
        payload2 = {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_bob_001",
                        "order_id": "order_bob_001",
                        "amount": 100000,
                        "currency": "INR",
                        "notes": {
                            "customer_id": "bob@example.com",
                            "device_id": "device_001",
                        },
                    }
                }
            },
        }
        raw2 = json.dumps(payload2).encode("utf-8")
        res2 = self._post_webhook(payload2, _sign_payload(raw2))
        self.assertEqual(res2.status_code, 200)
        data2 = res2.json()
        self.assertTrue(data2["structured_evidence"]["device"]["device_reused"])
        self.assertEqual(data2["structured_evidence"]["device"]["accounts_using_device"], 2)
        self.assertIn("Device reused across multiple accounts", data2["risk_factors"])
        self.assertEqual(data2["decision"]["decision"], "REVIEW")

    @patch("main.razorpay_client.order.fetch")
    @patch("main.investigate_risk", side_effect=_mock_investigate)
    @patch("main.run_risk_agent", side_effect=_mock_agent)
    def test_05_order_notes_fallback_when_payment_notes_missing(self, _agent, _inv, mock_fetch):
        mock_fetch.return_value = {
            "id": "order_fallback_1",
            "notes": {
                "customer_id": "fallback@example.com",
                "device_id": "device_fallback_1",
                "location": "Chennai, IN",
            },
        }
        payload = {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_fallback_1",
                        "order_id": "order_fallback_1",
                        "amount": 50000,
                        "currency": "INR",
                        "notes": [],
                    }
                }
            },
        }
        raw = json.dumps(payload).encode("utf-8")
        res = self._post_webhook(payload, _sign_payload(raw))
        self.assertEqual(res.status_code, 200)
        data = res.json()
        mock_fetch.assert_called_once_with("order_fallback_1")
        self.assertEqual(data["customer_id"], "fallback@example.com")
        self.assertEqual(data["device_id"], "device_fallback_1")
        self.assertEqual(data["location"], "Chennai, IN")

    @patch("main.investigate_risk", side_effect=_mock_investigate)
    @patch("main.run_risk_agent", side_effect=_mock_agent)
    def test_06_failed_payments_and_retry_success_pattern(self, _agent, _inv):
        for i in range(3):
            payload = {
                "event": "payment.failed",
                "payload": {
                    "payment": {
                        "entity": {
                            "id": f"pay_fail_{i+1}",
                            "order_id": f"ord_fail_{i+1}",
                            "amount": 150000,
                            "currency": "INR",
                            "error_reason": "payment_failed",
                            "error_description": "Insufficient funds",
                            "notes": {
                                "customer_id": "retry@example.com",
                                "device_id": "dev_retry",
                            },
                        }
                    }
                },
            }
            raw = json.dumps(payload).encode("utf-8")
            res = self._post_webhook(payload, _sign_payload(raw))
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["payment_status"], "FAILED")

        # Subsequent captured payment should see recent failures + failed-then-success pattern
        success_payload = {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_retry_success",
                        "order_id": "ord_retry_success",
                        "amount": 150000,
                        "currency": "INR",
                        "notes": {
                            "customer_id": "retry@example.com",
                            "device_id": "dev_retry",
                        },
                    }
                }
            },
        }
        raw_ok = json.dumps(success_payload).encode("utf-8")
        res_ok = self._post_webhook(success_payload, _sign_payload(raw_ok))
        self.assertEqual(res_ok.status_code, 200)
        failure_info = res_ok.json()["structured_evidence"]["failure_analysis"]
        self.assertTrue(failure_info["failed_then_success_pattern"])
        self.assertEqual(failure_info["recent_failed_attempts"], 3)
        self.assertIn("Multiple failed payment attempts", res_ok.json()["risk_factors"])

    @patch("main.investigate_risk", side_effect=_mock_investigate)
    @patch("main.run_risk_agent", side_effect=_mock_agent)
    def test_07_location_anomaly_and_combined_block_decision(self, _agent, _inv):
        # Seed prior activity for device_shared & customer in Mumbai
        self.client.post(
            "/transactions/analyze",
            json={
                "transaction_id": "TX_LOC_SEED_1",
                "amount": 500,
                "customer_id": "other@example.com",
                "device_id": "dev_combo",
                "location": "Kolkata, IN",
            },
        )
        for i in range(2):
            self.client.post(
                "/transactions/analyze",
                json={
                    "transaction_id": f"TX_LOC_SEED_{i+2}",
                    "amount": 500,
                    "customer_id": "target@example.com",
                    "device_id": "dev_own",
                    "location": "Mumbai, IN",
                },
            )

        # Combined suspicious transaction:
        # >=50k (+20) + new customer (+15) + reused device (+15) + velocity (+20) + location anomaly (+15) = 85 -> BLOCK
        res = self.client.post(
            "/transactions/analyze",
            json={
                "transaction_id": "TX_COMBO_BLOCK",
                "amount": 75000,
                "customer_id": "target@example.com",
                "device_id": "dev_combo",
                "location": "Delhi, IN",
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["structured_evidence"]["location_analysis"]["location_anomaly"])
        self.assertGreaterEqual(data["risk_score"], 75)
        self.assertEqual(data["risk_level"], "HIGH")
        self.assertEqual(data["decision"]["decision"], "BLOCK")

    @patch("main.investigate_risk", side_effect=RuntimeError("Gemini API outage"))
    @patch("main.run_risk_agent", side_effect=RuntimeError("Gemini Interactions outage"))
    def test_08_gemini_api_failure_graceful_fallback(self, _agent, _inv):
        res = self.client.post(
            "/transactions/analyze",
            json={
                "transaction_id": "TX_GEMINI_FAIL",
                "amount": 60000,
                "customer_id": "fallback_ai@example.com",
                "device_id": "dev_ai_fail",
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["risk_score"], 35)  # 20 large + 15 new customer
        self.assertEqual(data["decision"]["decision"], "REVIEW")
        self.assertIn("deterministically", data["investigation"]["summary"])

    @patch("main.investigate_risk", side_effect=_mock_investigate)
    @patch("main.run_risk_agent", side_effect=_mock_agent)
    def test_09_webhook_security_duplicates_and_missing_identity(self, _agent, _inv):
        payload = {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_dup_001",
                        "amount": 40000,
                        "currency": "INR",
                        "notes": {},
                    }
                }
            },
        }
        raw = json.dumps(payload).encode("utf-8")

        # Missing signature -> 400
        res_missing = self._post_webhook(payload, signature=None)
        self.assertEqual(res_missing.status_code, 400)

        # Invalid signature -> 400
        res_invalid = self._post_webhook(payload, signature="bad_sig")
        self.assertEqual(res_invalid.status_code, 400)

        # Valid signature with missing customer & device -> processed safely
        valid_sig = _sign_payload(raw)
        res_ok = self._post_webhook(payload, signature=valid_sig)
        self.assertEqual(res_ok.status_code, 200)
        self.assertEqual(res_ok.json()["status"], "processed")

        # Duplicate event -> already_processed
        res_dup = self._post_webhook(payload, signature=valid_sig)
        self.assertEqual(res_dup.status_code, 200)
        self.assertEqual(res_dup.json()["status"], "already_processed")

    @patch("main.investigate_risk", side_effect=_mock_investigate)
    @patch("main.run_risk_agent", side_effect=_mock_agent)
    def test_10_audit_trail_and_dashboard_endpoints(self, _agent, _inv):
        self.client.post(
            "/transactions/analyze",
            json={
                "transaction_id": "TX_AUDIT_1",
                "amount": 1200,
                "customer_id": "audit@example.com",
                "device_id": "dev_audit",
                "location": "Hyderabad, IN",
            },
        )

        summary = self.client.get("/dashboard/summary")
        self.assertEqual(summary.status_code, 200)
        self.assertEqual(summary.json()["total_transactions"], 1)

        analytics = self.client.get("/dashboard/analytics")
        self.assertEqual(analytics.status_code, 200)
        self.assertIn("risk_distribution", analytics.json())

        audit = self.client.get("/transactions/TX_AUDIT_1/audit")
        self.assertEqual(audit.status_code, 200)
        self.assertEqual(audit.json()["transaction_id"], "TX_AUDIT_1")
        self.assertIn("customer_history", audit.json()["collected_evidence"])

        inv = self.client.get("/transactions/TX_AUDIT_1/investigation")
        self.assertEqual(inv.status_code, 200)
        self.assertIsInstance(inv.json()["structured_evidence"], dict)

    @patch("main.razorpay_client.order.fetch")
    @patch("main.razorpay_client.payment.fetch")
    @patch("main.investigate_risk", side_effect=_mock_investigate)
    @patch("main.run_risk_agent", side_effect=_mock_agent)
    def test_11_checkout_verify_and_record_failure(self, _agent, _inv, mock_pay_fetch, mock_order_fetch):
        order_id = "order_chk_001"
        payment_id = "pay_chk_001"
        sig = hmac.new(
            b"rzp_test_secret",
            f"{order_id}|{payment_id}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        mock_pay_fetch.return_value = {
            "id": payment_id,
            "amount": 50000,
            "currency": "INR",
            "notes": {"customer_id": "chk@example.com", "device_id": "dev_chk_1"},
        }
        mock_order_fetch.return_value = {"id": order_id, "notes": {}}

        # Invalid signature -> 400
        bad_res = self.client.post(
            "/payments/verify",
            json={
                "razorpay_payment_id": payment_id,
                "razorpay_order_id": order_id,
                "razorpay_signature": "invalid_sig",
            },
        )
        self.assertEqual(bad_res.status_code, 400)

        # Valid signature -> processed & saved
        ok_res = self.client.post(
            "/payments/verify",
            json={
                "razorpay_payment_id": payment_id,
                "razorpay_order_id": order_id,
                "razorpay_signature": sig,
                "amount": 500,
                "customer_id": "chk@example.com",
                "device_id": "dev_chk_1",
            },
        )
        self.assertEqual(ok_res.status_code, 200)
        self.assertEqual(ok_res.json()["status"], "processed")
        self.assertEqual(ok_res.json()["transaction_id"], payment_id)

        # Record failure from checkout
        fail_res = self.client.post(
            "/payments/record-failure",
            json={
                "payment_id": "pay_chk_fail_1",
                "order_id": "order_chk_002",
                "amount": 500,
                "customer_id": "chk@example.com",
                "device_id": "dev_chk_1",
                "error_reason": "payment_failed",
                "error_description": "Bank declined",
            },
        )
        self.assertEqual(fail_res.status_code, 200)
        self.assertEqual(fail_res.json()["payment_status"], "FAILED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
