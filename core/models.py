"""
Domain models

These are the core entities of the application.
"""

from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional


# ── Value objects ──────────────────────────────────────────────────────────────

class ProcessStatus(str, Enum):
    PENDING  = "pending"
    RUNNING  = "running"
    COMPLETED = "completed"
    FAILED   = "failed"
    STOPPED  = "stopped"

    @property
    def is_terminal(self) -> bool:
        """Returns True if the process cannot transition to another state."""
        return self in (
            ProcessStatus.COMPLETED,
            ProcessStatus.FAILED,
            ProcessStatus.STOPPED,
        )


@dataclass
class AnalysisProgress:
    total_files: int = 0
    processed_files: int = 0

    @property
    def percentage(self) -> float:
        if self.total_files == 0:
            return 0.0
        return round((self.processed_files / self.total_files) * 100, 1)

    def to_dict(self) -> dict:
        return {
            "total_files":     self.total_files,
            "processed_files": self.processed_files,
            "percentage":      self.percentage,
        }


@dataclass
class AnalysisResults:
    total_words: int = 0
    total_lines: int = 0
    most_frequent_words: list[str] = field(default_factory=list)
    files_processed: list[str] = field(default_factory=list)
    files_failed: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "total_words":         self.total_words,
            "total_lines":         self.total_lines,
            "most_frequent_words": self.most_frequent_words,
            "files_processed":     self.files_processed,
            "files_failed":        self.files_failed,
        }


@dataclass
class FileAnalysis:
    """Output of analyzing a single file."""
    line_count: int
    total_words: int
    filtered_words: int
    word_frequencies: dict[str, int]


@dataclass
class AnalysisProcess:
    """
    Aggregate root representing a single analysis job.

    Owns its own state transitions — callers cannot set status directly,
    they call methods like start(), finish(), fail(), stop().
    """
    process_id: str
    file_paths: list[str]
    top_n: int
    created_at: str
    status: ProcessStatus = ProcessStatus.PENDING
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    estimated_completion: Optional[str] = None
    error: Optional[str] = None
    progress: AnalysisProgress = field(default_factory=AnalysisProgress)
    results: AnalysisResults = field(default_factory=AnalysisResults)

    # ── Factory ───────────────────────────────────────────────────────────────

    @classmethod
    def create(cls, file_paths: list[str], top_n: int) -> "AnalysisProcess":
        return cls(
            process_id=str(uuid.uuid4()),
            file_paths=file_paths,
            top_n=top_n,
            created_at=_utc_now(),
        )

    # ── State transitions ─────────────────────────────────────────────────────

    def start(self) -> None:
        self.status = ProcessStatus.RUNNING
        self.started_at = _utc_now()
        self.progress.total_files = len(self.file_paths)

    def finish(self) -> None:
        self.status = ProcessStatus.COMPLETED
        self.finished_at = _utc_now()
        self.estimated_completion = None
        self.progress.processed_files = self.progress.total_files

    def fail(self, reason: str) -> None:
        self.status = ProcessStatus.FAILED
        self.error = reason
        self.finished_at = _utc_now()

    def stop(self) -> None:
        self.status = ProcessStatus.STOPPED
        self.finished_at = _utc_now()


# ── Helpers ───────────────────────────────────────────────────────────────────

def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")