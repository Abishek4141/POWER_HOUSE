"""Member Dashboard & Admin Dashboard analytics/action endpoints."""

import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from auth import get_current_user, get_or_create_member_profile, require_admin
from database import get_db
from models import (
    BMIRecord,
    ClassBooking,
    ContactMessage,
    GymClass,
    Member,
    MemberSubscription,
    MembershipPlan,
    Trainer,
    User,
    WorkoutHistory,
    WorkoutPlan,
)
from schemas import (
    BMICreate,
    BMIRecordOut,
    MemberOut,
    MemberUpdate,
    WorkoutLogCreate,
    WorkoutLogOut,
)

router = APIRouter(prefix="/api/dashboard", tags=["Dashboards"])


def _bmi_category(bmi: float) -> str:
    if bmi < 18.5:
        return "Underweight"
    if bmi < 25:
        return "Normal Weight"
    if bmi < 30:
        return "Overweight"
    return "Obese Range"


@router.get("/me")
def get_member_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Aggregate all database-backed data for the Member Dashboard."""
    member = get_or_create_member_profile(db, current_user)

    active_sub = (
        db.query(MemberSubscription)
        .filter(MemberSubscription.member_id == member.id, MemberSubscription.status == "active")
        .order_by(MemberSubscription.start_date.desc())
        .first()
    )
    sub_data = None
    if active_sub:
        sub_data = {
            "id": active_sub.id,
            "plan_id": active_sub.plan_id,
            "plan_name": active_sub.plan.name if active_sub.plan else "Membership",
            "billing_cycle": active_sub.billing_cycle,
            "amount_paid": active_sub.amount_paid,
            "status": active_sub.status,
            "payment_reference": active_sub.payment_reference,
            "start_date": active_sub.start_date,
            "expiry_date": active_sub.expiry_date,
        }

    bookings = (
        db.query(ClassBooking)
        .filter(ClassBooking.member_id == member.id)
        .order_by(ClassBooking.booked_at.desc())
        .all()
    )
    bookings_data = [
        {
            "id": b.id,
            "class_id": b.class_id,
            "class_title": b.gym_class.title if b.gym_class else "Class",
            "class_date": b.gym_class.class_date if b.gym_class else None,
            "class_time": b.gym_class.class_time if b.gym_class else None,
            "trainer_name": b.gym_class.trainer.name if (b.gym_class and b.gym_class.trainer) else None,
            "booking_status": b.booking_status,
            "booked_at": b.booked_at,
        }
        for b in bookings
    ]

    workout_history = (
        db.query(WorkoutHistory)
        .filter(WorkoutHistory.member_id == member.id)
        .order_by(WorkoutHistory.completed_at.desc())
        .limit(20)
        .all()
    )

    bmi_records = (
        db.query(BMIRecord)
        .filter(BMIRecord.member_id == member.id)
        .order_by(BMIRecord.recorded_at.desc())
        .limit(15)
        .all()
    )

    # Personal recommended workout plan matched by member's fitness_goal or level
    goal = (member.fitness_goal or "").strip()
    recommended = (
        db.query(WorkoutPlan)
        .filter(WorkoutPlan.goal.ilike(f"%{goal}%"))
        .first()
        or db.query(WorkoutPlan).order_by(WorkoutPlan.id.asc()).first()
    )
    rec_plan = None
    if recommended:
        try:
            exercises = json.loads(recommended.exercises_json or "[]")
        except json.JSONDecodeError:
            exercises = []
        rec_plan = {
            "id": recommended.id,
            "title": recommended.title,
            "level": recommended.level,
            "goal": recommended.goal,
            "duration_weeks": recommended.duration_weeks,
            "days_per_week": recommended.days_per_week,
            "description": recommended.description,
            "exercises": exercises,
        }

    return {
        "user": {
            "id": current_user.id,
            "full_name": current_user.full_name,
            "email": current_user.email,
            "role": current_user.role,
        },
        "member": MemberOut.model_validate(member),
        "active_subscription": sub_data,
        "bookings": bookings_data,
        "workout_history": [WorkoutLogOut.model_validate(w) for w in workout_history],
        "bmi_records": [BMIRecordOut.model_validate(r) for r in bmi_records],
        "recommended_workout_plan": rec_plan,
    }


@router.put("/profile", response_model=MemberOut)
def update_my_profile(
    payload: MemberUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update the logged-in member's profile and fitness goals."""
    member = get_or_create_member_profile(db, current_user)
    update_data = payload.model_dump(exclude_unset=True)
    update_data.pop("membership_status", None)

    for key, value in update_data.items():
        setattr(member, key, value)
    if "full_name" in update_data and update_data["full_name"]:
        current_user.full_name = update_data["full_name"]

    db.commit()
    db.refresh(member)
    return MemberOut.model_validate(member)


@router.post("/bmi", response_model=BMIRecordOut, status_code=status.HTTP_201_CREATED)
def record_bmi(
    payload: BMICreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Calculate and persist a BMI record in SQLite for the logged-in member."""
    member = get_or_create_member_profile(db, current_user)
    bmi_val = round(payload.weight_kg / ((payload.height_cm / 100.0) ** 2), 1)
    cat = _bmi_category(bmi_val)

    member.height_cm = payload.height_cm
    member.weight_kg = payload.weight_kg

    record = BMIRecord(
        member_id=member.id,
        height_cm=payload.height_cm,
        weight_kg=payload.weight_kg,
        bmi_value=bmi_val,
        category=cat,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.post("/workouts/log", response_model=WorkoutLogOut, status_code=status.HTTP_201_CREATED)
def log_workout_session(
    payload: WorkoutLogCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Log a completed workout session to member workout history."""
    member = get_or_create_member_profile(db, current_user)
    if payload.workout_plan_id:
        plan = db.query(WorkoutPlan).filter(WorkoutPlan.id == payload.workout_plan_id).first()
        if not plan:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workout plan not found.")

    entry = WorkoutHistory(
        member_id=member.id,
        workout_plan_id=payload.workout_plan_id,
        workout_title=payload.workout_title.strip(),
        duration_minutes=payload.duration_minutes,
        calories_burned=payload.calories_burned,
        notes=payload.notes,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


@router.get("/admin/overview")
def get_admin_overview(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Admin-only statistics summary across members, subscriptions, trainers, classes, and messages."""
    total_members = db.query(Member).count()
    active_members = db.query(Member).filter(Member.membership_status == "active").count()
    total_trainers = db.query(Trainer).count()
    total_classes = db.query(GymClass).count()
    total_bookings = db.query(ClassBooking).filter(ClassBooking.booking_status == "confirmed").count()
    total_messages = db.query(ContactMessage).count()
    active_subs = db.query(MemberSubscription).filter(MemberSubscription.status == "active").all()
    estimated_revenue = round(sum(s.amount_paid for s in active_subs), 2)

    plans = db.query(MembershipPlan).all()
    plan_breakdown = []
    for p in plans:
        count = (
            db.query(MemberSubscription)
            .filter(MemberSubscription.plan_id == p.id, MemberSubscription.status == "active")
            .count()
        )
        plan_breakdown.append({"plan_id": p.id, "plan_name": p.name, "active_subscribers": count})

    return {
        "total_members": total_members,
        "active_members": active_members,
        "total_trainers": total_trainers,
        "total_classes": total_classes,
        "confirmed_bookings": total_bookings,
        "contact_messages_count": total_messages,
        "active_subscriptions": len(active_subs),
        "simulated_revenue_total": estimated_revenue,
        "plan_breakdown": plan_breakdown,
    }


@router.get("/public-stats")
def get_public_stats(db: Session = Depends(get_db)):
    """Public live gym counts from SQLite for the home page statistics."""
    return {
        "total_members": db.query(Member).count(),
        "total_trainers": db.query(Trainer).count(),
        "total_classes": db.query(GymClass).count(),
        "total_workouts": db.query(WorkoutPlan).count(),
        "total_plans": db.query(MembershipPlan).count(),
    }
