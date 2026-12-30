import os
import random
import time

from sqlalchemy import select

from app.database import SessionLocal
from app.models import User, GenerationJob


def settle_job(job_id: str, success: bool, error: str = None):
    """
    Finalize a job and settle its credit reservation.

    A job can be settled only once.
    """

    with SessionLocal.begin() as db:

        job = db.execute(
            select(GenerationJob)
            .where(GenerationJob.id == job_id)
            .with_for_update()
        ).scalar_one_or_none()

        if job is None:
            return

        # Prevent duplicate charging or credit refunds.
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

        else:
            user.credits_available += job.credit_cost
            job.status = "FAILED"
            job.error_message = error or "Generation failed"


def process_generation(job_id: str):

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

    print(f"Starting generation: {job_id}")

    # Simulate a generation failure for testing.
    if os.getenv("SIMULATE_GENERATION_FAILURE", "false").lower() == "true":
        raise RuntimeError("Simulated generation failure")

    # Simulate AI video generation.
    duration = random.randint(30, 90)

    print(f"Generating video for {duration} seconds...")

    time.sleep(duration)

    settle_job(
        job_id=job_id,
        success=True
    )

    print(f"Generation completed: {job_id}")


def handle_failure(job, connection, exception_type, exception_value, traceback):

    job_id = job.args[0]

    print(f"Job failed permanently: {job_id}")

    settle_job(
        job_id=job_id,
        success=False,
        error=str(exception_value)
    )