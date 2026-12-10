from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from ...retrieval.filters import InvalidFilterError
from ...retrieval.service import QueryValidationError
from ..schemas.models import RetrieveRequest, RetrieveResponse
from ..security import caller_groups

router = APIRouter(prefix="/v1", tags=["retrieval"])


@router.post("/retrieve", response_model=RetrieveResponse)
def retrieve(body: RetrieveRequest, request: Request, groups: list[str] = Depends(caller_groups)):
    p = request.app.state.platform
    if p.index.encoder is None:
        raise HTTPException(status_code=503, detail="index not built yet: run ingestion")
    try:
        return p.service.retrieve(body.query, top_k=body.top_k, filters=body.filters, method=body.method,
                                  use_query_rewriting=body.use_query_rewriting,
                                  use_reranking=body.use_reranking, caller_groups=groups)
    except (QueryValidationError, InvalidFilterError) as e:
        raise HTTPException(status_code=422, detail=str(e))
