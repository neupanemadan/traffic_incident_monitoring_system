# Traffic Incident Monitoring System

Real-time dashboard for highway traffic incidents detected by an AI camera network.
Operations center staff can view, acknowledge, and resolve incidents as they arrive — live, without refreshing.

---

## Table of Contents

- [Prerequisites](#prerequisites)
- [Installation — Docker (recommended)](#installation--docker-recommended)
- [Installation — Local development](#installation--local-development)
- [Verify everything is working](#verify-everything-is-working)
- [Testing real-time updates across browsers](#testing-real-time-updates-across-browsers)
- [Stack](#stack)
- [Docs](#docs)

---

## Prerequisites

**Docker (recommended)**
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) — includes both Docker and Docker Compose

**Local development (without Docker)**
- Python 3.11 or higher
- Node.js 18 or higher
- npm

---

## Installation — Docker (recommended)

This is the fastest way to run the full system with a single command.

**1. Clone the repository**

```bash
git clone <your-repo-url>
cd traffic_incident_monitoring_system
```

**2. Start all services**

```bash
docker compose up --build
```

The first run will build both images — this takes about a minute.
Subsequent starts (without `--build`) are instant.

**3. Open the app**

| Service | URL |
|---|---|
| Dashboard | http://localhost:5173 |
| Test Panel | http://localhost:5173/test |
| API (Swagger docs) | http://localhost:8000/docs |
| Health check | http://localhost:8000/health |

**4. Stop the system**

```bash
docker compose down
```

The SQLite database is stored in a named Docker volume and persists across restarts.
To wipe all data and start fresh:

```bash
docker compose down -v
```

---

## Installation — Local Development

Run backend and frontend separately, without Docker.

### Backend

**1. Create and activate a virtual environment**

```bash
cd backend
python3 -m venv .venv
```

```bash
# macOS / Linux
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

**2. Install dependencies**

```bash
pip install -r requirements.txt
```

**3. Start the backend server**

```bash
uvicorn app.main:app --reload --port 8000
```

The API is now running at http://localhost:8000.
Swagger docs: http://localhost:8000/docs

### Frontend

Open a second terminal window.

**1. Install dependencies**

```bash
cd frontend
npm install
```

**2. Start the dev server**

```bash
npm run dev
```

The dashboard is now running at http://localhost:5173.

---

## Verify everything is working

Run through these steps after starting the system to confirm all parts are connected.

**1. Health check**

Open http://localhost:8000/health in your browser. You should see:

```json
{ "status": "ok" }
```

**2. Dashboard loads**

Open http://localhost:5173. The dashboard should display:
- A green **"Live — WebSocket connected"** status bar at the top
- An empty incident list (or existing incidents if you have run the system before)

**3. Generate a fake incident**

Open http://localhost:5173/test in your browser.

- Leave type and severity on "Random"
- Click **Generate Incident**
- A row should appear in the "Recent Generated Incidents" log below the button

**4. Confirm it appears on the Dashboard**

Switch back to http://localhost:5173 (the Dashboard tab).
The new incident should have appeared at the top of the list automatically — no refresh needed.

**5. Acknowledge an incident**

On the Dashboard, find a card with status **NEW** and click **Acknowledge**.
The status badge should change from NEW (blue) to ACKNOWLEDGED (purple) immediately.

**6. Resolve an incident**

Click **Resolve** on an ACKNOWLEDGED card.
The card should move to the bottom of the list with status RESOLVED (grey).

---

## Testing real-time updates across browsers

A key feature of this system is that all connected dashboards stay in sync.
When one operator acknowledges or resolves an incident, every other operator sees it update instantly via WebSocket — no polling, no refresh.

**How to verify this:**

**1. Open two browser windows side by side**

Open http://localhost:5173 in two separate windows (or use two different browsers, e.g. Chrome and Firefox). Both should show the green "Live" indicator and the same incident list.

**2. Generate an incident from a third tab**

In a third tab, open http://localhost:5173/test and click **Generate Incident**.

Watch both dashboard windows — the new incident should appear in **both** at the same time.

**3. Acknowledge from one window, observe the other**

In Window 1, click **Acknowledge** on any NEW incident.

Without touching Window 2, the same incident's status badge should change to ACKNOWLEDGED in Window 2 as well.

**4. Resolve from Window 2**

In Window 2, click **Resolve** on the now-acknowledged incident.

Watch Window 1 — the card should immediately move to the bottom of the list with status RESOLVED.

**5. Try with the API directly**

You can also trigger updates from the terminal to see dashboards react:

```bash
# Generate a CRITICAL incident
curl -X POST http://localhost:8000/api/v1/incidents/fake \
  -H "Content-Type: application/json" \
  -d '{"type": "WRONG_WAY_DRIVER", "severity": "CRITICAL"}'
```

The new incident appears on all open dashboards within milliseconds.

---

## Stack

| Layer | Technology |
|---|---|
| Backend framework | FastAPI + Uvicorn (async) |
| Database | SQLite + SQLAlchemy (async) + aiosqlite |
| Real-time transport | Native FastAPI WebSockets |
| Frontend framework | Vue 3 (Composition API) + Vite + TypeScript |
| State management | Pinia |
| HTTP client | Axios |
| Containerisation | Docker Compose + Nginx |

---

## Docs

- [Architecture](docs/architecture.md) — system overview, layer diagram, trade-offs
- [API reference](docs/api.md) — all endpoints with request/response examples
- [Data schema](docs/schema.md) — incident model, enums, lifecycle state machine
- [WebSocket protocol](docs/websocket.md) — event types, reconnect strategy
- [Development guide](docs/development.md) — env vars, seeding data, curl examples
- [AI conversation log](docs/ai-conversation-log.md) — full Claude Code development session
