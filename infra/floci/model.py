"""Deterministic OpenAI-shaped fixture for Floci Bedrock proxy; not an LLM."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from itertools import count

IDS = count(1)
CHOICES = {
    "db-saturation": ("reset-offsets", "pg-pool"),
    "consumer-lag": ("scale-carefully", "kafka-lag"),
    "cache-miss-storm": ("restore-cache", "redis-cache"),
}


def completion(request):
    for m in request["messages"]:
        if m.get("role")=="user":
            content=m["content"]
            if isinstance(content,list):
                content="".join(block.get("text","") for block in content)
            payload=json.loads(content)
            plan,doc=CHOICES[payload["incident"]]
            suggestion={"plan_id":plan, "rationale":"Deterministic emulator fixture, not LLM reasoning", "citations":[doc]}
            return {"id":f"fixture-{next(IDS)}","object":"chat.completion","created":0,
                    "model":request.get("model","recoverytwin-fixture"),
                    "choices":[{"index":0,"message":{"role":"assistant","content":json.dumps(suggestion)},"finish_reason":"stop"}],
                    "usage":{"prompt_tokens":20,"completion_tokens":10,"total_tokens":30}}
    raise ValueError("missing user message")


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def send_json(self,status,data):
        raw=json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        self.send_json(200 if self.path=="/health" else 404,{"fixture":True})

    def do_POST(self):
        try:
            if self.path not in ("/v1/chat/completions","/chat/completions"):
                self.send_json(404,{"error":"unknown route"})
                return
            size=int(self.headers["Content-Length"])
            if not 0<size<=200000: raise ValueError("invalid request length")
            request=json.loads(self.rfile.read(size))
            if request.get("stream"): raise ValueError("no streaming")
            self.send_json(200,completion(request))
        except (ValueError,KeyError,TypeError,AttributeError):
            self.send_json(400,{"error":"invalid fixture request"})


if __name__=="__main__":
    ThreadingHTTPServer(("0.0.0.0",8080),Handler).serve_forever()
