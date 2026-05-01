"""
JsonProcessRepository 

Wraps all I/O in typed domain exceptions so callers never see
raw OSError, JSONDecodeError, or KeyError from storage failures.
"""

import asyncio
import json
import os
from typing import Optional
import aiofiles
from core.exceptions import StorageReadError, StorageWriteError
from core.interfaces import ProcessRepository
from core.models import AnalysisProcess, AnalysisProgress, AnalysisResults, ProcessStatus

STORAGE_DIR = "storage"


class JsonProcessRepository(ProcessRepository):

    def __init__(self, storage_dir: str = STORAGE_DIR) -> None:
        self._storage_dir = storage_dir
        self._write_locks: dict[str, asyncio.Lock] = {}
        os.makedirs(self._storage_dir, exist_ok=True)

    # ── ProcessRepository interface ───────────────────────────────────────────

    async def save(self, process: AnalysisProcess) -> None:
        path = self._path_for(process.process_id)
        lock = self._get_lock(process.process_id)

        try:
            async with lock:
                async with aiofiles.open(path, "w", encoding="utf-8") as f:
                    payload = json.dumps(self._serialize(process), indent=2, ensure_ascii=False)
                    await f.write(payload)
        except OSError as error:
            raise StorageWriteError(process.process_id, str(error)) from error

    async def get(self, process_id: str) -> Optional[AnalysisProcess]:
        path = self._path_for(process_id)

        if not os.path.exists(path):
            return None

        try:
            async with aiofiles.open(path, "r", encoding="utf-8") as f:
                content = await f.read()
            data = json.loads(content)
            return self._deserialize(data)
        except json.JSONDecodeError as error:
            raise StorageReadError(process_id, f"invalid JSON — {error}") from error
        except KeyError as error:
            raise StorageReadError(process_id, f"missing field {error}") from error
        except OSError as error:
            raise StorageReadError(process_id, str(error)) from error

    async def list_all(self, status_filter: Optional[ProcessStatus] = None) -> list[AnalysisProcess]:
        filenames = [f for f in os.listdir(self._storage_dir) if f.endswith(".json")]

        results = await asyncio.gather(
            *[self._safe_get(filename[:-5]) for filename in filenames],
            return_exceptions=False,
        )

        valid = [p for p in results if p is not None]

        if status_filter is not None:
            valid = [p for p in valid if p.status == status_filter]

        return sorted(valid, key=lambda p: p.created_at, reverse=True)

    # ── Helpers ───────────────────────────────────────────────────────────────

    async def _safe_get(self, process_id: str) -> Optional[AnalysisProcess]:
        """
        Load a process, returning None if the file is corrupt or unreadable.

        """
        try:
            return await self.get(process_id)
        except StorageReadError:
            return None

    def _path_for(self, process_id: str) -> str:
        return os.path.join(self._storage_dir, f"{process_id}.json")

    def _get_lock(self, process_id: str) -> asyncio.Lock:
        if process_id not in self._write_locks:
            self._write_locks[process_id] = asyncio.Lock()
        return self._write_locks[process_id]

    # ── Serialization ─────────────────────────────────────────────────────────

    def _serialize(self, process: AnalysisProcess) -> dict:
        return {
            "process_id":           process.process_id,
            "status":               process.status.value,
            "file_paths":           process.file_paths,
            "top_n":                process.top_n,
            "created_at":           process.created_at,
            "started_at":           process.started_at,
            "finished_at":          process.finished_at,
            "estimated_completion": process.estimated_completion,
            "error":                process.error,
            "progress": {
                "total_files":     process.progress.total_files,
                "processed_files": process.progress.processed_files,
            },
            "results": {
                "total_words":         process.results.total_words,
                "total_lines":         process.results.total_lines,
                "most_frequent_words": process.results.most_frequent_words,
                "files_processed":     process.results.files_processed,
                "files_failed":        process.results.files_failed,
            },
        }

    def _deserialize(self, data: dict) -> AnalysisProcess:
        return AnalysisProcess(
            process_id=data["process_id"],
            status=ProcessStatus(data["status"]),
            file_paths=data["file_paths"],
            top_n=data["top_n"],
            created_at=data["created_at"],
            started_at=data["started_at"],
            finished_at=data["finished_at"],
            estimated_completion=data["estimated_completion"],
            error=data["error"],
            progress=AnalysisProgress(
                total_files=data["progress"]["total_files"],
                processed_files=data["progress"]["processed_files"],
            ),
            results=AnalysisResults(
                total_words=data["results"]["total_words"],
                total_lines=data["results"]["total_lines"],
                most_frequent_words=data["results"]["most_frequent_words"],
                files_processed=data["results"]["files_processed"],
                files_failed=data["results"]["files_failed"],
            ),
        )