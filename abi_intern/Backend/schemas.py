"""Pydantic v2 request and response schemas for POWER HOUSE APIs."""

from datetime import datetime
from typing import Any, List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ==============================================================================
# AUTHENTICATION SCHEMAS
# ==============================================================================
class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    phone: Optional[str] = Field(default=None, max_length=30)
    fitness_goal: Optional[str] = Field(default="General Fitness", max_length=120)
    fitness_level: Optional[str] = Field(default="Beginner", max_length=40)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ==============================================================================
# MEMBER SCHEMAS
# ==============================================================================
class MemberBase(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    phone: Optional[str] = Field(default=None, max_length=30)
    age: Optional[int] = Field(default=None, ge=13, le=110)
    gender: Optional[str] = Field(default=None, max_length=20)
    height_cm: Optional[float] = Field(default=None, ge=80, le=260)
    weight_kg: Optional[float] = Field(default=None, ge=25, le=350)
    fitness_goal: Optional[str] = Field(default="General Fitness", max_length=120)
    fitness_level: Optional[str] = Field(default="Beginner", max_length=40)


class MemberCreate(MemberBase):
    membership_status: Optional[str] = Field(default="inactive", max_length=30)


class MemberUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=30)
    age: Optional[int] = Field(default=None, ge=13, le=110)
    gender: Optional[str] = Field(default=None, max_length=20)
    height_cm: Optional[float] = Field(default=None, ge=80, le=260)
    weight_kg: Optional[float] = Field(default=None, ge=25, le=350)
    fitness_goal: Optional[str] = Field(default=None, max_length=120)
    fitness_level: Optional[str] = Field(default=None, max_length=40)
    membership_status: Optional[str] = Field(default=None, max_length=30)


class MemberOut(MemberBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: Optional[int] = None
    membership_status: str
    joined_at: datetime


# ==============================================================================
# TRAINER SCHEMAS
# ==============================================================================
class TrainerBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    specialization: str = Field(..., min_length=2, max_length=160)
    experience_years: int = Field(..., ge=0, le=60)
    bio: str = Field(..., min_length=10, max_length=1500)
    email: EmailStr
    phone: Optional[str] = Field(default=None, max_length=30)
    image_url: Optional[str] = Field(default=None, max_length=500)
    is_available: bool = True


class TrainerCreate(TrainerBase):
    pass


class TrainerUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    specialization: Optional[str] = Field(default=None, min_length=2, max_length=160)
    experience_years: Optional[int] = Field(default=None, ge=0, le=60)
    bio: Optional[str] = Field(default=None, min_length=10, max_length=1500)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=30)
    image_url: Optional[str] = Field(default=None, max_length=500)
    is_available: Optional[bool] = None


class TrainerOut(TrainerBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


# ==============================================================================
# MEMBERSHIP PLAN & SUBSCRIPTION SCHEMAS
# ==============================================================================
class MembershipPlanBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    tier: str = Field(..., min_length=2, max_length=40)
    monthly_price: float = Field(..., gt=0, le=10000)
    yearly_price: float = Field(..., gt=0, le=100000)
    duration_days: int = Field(default=30, ge=1, le=3650)
    description: str = Field(..., min_length=5, max_length=500)
    features: List[str] = Field(default_factory=list)
    is_featured: bool = False


class MembershipPlanCreate(MembershipPlanBase):
    pass


class MembershipPlanUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    tier: Optional[str] = Field(default=None, min_length=2, max_length=40)
    monthly_price: Optional[float] = Field(default=None, gt=0, le=10000)
    yearly_price: Optional[float] = Field(default=None, gt=0, le=100000)
    duration_days: Optional[int] = Field(default=None, ge=1, le=3650)
    description: Optional[str] = Field(default=None, min_length=5, max_length=500)
    features: Optional[List[str]] = None
    is_featured: Optional[bool] = None


class MembershipPlanOut(BaseModel):
    id: int
    name: str
    tier: str
    monthly_price: float
    yearly_price: float
    duration_days: int
    description: str
    features: List[str]
    is_featured: bool
    created_at: datetime


class SelectMembershipRequest(BaseModel):
    plan_id: int = Field(..., ge=1)
    billing_cycle: str = Field(default="monthly", pattern="^(monthly|yearly)$")


class SubscriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    member_id: int
    plan_id: int
    plan_name: Optional[str] = None
    billing_cycle: str
    amount_paid: float
    status: str
    payment_reference: str
    start_date: datetime
    expiry_date: datetime


# ==============================================================================
# GYM CLASS & BOOKING SCHEMAS
# ==============================================================================
class GymClassBase(BaseModel):
    title: str = Field(..., min_length=2, max_length=120)
    category: str = Field(..., min_length=2, max_length=60)
    trainer_id: int = Field(..., ge=1)
    class_date: str = Field(..., min_length=8, max_length=30)
    class_time: str = Field(..., min_length=4, max_length=40)
    duration_minutes: int = Field(default=60, ge=15, le=240)
    capacity: int = Field(default=20, ge=1, le=200)
    intensity: str = Field(default="Moderate", max_length=40)
    description: Optional[str] = Field(default=None, max_length=600)


class GymClassCreate(GymClassBase):
    pass


class GymClassUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=120)
    category: Optional[str] = Field(default=None, min_length=2, max_length=60)
    trainer_id: Optional[int] = Field(default=None, ge=1)
    class_date: Optional[str] = Field(default=None, min_length=8, max_length=30)
    class_time: Optional[str] = Field(default=None, min_length=4, max_length=40)
    duration_minutes: Optional[int] = Field(default=None, ge=15, le=240)
    capacity: Optional[int] = Field(default=None, ge=1, le=200)
    intensity: Optional[str] = Field(default=None, max_length=40)
    description: Optional[str] = Field(default=None, max_length=600)


class GymClassOut(GymClassBase):
    id: int
    enrolled_count: int
    available_seats: int
    trainer_name: Optional[str] = None


class BookingCreate(BaseModel):
    class_id: int = Field(..., ge=1)
    member_id: Optional[int] = Field(default=None, ge=1)
    notes: Optional[str] = Field(default=None, max_length=255)


class BookingUpdate(BaseModel):
    booking_status: Optional[str] = Field(default=None, pattern="^(confirmed|cancelled)$")
    notes: Optional[str] = Field(default=None, max_length=255)


class BookingOut(BaseModel):
    id: int
    member_id: int
    member_name: Optional[str] = None
    class_id: int
    class_title: Optional[str] = None
    class_date: Optional[str] = None
    class_time: Optional[str] = None
    booking_status: str
    notes: Optional[str] = None
    booked_at: datetime


# ==============================================================================
# WORKOUT PLAN, WORKOUT HISTORY & BMI SCHEMAS
# ==============================================================================
class WorkoutPlanBase(BaseModel):
    title: str = Field(..., min_length=3, max_length=140)
    level: str = Field(..., min_length=3, max_length=40)
    goal: str = Field(..., min_length=3, max_length=80)
    duration_weeks: int = Field(default=8, ge=1, le=52)
    days_per_week: int = Field(default=4, ge=1, le=7)
    description: str = Field(..., min_length=10, max_length=1000)
    exercises: List[str] = Field(default_factory=list)


class WorkoutPlanCreate(WorkoutPlanBase):
    pass


class WorkoutPlanUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=140)
    level: Optional[str] = Field(default=None, min_length=3, max_length=40)
    goal: Optional[str] = Field(default=None, min_length=3, max_length=80)
    duration_weeks: Optional[int] = Field(default=None, ge=1, le=52)
    days_per_week: Optional[int] = Field(default=None, ge=1, le=7)
    description: Optional[str] = Field(default=None, min_length=10, max_length=1000)
    exercises: Optional[List[str]] = None


class WorkoutPlanOut(WorkoutPlanBase):
    id: int
    created_at: datetime


class WorkoutLogCreate(BaseModel):
    workout_plan_id: Optional[int] = Field(default=None, ge=1)
    workout_title: str = Field(..., min_length=2, max_length=140)
    duration_minutes: int = Field(default=45, ge=5, le=300)
    calories_burned: Optional[int] = Field(default=300, ge=10, le=4000)
    notes: Optional[str] = Field(default=None, max_length=255)


class WorkoutLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    member_id: int
    workout_plan_id: Optional[int] = None
    workout_title: str
    duration_minutes: int
    calories_burned: Optional[int] = None
    notes: Optional[str] = None
    completed_at: datetime


class BMICreate(BaseModel):
    height_cm: float = Field(..., ge=80, le=260)
    weight_kg: float = Field(..., ge=25, le=350)


class BMIRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    member_id: int
    height_cm: float
    weight_kg: float
    bmi_value: float
    category: str
    recorded_at: datetime


# ==============================================================================
# CONTACT & CHATBOT SCHEMAS
# ==============================================================================
class ContactCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    phone: Optional[str] = Field(default=None, max_length=30)
    subject: str = Field(..., min_length=2, max_length=160)
    message: str = Field(..., min_length=5, max_length=2000)
    inquiry_type: str = Field(default="general", max_length=40)


class ContactOut(ContactCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    created_at: datetime


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    history: Optional[List[dict[str, Any]]] = None


class ChatResponse(BaseModel):
    reply: str
    mode: str
    provider: str
