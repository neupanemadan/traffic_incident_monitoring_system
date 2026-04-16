# Incident Data Model

## Design Reasoning

The incident model answers 5 questions:

1. **What happened?** → `type` + `severity` + `description`
2. **Where?** → `highway` + `mile_marker` + `direction` + `latitude` + `longitude`
3. **Which camera?** → `camera_id` + `image_url`
4. **What state is it in?** → `status` + lifecycle timestamps
5. **When?** → `detected_at` (camera time) vs `created_at` (API ingestion time) — kept separate because network/processing delay is real

---

## Enums

### IncidentType
| Value | Description |
|---|---|
| `STOPPED_VEHICLE` | Car or truck stopped in a live lane or on the shoulder |
| `DEBRIS` | Object detected on the road surface |
| `CONGESTION` | Abnormal traffic slowdown |
| `WRONG_WAY_DRIVER` | Vehicle travelling against traffic direction |
| `ACCIDENT` | Collision detected |

### Severity
| Value | Description |
|---|---|
| `LOW` | Monitor only — no immediate action needed |
| `MEDIUM` | Warrants attention — dispatch at operator discretion |
| `HIGH` | Likely needs a response team dispatched |
| `CRITICAL` | Immediate dispatch required |

### IncidentStatus
| Value | Description |
|---|---|
| `NEW` | Just ingested — not yet seen by an operator |
| `ACKNOWLEDGED` | Operator has seen it and is handling |
| `RESOLVED` | Situation has been cleared |

### RoadDirection
| Value |
|---|
| `NORTHBOUND` |
| `SOUTHBOUND` |
| `EASTBOUND` |
| `WESTBOUND` |
| `UNKNOWN` |

---

## Field Table

| Column | Type | Nullable | Notes |
|---|---|---|---|
| `id` | UUID | No | Primary key, generated server-side |
| `type` | Enum(IncidentType) | No | What kind of incident |
| `severity` | Enum(Severity) | No | How critical it is |
| `status` | Enum(IncidentStatus) | No | Default: `NEW` |
| `description` | String(500) | No | Human-readable summary from the detection system |
| `highway` | String(20) | No | e.g. `"I-95"`, `"US-101"` |
| `mile_marker` | Float | No | Distance marker position on the highway |
| `direction` | Enum(RoadDirection) | No | Which carriageway the incident is on |
| `latitude` | Float | No | GPS coordinate |
| `longitude` | Float | No | GPS coordinate |
| `camera_id` | String(50) | No | ID of the camera that detected the incident |
| `image_url` | String(500) | **Yes** | Snapshot from camera — nullable, may not always be produced |
| `detected_at` | DateTime (UTC) | No | When the camera detected the event (sent by detection system) |
| `created_at` | DateTime (UTC) | No | When the API received and stored the event — server default `utcnow` |
| `acknowledged_at` | DateTime (UTC) | **Yes** | Stamped when operator acknowledges |
| `resolved_at` | DateTime (UTC) | **Yes** | Stamped when incident is resolved |
| `acknowledged_by` | String(100) | **Yes** | Operator identifier — nullable for now, future-proof for auth |

---

## Lifecycle State Machine

```
        [Detection System]
               │
               ▼
           NEW (created_at set)
               │
       operator sees it
               │
               ▼
       ACKNOWLEDGED (acknowledged_at + acknowledged_by set)
               │
       situation cleared
               │
               ▼
         RESOLVED (resolved_at set)
```

**Valid transitions only:** `NEW → ACKNOWLEDGED → RESOLVED`
- No backwards transitions
- No skipping (cannot resolve without acknowledging first)
- Each transition stamps a timestamp

---

## What is NOT Stored (and Why)

| Omitted Field | Reason |
|---|---|
| Video clip URL | Out of scope — image snapshot is sufficient for this layer |
| Operator notes | Not in requirements — easy column to add later |
| Lane number | Too granular — `mile_marker` + `direction` is sufficient for dispatch |
| Response team info | Dispatch is a downstream system, not our concern |
