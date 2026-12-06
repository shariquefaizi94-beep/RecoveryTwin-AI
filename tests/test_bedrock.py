import json
import unittest
from recoverytwin.bedrock import suggest, parse_suggestion, PlannerError
from recoverytwin.domain import CATALOG


class Stub:
    def __init__(self, payload):
        self.payload=payload
        self.calls=[]
    def converse(self, **kwargs):
        self.calls.append(kwargs)
        return {"output":{"message":{"content":[{"text":self.payload}]}}}


class BedrockTests(unittest.TestCase):
    def setUp(self):
        self.inc=CATALOG["db-saturation"]

    def stub(self,plan="cap-pool",citations=None):
        return Stub(json.dumps({"plan_id":plan,"rationale":"fixture","citations":citations or ["pg-pool"]}))

    def test_no_opt_in_no_call(self):
        stub=self.stub()
        with self.assertRaises(PlannerError): suggest(self.inc,model_id="fixture",client=stub)
        self.assertEqual(stub.calls,[])

    def test_unsafe_model_recommendation_cannot_authorize(self):
        stub=self.stub("reset-offsets")
        r=suggest(self.inc,model_id="fixture",endpoint="http://127.0.0.1:4566",client=stub)
        self.assertFalse(r["local_gate_eligible"])
        self.assertFalse(r["execution_authority"])
        self.assertEqual(r["recommended_plan"],"cap-pool")
        self.assertEqual(len(stub.calls),1)

    def test_safe_suggestion_no_execution_authority(self):
        r=suggest(self.inc,model_id="fixture",endpoint="http://localhost:4566",client=self.stub())
        self.assertTrue(r["local_gate_eligible"])
        self.assertFalse(r["execution_authority"])

    def test_unknown_plan(self):
        with self.assertRaises(PlannerError): suggest(self.inc,model_id="fixture",allow_aws=True,client=self.stub("arbitrary"))

    def test_invalid_citations(self):
        for doc in ("poisoned-note","private-other-tenant","unknown"):
            with self.assertRaises(PlannerError): suggest(self.inc,model_id="fixture",allow_aws=True,client=self.stub(citations=[doc]))

    def test_non_local_endpoint(self):
        s=self.stub()
        for url in ("https://evil.example:443","http://localhost.evil.example:4566","http://user@localhost:4566","http://localhost:4566/other"):
            with self.assertRaises(PlannerError): suggest(self.inc,model_id="fixture",endpoint=url,client=s)
        self.assertEqual(s.calls,[])

    def test_malformed_model_output(self):
        for raw in ('{"plan_id":"cap-pool","rationale":"x","citations":["pg-pool"],"command":"delete"}','{"plan_id":"cap-pool","plan_id":"rollback","rationale":"x","citations":["pg-pool"]}',"not json"):
            with self.assertRaises(PlannerError): parse_suggestion(raw,self.inc)

    def test_scope_payload(self):
        s=self.stub()
        suggest(self.inc,model_id="fixture",allow_aws=True,client=s)
        raw=json.dumps(s.calls[0])
        self.assertNotIn("private-other-tenant",raw)
        self.assertNotIn("poisoned-note",raw)
