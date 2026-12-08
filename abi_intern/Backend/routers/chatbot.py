"""BENZ AI Fitness Assistant API router (/api/chat)."""

import os
import re
from typing import List
import httpx
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from models import GymClass, MembershipPlan, Trainer
from schemas import ChatRequest, ChatResponse

router = APIRouter(prefix="/api/chat", tags=["BENZ AI Chatbot"])


def _build_local_fallback_reply(user_message: str, db: Session) -> str:
    """Provide accurate, SQLite-aware general fitness guidance when no external AI key is configured."""
    q = user_message.lower().strip()

    # Inline BMI quick calculation (e.g. "bmi 175 72" or "175cm 72kg")
    bmi_match = re.search(r"(\d{2,3})\s*(?:cm)?[\s,/]+(\d{2,3}(?:\.\d+)?)\s*(?:kg)?", q)
    if "bmi" in q and bmi_match:
        h = float(bmi_match.group(1))
        w = float(bmi_match.group(2))
        if 100 <= h <= 240 and 30 <= w <= 250:
            bmi = round(w / ((h / 100) ** 2), 1)
            cat = "Normal Weight"
            if bmi < 18.5:
                cat = "Underweight"
            elif 25 <= bmi < 30:
                cat = "Overweight"
            elif bmi >= 30:
                cat = "Obese Range"
            return (
                f"Quick BMI Estimate ({h:.0f} cm, {w:.1f} kg): {bmi} ({cat}).\n"
                "Note: BMI is a general screening estimate and does not distinguish lean muscle from fat. "
                "You can also save your BMI history inside your POWER HOUSE Member Dashboard!"
            )

    if re.match(r"^(hi|hello|hey|yo|hola|namaste|good morning|good evening)\b", q):
        return (
            "Hey! I'm BENZ, your POWER HOUSE fitness assistant! 💪 "
            "Ask me about workout plans, weight loss, muscle building, nutrition, BMI, trainers, "
            "class schedules, or membership plans."
        )

    # Live DB Membership Plans
    if any(k in q for k in ("membership", "plan", "price", "cost", "fee", "join", "subscription")):
        plans: List[MembershipPlan] = db.query(MembershipPlan).order_by(MembershipPlan.monthly_price.asc()).all()
        if plans:
            lines = ["Here are our current POWER HOUSE membership plans from the database:"]
            for p in plans:
                lines.append(
                    f"• {p.name}: ${p.monthly_price:.0f}/month (${p.yearly_price:.0f}/year) — {p.description}"
                )
            lines.append("Visit the Membership section or your Member Dashboard to select a plan!")
            return "\n".join(lines)

    # Live DB Classes / Schedule
    if any(k in q for k in ("class", "schedule", "timetable", "timing", "book", "session")):
        classes: List[GymClass] = db.query(GymClass).order_by(GymClass.class_date.asc()).limit(5).all()
        if classes:
            lines = ["Upcoming POWER HOUSE classes you can book right now:"]
            for c in classes:
                seats = max(0, c.capacity - c.enrolled_count)
                t_name = c.trainer.name if c.trainer else "Coach"
                lines.append(
                    f"• {c.title} ({c.category}) with {t_name} — {c.class_date} at {c.class_time} ({seats} seats left)"
                )
            return "\n".join(lines)

    # Live DB Trainers
    if any(k in q for k in ("trainer", "coach", "instructor", "personal training")):
        trainers: List[Trainer] = db.query(Trainer).order_by(Trainer.id.asc()).all()
        if trainers:
            lines = ["Meet our certified POWER HOUSE trainers:"]
            for t in trainers:
                lines.append(f"• {t.name} ({t.experience_years}+ yrs exp) — {t.specialization}")
            return "\n".join(lines)

    if "home" in q and ("workout" in q or "exercise" in q):
        return (
            "25-Minute No-Equipment Home Workout (3-4 Rounds, 40s work / 20s rest):\n"
            "1. Bodyweight Squats\n2. Push-Ups (incline or knee variation if needed)\n"
            "3. Reverse Lunges\n4. Plank Shoulder Taps\n5. Glute Bridges\n"
            "Warm up for 3 minutes first and hydrate well!"
        )

    if "beginner" in q:
        return (
            "Beginner 3-Day Full-Body Starter Plan (Mon / Wed / Fri):\n"
            "• Goblet Squat or Leg Press — 3x10-12\n"
            "• Dumbbell Chest Press — 3x10\n"
            "• Lat Pulldown or Seated Row — 3x10-12\n"
            "• Dumbbell Shoulder Press — 2x10\n"
            "• Forearm Plank — 3x30 sec\n"
            "Start light, focus on controlled form, and log your sessions in your Member Dashboard."
        )

    if any(k in q for k in ("muscle", "build", "bulk", "hypertrophy", "workout plan", "strength", "split")):
        return (
            "Muscle-Building & Strength Blueprint (4-Day Upper / Lower Split):\n"
            "• Day 1 (Upper Strength): Bench Press 4x6, Barbell Row 4x8, Overhead Press 3x8, Pull-Ups 3xMax\n"
            "• Day 2 (Lower Power): Back Squat 4x6, Romanian Deadlift 3x8, Lunges 3x12, Calf Raises 4x15\n"
            "• Day 3: Mobility / Yoga or 30 min Zone-2 Cardio\n"
            "• Day 4 (Upper Hypertrophy): Incline DB Press 3x10, Cable Row 3x12, Lateral Raises 4x15\n"
            "• Day 5 (Lower Hypertrophy): Leg Press 4x12, Hamstring Curls 3x12, Core\n"
            "Pair progressive overload with ~1.8g protein/kg body weight and 7-9 hours sleep."
        )

    if any(k in q for k in ("weight loss", "fat loss", "lose weight", "slim", "cut", "lean")):
        return (
            "Sustainable Weight-Loss Guidelines:\n"
            "1. Moderate Calorie Deficit: Aim for 300-500 kcal below daily maintenance.\n"
            "2. High Protein & Fiber: ~1.6-2.0g protein/kg helps preserve muscle and control hunger.\n"
            "3. Lift Weights 3-4x/week + 2 HIIT or brisk cardio sessions.\n"
            "4. Daily Steps & Sleep: Target 8,000+ steps and 7-8 hours of sleep.\n"
            "Note: This is general fitness education, not medical advice."
        )

    if any(k in q for k in ("diet", "nutrition", "food", "meal", "protein", "veg", "eat")):
        return (
            "High-Protein Meal Suggestions:\n"
            "• Vegetarian: Oats + whey/plant protein, grilled paneer or tofu with brown rice & dal, soya chunks, Greek yogurt, lentils & chickpeas.\n"
            "• Non-Vegetarian: Whole eggs + egg whites, grilled chicken breast with sweet potato, baked salmon or tuna, lean turkey.\n"
            "Keep hydration around 35 ml/kg daily plus extra water around workouts."
        )

    if any(k in q for k in ("bmi", "bmr", "calorie", "tdee", "water", "calculator")):
        return (
            "Fitness Calculators Guide:\n"
            "• BMI estimates weight relative to height (type e.g. 'BMI 175cm 72kg' or use our Fitness Calculators section!).\n"
            "• BMR is resting daily energy burn; TDEE multiplies BMR by your activity level.\n"
            "Logged-in members can save BMI calculations straight to their dashboard progress history."
        )

    return (
        "I'm BENZ, POWER HOUSE's local fitness assistant (currently running in built-in fitness FAQ fallback mode). "
        "Try asking me:\n"
        "• 'Create a beginner workout plan'\n"
        "• 'How can I build muscle?'\n"
        "• 'Weight loss nutrition tips'\n"
        "• 'Show membership plans' or 'Show upcoming classes'\n"
        "• 'BMI 175cm 72kg'\n"
        "(General fitness guidance only — not medical advice.)"
    )


@router.post("", response_model=ChatResponse)
async def chat_with_benz(payload: ChatRequest, db: Session = Depends(get_db)):
    """Process BENZ AI messages via configured AI provider or secure local fallback."""
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

    if api_key and not api_key.startswith("your-"):
        system_prompt = (
            "You are BENZ, the friendly, motivating personal fitness assistant for POWER HOUSE gym. "
            "Give clear, practical, safe general fitness, workout, nutrition, and gym guidance in simple English. "
            "Never provide medical diagnoses."
        )
        messages = [{"role": "system", "content": system_prompt}]
        if payload.history:
            for item in payload.history[-6:]:
                role = item.get("role")
                content = item.get("content")
                if role in ("user", "assistant") and isinstance(content, str):
                    messages.append({"role": role, "content": content[:600]})
        messages.append({"role": "user", "content": payload.message})

        try:
            async with httpx.AsyncClient(timeout=18.0) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json={"model": model, "messages": messages, "temperature": 0.6, "max_tokens": 420},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    reply_text = data["choices"][0]["message"]["content"].strip()
                    return ChatResponse(reply=reply_text, mode="ai", provider=f"openai:{model}")
        except httpx.HTTPError:
            pass

    fallback_reply = _build_local_fallback_reply(payload.message, db)
    return ChatResponse(
        reply=fallback_reply,
        mode="fallback",
        provider="powerhouse-local-fallback",
    )
