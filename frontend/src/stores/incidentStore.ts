import { defineStore } from 'pinia'
import { ref, reactive } from 'vue'
import { useIncidentApi } from '@/composables/useIncidentApi'
import { IncidentStatus, Severity } from '@/types/incident'
import type {
  Incident,
  IncidentFilters,
  SortField,
  SortOrder,
} from '@/types/incident'

// ---------------------------------------------------------------------------
// In-memory sort — mirrors the backend ORDER BY logic so WS updates stay
// visually consistent without a full re-fetch.
//
// Primary:   RESOLVED sinks to the bottom (status priority 0/1/2)
// Secondary: severity urgency DESC (CRITICAL=4 … LOW=1)
// Tertiary:  detected_at DESC (newest first as tiebreaker)
// ---------------------------------------------------------------------------

const _STATUS_PRIORITY: Record<IncidentStatus, number> = {
  [IncidentStatus.NEW]:          0,
  [IncidentStatus.ACKNOWLEDGED]: 1,
  [IncidentStatus.RESOLVED]:     2,
}

const _SEVERITY_PRIORITY: Record<Severity, number> = {
  [Severity.CRITICAL]: 4,
  [Severity.HIGH]:     3,
  [Severity.MEDIUM]:   2,
  [Severity.LOW]:      1,
}

function _sortIncidents(list: Incident[]): Incident[] {
  return [...list].sort((a, b) => {
    // 1. Status: NEW/ACKNOWLEDGED before RESOLVED
    const statusDiff = _STATUS_PRIORITY[a.status] - _STATUS_PRIORITY[b.status]
    if (statusDiff !== 0) return statusDiff

    // 2. Severity: CRITICAL → LOW (descending urgency)
    const sevDiff = _SEVERITY_PRIORITY[b.severity] - _SEVERITY_PRIORITY[a.severity]
    if (sevDiff !== 0) return sevDiff

    // 3. Newest detected first
    return new Date(b.detected_at).getTime() - new Date(a.detected_at).getTime()
  })
}

const api = useIncidentApi()

export const useIncidentStore = defineStore('incidents', () => {
  // -------------------------------------------------------------------------
  // State
  // -------------------------------------------------------------------------

  const incidents  = ref<Incident[]>([])
  const total      = ref(0)
  const page       = ref(1)
  const pageSize   = ref(20)
  const loading    = ref(false)
  const error      = ref<string | null>(null)

  const filters = reactive<IncidentFilters>({
    type:     null,
    severity: null,
    status:   null,
    highway:  null,
  })

  const sort = reactive<{ sort_by: SortField; order: SortOrder }>({
    sort_by: 'severity',
    order:   'desc',
  })

  // -------------------------------------------------------------------------
  // Fetch — builds full param object from current state and calls the API
  // -------------------------------------------------------------------------

  async function fetchIncidents(): Promise<void> {
    loading.value = true
    error.value   = null

    try {
      const result = await api.fetchIncidents({
        ...filters,
        sort_by:   sort.sort_by,
        order:     sort.order,
        page:      page.value,
        page_size: pageSize.value,
      })

      incidents.value = _sortIncidents(result.items)
      total.value     = result.total
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : 'Failed to fetch incidents'
    } finally {
      loading.value = false
    }
  }

  // -------------------------------------------------------------------------
  // Filter + sort — resets to page 1 and re-fetches
  // -------------------------------------------------------------------------

  async function applyFilters(newFilters: IncidentFilters): Promise<void> {
    Object.assign(filters, newFilters)
    page.value = 1
    await fetchIncidents()
  }

  async function applySort(sortBy: SortField, order: SortOrder): Promise<void> {
    sort.sort_by = sortBy
    sort.order   = order
    page.value   = 1
    await fetchIncidents()
  }

  async function setPage(n: number): Promise<void> {
    page.value = n
    await fetchIncidents()
  }

  function clearFilters(): void {
    filters.type     = null
    filters.severity = null
    filters.status   = null
    filters.highway  = null
    page.value = 1
    fetchIncidents()
  }

  // -------------------------------------------------------------------------
  // Lifecycle actions — acknowledge + resolve
  // -------------------------------------------------------------------------

  async function acknowledge(id: string, acknowledgedBy?: string): Promise<void> {
    const updated = await api.acknowledgeIncident(id, {
      acknowledged_by: acknowledgedBy ?? null,
    })
    _replaceInList(updated)
  }

  async function resolve(id: string): Promise<void> {
    const updated = await api.resolveIncident(id)
    _replaceInList(updated)
  }

  // -------------------------------------------------------------------------
  // upsertIncident — called by wsStore when a WS event arrives
  //
  //  - new_incident:      id not in list → prepend to top
  //  - incident_updated:  id exists → merge changed fields in place
  // -------------------------------------------------------------------------

  function upsertIncident(incoming: Incident | (Partial<Incident> & { id: string })): void {
    const idx = incidents.value.findIndex(i => i.id === incoming.id)

    if (idx === -1) {
      incidents.value.unshift(incoming as Incident)
      total.value += 1
    } else {
      incidents.value[idx] = { ...incidents.value[idx], ...incoming } as Incident
    }

    // Re-sort so RESOLVED sinks to the bottom and severity order is preserved
    incidents.value = _sortIncidents(incidents.value)
  }

  // -------------------------------------------------------------------------
  // Internal helpers
  // -------------------------------------------------------------------------

  function _replaceInList(updated: Incident): void {
    const idx = incidents.value.findIndex(i => i.id === updated.id)
    if (idx !== -1) {
      incidents.value[idx] = updated
      incidents.value = _sortIncidents(incidents.value)
    }
  }

  // -------------------------------------------------------------------------
  // Expose
  // -------------------------------------------------------------------------

  return {
    // state
    incidents,
    total,
    page,
    pageSize,
    loading,
    error,
    filters,
    sort,
    // actions
    fetchIncidents,
    applyFilters,
    applySort,
    setPage,
    clearFilters,
    acknowledge,
    resolve,
    upsertIncident,
  }
})
