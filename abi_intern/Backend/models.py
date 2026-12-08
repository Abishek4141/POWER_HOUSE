"""SQLAlchemy ORM models for all POWER HOUSE gym entities."""

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from database import Base


def utc_now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(180), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="member")  # 'member' or 'admin'
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    member_profile = relationship(
        "Member", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )


class Member(Base):
    __tablename__ = "members"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(180), unique=True, index=True, nullable=False)
    phone = Column(String(30), nullable=True)
    age = Column(Integer, nullable=True)
    gender = Column(String(20), nullable=True)
    height_cm = Column(Float, nullable=True)
    weight_kg = Column(Float, nullable=True)
    fitness_goal = Column(String(120), nullable=True, default="General Fitness")
    fitness_level = Column(String(40), nullable=True, default="Beginner")
    membership_status = Column(String(30), nullable=False, default="inactive")
    joined_at = Column(DateTime, default=utc_now, nullable=False)

    user = relationship("User", back_populates="member_profile")
    subscriptions = relationship(
        "MemberSubscription", back_populates="member", cascade="all, delete-orphan"
    )
    bookings = relationship(
        "ClassBooking", back_populates="member", cascade="all, delete-orphan"
    )
    workout_history = relationship(
        "WorkoutHistory", back_populates="member", cascade="all, delete-orphan"
    )
    bmi_records = relationship(
        "BMIRecord", back_populates="member", cascade="all, delete-orphan"
    )


class Trainer(Base):
    __tablename__ = "trainers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False, index=True)
    specialization = Column(String(160), nullable=False)
    experience_years = Column(Integer, nullable=False, default=5)
    bio = Column(Text, nullable=False)
    email = Column(String(180), unique=True, nullable=False)
    phone = Column(String(30), nullable=True)
    image_url = Column(String(500), nullable=True)
    is_available = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    classes = relationship("GymClass", back_populates="trainer", cascade="all, delete-orphan")


class MembershipPlan(Base):
    __tablename__ = "membership_plans"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(80), unique=True, nullable=False)
    tier = Column(String(40), nullable=False)  # Basic, Standard, Premium
    monthly_price = Column(Float, nullable=False)
    yearly_price = Column(Float, nullable=False)
    duration_days = Column(Integer, nullable=False, default=30)
    description = Column(Text, nullable=False)
    features_json = Column(Text, nullable=False, default="[]")
    is_featured = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    subscriptions = relationship(
        "MemberSubscription", back_populates="plan", cascade="all, delete-orphan"
    )


class MemberSubscription(Base):
    __tablename__ = "member_subscriptions"

    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("members.id", ondelete="CASCADE"), nullable=False)
    plan_id = Column(Integer, ForeignKey("membership_plans.id", ondelete="CASCADE"), nullable=False)
    billing_cycle = Column(String(20), nullable=False, default="monthly")  # monthly / yearly
    amount_paid = Column(Float, nullable=False)
    status = Column(String(20), nullable=False, default="active")  # active / cancelled / expired
    payment_reference = Column(String(80), nullable=False)
    start_date = Column(DateTime, default=utc_now, nullable=False)
    expiry_date = Column(DateTime, nullable=False)

    member = relationship("Member", back_populates="subscriptions")
    plan = relationship("MembershipPlan", back_populates="subscriptions")


class GymClass(Base):
    __tablename__ = "gym_classes"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(120), nullable=False)
    category = Column(String(60), nullable=False)
    trainer_id = Column(Integer, ForeignKey("trainers.id", ondelete="CASCADE"), nullable=False)
    class_date = Column(String(30), nullable=False)  # YYYY-MM-DD
    class_time = Column(String(40), nullable=False)  # e.g. 07:00 AM - 08:00 AM
    duration_minutes = Column(Integer, nullable=False, default=60)
    capacity = Column(Integer, nullable=False, default=20)
    enrolled_count = Column(Integer, nullable=False, default=0)
    intensity = Column(String(40), nullable=False, default="Moderate")
    description = Column(Text, nullable=True)

    trainer = relationship("Trainer", back_populates="classes")
    bookings = relationship(
        "ClassBooking", back_populates="gym_class", cascade="all, delete-orphan"
    )


class ClassBooking(Base):
    __tablename__ = "class_bookings"
    __table_args__ = (
        UniqueConstraint("member_id", "class_id", name="uq_member_class_booking"),
    )

    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("members.id", ondelete="CASCADE"), nullable=False)
    class_id = Column(Integer, ForeignKey("gym_classes.id", ondelete="CASCADE"), nullable=False)
    booking_status = Column(String(30), nullable=False, default="confirmed")
    notes = Column(String(255), nullable=True)
    booked_at = Column(DateTime, default=utc_now, nullable=False)

    member = relationship("Member", back_populates="bookings")
    gym_class = relationship("GymClass", back_populates="bookings")


class WorkoutPlan(Base):
    __tablename__ = "workout_plans"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(140), unique=True, nullable=False)
    level = Column(String(40), nullable=False)  # Beginner, Intermediate, Advanced
    goal = Column(String(80), nullable=False)  # Muscle Building, Fat Loss, Strength, General
    duration_weeks = Column(Integer, nullable=False, default=8)
    days_per_week = Column(Integer, nullable=False, default=4)
    description = Column(Text, nullable=False)
    exercises_json = Column(Text, nullable=False, default="[]")
    created_at = Column(DateTime, default=utc_now, nullable=False)


class WorkoutHistory(Base):
    __tablename__ = "workout_history"

    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("members.id", ondelete="CASCADE"), nullable=False)
    workout_plan_id = Column(Integer, ForeignKey("workout_plans.id", ondelete="SET NULL"), nullable=True)
    workout_title = Column(String(140), nullable=False)
    duration_minutes = Column(Integer, nullable=False, default=45)
    calories_burned = Column(Integer, nullable=True, default=320)
    notes = Column(String(255), nullable=True)
    completed_at = Column(DateTime, default=utc_now, nullable=False)

    member = relationship("Member", back_populates="workout_history")


class BMIRecord(Base):
    __tablename__ = "bmi_records"

    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("members.id", ondelete="CASCADE"), nullable=False)
    height_cm = Column(Float, nullable=False)
    weight_kg = Column(Float, nullable=False)
    bmi_value = Column(Float, nullable=False)
    category = Column(String(50), nullable=False)
    recorded_at = Column(DateTime, default=utc_now, nullable=False)

    member = relationship("Member", back_populates="bmi_records")


class ContactMessage(Base):
    __tablename__ = "contact_messages"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(180), nullable=False)
    phone = Column(String(30), nullable=True)
    subject = Column(String(160), nullable=False)
    message = Column(Text, nullable=False)
    inquiry_type = Column(String(40), nullable=False, default="general")
    status = Column(String(30), nullable=False, default="new")
    created_at = Column(DateTime, default=utc_now, nullable=False)
