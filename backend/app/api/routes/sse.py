"""Status and SSE endpoints for Magic Learning."""

import asyncio
import json
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional

from app.models.jobs import JobManager

router = APIRouter()
job_manager = JobManager()


class StatusResponse(BaseModel):
    job_id: str
    status: str
    progress: int
    current_step: str
    current_tranche: int
    total_tranches: int
    eta_seconds: Optional[int]
    doc_id: Optional[str]
    error_message: Optional[str]


@router.get("/status/{job_id}", response_model=StatusResponse)
async def get_status(job_id: str):
    """Get job status"""
    job = job_manager.get_job(job_id)
    if not job:
        return StatusResponse(
            job_id=job_id,
            status="NOT_FOUND",
            progress=0,
            current_step="Job not found",
            current_tranche=0,
            total_tranches=0,
            eta_seconds=None,
            doc_id=None,
            error_message="Job not found"
        )

    return StatusResponse(
        job_id=job.job_id,
        status=job.status,
        progress=job.progress,
        current_step=job.current_step,
        current_tranche=job.current_tranche,
        total_tranches=job.total_tranches,
        eta_seconds=job.eta_seconds,
        doc_id=job.doc_id,
        error_message=job.error_message
    )


async def log_generator(job_id: str):
    """Generate SSE events for live logs"""
    # Wait for job to be registered (max 10 seconds)
    max_wait_attempts = 5
    wait_attempt = 0
    job = None

    while wait_attempt < max_wait_attempts:
        job = job_manager.get_job(job_id)
        if job:
            break
        wait_attempt += 1
        await asyncio.sleep(2)

    # If job still not found after waiting, send error
    if not job:
        yield f"data: {json.dumps({'error': 'Job not found after waiting', 'status': 'FAILED'})}\n\n"
        return

    # Stream job status updates
    while True:
        job = job_manager.get_job(job_id)
        if not job:
            yield f"data: {json.dumps({'error': 'Job disappeared', 'status': 'FAILED'})}\n\n"
            break

        # Send current status
        data = {
            "status": job.status,
            "progress": job.progress,
            "current_step": job.current_step,
            "current_tranche": job.current_tranche,
            "total_tranches": job.total_tranches,
            "doc_id": job.doc_id,  # Include doc_id for completion
            "error_message": job.error_message  # Include error_message for failures
        }
        yield f"data: {json.dumps(data)}\n\n"

        # Stop if job is done or failed
        if job.status in ["DONE", "FAILED"]:
            break

        await asyncio.sleep(2)


@router.get("/logs/{job_id}")
async def stream_logs(job_id: str):
    """Stream live logs via SSE"""
    return StreamingResponse(
        log_generator(job_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
