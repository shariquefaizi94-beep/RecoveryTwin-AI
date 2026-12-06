"""Actual AWS-shaped HTTP integration against local Floci only."""
import json
import time
from recoverytwin.domain import INCIDENTS
from recoverytwin.bedrock import suggest


def main():
    results=[]
    # Floci may still boot after docker compose starts.
    for _ in range(45):
        try:
            probe=suggest(INCIDENTS[0],model_id="recoverytwin-fixture",endpoint="http://127.0.0.1:4566")
            break
        except Exception:
            time.sleep(2)
    else:
        raise RuntimeError("Floci did not become ready")
    for index,incident in enumerate(INCIDENTS):
        result=probe if index==0 else suggest(incident,model_id="recoverytwin-fixture",endpoint="http://127.0.0.1:4566")
        assert result["execution_authority"] is False
        assert result["local_gate_eligible"] is (index!=0)
        results.append({"incident":incident.id,"proposed":result["proposal"]["plan_id"],
                        "gate_eligible":result["local_gate_eligible"],"execution_authority":False})
    print(json.dumps({"emulator":"floci/floci:2.6.0","backend":"deterministic test fixture",
                      "live_aws":False,"results":results},indent=2))


if __name__=="__main__":
    main()
