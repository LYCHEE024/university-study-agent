"""Generation endpoint for Magic Learning."""

import os
import sys
import uuid
import asyncio
import subprocess
import signal
from pathlib import Path
from fastapi import APIRouter, BackgroundTasks, HTTPException, Depends, status
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session

from app.models.jobs import JobManager, JobStatus
from app.db.base import get_db
from app.db.models import UploadedFile
from app.models.user import User
from app.auth.dependencies import get_current_user

router = APIRouter()
job_manager = JobManager()

# Resolve backend root directory from this file's location, not from cwd
BACKEND_DIR = str(Path(__file__).resolve().parents[3])


class GenerateRequest(BaseModel):
    upload_id: str
    week_number: int
    subject: Optional[str] = None
    language: Optional[str] = "zh-bilingual"


class GenerateResponse(BaseModel):
    job_id: str
    status: str
    message: str
    pages_generated: Optional[int] = None
    total_pages: Optional[int] = None
    pages_remaining: Optional[int] = None
    new_balance: Optional[int] = None


def cancel_active_jobs(user_id: str = None):
    """
    Cancel active generation jobs for a specific user (or all if user_id is None).
    This kills their subprocesses and marks them as FAILED.
    """
    jobs = job_manager._load_jobs()
    cancelled_count = 0

    for job_id, job_data in jobs.items():
        if job_data.get('status') == JobStatus.PROCESSING:
            # Only cancel jobs belonging to this user
            if user_id and job_data.get('user_id') and job_data.get('user_id') != user_id:
                continue
            process_pid = job_data.get('process_pid')

            if process_pid:
                try:
                    # Kill the subprocess
                    os.kill(process_pid, signal.SIGTERM)
                    print(f"[Generation] Killed subprocess PID {process_pid} for job {job_id}")
                    cancelled_count += 1
                except ProcessLookupError:
                    # Process already dead
                    print(f"[Generation] Process {process_pid} already terminated")
                except Exception as e:
                    print(f"[Generation] Error killing process {process_pid}: {e}")

            # Update job status to FAILED
            job_manager.update_job(
                job_id,
                status=JobStatus.FAILED,
                error_message="Cancelled: New generation started"
            )

    if cancelled_count > 0:
        print(f"[Generation] Cancelled {cancelled_count} active job(s)")

    return cancelled_count


def run_generation(job_id: str, upload_id: str, week_number: int, subject: Optional[str], language: str = "zh-bilingual", max_pages: Optional[int] = None, pages_deducted: int = 0):
    """
    Run the generation script as a subprocess.
    This runs in the background and updates job status.
    """
    try:
        # Update job status to PROCESSING
        job_manager.update_job(job_id, status=JobStatus.PROCESSING, current_step="Starting generation...")

        # Build command to run generation script
        venv_python = sys.executable
        print(f"[DEBUG] venv_python = {venv_python}")

        # Choose script and file prefix based on language
        if language == "en":
            func_import = "from generate_english_version import generate_english_comprehensive"
            func_call = "generate_english_comprehensive"
            file_prefix = "english-comp"
        else:
            func_import = "from generate_bilingual_version import generate_bilingual_comprehensive"
            func_call = "generate_bilingual_comprehensive"
            file_prefix = "bilingual-comp"

        print(f"[DEBUG] language={language}, file_prefix={file_prefix}")

        # Create a temporary Python script that calls the generation function
        max_pages_arg = f",\n    max_pages={max_pages}" if max_pages else ""
        temp_script = f"""
import sys
sys.path.insert(0, {repr(BACKEND_DIR)})

{func_import}

{func_call}(
    upload_id="{upload_id}",
    subject={repr(subject)},
    week_number={week_number}{max_pages_arg}
)
"""

        temp_file = f"/tmp/temp_gen_{job_id}.py"
        with open(temp_file, 'w') as f:
            f.write(temp_script)

        # Run the generation
        print(f"[DEBUG] Running subprocess with command: {[venv_python, temp_file]}")

        # Redirect stdout/stderr to files to avoid pipe buffer deadlock
        log_file = f"/tmp/temp_gen_{job_id}.log"
        with open(log_file, 'w') as log_f:
            process = subprocess.Popen(
                [venv_python, temp_file],
                stdout=log_f,
                stderr=subprocess.STDOUT,  # Merge stderr into stdout
                text=True,
                cwd=BACKEND_DIR
            )

        # Store the process PID so we can kill it later if needed
        job_manager.update_job(job_id, process_pid=process.pid)
        print(f"[Generation] Started subprocess with PID: {process.pid}")

        # Poll the process and update progress periodically
        import time
        elapsed = 0
        MAX_GENERATION_TIME = 7200  # 2 hours max (heavy docs with self-correction can take 60+ min)
        while process.poll() is None:
            time.sleep(10)  # Check every 10 seconds
            elapsed += 10

            if elapsed >= MAX_GENERATION_TIME:
                # Kill the hung process
                try:
                    os.kill(process.pid, signal.SIGTERM)
                    print(f"[Generation] Killed subprocess (timeout after {elapsed}s)")
                except ProcessLookupError:
                    pass
                break

            # Parse actual tranche progress from log file
            current_tranche = 0
            total_tranches = 0
            current_step_text = f"Generating... ({elapsed}s elapsed)"
            pages_done = 0
            total_pages = 0
            if os.path.exists(log_file):
                try:
                    with open(log_file, 'r') as lf:
                        log_content = lf.read()
                    import re
                    # Parse "Completed Tranche X/Y: N pages generated" — actual log format
                    tranche_matches = re.findall(r'Completed Tranche (\d+)/(\d+): (\d+) pages generated', log_content)
                    if tranche_matches:
                        last = tranche_matches[-1]
                        current_tranche = int(last[0])
                        total_tranches = int(last[1])
                        pages_done = sum(int(m[2]) for m in tranche_matches)
                    # Parse total pages from content map
                    total_pages_match = re.search(r"'total_pages': (\d+)", log_content)
                    if total_pages_match:
                        total_pages = int(total_pages_match.group(1))
                    # Build step text
                    if current_tranche > 0:
                        current_step_text = f"Tranche {current_tranche}/{total_tranches} done, {pages_done} pages ({elapsed}s elapsed)"
                    elif 'Batch' in log_content:
                        batch_matches = re.findall(r'Batch (\d+): Processing pages', log_content)
                        if batch_matches:
                            current_step_text = f"Processing batch {batch_matches[-1]}... ({elapsed}s elapsed)"
                except Exception:
                    pass

            # Progress based on pages completed (accurate) — tranches vary too much in size
            if total_pages > 0 and pages_done > 0:
                estimated_progress = max(int((pages_done / total_pages) * 90), 5)
            elif total_tranches > 0:
                estimated_progress = max(int((current_tranche / total_tranches) * 90), 5)
            elif elapsed < 3600:
                estimated_progress = int((elapsed / 3600) * 90)
            else:
                estimated_progress = min(90 + int(((elapsed - 3600) / 1800) * 8), 98)

            job_manager.update_job(
                job_id,
                progress=estimated_progress,
                current_step=current_step_text,
                current_tranche=current_tranche,
                total_tranches=total_tranches
            )

        # Process completed, read output from log file
        process.wait()  # Ensure process has finished

        stdout = ""
        if os.path.exists(log_file):
            with open(log_file, 'r') as f:
                stdout = f.read()

        # Log subprocess output for debugging
        if stdout:
            print(f"[Generation output - first 500 chars]: {stdout[:500]}")
            print(f"[Generation output - last 1000 chars]: {stdout[-1000:]}")

        # Clean up temp files
        # TEMPORARILY DISABLED FOR DEBUGGING
        # if os.path.exists(temp_file):
        #     os.remove(temp_file)

        print(f"[Generation] Process completed with return code: {process.returncode}")

        if process.returncode == 0:
            # Success - extract doc_id from generation output
            # Look for the success message: "💾 Saving JSON: data/comprehensive_learning/bilingual-comp-XXX.json"
            doc_id = None

            if stdout and "Saving JSON:" in stdout:
                for line in stdout.split('\n'):
                    if 'Saving JSON:' in line:
                        # Extract: "💾 Saving JSON: data/comprehensive_learning/bilingual-comp-test-lec.json"
                        json_path = line.split('Saving JSON:')[-1].strip()
                        doc_id = os.path.basename(json_path).replace('.json', '')
                        print(f"[Generation] ✅ Extracted doc_id: {doc_id}")
                        break

            if doc_id:
                job_manager.update_job(
                    job_id,
                    status=JobStatus.DONE,
                    doc_id=doc_id,
                    progress=100,
                    current_step="Completed!"
                )
            else:
                # Try alternative extraction: look for the output file directly
                print("[Generation] Could not find 'Saving JSON:' in output, checking for output files...")
                output_dir = "data/comprehensive_learning"
                if os.path.exists(output_dir):
                    # Find the most recent file matching the language prefix
                    import glob
                    pattern = os.path.join(output_dir, f"{file_prefix}-*.json")
                    files = glob.glob(pattern)
                    # CRITICAL FIX: Exclude quality report and coverage files
                    files = [f for f in files if not f.endswith('_quality_report.json') and not f.endswith('_coverage.json')]
                    if files:
                        # Sort by modification time, get most recent
                        latest_file = max(files, key=os.path.getmtime)
                        doc_id = os.path.basename(latest_file).replace('.json', '')
                        print(f"[Generation] ✅ Found output file: {doc_id}")
                        job_manager.update_job(
                            job_id,
                            status=JobStatus.DONE,
                            doc_id=doc_id,
                            progress=100,
                            current_step="Completed!"
                        )
                    else:
                        error_msg = f"Generation completed but could not find output filename. Log file: {log_file}"
                        print(f"[Generation] ❌ {error_msg}")
                        job_manager.update_job(
                            job_id,
                            status=JobStatus.FAILED,
                            error_message=error_msg
                        )
                else:
                    error_msg = f"Generation completed but output directory not found. Log file: {log_file}"
                    print(f"[Generation] ❌ {error_msg}")
                    job_manager.update_job(
                        job_id,
                        status=JobStatus.FAILED,
                        error_message=error_msg
                    )
        else:
            # Failed - refund pages to user
            if pages_deducted > 0:
                try:
                    from app.db.base import SessionLocal
                    refund_db = SessionLocal()
                    refund_user = refund_db.query(User).join(
                        UploadedFile, User.id == UploadedFile.user_id
                    ).filter(UploadedFile.upload_id == upload_id).first()
                    if refund_user:
                        refund_user.page_balance += pages_deducted
                        refund_db.commit()
                        print(f"[Generation] Refunded {pages_deducted} pages to user {refund_user.username}")
                    refund_db.close()
                except Exception as refund_err:
                    print(f"[Generation] Failed to refund pages: {refund_err}")

            # Failed - extract actual error message from stdout
            error_msg = "Generation failed with no output"
            if stdout:
                # Check if generation actually succeeded despite non-zero exit
                if "GENERATED SUCCESSFULLY" in stdout and "Saving JSON:" in stdout:
                    # Generation succeeded! Extract doc_id and mark as DONE
                    for line in stdout.split('\n'):
                        if 'Saving JSON:' in line:
                            json_path = line.split('Saving JSON:')[-1].strip()
                            doc_id = os.path.basename(json_path).replace('.json', '')
                            print(f"[Generation] ✅ Recovered successful generation: {doc_id}")
                            job_manager.update_job(
                                job_id,
                                status=JobStatus.DONE,
                                doc_id=doc_id,
                                progress=100,
                                current_step="Completed!"
                            )
                            return  # Don't mark as failed

                # Look for actual fatal error messages (skip non-fatal self_correction warnings)
                lines = stdout.split('\n')
                error_lines = []
                for line in lines:
                    stripped = line.strip()
                    # Skip non-fatal self-correction and quality validation warnings
                    if 'self_correction_service' in stripped:
                        continue
                    if 'quality_validator' in stripped:
                        continue
                    if 'retry_handler' in stripped:
                        continue
                    if 'chromadb.telemetry' in stripped:
                        continue
                    if 'deepseek_service' in stripped:
                        continue
                    if 'comprehensive_generator_async' in stripped:
                        continue
                    if stripped.startswith('❌') or stripped.startswith('ERROR:'):
                        error_lines.append(stripped)

                if error_lines:
                    # Use the last error message found
                    error_msg = error_lines[-1]
                    # Remove emoji if present
                    error_msg = error_msg.replace('❌ Error: ', '').replace('❌', '').strip()
                else:
                    # If no error markers found, use last non-empty line
                    non_empty_lines = [l.strip() for l in lines if l.strip()]
                    if non_empty_lines:
                        error_msg = non_empty_lines[-1][:500]  # Limit to 500 chars

            # Check if job was already cancelled before overwriting error message
            current_job = job_manager.get_job(job_id)
            if current_job and current_job.status == JobStatus.FAILED:
                # Job was already marked as failed (likely cancelled), don't overwrite
                print(f"[Generation] Job {job_id} already marked as FAILED, skipping update")
            else:
                job_manager.update_job(
                    job_id,
                    status=JobStatus.FAILED,
                    error_message=error_msg
                )

    except Exception as e:
        job_manager.update_job(
            job_id,
            status=JobStatus.FAILED,
            error_message=str(e)
        )


@router.get("/generate/jobs")
async def list_jobs():
    """
    List all generation jobs.
    Returns all jobs sorted by creation time (newest first).
    """
    jobs = job_manager._load_jobs()

    # Convert to list and sort by created_at
    job_list = []
    for job_id, job_data in jobs.items():
        job_list.append(job_data)

    # Sort by created_at (newest first)
    job_list.sort(key=lambda x: x.get('created_at', ''), reverse=True)

    return {"jobs": job_list}


@router.post("/generate", response_model=GenerateResponse)
async def generate(request: GenerateRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    Start generation process.
    Returns job_id to track progress.
    Cancels any existing active generation jobs.
    """
    # Check page balance - get page count from uploaded file
    uploaded_file = db.query(UploadedFile).filter(UploadedFile.upload_id == request.upload_id).first()
    if not uploaded_file:
        raise HTTPException(status_code=404, detail="在数据库中未找到上传记录")

    total_pages = uploaded_file.total_slides or 0

    # If total_slides is missing, count pages directly from the file
    if total_pages <= 0:
        file_path = None
        for ext in ['.pdf', '.pptx', '.ppt']:
            p = os.path.join("data/uploads", f"{request.upload_id}{ext}")
            if os.path.exists(p):
                file_path = p
                break
        if file_path:
            try:
                # For .ppt files, use python-pptx via LibreOffice conversion
                if file_path.endswith('.ppt'):
                    import subprocess, tempfile
                    tmp_dir = tempfile.mkdtemp()
                    subprocess.run(
                        ['libreoffice', '--headless', '--convert-to', 'pptx', '--outdir', tmp_dir, file_path],
                        check=True, capture_output=True, timeout=120
                    )
                    converted = os.path.join(tmp_dir, os.path.basename(file_path).replace('.ppt', '.pptx'))
                    if os.path.exists(converted):
                        from pptx import Presentation
                        prs = Presentation(converted)
                        total_pages = len(prs.slides)
                    else:
                        raise ValueError("LibreOffice conversion produced no output")
                elif file_path.endswith('.pptx'):
                    from pptx import Presentation
                    prs = Presentation(file_path)
                    total_pages = len(prs.slides)
                else:
                    import fitz
                    doc = fitz.open(file_path)
                    total_pages = len(doc)
                    doc.close()
                # Fix the database record
                uploaded_file.total_slides = total_pages
                uploaded_file.status = "completed"
                db.commit()
                print(f"[Generate] Fixed missing total_slides for {request.upload_id}: {total_pages} pages")
            except Exception as e:
                print(f"[Generate] Failed to count pages: {e}")

    if total_pages <= 0:
        raise HTTPException(status_code=400, detail="无法确定此文件的页数")

    if current_user.page_balance <= 0:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"页面余额为0，请先充值。文档共{total_pages}页。"
        )

    # Calculate how many pages we can generate (partial generation if not enough)
    pages_to_generate = min(total_pages, current_user.page_balance)
    pages_remaining = total_pages - pages_to_generate
    max_pages = pages_to_generate if pages_to_generate < total_pages else None

    # Deduct only the pages we will generate
    old_balance = current_user.page_balance
    deducted = current_user.deduct_pages(pages_to_generate)
    if not deducted:
        print(f"[Generate] WARNING: deduct_pages returned False! balance={old_balance}, pages_to_generate={pages_to_generate}")
    db.commit()
    # Re-read to confirm the deduction persisted
    db.refresh(current_user)
    new_balance = current_user.page_balance
    print(f"[Generate] Page deduction: {old_balance} - {pages_to_generate} = {new_balance} (user={current_user.username})")

    # Cancel any existing active jobs for THIS user only
    cancelled_count = cancel_active_jobs(user_id=str(current_user.id))
    if cancelled_count > 0:
        print(f"[Generation] Cancelled {cancelled_count} existing job(s) for user {current_user.username}")

    # Verify upload exists
    upload_file = None
    for ext in ['.ppt', '.pptx', '.pdf']:
        path = f"data/uploads/{request.upload_id}{ext}"
        if os.path.exists(path):
            upload_file = path
            break

    if not upload_file:
        raise HTTPException(status_code=404, detail="Upload not found")

    # Create job
    job_id = str(uuid.uuid4())
    job_manager.create_job(job_id, request.upload_id, user_id=str(current_user.id))

    # Start generation in background
    background_tasks.add_task(
        run_generation,
        job_id,
        request.upload_id,
        request.week_number,
        request.subject,
        request.language or "zh-bilingual",
        max_pages,
        pages_to_generate
    )

    message = "生成已启动"
    if pages_remaining > 0:
        message = f"正在生成前{pages_to_generate}页（共{total_pages}页）。剩余{pages_remaining}页需要充值后生成。"

    return GenerateResponse(
        job_id=job_id,
        status="PENDING",
        message=message,
        pages_generated=pages_to_generate,
        total_pages=total_pages,
        pages_remaining=pages_remaining,
        new_balance=new_balance
    )


@router.get("/generate/status/{job_id}")
async def get_generation_status(job_id: str):
    """
    Get the status of a generation job.
    Returns progress information for the frontend.
    """
    job = job_manager.get_job(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Map backend status to frontend status
    status_map = {
        JobStatus.PENDING: "processing",
        JobStatus.PROCESSING: "processing",
        JobStatus.DONE: "completed",
        JobStatus.FAILED: "failed"
    }

    # Calculate time estimates (rough estimates)
    # Assume 25 minutes total for a typical document
    estimated_total_seconds = 1500
    elapsed_seconds = 0
    if job.created_at:
        from datetime import datetime
        created = datetime.fromisoformat(job.created_at)
        elapsed_seconds = int((datetime.utcnow() - created).total_seconds())

    remaining_seconds = max(0, estimated_total_seconds - elapsed_seconds)

    return {
        "status": status_map.get(job.status, "processing"),
        "progress_percentage": job.progress,
        "time_elapsed": f"{elapsed_seconds // 60}m {elapsed_seconds % 60}s",
        "time_remaining": f"{remaining_seconds // 60}m {remaining_seconds % 60}s",
        "estimated_total_time": f"{estimated_total_seconds // 60}m",
        "current_tranche": job.current_tranche,
        "total_tranches": job.total_tranches if job.total_tranches > 0 else 4,
        "tranche_details": [],  # Not implemented yet
        "pages_completed": 0,  # Not implemented yet
        "total_pages": 65,  # Rough estimate
        "current_stage": job.current_step or "Starting...",
        "doc_id": job.doc_id,
        "error_message": job.error_message
    }


@router.post("/cancel/{job_id}")
async def cancel_job(job_id: str):
    """
    Cancel a specific generation job.
    Called when user navigates away from the generation page.
    """
    job = job_manager.get_job(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.status != JobStatus.PROCESSING:
        return {"message": f"Job is not active (status: {job.status})"}

    # Kill the subprocess if it exists
    if job.process_pid:
        try:
            os.kill(job.process_pid, signal.SIGTERM)
            print(f"[Generation] Killed subprocess PID {job.process_pid} for job {job_id}")
        except ProcessLookupError:
            print(f"[Generation] Process {job.process_pid} already terminated")
        except Exception as e:
            print(f"[Generation] Error killing process {job.process_pid}: {e}")

    # Update job status
    job_manager.update_job(
        job_id,
        status=JobStatus.FAILED,
        error_message="Cancelled by user"
    )

    return {"message": "Job cancelled successfully"}


@router.delete("/generate/jobs/{job_id}")
async def delete_job(job_id: str):
    """
    Delete a generation job from the job list.
    This removes the job record but does not delete generated files.
    """
    job = job_manager.get_job(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # If job is still processing, cancel it first
    if job.status == JobStatus.PROCESSING and job.process_pid:
        try:
            os.kill(job.process_pid, signal.SIGTERM)
            print(f"[Generation] Killed subprocess PID {job.process_pid} before deleting job {job_id}")
        except (ProcessLookupError, Exception) as e:
            print(f"[Generation] Could not kill process: {e}")

    # Delete the job
    job_manager.delete_job(job_id)

    return {"message": "Job deleted successfully"}


@router.get("/job/{job_id}/status")
async def get_job_status(job_id: str):
    """
    Get the current status of a generation job.
    Used by frontend to verify job completion after SSE connection closes.
    """
    job = job_manager.get_job(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return {
        "job_id": job.job_id,
        "status": job.status,
        "doc_id": job.doc_id,
        "progress": job.progress,
        "current_step": job.current_step,
        "error_message": job.error_message,
        "created_at": job.created_at,
        "completed_at": job.completed_at
    }
