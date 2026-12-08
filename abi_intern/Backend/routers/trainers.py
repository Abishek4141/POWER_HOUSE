"""Trainers CRUD API router."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from auth import require_admin
from database import get_db
from models import Trainer, User
from schemas import TrainerCreate, TrainerOut, TrainerUpdate

router = APIRouter(prefix="/api/trainers", tags=["Trainers"])


@router.get("", response_model=List[TrainerOut])
def list_trainers(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    q: Optional[str] = Query(None, max_length=100),
    db: Session = Depends(get_db),
):
    """List all gym trainers with optional search."""
    query = db.query(Trainer)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            (Trainer.name.ilike(like)) | (Trainer.specialization.ilike(like))
        )
    return query.order_by(Trainer.id.asc()).offset(skip).limit(limit).all()


@router.get("/{trainer_id}", response_model=TrainerOut)
def get_trainer(trainer_id: int, db: Session = Depends(get_db)):
    """Get one trainer by ID."""
    trainer = db.query(Trainer).filter(Trainer.id == trainer_id).first()
    if not trainer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trainer not found.")
    return trainer


@router.post("", response_model=TrainerOut, status_code=status.HTTP_201_CREATED)
def create_trainer(
    payload: TrainerCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Create a new trainer profile (Admin only)."""
    email_norm = payload.email.strip().lower()
    if db.query(Trainer).filter(Trainer.email == email_norm).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A trainer with this email already exists.",
        )

    trainer = Trainer(
        name=payload.name.strip(),
        specialization=payload.specialization.strip(),
        experience_years=payload.experience_years,
        bio=payload.bio.strip(),
        email=email_norm,
        phone=payload.phone,
        image_url=payload.image_url,
        is_available=payload.is_available,
    )
    db.add(trainer)
    db.commit()
    db.refresh(trainer)
    return trainer


@router.put("/{trainer_id}", response_model=TrainerOut)
def update_trainer(
    trainer_id: int,
    payload: TrainerUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Update an existing trainer (Admin only)."""
    trainer = db.query(Trainer).filter(Trainer.id == trainer_id).first()
    if not trainer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trainer not found.")

    update_data = payload.model_dump(exclude_unset=True)
    if "email" in update_data and update_data["email"]:
        update_data["email"] = update_data["email"].strip().lower()
        conflict = (
            db.query(Trainer)
            .filter(Trainer.email == update_data["email"], Trainer.id != trainer_id)
            .first()
        )
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Another trainer already uses that email.",
            )

    for key, value in update_data.items():
        setattr(trainer, key, value)

    db.commit()
    db.refresh(trainer)
    return trainer


@router.delete("/{trainer_id}", status_code=status.HTTP_200_OK)
def delete_trainer(
    trainer_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Delete a trainer (Admin only)."""
    trainer = db.query(Trainer).filter(Trainer.id == trainer_id).first()
    if not trainer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trainer not found.")

    db.delete(trainer)
    db.commit()
    return {"message": f"Trainer {trainer_id} deleted successfully."}
