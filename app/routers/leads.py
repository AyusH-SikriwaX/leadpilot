
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import LeadDB, UserDB
from app.schemas import LeadCreate, LeadUpdate, LeadPublic
from app.schemas.lead import (
    LeadStatus,
    LeadProcessingStatus,
    LeadProcessResponse
)
from app.core.dependencies import get_current_user
from app.workers.tasks import process_lead


router = APIRouter(
    prefix="/leads",
    tags=["Leads"]
)


# CREATE LEAD
@router.post(
    "",
    response_model=LeadPublic,
    status_code=201
)
def create_lead(
    lead_input: LeadCreate,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):

    lead = LeadDB(
        **lead_input.model_dump(),
        user_id=current_user.id
    )

    db.add(lead)
    db.commit()
    db.refresh(lead)

    return lead


# READ ALL LEADS
@router.get(
    "",
    response_model=list[LeadPublic]
)
def list_leads(
    status: LeadStatus | None = None,
    search: str | None = None,
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):

    if skip < 0:
        raise HTTPException(
            status_code=422,
            detail="Skip cannot be negative"
        )

    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=422,
            detail="Limit must be between 1 and 100"
        )

    query = select(LeadDB).where(
        LeadDB.user_id == current_user.id
    )

    # Filter by lead status
    if status is not None:
        query = query.where(
            LeadDB.status == status
        )

    # Search by company or contact name
    if search:
        search_term = f"%{search.strip()}%"

        query = query.where(
            LeadDB.company_name.ilike(search_term)
            | LeadDB.contact_name.ilike(search_term)
        )

    # Newest leads first
    query = query.order_by(
        LeadDB.created_at.desc(),
        LeadDB.id.desc()
    )

    # Pagination
    query = query.offset(skip).limit(limit)

    leads = db.scalars(query).all()

    return leads


# READ ONE LEAD
@router.get(
    "/{lead_id}",
    response_model=LeadPublic
)
def get_lead(
    lead_id: int,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):

    lead = db.scalar(
        select(LeadDB).where(
            LeadDB.id == lead_id,
            LeadDB.user_id == current_user.id
        )
    )

    if lead is None:
        raise HTTPException(
            status_code=404,
            detail="Lead not found"
        )

    return lead


# UPDATE LEAD
@router.patch(
    "/{lead_id}",
    response_model=LeadPublic
)
def update_lead(
    lead_id: int,
    lead_input: LeadUpdate,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):

    lead = db.scalar(
        select(LeadDB).where(
            LeadDB.id == lead_id,
            LeadDB.user_id == current_user.id
        )
    )

    if lead is None:
        raise HTTPException(
            status_code=404,
            detail="Lead not found"
        )

    update_data = lead_input.model_dump(
        exclude_unset=True
    )

    if not update_data:
        raise HTTPException(
            status_code=422,
            detail="At least one field must be provided"
        )

    if "company_name" in update_data and update_data["company_name"] is None:
        raise HTTPException(
            status_code=422,
            detail="Company name cannot be null"
        )

    for field, value in update_data.items():
        setattr(lead, field, value)

    db.commit()
    db.refresh(lead)

    return lead


# DELETE LEAD
@router.delete(
    "/{lead_id}",
    status_code=204
)
def delete_lead(
    lead_id: int,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):

    lead = db.scalar(
        select(LeadDB).where(
            LeadDB.id == lead_id,
            LeadDB.user_id == current_user.id
        )
    )

    if lead is None:
        raise HTTPException(
            status_code=404,
            detail="Lead not found"
        )

    db.delete(lead)
    db.commit()

    return Response(status_code=204)


# TRIGGER BACKGROUND LEAD PROCESSING

@router.post(
    "/{lead_id}/process",
    response_model=LeadProcessResponse,
    status_code=202
)
def trigger_lead_processing(
    lead_id: int,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):

    # Retrieve the lead and lock its row against concurrent requests
    lead = db.scalar(
        select(LeadDB)
        .where(
            LeadDB.id == lead_id,
            LeadDB.user_id == current_user.id
        )
        .with_for_update()
    )

    if lead is None:
        raise HTTPException(
            status_code=404,
            detail="Lead not found"
        )

    # Prevent duplicate processing
    if lead.processing_status in ["queued", "processing"]:
        raise HTTPException(
            status_code=409,
            detail="Lead is already being processed"
        )

    if not lead.website:
        raise HTTPException(
            status_code=422,
            detail="Lead must have a website before processing"
        )

    # Set initial processing state
    lead.processing_status = "queued"
    lead.processing_error = None
    lead.celery_task_id = None
    lead.processed_at = None

    db.commit()

    try:
        # Submit task to Celery
        task = process_lead.delay(
            lead_id,
            current_user.id
        )

        # Save Celery task ID
        lead = db.scalar(
            select(LeadDB).where(
                LeadDB.id == lead_id,
                LeadDB.user_id == current_user.id
            )
        )

        if lead is not None:
            lead.celery_task_id = task.id
            db.commit()

        return LeadProcessResponse(
            lead_id=lead_id,
            processing_status="queued",
            celery_task_id=task.id,
            message="Lead processing task queued successfully"
        )

    except Exception as exc:

        db.rollback()

        # Record task submission failure
        lead = db.scalar(
            select(LeadDB).where(
                LeadDB.id == lead_id,
                LeadDB.user_id == current_user.id
            )
        )

        if lead is not None:
            lead.processing_status = "failed"
            lead.processing_error = (
                f"Task submission failed: {str(exc)}"
            )[:2000]

            lead.processed_at = datetime.now(timezone.utc)

            db.commit()

        raise HTTPException(
            status_code=503,
            detail="Unable to queue lead processing task"
        ) from exc


# GET LEAD PROCESSING STATUS

@router.get(
    "/{lead_id}/processing-status",
    response_model=LeadProcessingStatus
)
def get_lead_processing_status(
    lead_id: int,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):

    lead = db.scalar(
        select(LeadDB).where(
            LeadDB.id == lead_id,
            LeadDB.user_id == current_user.id
        )
    )

    if lead is None:
        raise HTTPException(
            status_code=404,
            detail="Lead not found"
        )

    return LeadProcessingStatus(
        lead_id=lead.id,
        processing_status=lead.processing_status,
        celery_task_id=lead.celery_task_id,
        processing_error=lead.processing_error,
        processed_at=lead.processed_at
    )

