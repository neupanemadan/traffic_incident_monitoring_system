/**
 * useIncidentApi — stateless Axios wrappers
 *
 * No state lives here. Every function makes one HTTP call and returns
 * the typed result. Pinia store actions are the only callers.
 *
 * baseURL comes from the Vite proxy in dev (/api → localhost:8000)
 * and from VITE_API_URL at build time for production.
 */

import axios from 'axios'
import type {
  AcknowledgePayload,
  FakeIncidentPayload,
  Incident,
  IncidentFilters,
  PaginatedIncidents,
  SortField,
  SortOrder,
} from '@/types/incident'

// ---------------------------------------------------------------------------
// Axios instance — base URL switches between dev proxy and prod env var
// ---------------------------------------------------------------------------

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? '',
  headers: { 'Content-Type': 'application/json' },
  timeout: 10_000,
})

// ---------------------------------------------------------------------------
// Query param builder for GET /incidents
// ---------------------------------------------------------------------------

interface FetchParams extends IncidentFilters {
  sort_by?:  SortField
  order?:    SortOrder
  page?:     number
  page_size?: number
}

function stripNulls(params: Record<string, unknown>): Record<string, unknown> {
  // Axios will include null/undefined as "null" string — strip them instead
  return Object.fromEntries(
    Object.entries(params).filter(([, v]) => v !== null && v !== undefined),
  )
}

// ---------------------------------------------------------------------------
// API functions
// ---------------------------------------------------------------------------

export function useIncidentApi() {
  /**
   * GET /api/v1/incidents
   * Returns paginated + filtered list.
   */
  async function fetchIncidents(params: FetchParams = {}): Promise<PaginatedIncidents> {
    const { data } = await api.get<PaginatedIncidents>(
      '/api/v1/incidents',
      { params: stripNulls(params as Record<string, unknown>) },
    )
    return data
  }

  /**
   * GET /api/v1/incidents/:id
   * Returns a single incident or throws 404.
   */
  async function fetchIncident(id: string): Promise<Incident> {
    const { data } = await api.get<Incident>(`/api/v1/incidents/${id}`)
    return data
  }

  /**
   * PATCH /api/v1/incidents/:id/acknowledge
   * Transitions NEW → ACKNOWLEDGED.
   */
  async function acknowledgeIncident(
    id: string,
    payload: AcknowledgePayload = {},
  ): Promise<Incident> {
    const { data } = await api.patch<Incident>(
      `/api/v1/incidents/${id}/acknowledge`,
      payload,
    )
    return data
  }

  /**
   * PATCH /api/v1/incidents/:id/resolve
   * Transitions ACKNOWLEDGED → RESOLVED.
   */
  async function resolveIncident(id: string): Promise<Incident> {
    const { data } = await api.patch<Incident>(`/api/v1/incidents/${id}/resolve`)
    return data
  }

  /**
   * POST /api/v1/incidents/fake
   * Generates a randomized incident. type/severity are optional overrides.
   */
  async function generateFakeIncident(
    payload: FakeIncidentPayload = {},
  ): Promise<Incident> {
    const { data } = await api.post<Incident>(
      '/api/v1/incidents/fake',
      stripNulls(payload as Record<string, unknown>),
    )
    return data
  }

  return {
    fetchIncidents,
    fetchIncident,
    acknowledgeIncident,
    resolveIncident,
    generateFakeIncident,
  }
}
