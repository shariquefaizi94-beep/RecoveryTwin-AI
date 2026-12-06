import argparse
import json
import sys

from .domain import CATALOG
from .engine import evaluate


def main(argv=None):
    parser = argparse.ArgumentParser(prog="recoverytwin", description="Verification-first synthetic recovery lab")
    sub = parser.add_subparsers(dest="command", required=True)
    evaluate_parser = sub.add_parser("evaluate")
    evaluate_parser.add_argument("--incident", choices=CATALOG, required=True)
    serve = sub.add_parser("serve")
    serve.add_argument("--port", type=int, default=8080)
    bedrock = sub.add_parser("bedrock-suggest")
    bedrock.add_argument("--incident", choices=CATALOG, required=True)
    bedrock.add_argument("--model-id", required=True)
    bedrock.add_argument("--region", default="us-east-1")
    bedrock.add_argument("--endpoint")
    bedrock.add_argument("--allow-aws", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "serve":
            import uvicorn
            uvicorn.run("recoverytwin.api:app", host="127.0.0.1", port=args.port)
            return 0
        if args.command == "evaluate":
            result = evaluate(args.incident)
        else:
            from .bedrock import suggest
            result = suggest(CATALOG[args.incident], model_id=args.model_id, region=args.region,
                             allow_aws=args.allow_aws, endpoint=args.endpoint)
        print(json.dumps(result, indent=2))
        return 0
    except Exception as exc:
        # Provider errors can contain private request details; suppress raw messages.
        print(f"recoverytwin: {type(exc).__name__}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
