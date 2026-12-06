"""Local-only FastAPI dashboard and bounded synthetic recovery API."""
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from .domain import CATALOG, INCIDENTS, incident_public
from .service import RecoveryService, Conflict

ARCHITECTURE_CSP = (
    "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
    "img-src 'self' data: blob:; font-src data:; media-src blob:; worker-src blob:; "
    "connect-src 'none'; form-action 'none'; frame-ancestors 'none'; base-uri 'none'"
)


class StrictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EvaluateRequest(StrictRequest):
    incident_id: str = Field(max_length=64)


class ApproveRequest(StrictRequest):
    plan_id: str = Field(max_length=64)
    confirm: StrictBool


class ExecuteRequest(StrictRequest):
    plan_id: str = Field(max_length=64)
    token: str = Field(min_length=40, max_length=128)


def create_app(service=None):
    app = FastAPI(title="RecoveryTwin AI", version="0.1.0",
                  description="Synthetic, simulation-only incident recovery. No external write authority.")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
    service = service or RecoveryService()
    web = Path(__file__).parent / "web"

    @app.middleware("http")
    async def security_headers(request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Cache-Control"] = "no-store"
        # Swagger UI uses its own external assets; apply CSP only to app interface.
        if request.url.path == "/assets/architecture.html":
            # Self-contained, read-only Archify diagram: inline code only, no network access.
            response.headers["Content-Security-Policy"] = ARCHITECTURE_CSP
        elif request.url.path not in ("/docs", "/redoc"):
            response.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"
        return response

    @app.get("/api/health")
    def health():
        return {"status": "ok", "mode": "synthetic-simulation-only", "external_actions": False}

    @app.get("/api/incidents")
    def incidents():
        return [incident_public(i) for i in INCIDENTS]

    @app.post("/api/evaluations")
    def start(body: EvaluateRequest):
        if body.incident_id not in CATALOG:
            raise HTTPException(404, "unknown synthetic incident")
        try:
            return service.start(body.incident_id)
        except Conflict as exc:
            raise HTTPException(409, str(exc)) from None

    @app.post("/api/evaluations/{run_id}/approve")
    def approve(run_id: str, body: ApproveRequest):
        try:
            return service.approve(run_id, body.plan_id, body.confirm)
        except Conflict as exc:
            raise HTTPException(409, str(exc)) from None

    @app.post("/api/evaluations/{run_id}/execute")
    def execute(run_id: str, body: ExecuteRequest):
        try:
            return service.execute(run_id, body.plan_id, body.token)
        except Conflict as exc:
            raise HTTPException(409, str(exc)) from None

    @app.get("/api/metrics", response_class=PlainTextResponse)
    def metrics():
        return service.metrics()

    @app.get("/", include_in_schema=False)
    def home():
        return FileResponse(web / "index.html")

    app.mount("/assets", StaticFiles(directory=web), name="dashboard")
    return app


app = create_app()
