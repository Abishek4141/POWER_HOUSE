"""Contact & inquiry messages API router."""

from typing import List
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from auth import require_admin
from database import get_db
from models import ContactMessage, User
from schemas import ContactCreate, ContactOut

router = APIRouter(prefix="/api/contact", tags=["Contact"])


@router.get("", response_model=List[ContactOut])
def list_contact_messages(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Retrieve all submitted contact messages (Admin only)."""
    return (
        db.query(ContactMessage)
        .order_by(ContactMessage.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.post("", response_model=ContactOut, status_code=status.HTTP_201_CREATED)
def submit_contact_message(payload: ContactCreate, db: Session = Depends(get_db)):
    """Submit a contact, membership enquiry, trainer request, or free trial message."""
    msg = ContactMessage(
        name=payload.name.strip(),
        email=payload.email.strip().lower(),
        phone=payload.phone.strip() if payload.phone else None,
        subject=payload.subject.strip(),
        message=payload.message.strip(),
        inquiry_type=payload.inquiry_type.strip() or "general",
        status="new",
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return msg
