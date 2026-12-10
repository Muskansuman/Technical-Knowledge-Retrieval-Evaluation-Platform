"""FastAPI application. Run: uvicorn retrieval_platform.api.main:app

On startup the service opens the existing index (TKR_INDEX_DIR). If no index
exists yet and TKR_AUTO_INGEST=true, it ingests the approved sample corpus.
"""
from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI

from ..bootstrap import Platform, build_platform
from .routes import admin, ops, retrieval


def create_app(platform: Platform | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if getattr(app.state, "platform", None) is None:
            app.state.platform = build_platform()
        p = app.state.platform
        if p.index.encoder is None and os.environ.get("TKR_AUTO_INGEST", "false").lower() == "true":
            p.pipeline.run(full_rebuild=True)
        yield

    app = FastAPI(title="Technical Knowledge Retrieval & Evaluation Platform", version="0.1.0", lifespan=lifespan)
    app.state.platform = platform
    app.include_router(ops.router)
    app.include_router(retrieval.router)
    app.include_router(admin.router)
    return app


app = create_app()
