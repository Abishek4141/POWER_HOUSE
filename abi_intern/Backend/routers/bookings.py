"""Class bookings CRUD API router."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from auth import get_current_user, get_or_create_member_profile
from database import get_db
from models import ClassBooking, GymClass, Member, User
from schemas import BookingCreate, BookingOut, BookingUpdate

router = APIRouter(prefix="/api/bookings", tags=["Bookings"])


def _serialize_booking(b: ClassBooking) -> BookingOut:
    return BookingOut(
        id=b.id,
        member_id=b.member_id,
        member_name=b.member.full_name if b.member else None,
        class_id=b.class_id,
        class_title=b.gym_class.title if b.gym_class else None,
        class_date=b.gym_class.class_date if b.gym_class else None,
        class_time=b.gym_class.class_time if b.gym_class else None,
        booking_status=b.booking_status,
        notes=b.notes,
        booked_at=b.booked_at,
    )


@router.get("", response_model=List[BookingOut])
def list_bookings(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return bookings (all for Admin, own bookings for Member)."""
    query = db.query(ClassBooking)
    if current_user.role != "admin":
        member = get_or_create_member_profile(db, current_user)
        query = query.filter(ClassBooking.member_id == member.id)
    bookings = query.order_by(ClassBooking.booked_at.desc()).offset(skip).limit(limit).all()
    return [_serialize_booking(b) for b in bookings]


@router.get("/{booking_id}", response_model=BookingOut)
def get_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return a single booking by ID."""
    booking = db.query(ClassBooking).filter(ClassBooking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")
    if current_user.role != "admin":
        member = get_or_create_member_profile(db, current_user)
        if booking.member_id != member.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this booking.")
    return _serialize_booking(booking)


@router.post("", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def create_booking(
    payload: BookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Book an available seat in a gym class."""
    gym_class = db.query(GymClass).filter(GymClass.id == payload.class_id).first()
    if not gym_class:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Gym class not found.")

    if current_user.role == "admin" and payload.member_id:
        member = db.query(Member).filter(Member.id == payload.member_id).first()
        if not member:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found.")
    else:
        member = get_or_create_member_profile(db, current_user)

    existing = (
        db.query(ClassBooking)
        .filter(
            ClassBooking.member_id == member.id,
            ClassBooking.class_id == gym_class.id,
        )
        .first()
    )
    if existing and existing.booking_status == "confirmed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already booked a seat in this class.",
        )

    if gym_class.enrolled_count >= gym_class.capacity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This class is currently full.",
        )

    if existing and existing.booking_status == "cancelled":
        existing.booking_status = "confirmed"
        existing.notes = payload.notes
        booking = existing
    else:
        booking = ClassBooking(
            member_id=member.id,
            class_id=gym_class.id,
            booking_status="confirmed",
            notes=payload.notes,
        )
        db.add(booking)

    gym_class.enrolled_count += 1
    db.commit()
    db.refresh(booking)
    return _serialize_booking(booking)


@router.put("/{booking_id}", response_model=BookingOut)
def update_booking(
    booking_id: int,
    payload: BookingUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update booking status or notes."""
    booking = db.query(ClassBooking).filter(ClassBooking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")

    if current_user.role != "admin":
        member = get_or_create_member_profile(db, current_user)
        if booking.member_id != member.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to modify this booking.")

    old_status = booking.booking_status
    update_data = payload.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(booking, key, value)

    if old_status == "confirmed" and booking.booking_status == "cancelled" and booking.gym_class:
        booking.gym_class.enrolled_count = max(0, booking.gym_class.enrolled_count - 1)
    elif old_status == "cancelled" and booking.booking_status == "confirmed" and booking.gym_class:
        if booking.gym_class.enrolled_count >= booking.gym_class.capacity:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Class is full.")
        booking.gym_class.enrolled_count += 1

    db.commit()
    db.refresh(booking)
    return _serialize_booking(booking)


@router.delete("/{booking_id}", status_code=status.HTTP_200_OK)
def delete_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Cancel and remove a class booking."""
    booking = db.query(ClassBooking).filter(ClassBooking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")

    if current_user.role != "admin":
        member = get_or_create_member_profile(db, current_user)
        if booking.member_id != member.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to cancel this booking.")

    if booking.booking_status == "confirmed" and booking.gym_class:
        booking.gym_class.enrolled_count = max(0, booking.gym_class.enrolled_count - 1)

    db.delete(booking)
    db.commit()
    return {"message": f"Booking {booking_id} cancelled successfully."}
