from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Header, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from rq import Retry

import time
import logging
import uuid

from fastapi import Request
from app.database import Base, engine, SessionLocal
from app.api_policy import api_policy, current_user_id
from app.models import User, GenerationJob
from app.queue import generation_queue
from app.logging_config import setup_logging

from worker.tasks import process_generation, handle_failure, settle_job
from prometheus_client import make_asgi_app

from app.metrics import (
    HTTP_REQUESTS_TOTAL,
    HTTP_REQUEST_DURATION
)

CREDIT_COST = 10

logger = setup_logging("edxso-api")

@asynccontextmanager
async def lifespan(app: FastAPI):

    # Create database tables.
    Base.metadata.create_all(bind=engine)

    # Create a demo user if one doesn't exist.
    with SessionLocal() as db:
        user = db.get(User, 1)

        if not user:
            db.add(
                User(
                    id=1,
                    email="demo@edxso.com",
                    credits_available=100,
                    credits_reserved=0,
                    credits_spent=0
                )
            )
            db.commit()

    yield


app = FastAPI(
    title="EDXSO AI Generation API",
    description="Asynchronous AI video generation demo",
    version="1.0.0",
    lifespan=lifespan
)

app.middleware("http")(api_policy)

@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):

    # Reuse an incoming request ID or generate a new one.
    request_id = request.headers.get("X-Request-ID")

    if not request_id or len(request_id) > 128:
        request_id = str(uuid.uuid4())

    request.state.request_id = request_id

    start_time = time.perf_counter()
    status_code = 500

    try:
        response = await call_next(request)
        status_code = response.status_code

        response.headers["X-Request-ID"] = request_id

        return response

    except Exception:
        logger.exception(
            "API request failed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path
            }
        )
        raise

    finally:
        duration = time.perf_counter() - start_time

        logger.info(
            "API request completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status": status_code,
                "duration_seconds": round(duration, 4)
            }
        )

@app.middleware("http")
async def prometheus_monitoring(request, call_next):

    # Do not monitor the metrics endpoint itself.
    if request.url.path == "/metrics":
        return await call_next(request)

    start_time = time.perf_counter()

    status_code = 500

    try:
        response = await call_next(request)
        status_code = response.status_code

        return response

    finally:

        duration = time.perf_counter() - start_time

        # Use FastAPI's registered route template.
        # This prevents individual job IDs becoming metric labels.
        route = request.scope.get("route")

        endpoint = getattr(
            route,
            "path",
            "unmatched"
        )

        method = request.method

        HTTP_REQUESTS_TOTAL.labels(
            method=method,
            endpoint=endpoint,
            status=str(status_code)
        ).inc()

        HTTP_REQUEST_DURATION.labels(
            method=method,
            endpoint=endpoint
        ).observe(duration)


class GenerateRequest(BaseModel):

    product_name: str = Field(min_length=1, max_length=100)

    prompt: str = Field(
        default="Generate a product advertisement",
        max_length=1000
    )


def job_response(job):

    return {
        "job_id": job.id,
        "status": job.status,
        "product_name": job.product_name,
        "attempt_count": job.attempt_count,
        "result_url": job.result_url,
        "error_message": job.error_message
    }


@app.post("/api/generate", status_code=202)
def generate_video(
    payload: GenerateRequest,
    request: Request,
    user_id: int = Depends(current_user_id),
    idempotency_key: str = Header(
        ...,
        alias="Idempotency-Key",
        min_length=1,
        max_length=128
    )
):

    request_id = request.state.request_id

    logger.info(
        "Generation request received",
        extra={
            "request_id": request_id,
            "method": "POST",
            "path": "/api/generate"
        }
    )

    # Check whether this request was already submitted.
    with SessionLocal() as db:

        existing = db.scalar(
            select(GenerationJob).where(
                GenerationJob.user_id == user_id,
                GenerationJob.idempotency_key == idempotency_key
            )
        )

        if existing:
            logger.info(
                "Returning existing idempotent job",
                extra={
                    "request_id": request_id,
                    "job_id": existing.id
                }
            )
            return job_response(existing)

        user = db.execute(
            select(User)
            .where(User.id == user_id)
            .with_for_update()
        ).scalar_one_or_none()

        if user is None:
            raise HTTPException(403, "Account unavailable")

        if user.credits_available < CREDIT_COST:
            raise HTTPException(
                status_code=402,
                detail="Insufficient credits"
            )

        # Reserve credits before creating the job.
        user.credits_available -= CREDIT_COST
        user.credits_reserved += CREDIT_COST

        job = GenerationJob(
            user_id=user_id,
            product_name=payload.product_name,
            prompt=payload.prompt,
            status="QUEUED",
            credit_cost=CREDIT_COST,
            idempotency_key=idempotency_key
        )

        db.add(job)

        try:
            db.commit()
            db.refresh(job)

        except IntegrityError:

            db.rollback()

            existing = db.scalar(
                select(GenerationJob).where(
                    GenerationJob.user_id == user_id,
                    GenerationJob.idempotency_key == idempotency_key
                )
            )

            if existing:
                return job_response(existing)

            raise HTTPException(
                status_code=409,
                detail="Could not create generation job"
            )

        job_id = job.id

    # Enqueue after the database transaction commits.
    try:

        queued_job = generation_queue.enqueue(
            process_generation,
            job_id,
            request_id,
            job_id=f"generation-{job_id}",
            retry=Retry(max=2, interval=[5, 10]),
            on_failure=handle_failure
        )

        with SessionLocal() as db:

            saved_job = db.get(GenerationJob, job_id)

            saved_job.rq_job_id = queued_job.id

            db.commit()

        logger.info(
            "Generation job submitted",
            extra={
                "request_id": request_id,
                "job_id": job_id
            }
        )

    except Exception as exc:

        logger.exception(
            "Generation job queue submission failed",
            extra={
                "request_id": request_id,
                "job_id": job_id,
                "error": str(exc)
            }
        )

        # Release the reserved credits.
        settle_job(
            job_id,
            success=False,
            error=f"Queue submission failed: {str(exc)}"
        )

        raise HTTPException(
            status_code=503,
            detail="Unable to submit generation job"
        )

    return {
        "job_id": job_id,
        "status": "QUEUED",
        "message": "Generation job submitted successfully"
    }


@app.get("/api/jobs/{job_id}")
def get_job_status(job_id: str, user_id: int = Depends(current_user_id)):

    with SessionLocal() as db:

        job = db.scalar(select(GenerationJob).where(
            GenerationJob.id == job_id, GenerationJob.user_id == user_id
        ))

        if not job:
            raise HTTPException(
                status_code=404,
                detail="Job not found"
            )

        return job_response(job)


@app.get("/api/demo/credits")
def get_demo_credits(user_id: int = Depends(current_user_id)):

    with SessionLocal() as db:

        user = db.get(User, user_id)
        if user is None:
            raise HTTPException(403, "Account unavailable")

        return {
            "available": user.credits_available,
            "reserved": user.credits_reserved,
            "spent": user.credits_spent
        }


@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": "edxso-api"
    }

# Prometheus metrics endpoint.
metrics_app = make_asgi_app()

app.mount("/metrics", metrics_app)
