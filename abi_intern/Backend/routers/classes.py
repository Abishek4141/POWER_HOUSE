"""Gym classes CRUD API router."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from auth import require_admin
from database import get_db
from models import GymClass, Trainer, User
from schemas import GymClassCreate, GymClassOut, GymClassUpdate

router = APIRouter(prefix="/api/classes", tags=["Classes"])


def _serialize_class(c: GymClass) -> GymClassOut:
    available = max(0, c.capacity - c.enrolled_count)
    return GymClassOut(
        id=c.id,
        title=c.title,
        category=c.category,
        trainer_id=c.trainer_id,
        class_date=c.class_date,
        class_time=c.class_time,
        duration_minutes=c.duration_minutes,
        capacity=c.capacity,
        enrolled_count=c.enrolled_count,
        available_seats=available,
        intensity=c.intensity,
        description=c.description,
        trainer_name=c.trainer.name if c.trainer else None,
    )


@router.get("", response_model=List[GymClassOut])
def list_classes(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    category: Optional[str] = Query(None, max_length=60),
    q: Optional[str] = Query(None, max_length=100),
    db: Session = Depends(get_db),
):
    """Return scheduled gym classes with live seat availability."""
    query = db.query(GymClass)
    if category and category.lower() != "all":
        query = query.filter(GymClass.category.ilike(f"%{category.strip()}%"))
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            (GymClass.title.ilike(like)) | (GymClass.category.ilike(like))
        )
    classes = query.order_by(GymClass.class_date.asc(), GymClass.id.asc()).offset(skip).limit(limit).all()
    return [_serialize_class(c) for c in classes]


@router.get("/{class_id}", response_model=GymClassOut)
def get_class(class_id: int, db: Session = Depends(get_db)):
    """Return a single gym class by ID."""
    gym_class = db.query(GymClass).filter(GymClass.id == class_id).first()
    if not gym_class:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found.")
    return _serialize_class(gym_class)


@router.post("", response_model=GymClassOut, status_code=status.HTTP_201_CREATED)
def create_class(
    payload: GymClassCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Schedule a new gym class (Admin only)."""
    trainer = db.query(Trainer).filter(Trainer.id == payload.trainer_id).first()
    if not trainer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assigned trainer not found.")

    gym_class = GymClass(
        title=payload.title.strip(),
        category=payload.category.strip(),
        trainer_id=payload.trainer_id,
        class_date=payload.class_date.strip(),
        class_time=payload.class_time.strip(),
        duration_minutes=payload.duration_minutes,
        capacity=payload.capacity,
        enrolled_count=0,
        intensity=payload.intensity.strip(),
        description=payload.description,
    )
    db.add(gym_class)
    db.commit()
    db.refresh(gym_class)
    return _serialize_class(gym_class)


@router.put("/{class_id}", response_model=GymClassOut)
def update_class(
    class_id: int,
    payload: GymClassUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Update a gym class (Admin only)."""
    gym_class = db.query(GymClass).filter(GymClass.id == class_id).first()
    if not gym_class:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found.")

    update_data = payload.model_dump(exclude_unset=True)
    if "trainer_id" in update_data:
        if not db.query(Trainer).filter(Trainer.id == update_data["trainer_id"]).first():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trainer not found.")

    for key, value in update_data.items():
        setattr(gym_class, key, value)

    db.commit()
    db.refresh(gym_class)
    return _serialize_class(gym_class)


@router.delete("/{class_id}", status_code=status.HTTP_200_OK)
def delete_class(
    class_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Delete a gym class (Admin only)."""
    gym_class = db.query(GymClass).filter(GymClass.id == class_id).first()
    if not gym_class:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found.")

    db.delete(gym_class)
    db.commit()
    return {"message": f"Class {class_id} deleted successfully."}
