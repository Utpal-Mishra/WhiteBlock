"""Private loopback browser entrypoint for the local MCP assistant."""
import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware
from api.knowledge import ingest
from api.mcp_assistant import run_assistant

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "api" / "assistant_assets"
CONFIG = ROOT / "config"
app = FastAPI(title="WHITEBLOCK local assistant", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
lock = asyncio.Lock()

class Ask(BaseModel):
    query: str = Field(min_length=1, max_length=500)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    duration: int = Field(strict=True, gt=0, le=10080)
    region: Literal["dublin", "cork", "wicklow", "kildare", "ireland"] | None = None
    arrival: datetime | None = None
    customer: bool = False

@app.middleware("http")
async def secure(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response

@app.get("/")
async def home():
    return FileResponse(ASSETS / "index.html")

@app.get("/assistant.css")
async def css():
    return FileResponse(ASSETS / "assistant.css", media_type="text/css")

@app.get("/assistant.js")
async def js():
    return FileResponse(ASSETS / "assistant.js", media_type="text/javascript")

@app.post("/ask")
async def ask(body: Ask, request: Request):
    # Reject web-page cross-origin requests and suppress database/model exception details.
    if request.headers.get("origin") != f"{request.url.scheme}://{request.headers.get('host')}":
        raise HTTPException(403, "Same-origin browser request required")
    if body.arrival and body.arrival.tzinfo is None:
        raise HTTPException(422, "Arrival must include UTC offset")
    if lock.locked():
        raise HTTPException(429, "Another local search is running")
    async with lock:
        try:
            docs = ingest(json.loads((CONFIG / "parking_knowledge.json").read_text()))
            rules = json.loads((CONFIG / "reviewed_session_rules.json").read_text())
            return await run_assistant(body.query, body.duration, body.latitude, body.longitude,
                 docs, body.customer, region=body.region, arrival=body.arrival, profiles=rules)
        except Exception:
            raise HTTPException(503, "Local parking intelligence unavailable. Check local database configuration.") from None

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8081, access_log=False)
