import time
import threading

from prometheus_client import start_http_server
from app.logging_config import setup_logging
from redis import Redis
from rq import Worker
from rq.registry import (
    StartedJobRegistry,
    FailedJobRegistry
)

from app.queue import generation_queue

from worker.metrics import (
    RQ_QUEUE_JOBS,
    RQ_STARTED_JOBS,
    RQ_FAILED_JOBS,
    RQ_WORKER_COUNT,
    RQ_WORKER_HEALTH
)


redis_connection = generation_queue.connection


def collect_worker_metrics():
    """
    Periodically collect queue and worker metrics from Redis.
    """

    started_registry = StartedJobRegistry(
        queue=generation_queue
    )

    failed_registry = FailedJobRegistry(
        queue=generation_queue
    )

    while True:

        try:
            # Waiting jobs.
            RQ_QUEUE_JOBS.set(
                generation_queue.count
            )

            # Currently processing jobs.
            RQ_STARTED_JOBS.set(
                started_registry.count
            )

            # Permanently failed jobs.
            RQ_FAILED_JOBS.set(
                failed_registry.count
            )

            # Registered active RQ workers.
            workers = Worker.all(
                connection=redis_connection
            )

            RQ_WORKER_COUNT.set(
                len(workers)
            )

            # Redis monitoring query succeeded.
            RQ_WORKER_HEALTH.set(1)

        except Exception as exc:

            RQ_WORKER_HEALTH.set(0)

            print(
                f"Worker metrics collection failed: {exc}"
            )

        time.sleep(10)


def main():

    print("Starting worker metrics server on port 9101")
    logger = setup_logging("edxso-worker")

    logger.info("Worker service starting")

    # Expose Prometheus metrics.
    start_http_server(
        port=9101,
        addr="0.0.0.0"
    )

    # Start background metrics collection.
    monitoring_thread = threading.Thread(
        target=collect_worker_metrics,
        daemon=True
    )

    monitoring_thread.start()

    print("Starting RQ generation worker")

    # Start the actual RQ worker.
    worker = Worker(
        [generation_queue],
        connection=redis_connection
    )

    worker.work()


if __name__ == "__main__":
    main()