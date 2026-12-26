from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import LeadDB, UserDB
from app.schemas import LeadCreate, LeadUpdate, LeadPublic
from app.schemas.lead import LeadStatus
from app.core.dependencies import get_current_user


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
