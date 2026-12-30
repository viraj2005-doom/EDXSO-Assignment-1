from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.database import SessionLocal
from app.models import GenerationJob
from worker.tasks import settle_job


def reconcile_stale_jobs():

    cutoff = datetime.now(timezone.utc) - timedelta(minutes=10)

    with SessionLocal() as db:

        stale_jobs = db.scalars(
            select(GenerationJob).where(
                GenerationJob.status.in_(["QUEUED", "PROCESSING"]),
                GenerationJob.updated_at < cutoff
            )
        ).all()

        job_ids = [job.id for job in stale_jobs]

    for job_id in job_ids:

        print(f"Reconciling abandoned job: {job_id}")

        settle_job(
            job_id=job_id,
            success=False,
            error="Job abandoned: processing timeout"
        )

    print(f"Reconciled {len(job_ids)} stale jobs")


if __name__ == "__main__":
    reconcile_stale_jobs()