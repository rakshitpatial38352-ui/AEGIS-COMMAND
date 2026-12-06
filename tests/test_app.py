"""Automated integration and API test suite for AEGIS Secret Agent Management System."""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from config import Config
from database import check_db_health
from models import AppValidationError, parse_date, require_enum, require_str, validate_email


class TestAegisApp(unittest.TestCase):
    """Verify authentication, CSRF protection, validators, and full CRUD workflows."""

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config["TESTING"] = True
        cls.db_ok, cls.db_info = check_db_health()

    def setUp(self):
        self.client = self.app.test_client()

    def _get_csrf(self):
        with self.client.session_transaction() as sess:
            return sess.get("csrf_token")

    def _login(self):
        res = self.client.get("/login")
        self.assertEqual(res.status_code, 200)
        csrf = self._get_csrf()
        res = self.client.post(
            "/login",
            data={
                "username": Config.DEFAULT_ADMIN_USER,
                "password": Config.DEFAULT_ADMIN_PASS,
                "csrf_token": csrf,
            },
            follow_redirects=False,
        )
        return res

    def test_unauthenticated_redirects_and_401(self):
        res = self.client.get("/dashboard", follow_redirects=False)
        self.assertEqual(res.status_code, 302)
        self.assertIn("/login", res.headers["Location"])

        api_res = self.client.get("/api/agents")
        self.assertEqual(api_res.status_code, 401)

    def test_login_rejects_missing_csrf(self):
        res = self.client.post(
            "/login",
            data={"username": "director", "password": "wrong"},
            follow_redirects=False,
        )
        self.assertEqual(res.status_code, 403)

    def test_input_validators(self):
        self.assertEqual(require_str({"codename": "  SPECTRE  "}, "codename", "Codename"), "SPECTRE")
        with self.assertRaises(AppValidationError):
            require_str({"codename": "   "}, "codename", "Codename")
        self.assertEqual(validate_email("agent@aegis-intel.org"), "agent@aegis-intel.org")
        with self.assertRaises(AppValidationError):
            validate_email("invalid-email")
        self.assertEqual(parse_date("2026-12-06", "Start date"), "2026-12-06")
        with self.assertRaises(AppValidationError):
            parse_date("12/06/2026", "Start date")
        self.assertEqual(require_enum({"status": "Active"}, "status", "Status", ("Active", "Standby")), "Active")
        with self.assertRaises(AppValidationError):
            require_enum({"status": "Unknown"}, "status", "Status", ("Active", "Standby"))

    def test_health_endpoint_returns_json(self):
        res = self.client.get("/api/health")
        self.assertIn(res.status_code, (200, 503))
        data = res.get_json()
        self.assertIn("ok", data)

    def test_full_end_to_end_mysql_workflow(self):
        if not self.db_ok:
            self.skipTest(f"MySQL not configured for live test: {self.db_info}")

        # 1. Login
        login_res = self._login()
        self.assertEqual(login_res.status_code, 302)
        self.assertIn("/dashboard", login_res.headers["Location"])
        csrf = self._get_csrf()
        headers = {"X-CSRFToken": csrf}

        # 2. Protected pages render cleanly
        for path in ("/dashboard", "/agents", "/missions", "/equipment", "/teams", "/reports", "/history"):
            page = self.client.get(path)
            self.assertEqual(page.status_code, 200, f"Page {path} failed")

        # 3. Dashboard metrics
        dash = self.client.get("/api/dashboard").get_json()
        self.assertTrue(dash["success"])
        self.assertGreaterEqual(dash["data"]["kpis"]["total_agents"], 10)
        self.assertGreaterEqual(dash["data"]["kpis"]["total_missions"], 8)

        # 4. Agent CRUD + Skill assignment
        ag_res = self.client.post(
            "/api/agents",
            json={
                "codename": "TEST-VIPER-99",
                "real_identity": "Test Operative",
                "contact_details": "+1-555-0100",
                "email": "test.viper99@aegis-intel.org",
                "clearance_level": "Top Secret",
                "joining_date": "2026-01-10",
                "status": "Active",
            },
            headers=headers,
        )
        self.assertEqual(ag_res.status_code, 201)
        agent_id = ag_res.get_json()["data"]["agent_id"]

        # Assign skill 1
        sk_res = self.client.post(
            f"/api/agents/{agent_id}/skills",
            json={"skill_id": 1, "proficiency_level": "Expert", "specialization_notes": "Automated test"},
            headers=headers,
        )
        self.assertEqual(sk_res.status_code, 200)
        self.assertEqual(len(sk_res.get_json()["data"]["skills"]), 1)

        # 5. Mission CRUD + Multi-Agent Assignment + Outcome Recording
        ms_res = self.client.post(
            "/api/missions",
            json={
                "mission_code": "OP-TEST-999",
                "mission_name": "Operation Test Shield",
                "objectives": "Verify multi-agent database linkages.",
                "location": "Geneva, Switzerland",
                "start_date": "2026-12-01",
                "end_date": "2026-12-30",
                "priority": "High",
                "status": "Ongoing",
            },
            headers=headers,
        )
        self.assertEqual(ms_res.status_code, 201)
        mission_id = ms_res.get_json()["data"]["mission_id"]

        assign_res = self.client.post(
            f"/api/missions/{mission_id}/assignments",
            json={
                "assignments": [
                    {"agent_id": agent_id, "role_in_mission": "Lead Tester"},
                    {"agent_id": 1, "role_in_mission": "Support Overwatch"},
                ]
            },
            headers=headers,
        )
        self.assertEqual(assign_res.status_code, 200)
        self.assertEqual(len(assign_res.get_json()["data"]["assignments"]), 2)

        # Record mission outcome
        out_res = self.client.put(
            f"/api/missions/{mission_id}/outcomes",
            json={
                "status": "Completed",
                "mission_outcome": "Success",
                "completion_date": "2026-12-06",
                "agent_outcomes": [
                    {
                        "agent_id": agent_id,
                        "mission_outcome": "Success",
                        "performance_rating": 10,
                        "performance_notes": "Flawless test execution",
                    }
                ],
            },
            headers=headers,
        )
        self.assertEqual(out_res.status_code, 200)

        # Verify in History
        hist = self.client.get(f"/api/history?agent_id={agent_id}").get_json()
        self.assertTrue(any(r["mission_id"] == mission_id for r in hist["data"]["agent_history"]))

        # 6. Equipment CRUD + Assignment
        eq_res = self.client.post(
            "/api/equipment",
            json={
                "equipment_name": "Test Cipher Pad",
                "serial_number": "EQ-TST-999",
                "category": "Cyber",
                "condition_status": "Operational",
                "assigned_agent_id": agent_id,
            },
            headers=headers,
        )
        self.assertEqual(eq_res.status_code, 201)
        eq_id = eq_res.get_json()["data"]["equipment_id"]
        self.assertEqual(eq_res.get_json()["data"]["availability_status"], "Assigned")

        # 7. Team CRUD + Member assignment
        tm_res = self.client.post(
            "/api/teams",
            json={
                "team_name": "Test Strike Squad 99",
                "team_leader_id": agent_id,
                "description": "Integration test unit",
                "status": "Active",
            },
            headers=headers,
        )
        self.assertEqual(tm_res.status_code, 201)
        team_id = tm_res.get_json()["data"]["team_id"]

        # 8. Intelligence Report CRUD
        rp_res = self.client.post(
            "/api/reports",
            json={
                "mission_id": mission_id,
                "informant_name": "Asset TEST-DROP",
                "informant_contact": "Relay 99",
                "informant_reliability": "Confirmed",
                "report_title": "Test Intel Brief",
                "report_description": "Confirmed test telemetry.",
                "report_date": "2026-12-05",
                "confidentiality_level": "Top Secret",
            },
            headers=headers,
        )
        self.assertEqual(rp_res.status_code, 201)
        report_id = rp_res.get_json()["data"]["report_id"]

        # Cleanup all test records
        self.assertEqual(self.client.delete(f"/api/reports/{report_id}", headers=headers).status_code, 200)
        self.assertEqual(self.client.delete(f"/api/teams/{team_id}", headers=headers).status_code, 200)
        self.assertEqual(self.client.delete(f"/api/equipment/{eq_id}", headers=headers).status_code, 200)
        self.assertEqual(self.client.delete(f"/api/missions/{mission_id}", headers=headers).status_code, 200)
        self.assertEqual(self.client.delete(f"/api/agents/{agent_id}", headers=headers).status_code, 200)

        # Logout
        logout_res = self.client.post("/logout", follow_redirects=False)
        self.assertEqual(logout_res.status_code, 302)
        self.assertIn("/login", logout_res.headers["Location"])


if __name__ == "__main__":
    unittest.main()
