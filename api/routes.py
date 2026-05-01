"""
API route handlers

FastAPI runs async handlers directly on the event loop,
so every `await service.*()` call yields control while waiting
for disk I/O, without spawning threads.
"""

from typing import Optional

from fastapi import APIRouter, HTTPException

from api.schemas import (
    ProcessListResponse,
    ProcessResultsResponse,
    ProcessStatusResponse,
    StartProcessRequest,
    StartProcessResponse,
    StopProcessResponse,
    to_results_response,
    to_status_response,
    to_summary,
)
from core.analysis_service import AnalysisService
from core.models import ProcessStatus

router = APIRouter(prefix="/process", tags=["Process Control"])


def build_router(service: AnalysisService) -> APIRouter:

    @router.post("/start", response_model=StartProcessResponse, summary="Start a new analysis process")
    async def start_process(body: StartProcessRequest) -> StartProcessResponse:
        """
        Schedules a background analysis task for all .txt files in the folder.
        Returns the process_id immediately without blocking.
        """
        try:
            process = await service.start(folder_path=body.folder_path, top_n=body.top_n)
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error))

        return StartProcessResponse(
            process_id=process.process_id,
            status=process.status,
            message="Process started successfully",
        )

    @router.post("/stop/{process_id}", response_model=StopProcessResponse, summary="Stop a running process")
    async def stop_process(process_id: str) -> StopProcessResponse:
        """
        Sets the asyncio.Event stop signal for a running process.
        The process halts before the next file begins.
        """
        process = await service.request_stop(process_id)

        if process is None:
            raise HTTPException(status_code=404, detail=f"Process '{process_id}' not found")

        if process.status.is_terminal:
            return StopProcessResponse(
                process_id=process_id,
                status=process.status,
                message=f"Process already in terminal state: {process.status}",
            )

        return StopProcessResponse(
            process_id=process_id,
            status="stop_requested",
            message="Stop signal sent. Process will halt before the next file.",
        )

    @router.get("/status/{process_id}", response_model=ProcessStatusResponse, summary="Get process status")
    async def get_status(process_id: str) -> ProcessStatusResponse:
        """Returns the current status and timestamps for a specific process."""
        process = await service.get(process_id)

        if process is None:
            raise HTTPException(status_code=404, detail=f"Process '{process_id}' not found")

        return to_status_response(process)

    @router.get("/list", response_model=ProcessListResponse, summary="List all processes")
    async def list_processes(status: Optional[ProcessStatus] = None) -> ProcessListResponse:
        """
        Returns all registered processes.
        Optionally filter by status: ?status=running|done|failed|stopped|pending
        """
        processes = await service.list_all(status_filter=status)

        return ProcessListResponse(
            total=len(processes),
            processes=[to_summary(p) for p in processes],
        )

    @router.get("/results/{process_id}", response_model=ProcessResultsResponse, summary="Get analysis results")
    async def get_results(process_id: str) -> ProcessResultsResponse:
        """
        Returns full analysis results.
        If the process is still running, returns partial results accumulated so far.
        """
        process = await service.get(process_id)

        if process is None:
            raise HTTPException(status_code=404, detail=f"Process '{process_id}' not found")

        if process.status == ProcessStatus.FAILED:
            raise HTTPException(
                status_code=500,
                detail={"message": "Process failed", "error": process.error},
            )

        return to_results_response(process)

    return router