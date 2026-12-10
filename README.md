# POWER HOUSE — Full-Stack Gym Website

A full-stack version of the supplied POWER HOUSE frontend. The original HTML/CSS layout and existing browser interactions are preserved, while forms and BENZ are connected to a Python FastAPI backend with a SQLite database.

## Technology

- Frontend: HTML, CSS and vanilla JavaScript
- Backend: Python + FastAPI
- Database: SQLite (`data/power_house.db`)
- BENZ: OpenAI Responses API-powered LLM through `/api/benz-chat` and `/api/chat`, with FAQ fallback when the API key is missing or the model is temporarily unavailable

## Enable the real BENZ AI

1. Create an API key at <https://platform.openai.com/api-keys>.
2. Copy `.env.example` to a new file named `.env` in the project root.
3. Put your key in `.env` as `OPENAI_API_KEY=...`. Keep this file private; it is ignored by Git.
4. The default model is `gpt-6-luna`. You can change it with `BENZ_MODEL` if another model is enabled for your API project.
5. Start the server. Open `/api/health`; `benz_mode` should show `openai_llm` when the key is detected.

If no key is configured, BENZ remains in FAQ fallback mode. The API key must only be configured on the backend (for Render, use the service's Environment settings). Never put it in `script.js`, `index.html`, or GitHub.

**Billing:** OpenAI API usage is billed separately from a ChatGPT subscription. Check your API billing and usage limits before enabling the public chatbot. BENZ has a basic per-IP request limit, but it is not a substitute for production-grade abuse prevention.

## Run locally on Windows

You do not need Node.js for this project. The easiest option is to double-click `run_windows.bat`; it creates a virtual environment, installs the Python packages and starts the website. Keep its terminal window open.

For manual setup, follow these steps:

1. Install Python 3.10 or later from <https://www.python.org/downloads/>. During setup, enable **Add Python to PATH**.
2. Extract this ZIP and open the `POWER_HOUSE-main` folder.
3. Open Command Prompt in that folder (click the folder address bar, type `cmd`, press Enter).
4. Create and activate a virtual environment:

   ```bat
   py -m venv .venv
   .venv\Scripts\activate
   ```

5. Install the backend packages:

   ```bat
   py -m pip install -r requirements.txt
   ```

6. Start the website and API:

   ```bat
   py -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
   ```

7. Open the website at <http://127.0.0.1:8000>.
8. Open the API test page at <http://127.0.0.1:8000/docs>.

Keep the terminal window open while using the site. Press `Ctrl + C` in that window to stop the server.

## What works

- Membership enquiry form → saved in `members`
- Personal trainer request → saved in `trainer_bookings`
- Free trial request → saved in `trial_bookings`
- Contact form → saved in `contact_messages`
- Newsletter form → saved in `newsletter_subscribers`
- BENZ chatbot → backend `/api/benz-chat` OpenAI LLM with FAQ fallback
- Plans and FAQs → GET APIs
- Member list, member details, update and delete → protected admin APIs
- Trainer bookings, trial bookings, contact messages and dashboard counts → protected admin APIs

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Server health |
| GET | `/api/plans` | Sample membership plans |
| GET | `/api/faqs` | BENZ FAQ list |
| POST | `/api/benz-chat` | Ask BENZ a question |
| POST | `/api/chat` | Backward-compatible chat endpoint |
| POST | `/api/members` | Save membership enquiry |
| GET | `/api/members` | List members (admin key required) |
| GET | `/api/members/{id}` | Get one member (admin key required) |
| PUT | `/api/members/{id}` | Update member (admin key required) |
| DELETE | `/api/members/{id}` | Delete member (admin key required) |
| POST | `/api/trainer-bookings` | Save trainer request |
| GET | `/api/trainer-bookings` | List trainer requests (admin key required) |
| POST | `/api/trial-bookings` | Save free-trial request |
| GET | `/api/trial-bookings` | List trial requests (admin key required) |
| POST | `/api/contact` | Save contact message |
| GET | `/api/contact` | List contact messages (admin key required) |
| POST | `/api/newsletter` | Subscribe an email |
| GET | `/api/dashboard/stats` | Record counts (admin key required) |

### Test an API

Open `/docs`, expand an endpoint, click **Try it out**, enter a JSON body and click **Execute**. The docs page also shows the expected request fields.

For protected admin endpoints, set an `ADMIN_API_KEY` environment variable before starting the server, then add this HTTP header in `/docs` or your API client:

```text
X-Admin-Key: your-secret-key
```

Windows Command Prompt example (use your own long secret):

```bat
set ADMIN_API_KEY=replace-this-with-a-long-random-secret
py -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

## Deploy to Render

1. Push the extracted project folder to a GitHub repository.
2. In Render, create a **New → Web Service** and connect that repository. Render can also read the included `render.yaml` as a Blueprint.
3. Use these settings if entering them manually:
   - Runtime: `Python 3`
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
   - Health check path: `/api/health`
4. Set a strong, private `ADMIN_API_KEY` in Render's environment variables.
5. In the Render service's **Environment** tab, add `OPENAI_API_KEY` with your private key from <https://platform.openai.com/api-keys>. Do not put the key in GitHub or frontend files. Keep `BENZ_MODEL` as `gpt-6-luna` unless you need to select another model enabled for your API project.
6. Deploy. Render will provide an `https://...onrender.com` URL for the website and APIs.
7. Open `/api/health` on the live URL. Confirm `benz_mode` is `openai_llm`; if it shows `faq_fallback`, the server has not received the API key.

### Database persistence on hosting

The SQLite database is stored at `data/power_house.db` by default. A basic Render service has an ephemeral filesystem, so SQLite data can be lost when the service restarts or is redeployed. For lasting production data, use a managed database such as PostgreSQL, or attach a paid Render persistent disk mounted at `/opt/render/project/src/data` so the existing SQLite path is preserved. Do not store important member records on an ephemeral filesystem.

## Before using with real customers

- Replace the sample address, phone number, trainer names and sample membership prices in the site with real business details.
- BENZ sends visitor messages and the recent chat history to the OpenAI API when `OPENAI_API_KEY` is configured. Make this clear in the site privacy notice before collecting real visitors’ messages.
- BENZ is an AI fitness helper, not a medical professional. Its responses can be incorrect; users with medical conditions, injuries, or symptoms should consult a qualified professional.
- Membership registration currently stores an enquiry; it does not charge payments or activate subscriptions.
- Admin list/update/delete APIs are protected with `ADMIN_API_KEY`, but this starter project does not include a staff login dashboard, payment processing, email notifications or advanced anti-spam/rate-limiting. Add these before a public production launch.
- BENZ gives general fitness information only, not medical advice.
