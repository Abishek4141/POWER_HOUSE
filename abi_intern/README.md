# POWER HOUSE — Full-Stack Gym Management Website & BENZ AI

A full-stack, responsive gym management platform built with **HTML5, CSS3, Vanilla JavaScript, Python FastAPI, SQLAlchemy, and SQLite**, featuring an integrated AI fitness assistant named **BENZ**, Member Dashboard, and Admin Dashboard.

---

## 1. Project Structure

```text
POWER-HOUSE/
|-- frontend/
|   |-- index.html            # Main gym website (Hero, Programs, Trainers, Classes, Membership, Calculators, Nutrition, Contact, BENZ AI)
|   |-- login.html            # Member & Admin login page
|   |-- register.html         # Member registration page
|   |-- dashboard.html        # Protected Member Dashboard (profile, membership, bookings, workouts, BMI history)
|   |-- admin.html            # Protected Admin Dashboard (CRUD trainers, classes, plans, members, bookings, messages)
|   |-- css/
|   |   |-- style.css         # Core obsidian black & crimson red design system
|   |   |-- responsive.css    # Tablet & mobile responsive rules
|   |-- js/
|   |   |-- api.js            # Centralized fetch() API client, JWT session helper, toasts & confirmation modals
|   |   |-- auth.js           # Login, registration, password toggle & route guards
|   |   |-- chatbot.js        # BENZ AI chatbot connected to POST /api/chat
|   |   |-- main.js           # Home page interactive features, calculators & backend data loading
|   |   |-- dashboard.js      # Member & Admin dashboard controllers
|   |-- assets/
|
|-- Backend/
|   |-- __init__.py
|   |-- main.py               # FastAPI app, CORS, Swagger docs, static frontend mount
|   |-- database.py           # SQLAlchemy SQLite engine & session management
|   |-- models.py             # 11 SQLite ORM tables & foreign-key relationships
|   |-- schemas.py            # Pydantic v2 request/response validation schemas
|   |-- auth.py               # bcrypt password hashing, JWT tokens & RBAC guards
|   |-- seed.py               # Idempotent initial data seeding (trainers, plans, classes, workouts)
|   |-- create_admin.py       # CLI helper to create/promote an Admin user interactively
|   |-- requirements.txt
|   |-- .env.example          # Sample environment variables (copy to .env)
|   |-- routers/
|       |-- auth.py           # /api/auth/*
|       |-- members.py        # /api/members/*
|       |-- trainers.py       # /api/trainers/*
|       |-- memberships.py    # /api/memberships/*
|       |-- classes.py        # /api/classes/*
|       |-- bookings.py       # /api/bookings/*
|       |-- workouts.py       # /api/workouts/*
|       |-- contact.py        # /api/contact/*
|       |-- chatbot.py        # /api/chat (BENZ AI)
|       |-- dashboard.py      # /api/dashboard/*
|   |-- tests/
|       |-- test_api.py       # Automated pytest + TestClient integration suite
|
|-- README.md
```

---

## 2. Installation (Windows PowerShell)

1. **Create and activate a virtual environment** (from project root):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
   *(If `python` is not on PATH, use the virtual environment already created at `.\.venv\Scripts\python.exe`.)*

2. **Install backend dependencies**:
   ```powershell
   .\.venv\Scripts\pip.exe install -r Backend\requirements.txt
   ```

3. **Configure environment variables (recommended)**:
   Copy `Backend\.env.example` to `Backend\.env` and customize `SECRET_KEY` (and optionally `OPENAI_API_KEY` for live LLM responses in BENZ AI):
   ```powershell
   Copy-Item Backend\.env.example Backend\.env
   ```

4. **Create an Admin user** (required to log into `admin.html`):
   ```powershell
   .\.venv\Scripts\python.exe -m Backend.create_admin
   ```

---

## 3. Starting the Application

### Option A — Single-Server Mode (Recommended)
FastAPI serves both the REST APIs (`/api/*`, `/docs`) and the frontend (`frontend/`) on port `8000`:
```powershell
.\.venv\Scripts\uvicorn.exe Backend.main:app --reload --host 127.0.0.1 --port 8000
```

- **Website URL:** `http://127.0.0.1:8000/`
- **Backend API Base URL:** `http://127.0.0.1:8000/api/`
- **Swagger UI Docs:** `http://127.0.0.1:8000/docs`
- **OpenAPI JSON:** `http://127.0.0.1:8000/openapi.json`

### Option B — Separate Frontend Static Server (Optional)
Run FastAPI on `:8000` (above) and serve `frontend/` separately on `:5500`:
```powershell
.\.venv\Scripts\python.exe -m http.server 5500 --directory frontend --bind 127.0.0.1
```
- **Frontend URL:** `http://127.0.0.1:5500/` (CORS is pre-configured for `:5500` and `:8000`).

---

## 4. Database Integration (SQLite)

Tables are automatically created on startup in `Backend/powerhouse.db` using SQLAlchemy:
- `users`, `members`, `trainers`, `membership_plans`, `member_subscriptions`
- `gym_classes`, `class_bookings`, `workout_plans`, `workout_history`, `bmi_records`, `contact_messages`

Initial trainers, membership plans (`Basic`, `Standard`, `Premium`), scheduled classes, workout plans, and sample showcase member records are seeded idempotently on first startup without duplicating records across restarts.

> **Note on Simulated Payments:** Membership plan selection uses a clearly labelled **simulated checkout** (`POST /api/memberships/select`) stored in `member_subscriptions` without collecting real card details.

---

## 5. BENZ AI Fitness Assistant & Fallback Mode

- Frontend sends chat messages to `POST /api/chat`.
- **With `OPENAI_API_KEY` in `Backend/.env`:** BENZ securely calls OpenAI from the backend (`mode: "ai"`). No API key is ever exposed to frontend JavaScript.
- **Without `OPENAI_API_KEY`:** BENZ runs in an honest local fitness & SQLite FAQ fallback (`mode: "fallback"`), providing workout plans, weight loss/muscle building tips, nutrition guidance, inline BMI calculation (`BMI 175cm 72kg`), and live membership plans, trainers, and upcoming classes from SQLite.

---

## 6. Running Automated Backend Tests

Run the full `pytest` integration suite:
```powershell
.\.venv\Scripts\pytest.exe Backend\tests\test_api.py -v
```

---

## 7. API Testing Examples

### Browser GET Requests
- `http://127.0.0.1:8000/api/health`
- `http://127.0.0.1:8000/api/trainers`
- `http://127.0.0.1:8000/api/memberships`
- `http://127.0.0.1:8000/api/classes`
- `http://127.0.0.1:8000/api/workouts`

### Swagger UI (`http://127.0.0.1:8000/docs`) / Postman
1. **Register Member:** `POST /api/auth/register` with JSON:
   ```json
   {
     "full_name": "Alex Morgan",
     "email": "alex@example.com",
     "password": "Password123!",
     "fitness_goal": "Muscle Building"
   }
   ```
2. **Login:** `POST /api/auth/login` -> copy `access_token` -> click **Authorize** in Swagger (`Bearer <token>`).
3. **Book a Class:** `POST /api/bookings` with `{"class_id": 1}`.
4. **Chat with BENZ:** `POST /api/chat` with `{"message": "How can I build muscle?"}`.
5. **Submit Contact Form:** `POST /api/contact` with name, email, subject, and message.
