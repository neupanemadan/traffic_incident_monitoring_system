import { defineStore } from 'pinia'
import { ref } from 'vue'
import { useIncidentStore } from '@/stores/incidentStore'
import type { WsEvent } from '@/types/incident'

// ---------------------------------------------------------------------------
// Reconnect backoff schedule (ms): 2s → 4s → 8s → 30s cap
// ---------------------------------------------------------------------------

const BACKOFF_SCHEDULE: number[] = [2_000, 4_000, 8_000, 30_000]

function getBackoffDelay(attempt: number): number {
  const idx = Math.min(attempt, BACKOFF_SCHEDULE.length - 1)
  return BACKOFF_SCHEDULE[idx]!
}

export const useWsStore = defineStore('ws', () => {
  // -------------------------------------------------------------------------
  // State
  // -------------------------------------------------------------------------

  const connected   = ref(false)
  const retryCount  = ref(0)

  let socket: WebSocket | null = null
  let retryTimer: ReturnType<typeof setTimeout> | null = null

  // -------------------------------------------------------------------------
  // Connect
  // -------------------------------------------------------------------------

  function connect(): void {
    // Prevent duplicate connections
    if (socket && socket.readyState === WebSocket.OPEN) return

    const wsUrl = `${import.meta.env.VITE_WS_URL ?? 'ws://localhost:8000'}/ws`
    socket = new WebSocket(wsUrl)

    socket.onopen = () => {
      connected.value  = true
      retryCount.value = 0
      _clearRetryTimer()
    }

    socket.onmessage = (event: MessageEvent) => {
      try {
        const msg = JSON.parse(event.data) as WsEvent
        _routeEvent(msg)
      } catch {
        console.warn('[WS] Failed to parse message:', event.data)
      }
    }

    socket.onclose = () => {
      connected.value = false
      socket = null
      _scheduleReconnect()
    }

    socket.onerror = () => {
      // onclose fires after onerror — let onclose handle the reconnect
      connected.value = false
    }
  }

  // -------------------------------------------------------------------------
  // Disconnect — explicit clean close, no reconnect
  // -------------------------------------------------------------------------

  function disconnect(): void {
    _clearRetryTimer()
    if (socket) {
      // Remove onclose so the backoff logic doesn't fire on intentional close
      socket.onclose = null
      socket.close()
      socket = null
    }
    connected.value  = false
    retryCount.value = 0
  }

  // -------------------------------------------------------------------------
  // Event routing — dispatches each WS event to the incident store
  // -------------------------------------------------------------------------

  function _routeEvent(msg: WsEvent): void {
    const store = useIncidentStore()

    switch (msg.event) {
      case 'init':
        // Seed the incident list with the last N incidents from the server
        store.incidents = msg.data
        store.total     = msg.data.length
        break

      case 'new_incident':
        // Prepend to the live feed — upsertIncident handles the prepend logic
        store.upsertIncident(msg.data)
        break

      case 'incident_updated':
        // Merge changed fields (status + timestamps) into the existing card
        store.upsertIncident(msg.data)
        break

      default:
        console.warn('[WS] Unknown event:', msg)
    }
  }

  // -------------------------------------------------------------------------
  // Reconnect backoff
  // -------------------------------------------------------------------------

  function _scheduleReconnect(): void {
    const delay = getBackoffDelay(retryCount.value)
    retryCount.value += 1

    retryTimer = setTimeout(() => {
      connect()
    }, delay)
  }

  function _clearRetryTimer(): void {
    if (retryTimer !== null) {
      clearTimeout(retryTimer)
      retryTimer = null
    }
  }

  // -------------------------------------------------------------------------
  // Expose
  // -------------------------------------------------------------------------

  return {
    connected,
    retryCount,
    connect,
    disconnect,
  }
})
