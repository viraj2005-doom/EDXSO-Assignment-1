import json
import logging
import sys

from datetime import datetime, timezone


class JSONFormatter(logging.Formatter):

    def __init__(self, service_name):
        super().__init__()
        self.service_name = service_name

    def format(self, record):

        log_data = {
            "timestamp": datetime.fromtimestamp(
                record.created,
                timezone.utc
            ).isoformat(),

            "level": record.levelname,
            "service": self.service_name,
            "message": record.getMessage()
        }

        for field in (
            "request_id",
            "job_id",
            "status",
            "method",
            "path",
            "duration_seconds",
            "error"
        ):
            value = getattr(record, field, None)

            if value is not None:
                log_data[field] = value

        if record.exc_info:
            log_data["exception"] = self.formatException(
                record.exc_info
            )

        return json.dumps(log_data, default=str)


def setup_logging(service_name):

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JSONFormatter(service_name))

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(logging.INFO)

    return logging.getLogger(service_name)