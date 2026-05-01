"""
Application entry point — composition root.

This is where implementations are instantiated
and wired together. 

"""

from fastapi import FastAPI
from api.routes import build_router
from core.analysis_service import AnalysisService
from infrastructure.file_discovery import TxtFileDiscovery
from infrastructure.json_process_repository import JsonProcessRepository
from infrastructure.text_analyzer import TextAnalyzer


def create_app() -> FastAPI:
    app = FastAPI(
        title="Process Control API",
        description="Text analyzer",
    )

    # ── Wire dependencies ─────────────────────────────────────────────────────
    service = AnalysisService(
        analyzer=TextAnalyzer(),
        file_discovery=TxtFileDiscovery(),
        repository=JsonProcessRepository(),
    )

    # ── Register routes ───────────────────────────────────────────────────────
    app.include_router(build_router(service))

    return app


app = create_app()


# Run with: uvicorn main:app --reload