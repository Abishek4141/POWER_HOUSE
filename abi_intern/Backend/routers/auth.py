"""Authentication API router: register, login, and current user profile."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from auth import (
    create_access_token,
    get_current_user,
    get_or_create_member_profile,
    hash_password,
    verify_password,
)
from database import get_db
from models import Member, User
from schemas import LoginRequest, RegisterRequest, TokenResponse, UserOut

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_member(payload: RegisterRequest, db: Session = Depends(get_db)):
    """Register a new gym member account and create their member profile."""
    email_norm = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == email_norm).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        full_name=payload.full_name.strip(),
        email=email_norm,
        hashed_password=hash_password(payload.password),
        role="member",
        is_active=True,
    )
    db.add(user)
    db.flush()

    existing_member = db.query(Member).filter(Member.email == email_norm).first()
    if existing_member:
        existing_member.user_id = user.id
        existing_member.full_name = user.full_name
        if payload.phone:
            existing_member.phone = payload.phone.strip()
        if payload.fitness_goal:
            existing_member.fitness_goal = payload.fitness_goal.strip()
        if payload.fitness_level:
            existing_member.fitness_level = payload.fitness_level.strip()
    else:
        member = Member(
            user_id=user.id,
            full_name=user.full_name,
            email=email_norm,
            phone=payload.phone.strip() if payload.phone else None,
            fitness_goal=payload.fitness_goal or "General Fitness",
            fitness_level=payload.fitness_level or "Beginner",
            membership_status="inactive",
        )
        db.add(member)

    db.commit()
    db.refresh(user)

    token = create_access_token(user_id=user.id, email=user.email, role=user.role)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login_user(payload: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate an existing member or admin and return a JWT token."""
    email_norm = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email_norm).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated.",
        )

    if user.role == "member":
        get_or_create_member_profile(db, user)

    token = create_access_token(user_id=user.id, email=user.email, role=user.role)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    """Return details of the currently authenticated user."""
    return UserOut.model_validate(current_user)
