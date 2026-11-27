"""FastAPI application entrypoint with CORS and exception handling."""

from __future__ import annotations

import logging
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.api.routes import router as api_router
from database.db import DatabaseError, init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


def create_app() -> FastAPI:
    app = FastAPI(
        title="ClassroomAgent API",
        version="2.0.0",
        description="Backend API for ClassroomAgent AI course & assignment management",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.on_event("startup")
    def _on_startup() -> None:
        init_db()

    @app.exception_handler(DatabaseError)
    async def _db_exception_handler(_request: Request, exc: DatabaseError):
        return JSONResponse(status_code=500, content={"detail": str(exc)})

    app.include_router(api_router)
    return app


app = create_app()
