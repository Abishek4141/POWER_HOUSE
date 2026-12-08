"""Idempotent initial database seeding for POWER HOUSE."""

import json
import os
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from auth import hash_password
from models import (
    GymClass,
    Member,
    MembershipPlan,
    Trainer,
    User,
    WorkoutPlan,
)


def seed_initial_data(db: Session) -> None:
    """Populate initial gym data once without duplicating rows across restarts."""
    # 1. Trainers
    if db.query(Trainer).count() == 0:
        trainers = [
            Trainer(
                name="Marcus Vance",
                specialization="Strength & Bodybuilding",
                experience_years=12,
                bio="CSCS-certified strength strategist specializing in compound biomechanics, lean hypertrophy, and progressive overload.",
                email="marcus.vance@powerhouse.example",
                phone="+1-555-0101",
                image_url="https://images.unsplash.com/photo-1567013127542-490d757e51fc?auto=format&fit=crop&w=700&q=80",
                is_available=True,
            ),
            Trainer(
                name="Elena Rostova",
                specialization="HIIT, Fat Loss & Functional Conditioning",
                experience_years=9,
                bio="Former national track athlete crafting high-energy metabolic circuits and sustainable fat-loss programs.",
                email="elena.rostova@powerhouse.example",
                phone="+1-555-0102",
                image_url="https://images.unsplash.com/photo-1594381898411-846e7d193883?auto=format&fit=crop&w=700&q=80",
                is_available=True,
            ),
            Trainer(
                name="Vikram Nair",
                specialization="CrossFit & Athletic Performance",
                experience_years=10,
                bio="CrossFit Level 3 coach focused on explosive power, Olympic lifting technique, and competitive endurance.",
                email="vikram.nair@powerhouse.example",
                phone="+1-555-0103",
                image_url="https://images.unsplash.com/photo-1534367507873-d2d7e24c797f?auto=format&fit=crop&w=700&q=80",
                is_available=True,
            ),
            Trainer(
                name="Maya Lin",
                specialization="Power Yoga, Mobility & Recovery",
                experience_years=8,
                bio="Integrates athletic mobility flows, breathwork, and injury-prevention recovery for total athletic longevity.",
                email="maya.lin@powerhouse.example",
                phone="+1-555-0104",
                image_url="https://images.unsplash.com/photo-1518611012118-696072aa579a?auto=format&fit=crop&w=700&q=80",
                is_available=True,
            ),
        ]
        db.add_all(trainers)
        db.commit()

    # 2. Membership Plans (Basic, Standard, Premium)
    if db.query(MembershipPlan).count() == 0:
        plans = [
            MembershipPlan(
                name="Basic",
                tier="Basic",
                monthly_price=49.0,
                yearly_price=449.0,
                duration_days=30,
                description="Essential gym floor access for independent strength and cardio training.",
                features_json=json.dumps([
                    "Full Weight & Cardio Floor Access",
                    "Luxury Locker & Shower Suites",
                    "1 Onboarding Fitness Assessment",
                    "BENZ AI Fitness Assistant Access",
                ]),
                is_featured=False,
            ),
            MembershipPlan(
                name="Standard",
                tier="Standard",
                monthly_price=79.0,
                yearly_price=749.0,
                duration_days=30,
                description="Complete floor access plus unlimited group classes and body composition scans.",
                features_json=json.dumps([
                    "Everything in Basic Membership",
                    "Unlimited HIIT, CrossFit, Cardio & Yoga Classes",
                    "Bi-Monthly Body Composition & BMI Tracking",
                    "Structured Workout & Nutrition Blueprints",
                ]),
                is_featured=True,
            ),
            MembershipPlan(
                name="Premium",
                tier="Premium",
                monthly_price=129.0,
                yearly_price=1199.0,
                duration_days=30,
                description="VIP all-access transformation tier with personal coaching and priority class booking.",
                features_json=json.dumps([
                    "Everything in Standard Membership",
                    "4 Dedicated 1-on-1 Personal Training Sessions / Month",
                    "Weekly Nutrition & Macro Check-Ins",
                    "Priority Class Reservation & Weekend Guest Passes",
                ]),
                is_featured=False,
            ),
        ]
        db.add_all(plans)
        db.commit()

    # 3. Gym Classes
    if db.query(GymClass).count() == 0:
        trainers = db.query(Trainer).order_by(Trainer.id).all()
        if trainers:
            t_map = {t.name: t.id for t in trainers}
            first_id = trainers[0].id
            today = datetime.now(timezone.utc).date()

            classes = [
                GymClass(
                    title="Barbell Strength Foundations",
                    category="Strength Training",
                    trainer_id=t_map.get("Marcus Vance", first_id),
                    class_date=(today + timedelta(days=1)).isoformat(),
                    class_time="06:30 AM - 07:30 AM",
                    duration_minutes=60,
                    capacity=18,
                    enrolled_count=4,
                    intensity="High",
                    description="Compound barbell squat, press, and deadlift mechanics coached with progressive loading.",
                ),
                GymClass(
                    title="HIIT Metabolic Burn",
                    category="Fat Loss",
                    trainer_id=t_map.get("Elena Rostova", first_id),
                    class_date=(today + timedelta(days=1)).isoformat(),
                    class_time="06:00 PM - 06:50 PM",
                    duration_minutes=50,
                    capacity=22,
                    enrolled_count=7,
                    intensity="High",
                    description="High-intensity intervals using battle ropes, kettlebells, and sprint ergs.",
                ),
                GymClass(
                    title="CrossFit Athletic WOD",
                    category="CrossFit",
                    trainer_id=t_map.get("Vikram Nair", first_id),
                    class_date=(today + timedelta(days=2)).isoformat(),
                    class_time="07:00 AM - 08:00 AM",
                    duration_minutes=60,
                    capacity=16,
                    enrolled_count=5,
                    intensity="Very High",
                    description="Scalable functional conditioning combining Olympic lifts, sleds, and metcons.",
                ),
                GymClass(
                    title="Power Yoga & Deep Mobility",
                    category="Yoga",
                    trainer_id=t_map.get("Maya Lin", first_id),
                    class_date=(today + timedelta(days=2)).isoformat(),
                    class_time="07:00 PM - 07:50 PM",
                    duration_minutes=50,
                    capacity=24,
                    enrolled_count=6,
                    intensity="Moderate",
                    description="Athletic flow unlocking hip, shoulder, and thoracic mobility for stronger lifts.",
                ),
                GymClass(
                    title="Hypertrophy Upper/Lower Lab",
                    category="Muscle Building",
                    trainer_id=t_map.get("Marcus Vance", first_id),
                    class_date=(today + timedelta(days=3)).isoformat(),
                    class_time="05:30 PM - 06:30 PM",
                    duration_minutes=60,
                    capacity=15,
                    enrolled_count=3,
                    intensity="High",
                    description="Targeted muscle-building volume block focused on form and time under tension.",
                ),
                GymClass(
                    title="Endurance Cardio Engine",
                    category="Cardio",
                    trainer_id=t_map.get("Elena Rostova", first_id),
                    class_date=(today + timedelta(days=4)).isoformat(),
                    class_time="06:30 AM - 07:15 AM",
                    duration_minutes=45,
                    capacity=25,
                    enrolled_count=5,
                    intensity="Moderate",
                    description="Heart-rate zone intervals across curved treadmills, Concept2 rowers, and assault bikes.",
                ),
            ]
            db.add_all(classes)
            db.commit()

    # 4. Workout Plans
    if db.query(WorkoutPlan).count() == 0:
        workouts = [
            WorkoutPlan(
                title="Beginner Full-Body Foundation",
                level="Beginner",
                goal="General Fitness",
                duration_weeks=6,
                days_per_week=3,
                description="A confidence-building 3-day full-body split teaching safe movement patterns and steady strength gains.",
                exercises_json=json.dumps([
                    "Goblet Squat — 3 sets x 10-12 reps",
                    "Dumbbell Bench Press — 3 sets x 10 reps",
                    "Lat Pulldown — 3 sets x 10-12 reps",
                    "Dumbbell Shoulder Press — 2 sets x 10 reps",
                    "Forearm Plank — 3 sets x 30-45 sec",
                ]),
            ),
            WorkoutPlan(
                title="Upper / Lower Muscle Builder",
                level="Intermediate",
                goal="Muscle Building",
                duration_weeks=10,
                days_per_week=4,
                description="4-day hypertrophy split balancing heavy compound lifts with precision isolation accessories.",
                exercises_json=json.dumps([
                    "Barbell Bench Press — 4 sets x 6-8 reps",
                    "Bent-Over Barbell Row — 4 sets x 8 reps",
                    "Back Squat — 4 sets x 6-8 reps",
                    "Romanian Deadlift — 3 sets x 8-10 reps",
                    "Lateral Raises & Cable Pushdowns — 3 sets x 12-15 reps",
                ]),
            ),
            WorkoutPlan(
                title="Metabolic Fat-Loss Circuit",
                level="All Levels",
                goal="Fat Loss",
                duration_weeks=8,
                days_per_week=4,
                description="High-output resistance and conditioning circuits engineered to preserve lean muscle while burning fat.",
                exercises_json=json.dumps([
                    "Kettlebell Swings — 4 rounds x 15 reps",
                    "Push-Ups or Incline Press — 4 rounds x 12 reps",
                    "Walking Lunges — 4 rounds x 20 steps",
                    "Rowing Sprint Intervals — 6 x 250m",
                    "Mountain Climbers — 4 rounds x 30 sec",
                ]),
            ),
            WorkoutPlan(
                title="Powerhouse 5x5 Strength Peak",
                level="Advanced",
                goal="Strength",
                duration_weeks=12,
                days_per_week=4,
                description="Periodized barbell strength program focused on squat, bench, deadlift, and overhead press PRs.",
                exercises_json=json.dumps([
                    "Competition Back Squat — 5 sets x 5 reps",
                    "Barbell Bench Press — 5 sets x 5 reps",
                    "Conventional Deadlift — 3 sets x 5 reps",
                    "Overhead Barbell Press — 4 sets x 6 reps",
                    "Weighted Pull-Ups — 4 sets x 6-8 reps",
                ]),
            ),
        ]
        db.add_all(workouts)
        db.commit()

    # 5. Sample Showcase Member Records (without hardcoded passwords)
    if db.query(Member).count() == 0:
        sample_members = [
            Member(
                full_name="Arjun Kapoor (Sample)",
                email="arjun.sample@powerhouse.example",
                phone="+1-555-0201",
                age=27,
                gender="Male",
                height_cm=176.0,
                weight_kg=74.0,
                fitness_goal="Muscle Building",
                fitness_level="Intermediate",
                membership_status="active",
            ),
            Member(
                full_name="Priya Sharma (Sample)",
                email="priya.sample@powerhouse.example",
                phone="+1-555-0202",
                age=29,
                gender="Female",
                height_cm=164.0,
                weight_kg=60.0,
                fitness_goal="Fat Loss",
                fitness_level="Beginner",
                membership_status="active",
            ),
        ]
        db.add_all(sample_members)
        db.commit()

    # 6. Optional Admin Bootstrap from Environment Variables (never hardcoded)
    admin_email = os.getenv("ADMIN_EMAIL", "").strip().lower()
    admin_password = os.getenv("ADMIN_PASSWORD", "").strip()
    if admin_email and admin_password:
        existing_admin = db.query(User).filter(User.email == admin_email).first()
        if not existing_admin:
            admin_user = User(
                full_name="POWER HOUSE Admin",
                email=admin_email,
                hashed_password=hash_password(admin_password),
                role="admin",
                is_active=True,
            )
            db.add(admin_user)
            db.commit()
