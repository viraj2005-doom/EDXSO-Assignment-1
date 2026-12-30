import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    UniqueConstraint
)

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, nullable=False)

    credits_available = Column(Integer, default=100)
    credits_reserved = Column(Integer, default=0)
    credits_spent = Column(Integer, default=0)


class GenerationJob(Base):
    __tablename__ = "generation_jobs"

    id = Column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    product_name = Column(String, nullable=False)
    prompt = Column(Text)

    status = Column(String, default="QUEUED")

    credit_cost = Column(Integer, default=10)

    idempotency_key = Column(String, nullable=False)

    attempt_count = Column(Integer, default=0)

    rq_job_id = Column(String, nullable=True)

    result_url = Column(String, nullable=True)
    error_message = Column(Text, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="unique_user_idempotency"
        ),
    )