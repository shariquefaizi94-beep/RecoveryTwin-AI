import unittest
from fastapi.testclient import TestClient
from recoverytwin.api import create_app


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(create_app())

    def test_dashboard(self):
        self.assertEqual(self.client.get("/").status_code,200)
        self.assertIn("Prove the recovery",self.client.get("/").text)
        self.assertEqual(self.client.get("/assets/app.js").status_code,200)
        self.assertEqual(self.client.get("/api/health").json()["external_actions"],False)
        self.assertEqual(len(self.client.get("/api/incidents").json()),3)

    def test_architecture_page_has_isolated_csp(self):
        page=self.client.get("/assets/architecture.html")
        self.assertEqual(page.status_code,200)
        self.assertIn("RecoveryTwin AI",page.text)
        csp=page.headers["content-security-policy"]
        self.assertIn("connect-src 'none'",csp)
        self.assertIn("default-src 'none'",csp)
        self.assertNotIn("unsafe-inline",self.client.get("/").headers["content-security-policy"])
        self.assertNotIn("unsafe-inline",self.client.get("/assets/app.js").headers["content-security-policy"])

    def test_unknown_scenario_and_extra_fields(self):
        self.assertEqual(self.client.post("/api/evaluations",json={"incident_id":"unknown"}).status_code,404)
        self.assertEqual(self.client.post("/api/evaluations",json={"incident_id":"db-saturation","command":"delete"}).status_code,422)

    def test_host_restriction(self):
        self.assertEqual(self.client.get("/api/health",headers={"Host":"evil.example"}).status_code,400)

    def test_complete_roundtrip(self):
        r=self.client.post("/api/evaluations",json={"incident_id":"cache-miss-storm"}).json()
        root="/api/evaluations/"+r["run_id"]
        self.assertEqual(self.client.post(root+"/approve",json={"plan_id":"reset-offsets","confirm":True}).status_code,409)
        self.assertEqual(self.client.post(root+"/approve",json={"plan_id":"restore-cache","confirm":"true"}).status_code,422)
        approval=self.client.post(root+"/approve",json={"plan_id":r["recommended_plan"],"confirm":True}).json()
        p={"plan_id":r["recommended_plan"],"token":approval["token"]}
        resp=self.client.post(root+"/execute",json=p)
        self.assertEqual(resp.status_code,200)
        self.assertEqual(resp.json()["external_actions"],0)
        self.assertEqual(self.client.post(root+"/execute",json=p).status_code,409)
        self.assertIn("recoverytwin_executions_total 1",self.client.get("/api/metrics").text)
