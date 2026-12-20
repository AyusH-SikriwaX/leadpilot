
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import UserDB
from app.schemas import (
    UserCreate,
    UserLogin,
    UserPublic,
    TokenResponse
)
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token
)
from app.core.dependencies import get_current_user


router = APIRouter(
    tags=["Authentication"]
)


# User registration
@router.post(
    "/auth/register",
    response_model=UserPublic,
    status_code=201
)
def register_user(
    user_input: UserCreate,
    db: Session = Depends(get_db)
):
    # Check whether the email is already registered
    existing_user = db.scalar(
        select(UserDB).where(
            UserDB.email == str(user_input.email)
        )
    )

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    # Hash the password before storing it
    user = UserDB(
        email=str(user_input.email),
        hashed_password=hash_password(user_input.password)
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


# User login
@router.post(
    "/auth/login",
    response_model=TokenResponse
)
def login_user(
    credentials: UserLogin,
    db: Session = Depends(get_db)
):
    # Find the user by email
    user = db.scalar(
        select(UserDB).where(
            UserDB.email == str(credentials.email)
        )
    )

    # Verify user and password
    if (
        user is None
        or not verify_password(
            credentials.password,
            user.hashed_password
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Generate JWT
    access_token = create_access_token(user.id)

    return TokenResponse(access_token=access_token)


# Retrieve the authenticated user's profile
@router.get(
    "/users/me",
    response_model=UserPublic
)
def get_my_profile(
    current_user: UserDB = Depends(get_current_user)
):
    return current_user
