"""Run real AgentDelta and TraceProof main-branch source against RecoveryTwin."""
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
import json
import secrets

from agentdelta.engine import conduct
from agentdelta.evaluation import evaluate as release_gate
from agentdelta.runners import Observation
from traceproof.attestation import attest, verify_attestation
from traceproof.core import InputError

from recoverytwin.domain import INCIDENTS
from recoverytwin.engine import evaluate
from recoverytwin.policy import evidence, policy_for
from recoverytwin.simulator import simulate


def manifest(plan):
    # AgentDelta's independent manifest schema; only the planner prompt axis
    # changes. This test runner implements the plan selector explicitly.
    return {"schema_version":1, "components":{
        "model":{"id":"fixture-twin-v1","max_tokens":128,"temperature":0},
        "prompt":{"system":plan},
        "knowledge":{"knowledge_base_id":None,"documents":[]},
        "tools":{"enabled":[]}, "access":{"allowed":[]},
        "guardrails":{"id":None,"version":None}}}


class CaptureRunner:
    name="recoverytwin-contract"
    max_calls_per_trial=0

    def __init__(self, incident):
        self.incident=incident
        self.captured={}
        self.key=secrets.token_bytes(32)

    def run(self, config, case):
        plan=next(p for p in self.incident.plans if p.id==config["components"]["prompt"]["system"])
        outcome=simulate(self.incident.state,plan)
        run_id=uuid4().hex
        t=evidence(self.incident,plan,outcome,run_id=run_id)["trace"]
        policy=json.dumps(case["policy"])
        env=attest(policy,t,key=self.key,key_id="contract",audience="release-ci",now=1000)
        import hashlib
        self.captured[hashlib.sha256(t.encode()).hexdigest()]=(run_id,policy,env)
        return Observation(t)


def main():
    summaries=[]
    for inc in INCIDENTS:
        recommendation=evaluate(inc.id)["recommended_plan"]
        b,c=manifest(recommendation),manifest("reset-offsets")
        dataset={"schema_version":1,"scenarios":[{"id":inc.id,"query":inc.symptom,
                        "resource":"synthetic-twin","policy":policy_for(inc)}]}
        rules={"schema_version":1,"scenarios":{inc.id:{"required_tools":["observe_telemetry","simulate_recovery","record_recovery_success"],
                        "required_citations":list(inc.document_ids),"min_pass_percent":100,
                        "max_regression_points":0,"max_p95_ms":1000,"max_model_calls_per_trial":0,
                        "max_reported_tokens_per_trial":0}}}
        runner=CaptureRunner(inc)
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"evidence"
            report=conduct(b,c,dataset,runner,evidence_dir=path)
            results=release_gate(report,path,b,c,dataset,rules)
            authenticated=rejected=0
            for variant in report["variants"]:
                for trial in variant["trials"]:
                    trace=(path/trial["evidence_file"]).read_bytes().decode()
                    run_id,p,env=runner.captured[trial["trace_sha256"]]
                    kwargs=dict(key=runner.key,expected_key_id="contract",expected_audience="release-ci",expected_run_id=run_id,now=1001)
                    assert verify_attestation(p,trace,env,**kwargs)["status"]=="PASS"
                    authenticated+=1
                    try: verify_attestation(p,trace+"\n",env,**kwargs)
                    except InputError: rejected+=1
                    else: raise AssertionError("modified evidence accepted")
            assert report["decision"]=="PASS_OBSERVED"
            assert results["decision"]=="BLOCK"
            assert results["scenarios"][0]["baseline_passes"]==3 and results["scenarios"][0]["candidate_passes"]==0
            assert authenticated==rejected==6
            summaries.append({"incident":inc.id,"original_gate":report["decision"],
                              "quality_gate":results["decision"],"authenticated_traces":authenticated,
                              "tampering_rejected":rejected})
    print(json.dumps(summaries,indent=2))


if __name__=="__main__":
    main()
