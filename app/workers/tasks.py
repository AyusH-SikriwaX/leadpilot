
from datetime import datetime, timezone

import httpx
from sqlalchemy import select

from app.workers.celery_app import celery_app
from app.database.session import SessionLocal
from app.models import LeadDB
from app.services.lead_processing import extract_website_content
from app.services.gemini_enrichment import enrich_company
from celery.exceptions import Retry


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
    2. Extract website information.
    3. Persist extracted content.
    4. Generate AI company enrichment.
    5. Persist enrichment results.
    6. Mark the lead as completed or failed.
    """

    db = SessionLocal()

    try:
        # Retrieve lead and verify ownership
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

            # Stage 1: Extract website information
            extracted_data = extract_website_content(lead.website)

            lead.website_title = extracted_data["website_title"]
            lead.website_content = extracted_data["website_content"]

            # Persist website content before calling Gemini
            db.commit()

            # Stage 2: Generate AI company enrichment
            enrichment = enrich_company(
                company_name=lead.company_name,
                website_title=lead.website_title,
                website_content=lead.website_content
            )

            # Stage 3: Persist AI-generated information
            lead.company_summary = enrichment.company_summary
            lead.products_services = enrichment.products_services
            lead.target_customers = enrichment.target_customers
            lead.business_model = enrichment.business_model

            # Preserve manually supplied industry information
            if not lead.industry:
                lead.industry = enrichment.industry

            # Mark processing as completed
            lead.processing_status = "completed"
            lead.processing_error = None
            lead.processed_at = datetime.now(timezone.utc)

            db.commit()

            return {
                "status": "completed",
                "lead_id": lead_id,
                "website_title": lead.website_title,
                "company_summary": lead.company_summary
            }

        except (httpx.TimeoutException, httpx.TransportError) as exc:
            db.rollback()

            # Retry temporary website network failures
            if self.request.retries < self.max_retries:
                raise self.retry(
                    exc=exc,
                    countdown=10
                )

            raise

        except Retry:

            raise

    except Exception as exc:
        # Record permanent processing failure
        db.rollback()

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
