"""Membership plans CRUD and simulated member subscription checkout router."""

import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from auth import get_current_user, get_or_create_member_profile, require_admin
from database import get_db
from models import MembershipPlan, MemberSubscription, User
from schemas import (
    MembershipPlanCreate,
    MembershipPlanOut,
    MembershipPlanUpdate,
    SelectMembershipRequest,
    SubscriptionOut,
)

router = APIRouter(prefix="/api/memberships", tags=["Memberships"])


def _serialize_plan(plan: MembershipPlan) -> MembershipPlanOut:
    try:
        features = json.loads(plan.features_json or "[]")
    except json.JSONDecodeError:
        features = []
    return MembershipPlanOut(
        id=plan.id,
        name=plan.name,
        tier=plan.tier,
        monthly_price=plan.monthly_price,
        yearly_price=plan.yearly_price,
        duration_days=plan.duration_days,
        description=plan.description,
        features=features,
        is_featured=plan.is_featured,
        created_at=plan.created_at,
    )


@router.get("", response_model=List[MembershipPlanOut])
def list_plans(db: Session = Depends(get_db)):
    """Return all membership plans."""
    plans = db.query(MembershipPlan).order_by(MembershipPlan.monthly_price.asc()).all()
    return [_serialize_plan(p) for p in plans]


@router.get("/{plan_id}", response_model=MembershipPlanOut)
def get_plan(plan_id: int, db: Session = Depends(get_db)):
    """Return a single membership plan by ID."""
    plan = db.query(MembershipPlan).filter(MembershipPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Membership plan not found.")
    return _serialize_plan(plan)


@router.post("", response_model=MembershipPlanOut, status_code=status.HTTP_201_CREATED)
def create_plan(
    payload: MembershipPlanCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Create a membership plan (Admin only)."""
    if db.query(MembershipPlan).filter(MembershipPlan.name == payload.name.strip()).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A membership plan with this name already exists.",
        )

    plan = MembershipPlan(
        name=payload.name.strip(),
        tier=payload.tier.strip(),
        monthly_price=payload.monthly_price,
        yearly_price=payload.yearly_price,
        duration_days=payload.duration_days,
        description=payload.description.strip(),
        features_json=json.dumps(payload.features),
        is_featured=payload.is_featured,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return _serialize_plan(plan)


@router.put("/{plan_id}", response_model=MembershipPlanOut)
def update_plan(
    plan_id: int,
    payload: MembershipPlanUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Update a membership plan (Admin only)."""
    plan = db.query(MembershipPlan).filter(MembershipPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Membership plan not found.")

    update_data = payload.model_dump(exclude_unset=True)
    if "features" in update_data:
        plan.features_json = json.dumps(update_data.pop("features") or [])

    for key, value in update_data.items():
        setattr(plan, key, value)

    db.commit()
    db.refresh(plan)
    return _serialize_plan(plan)


@router.delete("/{plan_id}", status_code=status.HTTP_200_OK)
def delete_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Delete a membership plan (Admin only)."""
    plan = db.query(MembershipPlan).filter(MembershipPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Membership plan not found.")

    db.delete(plan)
    db.commit()
    return {"message": f"Membership plan {plan_id} deleted successfully."}


@router.post("/select", response_model=SubscriptionOut, status_code=status.HTTP_201_CREATED)
def select_membership_plan(
    payload: SelectMembershipRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Simulated checkout: assign selected membership plan to the logged-in member."""
    plan = db.query(MembershipPlan).filter(MembershipPlan.id == payload.plan_id).first()
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected plan not found.")

    member = get_or_create_member_profile(db, current_user)

    # Mark any previous active subscriptions as superseded/cancelled
    prev_subs = (
        db.query(MemberSubscription)
        .filter(MemberSubscription.member_id == member.id, MemberSubscription.status == "active")
        .all()
    )
    for sub in prev_subs:
        sub.status = "cancelled"

    is_yearly = payload.billing_cycle == "yearly"
    amount = plan.yearly_price if is_yearly else plan.monthly_price
    days = 365 if is_yearly else plan.duration_days
    now = datetime.now(timezone.utc)
    expiry = now + timedelta(days=days)

    subscription = MemberSubscription(
        member_id=member.id,
        plan_id=plan.id,
        billing_cycle=payload.billing_cycle,
        amount_paid=amount,
        status="active",
        payment_reference=f"SIM-{uuid.uuid4().hex[:10].upper()}",
        start_date=now,
        expiry_date=expiry,
    )
    member.membership_status = "active"
    db.add(subscription)
    db.commit()
    db.refresh(subscription)

    return SubscriptionOut(
        id=subscription.id,
        member_id=subscription.member_id,
        plan_id=subscription.plan_id,
        plan_name=plan.name,
        billing_cycle=subscription.billing_cycle,
        amount_paid=subscription.amount_paid,
        status=subscription.status,
        payment_reference=subscription.payment_reference,
        start_date=subscription.start_date,
        expiry_date=subscription.expiry_date,
    )
