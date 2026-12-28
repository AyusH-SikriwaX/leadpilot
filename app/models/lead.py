
from datetime import datetime

from sqlalchemy import (
    String,
    ForeignKey,
    Text,
    DateTime,
    JSON,
    func
)

from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class LeadDB(Base):

    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    # User who owns this lead
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    # Company information
    company_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    website: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    website_title: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    website_content: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    industry: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True
    )


    # AI-generated company enrichment
    company_summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    products_services: Mapped[list[str] | None] = mapped_column(
        JSON,
        nullable=True
    )

    target_customers: Mapped[list[str] | None] = mapped_column(
        JSON,
        nullable=True
    )

    business_model: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    # Contact information
    contact_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    email: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    phone: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True
    )

    job_title: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True
    )

    # Lead management information
    source: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="new",
        server_default="new"
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )


    # Background processing information

    processing_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="not_started",
        server_default="not_started"
    )

    celery_task_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    processing_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    processed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
