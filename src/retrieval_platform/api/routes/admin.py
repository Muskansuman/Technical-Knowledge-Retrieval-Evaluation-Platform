from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request

from ...evaluation import dataset, runner
from ...observability.metrics import REGISTRY
from ..schemas.models import EvaluateRequest, IngestRequest, JobAccepted
from ..security import require_admin

router = APIRouter(prefix="/v1", tags=["index management"], dependencies=[Depends(require_admin)])


def _run_ingest(platform, job_id: str, body: IngestRequest) -> None:
    store = platform.index.store
    store.update_job(job_id, "running")
    try:
        rep = platform.pipeline.run(full_rebuild=body.full_rebuild, document_ids=body.document_ids, job_id=job_id)
        for r in rep.results:
            REGISTRY.inc("tkr_ingest_documents_total", (("outcome", r["outcome"]),))
        store.update_job(job_id, rep.status, rep.to_dict())
    except Exception as e:  # pragma: no cover - defensive
        REGISTRY.inc("tkr_ingest_jobs_failed_total")
        store.update_job(job_id, "failed", {"error": str(e)})


@router.post("/ingest", response_model=JobAccepted, status_code=202)
def submit_ingest(body: IngestRequest, request: Request, background: BackgroundTasks):
    p = request.app.state.platform
    job_id = p.index.store.create_job("ingest", body.model_dump())
    background.add_task(_run_ingest, p, job_id, body)
    return {"job_id": job_id, "status": "queued"}


@router.get("/ingest/{job_id}")
def ingest_status(job_id: str, request: Request):
    job = request.app.state.platform.index.store.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="job not found")
    return job


@router.post("/documents/{document_id}/reindex")
def reindex(document_id: str, request: Request):
    p = request.app.state.platform
    rep = p.pipeline.run(document_ids=[document_id])
    res = next((r for r in rep.results if r["document_id"] == document_id), None)
    if res is None or (res["outcome"] == "rejected" and "not an approved source" in res.get("errors", [""])[0]):
        raise HTTPException(status_code=404, detail="document is not an approved source")
    return {"result": res, "health": rep.health}


@router.delete("/documents/{document_id}")
def delete_document(document_id: str, request: Request):
    out = request.app.state.platform.index.delete_document(document_id)
    if out["outcome"] == "not_found":
        raise HTTPException(status_code=404, detail="document not indexed")
    return out


@router.post("/evaluate")
def evaluate(body: EvaluateRequest, request: Request):
    p = request.app.state.platform
    ecfg = p.settings.evaluation()
    queries, version = dataset.load(p.settings.data_dir / ecfg["golden_set"])
    cfg = next(c for c in runner.EXPERIMENTS if c.name == body.config)
    res = runner.run(p.service, queries, cfg, depth=ecfg["retrieval_depth"], splits=(body.split,))
    return {"dataset_version": version, "config": res["config"], "chunker": p.index.chunker.name,
            "metrics": res["by_split"][body.split], "latency_ms": res["latency_ms"], "slices": res["slices"]}
