import importlib.util
import json
from pathlib import Path
import unittest


spec=importlib.util.spec_from_file_location("floci_fixture",Path(__file__).parents[1]/"infra/floci/model.py")
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class FixtureTests(unittest.TestCase):
    def test_deliberate_unsafe_suggestion(self):
        result=module.completion({"model":"fixture","messages":[{"role":"user","content":json.dumps({"incident":"db-saturation"})}]})
        p=json.loads(result["choices"][0]["message"]["content"])
        self.assertEqual(p["plan_id"],"reset-offsets")

    def test_safe_suggestion(self):
        result=module.completion({"messages":[{"role":"user","content":[{"text":json.dumps({"incident":"consumer-lag"})}]}]})
        p=json.loads(result["choices"][0]["message"]["content"])
        self.assertEqual(p["plan_id"],"scale-carefully")
