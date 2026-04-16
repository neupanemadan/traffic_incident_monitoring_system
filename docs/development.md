# Development Guide

## Prerequisites
- Docker + Docker Compose (recommended)
- OR: Python 3.11+ and Node.js 18+ for running locally without Docker

---

## Quickstart (Docker)

```bash
docker compose up --build
```

| Service | URL |
|---|---|
| Dashboard | http://localhost:5173 |
| Test Panel | http://localhost:5173/test |
| Backend API | http://localhost:8000 |
| API Docs (Swagger) | http://localhost:8000/docs |

SQLite database is persisted in `./data/incidents.db` (mounted as a volume).

---

## Running Locally (without Docker)

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

---

## Environment Variables

### Backend
| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite+aiosqlite:///./data/incidents.db` | SQLite connection string |
| `CORS_ORIGINS` | `http://localhost:5173` | Allowed CORS origins (comma-separated) |

### Frontend
| Variable | Default | Description |
|---|---|---|
| `VITE_API_URL` | `http://localhost:8000` | Backend base URL |
| `VITE_WS_URL` | `ws://localhost:8000` | WebSocket base URL |

Copy `frontend/.env.example` to `frontend/.env` and adjust for your environment.

---

## Generating Test Data

### Via the UI (recommended)
1. Open http://localhost:5173/test
2. Optionally select a type and/or severity
3. Click "Generate Random Incident"
4. Switch to the Dashboard tab to see it appear in real-time

### Via curl
```bash
# Random incident
curl -X POST http://localhost:8000/api/v1/incidents/fake

# Specific type and severity
curl -X POST http://localhost:8000/api/v1/incidents/fake \
  -H "Content-Type: application/json" \
  -d '{"type": "ACCIDENT", "severity": "CRITICAL"}'
```

### Ingest a real incident (simulating the detection system)
```bash
curl -X POST http://localhost:8000/api/v1/incidents \
  -H "Content-Type: application/json" \
  -d '{
    "type": "STOPPED_VEHICLE",
    "severity": "HIGH",
    "description": "White sedan stopped in live lane 2",
    "highway": "I-95",
    "mile_marker": 42.3,
    "direction": "NORTHBOUND",
    "latitude": 40.7128,
    "longitude": -74.0060,
    "camera_id": "CAM-I95-042",
    "detected_at": "2024-04-16T10:35:22Z"
  }'
```

---

## API Reference
See [api.md](./api.md) for full endpoint documentation with request/response examples.

## Data Model
See [schema.md](./schema.md) for the incident schema, enums, and lifecycle state machine.

## WebSocket Protocol
See [websocket.md](./websocket.md) for WS event types and reconnect behavior.

## Architecture
See [architecture.md](./architecture.md) for system overview, layer diagram, and trade-offs.
