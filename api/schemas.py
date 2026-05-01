"""
API schemas

Input validation lives here via Field constraints and validators.
Response schemas define the exact shape of every API response,
including the standard error envelope used across all endpoints.
"""

import re
from typing import Optional
from pydantic import BaseModel, Field, field_validator
from config.settings import DEFAULT_TOP_N
from core.models import AnalysisProcess, ProcessStatus

_UUID_PATTERN = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
)


# ── Requests ──────────────────────────────────────────────────────────────────

class StartProcessRequest(BaseModel):
    folder_path: str = Field(
        ...,
        min_length=1,
        max_length=512,
        description="Path to a folder containing .txt files",
    )
    top_n: int = Field(
        DEFAULT_TOP_N,
        ge=1,
        le=100,
        description="Number of most frequent words to return (1–100)",
    )

    @field_validator("folder_path")
    @classmethod
    def reject_path_traversal(cls, value: str) -> str:
        """Block paths containing traversal sequences."""
        stripped = value.strip()
        if not stripped:
            raise ValueError("folder_path cannot be blank")
        if ".." in stripped.split("/") or ".." in stripped.split("\\"):
            raise ValueError("folder_path must not contain path traversal sequences (..)")
        return stripped


# ── Standard error envelope ───────────────────────────────────────────────────

class ErrorResponse(BaseModel):
    """Uniform error shape returned by all endpoints on failure."""
    error: str
    detail: Optional[str] = None


# ── Responses ─────────────────────────────────────────────────────────────────

class StartProcessResponse(BaseModel):
    process_id: str
    status: ProcessStatus
    message: str


class StopProcessResponse(BaseModel):
    process_id: str
    status: str
    message: str


class ProcessStatusResponse(BaseModel):
    process_id: str
    status: ProcessStatus
    created_at: Optional[str] = None
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    duration_sec: Optional[float] = None
    error: Optional[str] = None


class ProcessSummary(BaseModel):
    process_id: str
    status: ProcessStatus
    file_paths: list[str]
    created_at: Optional[str] = None
    started_at: Optional[str] = None
    finished_at: Optional[str] = None


class ProcessListResponse(BaseModel):
    total: int
    processes: list[ProcessSummary]


class ProgressResponse(BaseModel):
    total_files: int
    processed_files: int
    percentage: float


class ResultsDataResponse(BaseModel):
    total_words: int
    total_lines: int
    most_frequent_words: list[str]
    files_processed: list[str]
    files_failed: list[dict]


class ProcessResultsResponse(BaseModel):
    process_id: str
    status: ProcessStatus
    progress: ProgressResponse
    started_at: Optional[str] = None
    estimated_completion: Optional[str] = None
    results: ResultsDataResponse


# ── Assemblers (domain → schema) ──────────────────────────────────────────────

def to_status_response(process: AnalysisProcess) -> ProcessStatusResponse:
    return ProcessStatusResponse(
        process_id=process.process_id,
        status=process.status,
        created_at=process.created_at,
        started_at=process.started_at,
        finished_at=process.finished_at,
        duration_sec=None,
        error=process.error,
    )


def to_summary(process: AnalysisProcess) -> ProcessSummary:
    return ProcessSummary(
        process_id=process.process_id,
        status=process.status,
        file_paths=process.file_paths,
        created_at=process.created_at,
        started_at=process.started_at,
        finished_at=process.finished_at,
    )


def to_results_response(process: AnalysisProcess) -> ProcessResultsResponse:
    return ProcessResultsResponse(
        process_id=process.process_id,
        status=process.status,
        progress=ProgressResponse(**process.progress.to_dict()),
        started_at=process.started_at,
        estimated_completion=process.estimated_completion,
        results=ResultsDataResponse(**process.results.to_dict()),
    )