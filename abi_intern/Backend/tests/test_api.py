"""Comprehensive pytest suite for POWER HOUSE FastAPI REST APIs & SQLite persistence."""

import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from Backend.auth import hash_password
from Backend.database import Base, get_db
from Backend.main import app
from Backend.models import User
from Backend.seed import seed_initial_data


@pytest.fixture()
def client_and_db(tmp_path: Path):
    """Create an isolated SQLite database per test run and wire FastAPI TestClient."""
    db_file = tmp_path / "test_powerhouse.db"
    test_url = f"sqlite:///{db_file.as_posix()}"
    engine = create_engine(test_url, connect_args={"check_same_thread": False}, future=True)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        seed_initial_data(db)
        # Create a test-only admin user inside the isolated test database
        admin = User(
            full_name="Test Admin",
            email="admin-test@powerhouse.local",
            hashed_password=hash_password("AdminPass123!"),
            role="admin",
            is_active=True,
        )
        db.add(admin)
        db.commit()
    finally:
        db.close()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, TestingSessionLocal
    app.dependency_overrides.clear()
    engine.dispose()


def _register_and_login_member(client: TestClient, email: str = "member1@example.com") -> str:
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Jordan Athlete",
            "email": email,
            "password": "Password123!",
            "phone": "+15550001111",
            "fitness_goal": "Muscle Building",
            "fitness_level": "Intermediate",
        },
    )
    assert reg.status_code == 201, reg.text
    return reg.json()["access_token"]


def _login_admin(client: TestClient) -> str:
    resp = client.post(
        "/api/auth/login",
        json={"email": "admin-test@powerhouse.local", "password": "AdminPass123!"},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def test_general_and_swagger_endpoints(client_and_db):
    client, _ = client_and_db
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/").json()["status"] == "running"
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_auth_flow_and_rbac(client_and_db):
    client, _ = client_and_db

    # Unauthenticated access rejected
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/members").status_code == 401

    # Register member
    member_token = _register_and_login_member(client)
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {member_token}"})
    assert me.status_code == 200
    assert me.json()["role"] == "member"

    # Duplicate email returns 409
    dup = client.post(
        "/api/auth/register",
        json={"full_name": "Dup", "email": "member1@example.com", "password": "Password123!"},
    )
    assert dup.status_code == 409

    # Wrong password returns 401
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "member1@example.com", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    # Ordinary member blocked from admin operations
    assert (
        client.get("/api/members", headers={"Authorization": f"Bearer {member_token}"}).status_code
        == 403
    )
    assert (
        client.get("/api/contact", headers={"Authorization": f"Bearer {member_token}"}).status_code
        == 403
    )
    assert (
        client.post(
            "/api/trainers",
            headers={"Authorization": f"Bearer {member_token}"},
            json={
                "name": "Unauthorized",
                "specialization": "Yoga",
                "experience_years": 3,
                "bio": "Should not be allowed for member role.",
                "email": "unauth@example.com",
            },
        ).status_code
        == 403
    )


def test_trainers_crud(client_and_db):
    client, _ = client_and_db
    admin_token = _login_admin(client)
    headers = {"Authorization": f"Bearer {admin_token}"}

    # GET all seeded trainers
    all_t = client.get("/api/trainers")
    assert all_t.status_code == 200
    assert len(all_t.json()) >= 4

    # GET invalid ID -> 404
    assert client.get("/api/trainers/999999").status_code == 404

    # POST create
    created = client.post(
        "/api/trainers",
        headers=headers,
        json={
            "name": "Coach Rhea",
            "specialization": "Olympic Lifting",
            "experience_years": 7,
            "bio": "Certified Olympic weightlifting and mobility specialist.",
            "email": "rhea@powerhouse.example",
        },
    )
    assert created.status_code == 201
    tid = created.json()["id"]

    # GET single
    single = client.get(f"/api/trainers/{tid}")
    assert single.status_code == 200
    assert single.json()["name"] == "Coach Rhea"

    # PUT update
    updated = client.put(
        f"/api/trainers/{tid}",
        headers=headers,
        json={"experience_years": 8},
    )
    assert updated.status_code == 200
    assert updated.json()["experience_years"] == 8

    # DELETE
    deleted = client.delete(f"/api/trainers/{tid}", headers=headers)
    assert deleted.status_code == 200
    assert client.get(f"/api/trainers/{tid}").status_code == 404


def test_members_crud(client_and_db):
    client, _ = client_and_db
    admin_token = _login_admin(client)
    headers = {"Authorization": f"Bearer {admin_token}"}

    created = client.post(
        "/api/members",
        headers=headers,
        json={
            "full_name": "Samir Patel",
            "email": "samir@example.com",
            "phone": "+15559990000",
            "fitness_goal": "Fat Loss",
            "fitness_level": "Beginner",
        },
    )
    assert created.status_code == 201
    mid = created.json()["id"]

    assert client.get(f"/api/members/{mid}", headers=headers).status_code == 200
    assert client.get("/api/members/999999", headers=headers).status_code == 404

    upd = client.put(f"/api/members/{mid}", headers=headers, json={"fitness_goal": "Strength"})
    assert upd.status_code == 200
    assert upd.json()["fitness_goal"] == "Strength"

    assert client.delete(f"/api/members/{mid}", headers=headers).status_code == 200
    assert client.get(f"/api/members/{mid}", headers=headers).status_code == 404


def test_memberships_classes_bookings_and_dashboard_persistence(client_and_db):
    client, SessionLocal = client_and_db
    member_token = _register_and_login_member(client, "athlete2@example.com")
    admin_token = _login_admin(client)
    m_headers = {"Authorization": f"Bearer {member_token}"}
    a_headers = {"Authorization": f"Bearer {admin_token}"}

    # List membership plans & select one
    plans = client.get("/api/memberships").json()
    assert len(plans) >= 3
    assert client.get("/api/memberships/99999").status_code == 404

    select_resp = client.post(
        "/api/memberships/select",
        headers=m_headers,
        json={"plan_id": plans[1]["id"], "billing_cycle": "yearly"},
    )
    assert select_resp.status_code == 201
    assert select_resp.json()["status"] == "active"

    # List classes & book a seat
    classes = client.get("/api/classes").json()
    assert len(classes) >= 1
    assert client.get("/api/classes/99999").status_code == 404
    target_class = classes[0]
    initial_seats = target_class["available_seats"]

    booking = client.post("/api/bookings", headers=m_headers, json={"class_id": target_class["id"]})
    assert booking.status_code == 201
    bid = booking.json()["id"]

    # Duplicate booking returns 409
    dup_book = client.post("/api/bookings", headers=m_headers, json={"class_id": target_class["id"]})
    assert dup_book.status_code == 409

    # Seat count decremented
    after_book = client.get(f"/api/classes/{target_class['id']}").json()
    assert after_book["available_seats"] == initial_seats - 1

    # Record BMI & log workout
    bmi = client.post("/api/dashboard/bmi", headers=m_headers, json={"height_cm": 175, "weight_kg": 72})
    assert bmi.status_code == 201
    assert bmi.json()["bmi_value"] == 23.5

    wlog = client.post(
        "/api/dashboard/workouts/log",
        headers=m_headers,
        json={"workout_title": "Push Day", "duration_minutes": 55, "calories_burned": 410},
    )
    assert wlog.status_code == 201

    # Verify Member Dashboard aggregates real DB data
    dash = client.get("/api/dashboard/me", headers=m_headers).json()
    assert dash["active_subscription"]["plan_id"] == plans[1]["id"]
    assert len(dash["bookings"]) == 1
    assert len(dash["bmi_records"]) == 1
    assert len(dash["workout_history"]) == 1

    # Cancel booking and verify seat restored
    del_book = client.delete(f"/api/bookings/{bid}", headers=m_headers)
    assert del_book.status_code == 200
    after_cancel = client.get(f"/api/classes/{target_class['id']}").json()
    assert after_cancel["available_seats"] == initial_seats

    # Admin overview reflects real counts
    overview = client.get("/api/dashboard/admin/overview", headers=a_headers)
    assert overview.status_code == 200
    assert overview.json()["active_subscriptions"] >= 1


def test_workouts_contact_and_benz_chat(client_and_db):
    client, _ = client_and_db
    admin_token = _login_admin(client)
    a_headers = {"Authorization": f"Bearer {admin_token}"}

    # Workouts CRUD
    workouts = client.get("/api/workouts").json()
    assert len(workouts) >= 4
    assert client.get("/api/workouts/99999").status_code == 404

    w_create = client.post(
        "/api/workouts",
        headers=a_headers,
        json={
            "title": "Test Conditioning Split",
            "level": "Intermediate",
            "goal": "Fat Loss",
            "duration_weeks": 6,
            "days_per_week": 3,
            "description": "Balanced conditioning and core stability split.",
            "exercises": ["Rowing 500m", "Kettlebell Swing 3x15"],
        },
    )
    assert w_create.status_code == 201
    wid = w_create.json()["id"]
    assert client.put(f"/api/workouts/{wid}", headers=a_headers, json={"days_per_week": 4}).status_code == 200
    assert client.delete(f"/api/workouts/{wid}", headers=a_headers).status_code == 200

    # Contact submission & admin retrieval
    c_post = client.post(
        "/api/contact",
        json={
            "name": "Taylor Visitor",
            "email": "taylor@example.com",
            "subject": "Free Trial Inquiry",
            "message": "Interested in trying a CrossFit session this week.",
            "inquiry_type": "free_trial",
        },
    )
    assert c_post.status_code == 201
    c_list = client.get("/api/contact", headers=a_headers)
    assert c_list.status_code == 200
    assert any(m["email"] == "taylor@example.com" for m in c_list.json())

    # BENZ AI Chatbot endpoint
    chat_muscle = client.post("/api/chat", json={"message": "How can I build muscle?"})
    assert chat_muscle.status_code == 200
    assert "reply" in chat_muscle.json()
    assert len(chat_muscle.json()["reply"]) > 20

    chat_bmi = client.post("/api/chat", json={"message": "BMI 175cm 72kg"})
    assert chat_bmi.status_code == 200
    assert "23.5" in chat_bmi.json()["reply"]

    chat_plans = client.post("/api/chat", json={"message": "Show membership plans"})
    assert chat_plans.status_code == 200
    assert "Basic" in chat_plans.json()["reply"]

    # Validation error for empty chat message
    assert client.post("/api/chat", json={"message": ""}).status_code == 422
