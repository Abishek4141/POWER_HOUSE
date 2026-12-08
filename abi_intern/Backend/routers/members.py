"""Members CRUD API router."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from auth import get_current_user, require_admin
from database import get_db
from models import Member, User
from schemas import MemberCreate, MemberOut, MemberUpdate

router = APIRouter(prefix="/api/members", tags=["Members"])


@router.get("", response_model=List[MemberOut])
def list_members(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    q: Optional[str] = Query(None, max_length=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Return paginated gym members (Admin only)."""
    query = db.query(Member)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            (Member.full_name.ilike(like)) | (Member.email.ilike(like)) | (Member.fitness_goal.ilike(like))
        )
    return query.order_by(Member.id.desc()).offset(skip).limit(limit).all()


@router.get("/{member_id}", response_model=MemberOut)
def get_member(
    member_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return a single member by ID (self or Admin)."""
    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found.")
    if current_user.role != "admin" and member.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this member.")
    return member


@router.post("", response_model=MemberOut, status_code=status.HTTP_201_CREATED)
def create_member(
    payload: MemberCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Create a new member record (Admin only)."""
    email_norm = payload.email.strip().lower()
    if db.query(Member).filter(Member.email == email_norm).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A member with this email already exists.",
        )

    member = Member(
        full_name=payload.full_name.strip(),
        email=email_norm,
        phone=payload.phone,
        age=payload.age,
        gender=payload.gender,
        height_cm=payload.height_cm,
        weight_kg=payload.weight_kg,
        fitness_goal=payload.fitness_goal,
        fitness_level=payload.fitness_level,
        membership_status=payload.membership_status or "inactive",
    )
    db.add(member)
    db.commit()
    db.refresh(member)
    return member


@router.put("/{member_id}", response_model=MemberOut)
def update_member(
    member_id: int,
    payload: MemberUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update a member's profile (self or Admin)."""
    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found.")

    if current_user.role != "admin" and member.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to update this member.")

    update_data = payload.model_dump(exclude_unset=True)
    if current_user.role != "admin":
        update_data.pop("membership_status", None)

    for key, value in update_data.items():
        setattr(member, key, value)

    db.commit()
    db.refresh(member)
    return member


@router.delete("/{member_id}", status_code=status.HTTP_200_OK)
def delete_member(
    member_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Delete a member by ID (Admin only)."""
    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found.")

    db.delete(member)
    db.commit()
    return {"message": f"Member {member_id} deleted successfully."}
