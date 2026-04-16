# Frontend Design

## Tech
- Vue 3 (Composition API) + Vite
- Pinia — state management
- Axios — HTTP requests
- Native WebSocket API — real-time connection
- Scoped CSS only — no UI framework

---

## Folder Structure

```
frontend/src/
├── main.js                        App entry — mounts app, registers Pinia + Router
├── App.vue                        Root layout: nav bar + <router-view>
│
├── router/
│   └── index.js                   / → Dashboard,  /test → TestPanel
│
├── stores/
│   ├── incidentStore.js           Incidents list, filters, pagination, actions
│   └── wsStore.js                 WebSocket connection state + event routing
│
├── composables/
│   └── useIncidentApi.js          Axios wrappers — stateless HTTP calls
│
├── views/
│   ├── Dashboard.vue              Page 1: live operator feed
│   └── TestPanel.vue              Page 2: fake event generator
│
└── components/
    ├── FilterBar.vue              Type/severity/status/highway dropdowns + sort controls
    ├── IncidentList.vue           Renders IncidentCard list + pagination controls
    ├── IncidentCard.vue           Single incident: all fields + Acknowledge/Resolve buttons
    ├── SeverityBadge.vue          Color-coded severity pill
    ├── StatusBadge.vue            Color-coded status pill
    └── GeneratorLog.vue           Scrollable log of recently generated fake incidents
```

---

## Pinia Stores

### `incidentStore.js`

**State**
```
incidents[]     Current page of incidents
total           Total count across all pages (from API response)
page            Current page number (default: 1)
pageSize        Items per page (default: 20)
filters:
  type          IncidentType | null
  severity      Severity | null
  status        IncidentStatus | null
  highway       string | null
sort:
  sort_by       'detected_at' | 'severity' | 'created_at'  (default: 'detected_at')
  order         'asc' | 'desc'  (default: 'desc')
loading         bool
error           string | null
```

**Actions**
```
fetchIncidents()          Call GET /api/v1/incidents with current filters/sort/page
acknowledge(id)           Call PATCH /{id}/acknowledge, update incident in list
resolve(id)               Call PATCH /{id}/resolve, update incident in list
applyFilters(filters)     Set filter state, reset page to 1, call fetchIncidents()
setPage(n)                Set page, call fetchIncidents()
upsertIncident(incident)  Called by wsStore:
                            - if id not in list → prepend (new_incident event)
                            - if id exists → update in place (incident_updated event)
```

---

### `wsStore.js`

**State**
```
connected     bool
retryCount    int  (used for backoff display and logic)
```

**Actions**
```
connect()       Open WS to ws://localhost:8000/ws
                On message → route to incidentStore based on event type
                On close   → set connected=false, schedule reconnect with backoff
disconnect()    Close connection cleanly
```

**Event Routing**
```
"init"              → incidentStore.incidents = data  (seed on connect)
"new_incident"      → incidentStore.upsertIncident(data)  (prepend)
"incident_updated"  → incidentStore.upsertIncident(data)  (update in place)
```

**Reconnect backoff:** 2s → 4s → 8s → 30s (cap). UI shows "Reconnecting..." while retrying.

---

## Composable: `useIncidentApi.js`

Thin Axios wrappers — no state. Called only by Pinia store actions.

```
fetchIncidents(params)                  GET /api/v1/incidents
fetchIncident(id)                       GET /api/v1/incidents/:id
acknowledgeIncident(id, acknowledgedBy) PATCH /api/v1/incidents/:id/acknowledge
resolveIncident(id)                     PATCH /api/v1/incidents/:id/resolve
generateFakeIncident(type?, severity?)  POST /api/v1/incidents/fake
```

Axios `baseURL` is set via `VITE_API_URL` env var (default: `http://localhost:8000`).

---

## Pages

### Page 1: `Dashboard.vue` — Operator Feed

**On mount:**
1. `wsStore.connect()` — opens WebSocket, receives `init` event with last 20 incidents
2. `incidentStore.fetchIncidents()` — loads first page via REST

**Template:**
- WS status indicator (green dot = connected, "Reconnecting..." = retrying)
- `<FilterBar />` — emits `filter-change` → `incidentStore.applyFilters()`
- `<IncidentList />` — reads from `incidentStore`, handles pagination

**On unmount:** `wsStore.disconnect()`

---

### Page 2: `TestPanel.vue` — Fake Event Generator

**Local state:**
```
selectedType      IncidentType | null  (optional override)
selectedSeverity  Severity | null      (optional override)
generatedLog[]    Last 10 generated incidents (local only)
generating        bool  (button loading state)
```

**On "Generate" click:**
1. Call `useIncidentApi.generateFakeIncident(selectedType, selectedSeverity)`
2. Prepend result to `generatedLog`
3. Result also arrives via WebSocket → appears on Dashboard automatically

**Template:**
- Type dropdown (optional)
- Severity dropdown (optional)
- "Generate Random Incident" button (shows spinner while loading)
- `<GeneratorLog :items="generatedLog" />`

---

## Components

### `FilterBar.vue`
- Props: none
- Emits: `filter-change` → `{ type, severity, status, highway, sort_by, order }`
- Controls: Type dropdown, Severity dropdown, Status dropdown, Highway text input, sort_by select, asc/desc toggle, "Clear" button
- Filters apply immediately on change (no debounce — each change = one API call)

### `IncidentList.vue`
- Props: none (reads `incidentStore` directly)
- Renders: `<IncidentCard v-for="incident in incidentStore.incidents" />`
- Pagination: Prev / Next + "Page X of Y" label → calls `incidentStore.setPage()`
- Incidents arriving via WebSocket get a brief CSS highlight animation (`.is-new` class)

### `IncidentCard.vue`
- Props: `incident` (full incident object)
- Displays: `<SeverityBadge>`, `<StatusBadge>`, type label, highway + mile_marker + direction, description, camera_id, image (if present), `detected_at` formatted timestamp
- **Acknowledge button:** shown when `status === 'NEW'` → calls `incidentStore.acknowledge(id)`
- **Resolve button:** shown when `status === 'ACKNOWLEDGED'` → calls `incidentStore.resolve(id)`
- Both buttons show a loading spinner during async call
- Visual urgency: `CRITICAL` → red left border + light red background tint; `HIGH` → orange left border

### `SeverityBadge.vue`
- Props: `severity` (string)
- Colored pill: `CRITICAL`=red, `HIGH`=orange, `MEDIUM`=yellow, `LOW`=green

### `StatusBadge.vue`
- Props: `status` (string)
- Colored pill: `NEW`=blue, `ACKNOWLEDGED`=purple, `RESOLVED`=grey

### `GeneratorLog.vue`
- Props: `items[]`
- Compact rows (newest first): type + severity + highway + `detected_at`

---

## Data Flow Diagram

```
WebSocket
  "init"             → incidentStore.incidents = data
  "new_incident"     → incidentStore.upsertIncident()  (prepend)
  "incident_updated" → incidentStore.upsertIncident()  (update in place)

Dashboard.vue
  └── FilterBar      emits filter-change
        └── incidentStore.applyFilters()
              └── useIncidentApi.fetchIncidents()
                    └── GET /api/v1/incidents

  └── IncidentList   reads incidentStore.incidents  ◄── WebSocket feeds here too
        └── IncidentCard
              ├── Acknowledge → incidentStore.acknowledge(id)
              │     └── PATCH /{id}/acknowledge → server broadcasts "incident_updated"
              └── Resolve    → incidentStore.resolve(id)
                    └── PATCH /{id}/resolve → server broadcasts "incident_updated"

TestPanel.vue
  └── Generate → useIncidentApi.generateFakeIncident()
        └── POST /api/v1/incidents/fake
              └── server broadcasts "new_incident" → Dashboard updates automatically
```
