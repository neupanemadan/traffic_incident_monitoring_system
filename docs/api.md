# API Reference

## Base URL
```
http://localhost:8000/api/v1
```

---

## Endpoints Summary

| Method | Path | Who calls it | Purpose |
|---|---|---|---|
| `POST` | `/incidents` | Detection system | Ingest a new incident |
| `GET` | `/incidents` | Dashboard | List with filter / sort / paginate |
| `GET` | `/incidents/{id}` | Dashboard | Single incident detail |
| `PATCH` | `/incidents/{id}/acknowledge` | Operator | Acknowledge an incident |
| `PATCH` | `/incidents/{id}/resolve` | Operator | Resolve an incident |
| `POST` | `/incidents/fake` | Test Panel | Generate a fake incident |

---

## 1. Ingest a New Incident

```
POST /api/v1/incidents
```

Called by the AI detection system when it spots an event on camera.
The API saves it to the database then broadcasts it via WebSocket to all connected dashboard clients.

### Request Body
```json
{
  "type": "STOPPED_VEHICLE",
  "severity": "HIGH",
  "description": "White sedan stopped in live lane 2, hazard lights not active",
  "highway": "I-95",
  "mile_marker": 42.3,
  "direction": "NORTHBOUND",
  "latitude": 40.7128,
  "longitude": -74.0060,
  "camera_id": "CAM-I95-042",
  "image_url": "https://storage.example.com/snapshots/cam042-20240416T103522.jpg",
  "detected_at": "2024-04-16T10:35:22Z"
}
```

`image_url` is optional. All other fields are required.

### Response `201 Created`
```json
{
  "id": "a3f1c2d4-8b1e-4c2a-9f3d-1a2b3c4d5e6f",
  "type": "STOPPED_VEHICLE",
  "severity": "HIGH",
  "status": "NEW",
  "description": "White sedan stopped in live lane 2, hazard lights not active",
  "highway": "I-95",
  "mile_marker": 42.3,
  "direction": "NORTHBOUND",
  "latitude": 40.7128,
  "longitude": -74.0060,
  "camera_id": "CAM-I95-042",
  "image_url": "https://storage.example.com/snapshots/cam042-20240416T103522.jpg",
  "detected_at": "2024-04-16T10:35:22Z",
  "created_at": "2024-04-16T10:35:24Z",
  "acknowledged_at": null,
  "resolved_at": null,
  "acknowledged_by": null
}
```

### Errors
- `422 Unprocessable Entity` — missing required fields or invalid enum value

---

## 2. List Incidents

```
GET /api/v1/incidents
```

Used by the dashboard on load and whenever filters, sort, or page changes.

### Query Parameters

| Param | Type | Default | Description |
|---|---|---|---|
| `type` | IncidentType | — | Filter by incident type |
| `severity` | Severity | — | Filter by severity level |
| `status` | IncidentStatus | — | Filter by lifecycle status |
| `highway` | string | — | Filter by highway name (exact match) |
| `sort_by` | `detected_at` \| `severity` \| `created_at` | `detected_at` | Field to sort by |
| `order` | `asc` \| `desc` | `desc` | Sort direction |
| `page` | int | `1` | Page number (1-indexed) |
| `page_size` | int | `20` | Items per page — max `100` |

### Example Request
```
GET /api/v1/incidents?severity=CRITICAL&status=NEW&sort_by=detected_at&order=desc&page=1&page_size=20
```

### Response `200 OK`
```json
{
  "total": 84,
  "page": 1,
  "page_size": 20,
  "items": [
    {
      "id": "a3f1c2d4-...",
      "type": "STOPPED_VEHICLE",
      "severity": "CRITICAL",
      "status": "NEW",
      "description": "Vehicle stopped across two lanes",
      "highway": "I-95",
      "mile_marker": 42.3,
      "direction": "NORTHBOUND",
      "latitude": 40.7128,
      "longitude": -74.0060,
      "camera_id": "CAM-I95-042",
      "image_url": "https://...",
      "detected_at": "2024-04-16T10:35:22Z",
      "created_at": "2024-04-16T10:35:24Z",
      "acknowledged_at": null,
      "resolved_at": null,
      "acknowledged_by": null
    }
  ]
}
```

---

## 3. Get Single Incident

```
GET /api/v1/incidents/{id}
```

Returns full detail for one incident. Used when an operator clicks a card.

### Response `200 OK`
Full incident object (same shape as items in list response).

### Errors
- `404 Not Found` — `{ "detail": "Incident not found" }`

---

## 4. Acknowledge an Incident

```
PATCH /api/v1/incidents/{id}/acknowledge
```

Operator has seen the incident and is handling it.
Sets `status → ACKNOWLEDGED`, stamps `acknowledged_at`.

### Request Body
```json
{
  "acknowledged_by": "operator-7"
}
```
`acknowledged_by` is optional — nullable for now, ready for when auth is added.

### Response `200 OK`
```json
{
  "id": "a3f1c2d4-...",
  "status": "ACKNOWLEDGED",
  "acknowledged_at": "2024-04-16T10:37:05Z",
  "acknowledged_by": "operator-7",
  ...
}
```

### Errors
- `404 Not Found` — incident does not exist
- `409 Conflict` — `{ "detail": "Incident is already acknowledged" }` (if already ACKNOWLEDGED or RESOLVED)

---

## 5. Resolve an Incident

```
PATCH /api/v1/incidents/{id}/resolve
```

Operator marks the situation as cleared.
Sets `status → RESOLVED`, stamps `resolved_at`.

### Request Body
None required.

### Response `200 OK`
```json
{
  "id": "a3f1c2d4-...",
  "status": "RESOLVED",
  "resolved_at": "2024-04-16T10:52:10Z",
  ...
}
```

### Errors
- `404 Not Found` — incident does not exist
- `409 Conflict` — `{ "detail": "Incident must be acknowledged before it can be resolved" }` (if status is NEW)
- `409 Conflict` — `{ "detail": "Incident is already resolved" }` (if already RESOLVED)

---

## 6. Generate a Fake Incident

```
POST /api/v1/incidents/fake
```

Used by the Test Panel. Generates a realistic randomized incident, saves it to the database,
and broadcasts it via WebSocket — exactly the same path as a real ingestion.

### Request Body (all fields optional)
```json
{
  "type": "ACCIDENT",
  "severity": "CRITICAL"
}
```
If `type` or `severity` are omitted, they are randomized.

### Response `201 Created`
Full incident object with all fields filled in (randomized where not specified).

---

## Error Response Shape

All errors follow the same shape:
```json
{
  "detail": "Human readable error message"
}
```
