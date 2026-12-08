"""Workout plans CRUD API router."""

import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from auth import require_admin
from database import get_db
from models import User, WorkoutPlan
from schemas import WorkoutPlanCreate, WorkoutPlanOut, WorkoutPlanUpdate

router = APIRouter(prefix="/api/workouts", tags=["Workouts"])


def _serialize_workout(w: WorkoutPlan) -> WorkoutPlanOut:
    try:
        exercises = json.loads(w.exercises_json or "[]")
    except json.JSONDecodeError:
        exercises = []
    return WorkoutPlanOut(
        id=w.id,
        title=w.title,
        level=w.level,
        goal=w.goal,
        duration_weeks=w.duration_weeks,
        days_per_week=w.days_per_week,
        description=w.description,
        exercises=exercises,
        created_at=w.created_at,
    )


@router.get("", response_model=List[WorkoutPlanOut])
def list_workouts(
    level: Optional[str] = Query(None, max_length=40),
    goal: Optional[str] = Query(None, max_length=80),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Get structured workout plans with optional level/goal filters."""
    query = db.query(WorkoutPlan)
    if level and level.lower() != "all":
        query = query.filter(WorkoutPlan.level.ilike(f"%{level.strip()}%"))
    if goal and goal.lower() != "all":
        query = query.filter(WorkoutPlan.goal.ilike(f"%{goal.strip()}%"))
    plans = query.order_by(WorkoutPlan.id.asc()).offset(skip).limit(limit).all()
    return [_serialize_workout(w) for w in plans]


@router.get("/{workout_id}", response_model=WorkoutPlanOut)
def get_workout(workout_id: int, db: Session = Depends(get_db)):
    """Get a single workout plan by ID."""
    workout = db.query(WorkoutPlan).filter(WorkoutPlan.id == workout_id).first()
    if not workout:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workout plan not found.")
    return _serialize_workout(workout)


@router.post("", response_model=WorkoutPlanOut, status_code=status.HTTP_201_CREATED)
def create_workout(
    payload: WorkoutPlanCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Create a workout plan (Admin only)."""
    if db.query(WorkoutPlan).filter(WorkoutPlan.title == payload.title.strip()).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A workout plan with this title already exists.",
        )

    workout = WorkoutPlan(
        title=payload.title.strip(),
        level=payload.level.strip(),
        goal=payload.goal.strip(),
        duration_weeks=payload.duration_weeks,
        days_per_week=payload.days_per_week,
        description=payload.description.strip(),
        exercises_json=json.dumps(payload.exercises),
    )
    db.add(workout)
    db.commit()
    db.refresh(workout)
    return _serialize_workout(workout)


@router.put("/{workout_id}", response_model=WorkoutPlanOut)
def update_workout(
    workout_id: int,
    payload: WorkoutPlanUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Update a workout plan (Admin only)."""
    workout = db.query(WorkoutPlan).filter(WorkoutPlan.id == workout_id).first()
    if not workout:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workout plan not found.")

    update_data = payload.model_dump(exclude_unset=True)
    if "exercises" in update_data:
        workout.exercises_json = json.dumps(update_data.pop("exercises") or [])

    for key, value in update_data.items():
        setattr(workout, key, value)

    db.commit()
    db.refresh(workout)
    return _serialize_workout(workout)


@router.delete("/{workout_id}", status_code=status.HTTP_200_OK)
def delete_workout(
    workout_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Delete a workout plan (Admin only)."""
    workout = db.query(WorkoutPlan).filter(WorkoutPlan.id == workout_id).first()
    if not workout:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workout plan not found.")

    db.delete(workout)
    db.commit()
    return {"message": f"Workout plan {workout_id} deleted successfully."}
