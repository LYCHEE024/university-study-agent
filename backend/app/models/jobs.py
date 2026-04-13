"""Job state management for Magic Learning generation."""

import json
import os
import fcntl
import time
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel


class JobStatus(str, Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    DONE = "DONE"
    FAILED = "FAILED"


class Job(BaseModel):
    job_id: str
    status: JobStatus
    upload_id: str
    user_id: Optional[str] = None
    doc_id: Optional[str] = None
    current_tranche: int = 0
    total_tranches: int = 0
    progress: int = 0
    eta_seconds: Optional[int] = None
    current_step: str = ""
    created_at: str
    completed_at: Optional[str] = None
    error_message: Optional[str] = None
    process_pid: Optional[int] = None


class JobManager:
    """Manages job state persistence in jobs.json"""

    def __init__(self, jobs_file: str = "data/jobs.json"):
        self.jobs_file = jobs_file
        self._ensure_file_exists()

    def _ensure_file_exists(self):
        """Create jobs.json if it doesn't exist"""
        os.makedirs(os.path.dirname(self.jobs_file), exist_ok=True)
        if not os.path.exists(self.jobs_file):
            with open(self.jobs_file, 'w') as f:
                json.dump({}, f)

    def create_job(self, job_id: str, upload_id: str, user_id: str = None) -> Job:
        """Create a new job"""
        job = Job(
            job_id=job_id,
            status=JobStatus.PENDING,
            upload_id=upload_id,
            user_id=user_id,
            created_at=datetime.utcnow().isoformat()
        )
        self.save_job(job)
        return job

    def get_job(self, job_id: str) -> Optional[Job]:
        """Get job by ID"""
        jobs = self._load_jobs()
        job_data = jobs.get(job_id)
        if job_data:
            return Job(**job_data)
        return None

    def save_job(self, job: Job):
        """Save job to file with atomic read-modify-write"""
        self._atomic_update(lambda jobs: jobs.update({job.job_id: job.dict()}))

    def update_job(self, job_id: str, **kwargs):
        """Update job fields with atomic read-modify-write"""
        def update_fn(jobs):
            if job_id in jobs:
                for key, value in kwargs.items():
                    jobs[job_id][key] = value
        self._atomic_update(update_fn)

    def delete_job(self, job_id: str):
        """Delete job with atomic read-modify-write"""
        def delete_fn(jobs):
            if job_id in jobs:
                del jobs[job_id]
        self._atomic_update(delete_fn)

    def _atomic_update(self, update_fn):
        """Atomically read-modify-write jobs.json with exclusive lock held throughout"""
        max_retries = 5
        for attempt in range(max_retries):
            try:
                # Open in r+ mode to read and write
                with open(self.jobs_file, 'r+') as f:
                    # Acquire exclusive lock for entire operation
                    fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                    try:
                        # Read current state
                        f.seek(0)
                        try:
                            jobs = json.load(f)
                        except json.JSONDecodeError:
                            print(f"[JobManager] WARNING: jobs.json corrupted, resetting to empty")
                            jobs = {}

                        # Apply modification
                        update_fn(jobs)

                        # Write new state
                        f.seek(0)
                        f.truncate()
                        json.dump(jobs, f, indent=2)
                        f.flush()
                        os.fsync(f.fileno())
                    finally:
                        fcntl.flock(f.fileno(), fcntl.LOCK_UN)
                return
            except BlockingIOError:
                if attempt < max_retries - 1:
                    time.sleep(0.1)
                else:
                    print(f"[JobManager] ERROR: Could not acquire lock after {max_retries} attempts")
                    raise
            except Exception as e:
                print(f"[JobManager] ERROR in atomic update: {e}")
                raise

    def _load_jobs(self) -> Dict[str, Any]:
        """Load jobs from file with file locking"""
        max_retries = 5
        for attempt in range(max_retries):
            try:
                with open(self.jobs_file, 'r') as f:
                    # Acquire shared lock for reading
                    fcntl.flock(f.fileno(), fcntl.LOCK_SH)
                    try:
                        data = json.load(f)
                        return data
                    finally:
                        fcntl.flock(f.fileno(), fcntl.LOCK_UN)
            except json.JSONDecodeError:
                # JSON is corrupted, return empty dict
                print(f"[JobManager] WARNING: jobs.json is corrupted, returning empty dict")
                return {}
            except FileNotFoundError:
                return {}
            except BlockingIOError:
                # File is locked, retry after short delay
                if attempt < max_retries - 1:
                    time.sleep(0.1)
                else:
                    print(f"[JobManager] WARNING: Could not acquire lock after {max_retries} attempts")
                    return {}
            except Exception as e:
                print(f"[JobManager] ERROR loading jobs: {e}")
                return {}
        return {}

    def _save_jobs(self, jobs: Dict[str, Any]):
        """Save jobs to file with file locking"""
        max_retries = 5
        for attempt in range(max_retries):
            try:
                with open(self.jobs_file, 'w') as f:
                    # Acquire exclusive lock for writing
                    fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                    try:
                        json.dump(jobs, f, indent=2)
                        f.flush()
                        os.fsync(f.fileno())
                    finally:
                        fcntl.flock(f.fileno(), fcntl.LOCK_UN)
                return
            except BlockingIOError:
                # File is locked, retry after short delay
                if attempt < max_retries - 1:
                    time.sleep(0.1)
                else:
                    print(f"[JobManager] ERROR: Could not acquire write lock after {max_retries} attempts")
                    raise
            except Exception as e:
                print(f"[JobManager] ERROR saving jobs: {e}")
                raise
