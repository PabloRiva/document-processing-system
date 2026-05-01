"""
AnalysisService — async core use case with typed exception handling.
"""

from __future__ import annotations

import asyncio
from collections import Counter
from datetime import datetime, timezone
from typing import Optional

from core.exceptions import (
    FolderNotFoundError,
    InvalidFolderError,
    NoFilesFoundError,
    ProcessNotFoundError,
)
from core.interfaces import FileDiscovery, ProcessRepository, TextAnalyzer
from core.models import AnalysisProcess, ProcessStatus


class AnalysisService:

    def __init__(
        self,
        analyzer: TextAnalyzer,
        file_discovery: FileDiscovery,
        repository: ProcessRepository,
    ) -> None:
        self._analyzer = analyzer
        self._file_discovery = file_discovery
        self._repository = repository
        self._stop_events: dict[str, asyncio.Event] = {}

    # ── Public API ────────────────────────────────────────────────────────────

    async def start(self, folder_path: str, top_n: int) -> AnalysisProcess:
        """
        Raises:
            FolderNotFoundError: path does not exist.
            InvalidFolderError: path exists but is not a directory.
            NoFilesFoundError: folder contains no .txt files.
        """
        file_paths = self._file_discovery.find_files(folder_path)

        if not file_paths:
            raise NoFilesFoundError(folder_path)

        process = AnalysisProcess.create(file_paths=file_paths, top_n=top_n)
        stop_event = asyncio.Event()
        self._stop_events[process.process_id] = stop_event

        await self._repository.save(process)

        asyncio.create_task(
            self._execute(process, stop_event),
            name=f"analysis-{process.process_id[:8]}",
        )

        return process

    async def request_stop(self, process_id: str) -> AnalysisProcess:
        """
        Raises:
            ProcessNotFoundError: process_id does not exist.
        """
        process = await self._repository.get(process_id)

        if process is None:
            raise ProcessNotFoundError(process_id)

        if not process.status.is_terminal:
            event = self._stop_events.get(process_id)
            if event:
                event.set()

        return process

    async def get(self, process_id: str) -> AnalysisProcess:
        """
        Raises:
            ProcessNotFoundError: process_id does not exist.
        """
        process = await self._repository.get(process_id)

        if process is None:
            raise ProcessNotFoundError(process_id)

        return process

    async def list_all(self, status_filter: Optional[ProcessStatus] = None) -> list[AnalysisProcess]:
        return await self._repository.list_all(status_filter=status_filter)

    # ── Internal execution ────────────────────────────────────────────────────

    async def _execute(self, process: AnalysisProcess, stop_event: asyncio.Event) -> None:
        process.start()
        await self._repository.save(process)

        accumulated_frequencies: Counter = Counter()

        try:
            for index, file_path in enumerate(process.file_paths):
                if stop_event.is_set():
                    process.stop()
                    await self._repository.save(process)
                    return

                await self._process_single_file(process, file_path, accumulated_frequencies)
                self._update_progress(process, index, accumulated_frequencies)
                await self._repository.save(process)
                await asyncio.sleep(0)

            process.finish()

        except Exception as error:
            process.fail(reason=str(error))

        finally:
            await self._repository.save(process)
            self._stop_events.pop(process.process_id, None)

    async def _process_single_file(
        self,
        process: AnalysisProcess,
        file_path: str,
        accumulated_frequencies: Counter,
    ) -> None:
        try:
            file_analysis = await self._analyzer.analyze(file_path)
            process.results.total_lines += file_analysis.line_count
            process.results.total_words += file_analysis.total_words
            process.results.files_processed.append(file_path)
            accumulated_frequencies.update(file_analysis.word_frequencies)
        except FileNotFoundError:
            process.results.files_failed.append({"file": file_path, "error": "File not found"})
        except PermissionError:
            process.results.files_failed.append({"file": file_path, "error": "Permission denied"})
        except UnicodeDecodeError as error:
            process.results.files_failed.append({"file": file_path, "error": f"Encoding error: {error.reason}"})
        except Exception as error:
            process.results.files_failed.append({"file": file_path, "error": str(error)})

    def _update_progress(
        self,
        process: AnalysisProcess,
        current_index: int,
        accumulated_frequencies: Counter,
    ) -> None:
        processed_count = current_index + 1
        process.progress.processed_files = processed_count
        process.estimated_completion = _estimate_completion(
            started_at_iso=process.started_at,
            processed=processed_count,
            total=process.progress.total_files,
        )
        process.results.most_frequent_words = [
            word for word, _ in accumulated_frequencies.most_common(process.top_n)
        ]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _estimate_completion(started_at_iso: str, processed: int, total: int) -> Optional[str]:
    if processed == 0 or processed >= total:
        return None
    started_at = datetime.fromisoformat(started_at_iso.replace("Z", "+00:00"))
    elapsed_seconds = (datetime.now(timezone.utc) - started_at).total_seconds()
    seconds_per_file = elapsed_seconds / processed
    remaining_seconds = seconds_per_file * (total - processed)
    estimated_timestamp = datetime.now(timezone.utc).timestamp() + remaining_seconds
    return datetime.fromtimestamp(estimated_timestamp, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")