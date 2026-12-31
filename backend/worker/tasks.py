import os
import random
import time
import logging

from sqlalchemy import select

from app.database import SessionLocal
from app.models import User, GenerationJob

from worker.metrics import (
    GENERATION_JOBS_TOTAL,
    GENERATION_JOB_DURATION
)


logger = logging.getLogger("edxso.worker")


def settle_job(job_id: str, success: bool, error: str = None):
    """
    Finalize a job and settle its credit reservation.

    A job can be settled only once.
    """

    final_status = None

    with SessionLocal.begin() as db:

        job = db.execute(
            select(GenerationJob)
            .where(GenerationJob.id == job_id)
            .with_for_update()
        ).scalar_one_or_none()

        if job is None:
            return

        if job.status in ("COMPLETED", "FAILED"):
            return

        user = db.execute(
            select(User)
            .where(User.id == job.user_id)
            .with_for_update()
        ).scalar_one()

        user.credits_reserved -= job.credit_cost

        if success:

            user.credits_spent += job.credit_cost

            job.status = "COMPLETED"
            job.result_url = f"demo://generated/{job.id}.mp4"
            job.error_message = None

            final_status = "completed"

        else:

            user.credits_available += job.credit_cost

            job.status = "FAILED"
            job.error_message = error or "Generation failed"

            final_status = "failed"

    # Update metrics only after the database transaction commits.
    if final_status:

        GENERATION_JOBS_TOTAL.labels(
            status=final_status
        ).inc()

        logger.info(
            "Generation job finalized",
            extra={
                "job_id": job_id,
                "status": final_status
            }
        )


def process_generation(job_id: str, request_id: str = None):

    start_time = time.perf_counter()

    with SessionLocal.begin() as db:

        job = db.execute(
            select(GenerationJob)
            .where(GenerationJob.id == job_id)
            .with_for_update()
        ).scalar_one_or_none()

        if job is None or job.status in ("COMPLETED", "FAILED"):
            return

        job.status = "PROCESSING"
        job.attempt_count += 1

    logger.info(
    "Starting generation",
    extra={
        "request_id": request_id,
        "job_id": job_id
    }
)

    try:

        if os.getenv(
            "SIMULATE_GENERATION_FAILURE",
            "false"
        ).lower() == "true":

            raise RuntimeError(
                "Simulated generation failure"
            )

        duration = random.randint(30, 90)

        logger.info(
    "Generating video",
    extra={
        "request_id": request_id,
        "job_id": job_id,
        "simulated_duration_seconds": duration
    }
)

        time.sleep(duration)

        settle_job(
            job_id=job_id,
            success=True
        )

        logger.info(
            "Generation completed",
        extra={
            "request_id": request_id,
            "job_id": job_id,
            "status": "COMPLETED"
        }
    )

    finally:

        duration = time.perf_counter() - start_time

        GENERATION_JOB_DURATION.observe(duration)


def handle_failure(
    job,
    connection,
    exception_type,
    exception_value,
    traceback
):

    job_id = job.args[0]

    request_id = (
        job.args[1]
        if len(job.args) > 1
        else None
    )

    logger.error(
        "Generation job failed permanently",
        extra={
            "request_id": request_id,
            "job_id": job_id,
            "status": "FAILED",
            "error": str(exception_value)
        }
    )

    settle_job(
        job_id=job_id,
        success=False,
        error=str(exception_value)
    )