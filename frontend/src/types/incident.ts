// ---------------------------------------------------------------------------
// Enums — mirror the backend Python enums exactly
// ---------------------------------------------------------------------------

export enum IncidentType {
  STOPPED_VEHICLE  = 'STOPPED_VEHICLE',
  DEBRIS           = 'DEBRIS',
  CONGESTION       = 'CONGESTION',
  WRONG_WAY_DRIVER = 'WRONG_WAY_DRIVER',
  ACCIDENT         = 'ACCIDENT',
}

export enum Severity {
  LOW      = 'LOW',
  MEDIUM   = 'MEDIUM',
  HIGH     = 'HIGH',
  CRITICAL = 'CRITICAL',
}

export enum IncidentStatus {
  NEW          = 'NEW',
  ACKNOWLEDGED = 'ACKNOWLEDGED',
  RESOLVED     = 'RESOLVED',
}

export enum RoadDirection {
  NORTHBOUND = 'NORTHBOUND',
  SOUTHBOUND = 'SOUTHBOUND',
  EASTBOUND  = 'EASTBOUND',
  WESTBOUND  = 'WESTBOUND',
  UNKNOWN    = 'UNKNOWN',
}

// ---------------------------------------------------------------------------
// Core incident shape — matches IncidentResponse from the backend
// ---------------------------------------------------------------------------

export interface Incident {
  id:              string
  type:            IncidentType
  severity:        Severity
  status:          IncidentStatus
  description:     string
  highway:         string
  mile_marker:     number
  direction:       RoadDirection
  latitude:        number
  longitude:       number
  camera_id:       string
  image_url:       string | null
  detected_at:     string   // ISO-8601 UTC string from API
  created_at:      string
  acknowledged_at: string | null
  resolved_at:     string | null
  acknowledged_by: string | null
}

// ---------------------------------------------------------------------------
// Paginated list response — matches PaginatedIncidents from backend
// ---------------------------------------------------------------------------

export interface PaginatedIncidents {
  total:     number
  page:      number
  page_size: number
  items:     Incident[]
}

// ---------------------------------------------------------------------------
// Filter + sort state — maps to GET /incidents query params
// ---------------------------------------------------------------------------

export interface IncidentFilters {
  type?:     IncidentType | null
  severity?: Severity | null
  status?:   IncidentStatus | null
  highway?:  string | null
}

export type SortField = 'detected_at' | 'severity' | 'created_at'
export type SortOrder = 'asc' | 'desc'

export interface SortState {
  sort_by: SortField
  order:   SortOrder
}

// ---------------------------------------------------------------------------
// WebSocket message envelopes — matches server → client event shapes
// ---------------------------------------------------------------------------

export interface WsInitEvent {
  event: 'init'
  data:  Incident[]
}

export interface WsNewIncidentEvent {
  event: 'new_incident'
  data:  Incident
}

export interface WsIncidentUpdatedEvent {
  event: 'incident_updated'
  data: {
    id:              string
    status:          IncidentStatus
    acknowledged_at?: string | null
    acknowledged_by?: string | null
    resolved_at?:     string | null
  }
}

export type WsEvent = WsInitEvent | WsNewIncidentEvent | WsIncidentUpdatedEvent

// ---------------------------------------------------------------------------
// API request payloads
// ---------------------------------------------------------------------------

export interface AcknowledgePayload {
  acknowledged_by?: string | null
}

export interface FakeIncidentPayload {
  type?:     IncidentType | null
  severity?: Severity | null
}
