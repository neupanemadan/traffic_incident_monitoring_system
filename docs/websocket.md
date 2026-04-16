# WebSocket Protocol

## Endpoint

```
WS ws://localhost:8000/ws
```

The dashboard connects to this on load. The server maintains a list of all active connections
and broadcasts to all of them whenever an incident is created or updated.

---

## Connection Lifecycle

### On Connect
The server immediately sends the last 20 incidents as an initial seed payload so the
dashboard can populate without waiting for a REST call.

```json
{
  "event": "init",
  "data": [
    { ...full incident object... },
    { ...full incident object... }
  ]
}
```

### On Disconnect
The client is silently removed from the broadcast list. No message is sent.

---

## Server → Client Events

All messages follow this envelope:
```json
{
  "event": "<event_name>",
  "data": { ... }
}
```

### `init`
Sent once immediately on connection. Contains the last 20 incidents (newest first).

```json
{
  "event": "init",
  "data": [ ...array of incident objects... ]
}
```

**Client action:** Replace local incident list with this data.

---

### `new_incident`
Broadcast to all connected clients when a new incident is ingested
(via `POST /api/v1/incidents` or `POST /api/v1/incidents/fake`).

```json
{
  "event": "new_incident",
  "data": {
    "id": "a3f1c2d4-...",
    "type": "WRONG_WAY_DRIVER",
    "severity": "CRITICAL",
    "status": "NEW",
    "description": "Vehicle travelling southbound in northbound lane",
    "highway": "I-405",
    "mile_marker": 18.7,
    "direction": "NORTHBOUND",
    "latitude": 34.0522,
    "longitude": -118.2437,
    "camera_id": "CAM-I405-018",
    "image_url": null,
    "detected_at": "2024-04-16T11:02:45Z",
    "created_at": "2024-04-16T11:02:46Z",
    "acknowledged_at": null,
    "resolved_at": null,
    "acknowledged_by": null
  }
}
```

**Client action:** Prepend to the top of the incident list. Apply a brief highlight animation.

---

### `incident_updated`
Broadcast to all connected clients when an incident's status changes
(via `PATCH /acknowledge` or `PATCH /resolve`).

```json
{
  "event": "incident_updated",
  "data": {
    "id": "a3f1c2d4-...",
    "status": "ACKNOWLEDGED",
    "acknowledged_at": "2024-04-16T11:05:10Z",
    "acknowledged_by": "operator-3"
  }
}
```

**Client action:** Find the incident by `id` in the local list and update its fields in place.
This ensures all operator dashboards stay in sync when any one operator takes action.

---

## Client Reconnect Strategy

The client uses exponential backoff on disconnect:

| Attempt | Wait |
|---|---|
| 1 | 2s |
| 2 | 4s |
| 3 | 8s |
| 4+ | 30s (cap) |

On successful reconnect the server sends a fresh `init` event, re-seeding the client's incident list.

The UI shows a **"Reconnecting..."** indicator (`wsStore.retryCount > 0`) and a green dot when connected.

---

## Notes

- The WebSocket connection is read-only from the client's perspective — clients receive events but never send any.
- All status mutations go through the REST API (`PATCH` endpoints), which then trigger broadcasts.
- This keeps the WS layer simple and the REST layer authoritative.
