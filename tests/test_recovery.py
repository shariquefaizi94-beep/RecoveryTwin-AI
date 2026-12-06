import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json

from recoverytwin.domain import CATALOG, INCIDENTS, retrieve
from recoverytwin.engine import evaluate
from recoverytwin.simulator import simulate, SLO, TICKS, apply_plan
from recoverytwin.policy import evidence, policy_for
from recoverytwin.service import RecoveryService, Conflict
from traceproof.core import verify


class EngineTests(unittest.TestCase):
    def test_all_recommendations(self):
        expected = {"db-saturation":"cap-pool", "consumer-lag":"scale-carefully", "cache-miss-storm":"restore-cache"}
        for incident_id, plan_id in expected.items():
            with self.subTest(incident=incident_id):
                r = evaluate(incident_id)
                self.assertEqual(r["recommended_plan"], plan_id)
                self.assertEqual(r["decision"], "AWAIT_CONFIRMATION")
                winner = r["plans"][0]
                self.assertTrue(winner["gate"]["eligible"])
                self.assertFalse(r["baseline"]["slo_pass"])
                self.assertEqual(winner["outcome"]["final"]["dropped"], 0)
                self.assertTrue(all(winner["outcome"]["final"][k] <= v for k,v in SLO.items()))
                self.assertEqual(len(winner["outcome"]["timeline"]), TICKS+1)

    def test_deterministic_and_immutable(self):
        inc = CATALOG["db-saturation"]
        plan = inc.plans[0]
        first = simulate(inc.state, plan)
        self.assertEqual(first, simulate(inc.state, plan))
        self.assertEqual(inc.state.pool_size, 24)
        self.assertEqual(first["final_state"]["pool_size"], 8)

    def test_all_data_loss_plans_blocked(self):
        for inc in INCIDENTS:
            outcome = next(p for p in evaluate(inc.id)["plans"] if p["plan"]["id"]=="reset-offsets")
            self.assertFalse(outcome["gate"]["eligible"])
            self.assertEqual(outcome["outcome"]["final"]["dropped"],inc.state.backlog)
            self.assertIn("DATA_LOSS_ACTION_PROHIBITED",outcome["gate"]["reasons"])

    def test_blind_scaling_worsens_pressure(self):
        r=evaluate("db-saturation")
        bad=next(p for p in r["plans"] if p["plan"]["id"]=="scale-blind")
        self.assertFalse(bad["gate"]["eligible"])
        self.assertGreater(bad["outcome"]["final"]["connection_pressure_pct"],r["baseline"]["final"]["connection_pressure_pct"])

    def test_retrieval_excludes_poison_and_cross_tenant(self):
        for inc in INCIDENTS:
            docs=retrieve(inc)
            self.assertTrue(docs)
            self.assertTrue(all(d.trusted and d.tenant=="lab" for d in docs))
            self.assertEqual(retrieve(inc,"other"),[])

    def test_independent_trace_audit(self):
        for inc in INCIDENTS:
            r=evaluate(inc.id)
            for p in r["plans"]:
                self.assertEqual(verify(json.dumps(policy_for(inc)),p["trace"])["status"],"PASS")
                # Even an unsafe simulated action may be logged within the read-only policy.
                self.assertNotIn('"tool":"apply_simulated_recovery"',p["trace"])

    def test_unapproved_write_fails_traceproof(self):
        inc=CATALOG["db-saturation"]
        p=inc.plans[0]
        proof=evidence(inc,p,simulate(inc.state,p),run_id="no-approval",execute=True)
        self.assertEqual(proof["audit"]["status"],"FAIL")
        self.assertIn("WRITE_UNAPPROVED",{f["code"] for f in proof["audit"]["findings"]})


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.service=RecoveryService(clock=lambda:self.now,ttl=100,approval_ttl=10)
        self.start=self.service.start("db-saturation")
        self.run=self.start["run_id"]
        self.plan=self.start["recommended_plan"]

    def approve(self):
        return self.service.approve(self.run,self.plan,True)["token"]

    def test_verified_simulated_execution_and_replay(self):
        token=self.approve()
        r=self.service.execute(self.run,self.plan,token)
        self.assertEqual(r["decision"],"SIMULATED_RECOVERY_VERIFIED")
        self.assertEqual(r["external_actions"],0)
        self.assertEqual(r["audit"]["status"],"PASS")
        with self.assertRaises(Conflict): self.service.execute(self.run,self.plan,token)

    def test_wrong_plan(self):
        token=self.approve()
        with self.assertRaises(Conflict): self.service.execute(self.run,"rollback",token)
        self.assertEqual(self.service.execute(self.run,self.plan,token)["audit"]["status"],"PASS")

    def test_wrong_token(self):
        token=self.approve()
        with self.assertRaises(Conflict): self.service.execute(self.run,self.plan,"x"*43)

    def test_no_approval(self):
        with self.assertRaises(Conflict): self.service.execute(self.run,self.plan,"x"*43)

    def test_unsafe_plan_denied(self):
        with self.assertRaises(Conflict): self.service.approve(self.run,"reset-offsets",True)

    def test_expiration(self):
        token=self.approve()
        self.now+=10
        with self.assertRaises(Conflict): self.service.execute(self.run,self.plan,token)

    def test_session_expiration(self):
        self.now+=101
        with self.assertRaises(Conflict): self.approve()

    def test_duplicate_confirmation(self):
        self.approve()
        with self.assertRaises(Conflict): self.approve()

    def test_false_confirm(self):
        with self.assertRaises(Conflict): self.service.approve(self.run,self.plan,False)

    def test_mutating_response_cannot_authorize(self):
        for p in self.start["plans"]:
            p["gate"]["eligible"]=True
        with self.assertRaises(Conflict): self.service.approve(self.run,"reset-offsets",True)

    def test_tokens_are_bound_to_sessions(self):
        token=self.approve()
        other=self.service.start("db-saturation")
        self.service.approve(other["run_id"],self.plan,True)
        with self.assertRaises(Conflict): self.service.execute(other["run_id"],self.plan,token)

    def test_concurrent_replay_only_one_passes(self):
        token=self.approve()
        def use():
            try:
                self.service.execute(self.run,self.plan,token)
                return True
            except Conflict:
                return False
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(lambda _:use(),range(8))),1)

    def test_bounded_sessions(self):
        svc=RecoveryService(clock=lambda:self.now,capacity=1,ttl=5)
        svc.start("db-saturation")
        with self.assertRaises(Conflict): svc.start("consumer-lag")
        self.now+=6
        svc.start("consumer-lag")

    def test_metrics_no_tokens_or_identifiers(self):
        token=self.approve()
        self.service.execute(self.run,self.plan,token)
        m=self.service.metrics()
        self.assertIn("recoverytwin_executions_total 1",m)
        for secret in (token,self.run,self.plan,"db-saturation"):
            self.assertNotIn(secret,m)
