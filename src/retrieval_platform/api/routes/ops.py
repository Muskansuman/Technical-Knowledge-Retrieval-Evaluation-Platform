from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, PlainTextResponse

from ...observability.health import freshness, readiness
from ...observability.metrics import REGISTRY

router = APIRouter(tags=["operations"])


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/ready")
def ready(request: Request):
    r = readiness(request.app.state.platform.index)
    return JSONResponse(r, status_code=200 if r["ready"] else 503)


@router.get("/v1/index/stats")
def index_stats(request: Request):
    p = request.app.state.platform
    h = p.index.health()
    for k in ("active_documents", "active_chunks", "orphan_vectors", "failed_jobs"):
        REGISTRY.set(f"tkr_index_{k}", h[k])
    return {"index": h, "freshness": freshness(p.index, p.connector)}


@router.get("/metrics", response_class=PlainTextResponse)
def metrics():
    return REGISTRY.exposition()
