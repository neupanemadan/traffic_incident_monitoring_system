# System Architecture

## Overview

This system sits between an AI video detection layer and operations center staff.
The detection system pushes incident events to the API; operators view and respond
to them via a real-time dashboard.

```
[Highway Cameras]
      │
      ▼
[AI Detection System]
      │  POST /api/v1/incidents
      ▼
[FastAPI Backend] ──── SQLite DB
      │
      ├── REST API  (CRUD, filter, sort, paginate)
      │
      └── WebSocket ──── broadcast to all connected dashboards
                │
                ▼
        [Vue 3 Dashboard]  ←── Operators acknowledge / resolve
```

---

## Backend Layer Architecture

Clean layered separation — no layer skips.

```
Request
   │
   ▼
api/              LAYER 1 — Route handlers only. Validate input, return output.
   │                        No business logic here.
   ▼
services/         LAYER 2 — All business logic. Lifecycle rules, orchestration.
   │                        Pure Python — no HTTP, no SQLAlchemy here.
   ▼
repositories/     LAYER 3 — All database queries. Only place that touches SQLAlchemy.
   │
   ▼
models/           LAYER 4 — SQLAlchemy ORM table definitions. No logic.
   │
   ▼
db/session.py     Async engine, SessionLocal, get_db() dependency
   │
   ▼
SQLite
```

`schemas/` — Pydantic models used by `api/` for request validation and response serialization.

### File Map

```
backend/app/
├── main.py                  App factory, lifespan, CORS, router registration
├── config.py                Settings: DB path, CORS origins, env vars
│
├── api/
│   ├── incidents.py         Route handlers: POST, GET, PATCH acknowledge/resolve, POST fake
│   └── websocket.py         WS /ws endpoint + ConnectionManager (connect/disconnect/broadcast)
│
├── services/
│   ├── incident_service.py  create_incident, list_incidents, get_incident, acknowledge, resolve
│   └── fake_service.py      generate_fake_incident() — randomized realistic data
│
├── repositories/
│   └── incident_repo.py     insert, select_many (filters + sort + pagination), select_one, update_status
│
├── models/
│   └── incident.py          Incident SQLAlchemy model
│
├── schemas/
│   └── incident.py          IncidentCreate, IncidentResponse, PaginatedResponse, AcknowledgeRequest
│
└── db/
    └── session.py           Async SQLAlchemy engine, SessionLocal, get_db()
```

---

## Frontend Architecture

```
App.vue
  └── <router-view>
        ├── Dashboard.vue  (route: /)
        │     ├── wsStore.connect()       ← WebSocket (real-time feed)
        │     ├── incidentStore.fetch()   ← REST (initial + filtered load)
        │     ├── <FilterBar />           ← emits filter-change
        │     └── <IncidentList />        ← renders cards, pagination
        │           └── <IncidentCard />  ← Acknowledge / Resolve buttons
        │
        └── TestPanel.vue  (route: /test)
              └── <GeneratorLog />        ← log of generated incidents
```

### State Management (Pinia)

```
incidentStore
  state:  incidents[], total, page, pageSize, filters, sort, loading, error
  actions: fetchIncidents, acknowledge, resolve, applyFilters, setPage, upsertIncident

wsStore
  state:  connected, retryCount
  actions: connect, disconnect
  routing: init → seed incidentStore
           new_incident → incidentStore.upsertIncident (prepend)
           incident_updated → incidentStore.upsertIncident (update in place)
```

### HTTP Layer

`composables/useIncidentApi.js` — thin Axios wrappers, no state.
Called exclusively by Pinia store actions.
Base URL configured via `VITE_API_URL` env var.

---

## Real-Time Data Flow

```
Detection System
  └── POST /api/v1/incidents
        └── incident_service.create_incident()
              └── incident_repo.insert()  →  SQLite
              └── ws_manager.broadcast("new_incident", incident)
                    └── → all connected Dashboard clients
                          └── wsStore receives "new_incident"
                                └── incidentStore.upsertIncident()
                                      └── incident appears at top of Dashboard

Operator clicks Acknowledge
  └── incidentStore.acknowledge(id)
        └── PATCH /api/v1/incidents/{id}/acknowledge
              └── incident_service.acknowledge_incident()
                    └── incident_repo.update_status()  →  SQLite
                    └── ws_manager.broadcast("incident_updated", {...})
                          └── → all connected Dashboard clients
                                └── all operators see status change in real-time
```

---

## Tech Stack

| Layer | Choice | Reason |
|---|---|---|
| Backend framework | FastAPI + Uvicorn | Async, fast, minimal boilerplate, native WebSocket support |
| Database | SQLite + SQLAlchemy (async) | Zero infrastructure, single file, sufficient for this scale |
| Real-time | Native WebSockets (FastAPI built-in) | No extra dependencies, lightweight, one-way push fits the use case |
| Frontend framework | Vue 3 + Vite | Lightweight, Composition API, fast HMR |
| State management | Pinia | Official Vue store, simple and typed |
| HTTP client | Axios | Minimal, well-known |
| Containerization | Docker Compose | One command to run everything |

---

## Trade-offs

| Decision | Trade-off |
|---|---|
| SQLite over PostgreSQL | Zero infra overhead for an assessment; swap in PostgreSQL with a connection string change |
| Native WS over Socket.IO | Lighter, no extra dep; lose auto-reconnect (handled manually in wsStore) and rooms |
| No auth | Not in requirements; `acknowledged_by` field is nullable and ready when auth is added |
| Flat incident table | No normalization for location; simpler queries, slightly denormalized — fine at this scale |
| Docs-first approach | Schema and API designed before code so contracts are clear and implementation follows a spec |
