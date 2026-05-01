"""
Abstract interfaces


"""

from abc import ABC, abstractmethod
from typing import Optional
from core.models import AnalysisProcess, FileAnalysis, ProcessStatus


class TextAnalyzer(ABC):
    """Contract for analyzing a single text file."""

    @abstractmethod
    async def analyze(self, file_path: str) -> FileAnalysis:
        """
        Async: read and analyze a text file without blocking the event loop.

        Raises:
            FileNotFoundError: if the file does not exist.
            IOError: if the file cannot be read.
        """


class FileDiscovery(ABC):
    """Contract for finding files to analyze."""

    @abstractmethod
    def find_files(self, folder_path: str) -> list[str]:
        """
        Synchronous: directory listing is fast and does not need to be async.

        Raises:
            ValueError: if the path does not exist or is not a directory.
        """


class ProcessRepository(ABC):
    """Contract for storing and retrieving analysis processes."""

    @abstractmethod
    async def save(self, process: AnalysisProcess) -> None:
        """Async: persist or update a process without blocking the event loop."""

    @abstractmethod
    async def get(self, process_id: str) -> Optional[AnalysisProcess]:
        """Async: return process by ID, or None if not found."""

    @abstractmethod
    async def list_all(self, status_filter: Optional[ProcessStatus] = None) -> list[AnalysisProcess]:
        """Async: return all processes, optionally filtered by status."""