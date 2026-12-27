from datetime import datetime, timezone

import httpx
from sqlalchemy import select

from app.workers.celery_app import celery_app
from app.database.session import SessionLocal
from app.models import LeadDB
from app.services.lead_processing import extract_website_content


@celery_app.task(name="app.workers.tasks.health_check")
def health_check():
    return "LeadPilot background worker is running"


@celery_app.task(
    bind=True,
    name="app.workers.tasks.process_lead",
    max_retries=2,
    default_retry_delay=10
)
def process_lead(self, lead_id: int, user_id: int):
    """
    Process a lead asynchronously.

    1. Verify lead ownership.
    2. Mark the lead as processing.
    3. Extract website information.
    4. Store extracted information.
    5. Mark the lead as completed or failed.
    """

    db = SessionLocal()

    try:
        # Retrieve the lead and verify ownership
        lead = db.scalar(
            select(LeadDB).where(
                LeadDB.id == lead_id,
                LeadDB.user_id == user_id
            )
        )

        if lead is None:
            return {
                "status": "not_found",
                "lead_id": lead_id
            }

        # Mark processing as started
        lead.processing_status = "processing"
        lead.celery_task_id = self.request.id
        lead.processing_error = None

        db.commit()

        try:
            if not lead.website:
                raise ValueError("Lead does not have a website URL")

            # Extract website information
            extracted_data = extract_website_content(lead.website)

            # Store extracted information
            lead.website_title = extracted_data["website_title"]
            lead.website_content = extracted_data["website_content"]

            lead.processing_status = "completed"
            lead.processing_error = None
            lead.processed_at = datetime.now(timezone.utc)

            db.commit()

            return {
                "status": "completed",
                "lead_id": lead_id,
                "website_title": lead.website_title
            }

        except (httpx.TimeoutException, httpx.TransportError) as exc:

            db.rollback()

            # Retry temporary network failures
            if self.request.retries < self.max_retries:
                raise self.retry(
                    exc=exc,
                    countdown=10
                )

            # Maximum retries exhausted
            lead = db.scalar(
                select(LeadDB).where(
                    LeadDB.id == lead_id,
                    LeadDB.user_id == user_id
                )
            )

            if lead is not None:
                lead.processing_status = "failed"
                lead.processing_error = str(exc)[:2000]
                db.commit()

            raise

        except Exception as exc:

            db.rollback()

            # Record permanent processing failure
            lead = db.scalar(
                select(LeadDB).where(
                    LeadDB.id == lead_id,
                    LeadDB.user_id == user_id
                )
            )

            if lead is not None:
                lead.processing_status = "failed"
                lead.processing_error = str(exc)[:2000]
                db.commit()

            raise

    finally:
        db.close()
