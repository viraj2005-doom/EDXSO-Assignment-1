from prometheus_client import Counter, Gauge, Histogram


# Number of jobs waiting in the RQ queue.
RQ_QUEUE_JOBS = Gauge(
    "rq_queue_jobs",
    "Number of jobs waiting in the generation queue"
)


# Number of jobs currently being processed.
RQ_STARTED_JOBS = Gauge(
    "rq_started_jobs",
    "Number of currently processing jobs"
)


# Number of jobs in the failed registry.
RQ_FAILED_JOBS = Gauge(
    "rq_failed_jobs",
    "Number of jobs in the RQ failed registry"
)


# Number of active RQ workers.
RQ_WORKER_COUNT = Gauge(
    "rq_worker_count",
    "Number of registered active RQ workers"
)


# Worker process health.
RQ_WORKER_HEALTH = Gauge(
    "rq_worker_health",
    "Worker process health: 1=healthy, 0=unhealthy"
)


# Total successfully completed and permanently failed jobs.
GENERATION_JOBS_TOTAL = Counter(
    "generation_jobs_total",
    "Total generation jobs by final outcome",
    ["status"]
)


# Background job execution duration.
GENERATION_JOB_DURATION = Histogram(
    "generation_job_duration_seconds",
    "Time taken to process a generation job",
    buckets=(
        10,
        30,
        60,
        90,
        120,
        180
    )
)