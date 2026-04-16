<script setup lang="ts">
import { ref, computed } from 'vue'
import { useIncidentStore } from '@/stores/incidentStore'
import SeverityBadge from '@/components/SeverityBadge.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { IncidentStatus, Severity } from '@/types/incident'
import type { Incident } from '@/types/incident'

const props = defineProps<{ incident: Incident }>()

const store = useIncidentStore()

const acknowledging = ref(false)
const resolving     = ref(false)

async function acknowledge() {
  acknowledging.value = true
  try {
    await store.acknowledge(props.incident.id)
  } finally {
    acknowledging.value = false
  }
}

async function resolve() {
  resolving.value = true
  try {
    await store.resolve(props.incident.id)
  } finally {
    resolving.value = false
  }
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    month: 'short', day: 'numeric',
    hour:  '2-digit', minute: '2-digit', second: '2-digit',
  })
}

const cardClass = computed(() => ({
  'card--critical': props.incident.severity === Severity.CRITICAL,
  'card--high':     props.incident.severity === Severity.HIGH,
}))
</script>

<template>
  <div class="card" :class="cardClass">
    <!-- Header row: badges + type -->
    <div class="card__header">
      <span class="card__type">{{ incident.type.replace(/_/g, ' ') }}</span>
      <div class="card__badges">
        <SeverityBadge :severity="incident.severity" />
        <StatusBadge   :status="incident.status" />
      </div>
    </div>

    <!-- Location -->
    <div class="card__location">
      <span class="card__highway">{{ incident.highway }}</span>
      <span class="card__sep">·</span>
      <span>MM {{ incident.mile_marker.toFixed(1) }}</span>
      <span class="card__sep">·</span>
      <span>{{ incident.direction }}</span>
    </div>

    <!-- Description -->
    <p class="card__description">{{ incident.description }}</p>

    <!-- Camera + time -->
    <div class="card__meta">
      <span class="card__camera">📷 {{ incident.camera_id }}</span>
      <span class="card__time">{{ formatDate(incident.detected_at) }}</span>
    </div>

    <img v-if="incident.image_url" :src="incident.image_url" alt="Incident snapshot" class="card__image" />

    <!-- Actions -->
    <div v-if="incident.status !== IncidentStatus.RESOLVED" class="card__actions">
      <button
        v-if="incident.status === IncidentStatus.NEW"
        class="btn btn--acknowledge"
        :disabled="acknowledging"
        @click="acknowledge"
      >
        <span v-if="acknowledging" class="spinner" />
        <span v-else>Acknowledge</span>
      </button>

      <button
        v-if="incident.status === IncidentStatus.ACKNOWLEDGED"
        class="btn btn--resolve"
        :disabled="resolving"
        @click="resolve"
      >
        <span v-if="resolving" class="spinner" />
        <span v-else>Resolve</span>
      </button>
    </div>
  </div>
</template>

<style scoped>
.card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-left: 3px solid #e2e8f0;
  border-radius: 8px;
  padding: 1rem 1.1rem;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  box-shadow: 0 1px 3px rgba(0,0,0,0.04);
  transition: box-shadow 0.15s;
}

.card:hover {
  box-shadow: 0 2px 8px rgba(0,0,0,0.08);
}

.card--critical {
  border-left-color: #ef4444;
  background: #fff8f8;
}

.card--high {
  border-left-color: #f97316;
  background: #fffaf6;
}

.card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.card__type {
  font-size: 0.85rem;
  font-weight: 700;
  color: #1e293b;
  text-transform: capitalize;
  letter-spacing: 0.01em;
}

.card__badges {
  display: flex;
  gap: 0.4rem;
  flex-wrap: wrap;
}

.card__location {
  font-size: 0.78rem;
  color: #64748b;
  display: flex;
  gap: 0.35rem;
  align-items: center;
  flex-wrap: wrap;
}

.card__highway {
  color: #2563eb;
  font-weight: 600;
}

.card__sep {
  color: #cbd5e1;
}

.card__description {
  font-size: 0.82rem;
  color: #334155;
  margin: 0;
  line-height: 1.55;
}

.card__meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.72rem;
  color: #94a3b8;
  flex-wrap: wrap;
  gap: 0.3rem;
}

.card__camera {
  font-family: monospace;
  color: #64748b;
}

.card__image {
  width: 100%;
  max-height: 160px;
  object-fit: cover;
  border-radius: 4px;
  border: 1px solid #e2e8f0;
}

.card__actions {
  display: flex;
  gap: 0.5rem;
  margin-top: 0.25rem;
}

.btn {
  padding: 0.3rem 0.85rem;
  border: none;
  border-radius: 5px;
  font-size: 0.78rem;
  font-weight: 600;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 90px;
  min-height: 28px;
  transition: opacity 0.15s, background 0.15s;
}

.btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.btn--acknowledge {
  background: #eff6ff;
  color: #1d4ed8;
  border: 1px solid #93c5fd;
}

.btn--acknowledge:hover:not(:disabled) {
  background: #2563eb;
  color: #ffffff;
  border-color: #2563eb;
}

.btn--resolve {
  background: #f0fdf4;
  color: #15803d;
  border: 1px solid #86efac;
}

.btn--resolve:hover:not(:disabled) {
  background: #16a34a;
  color: #ffffff;
  border-color: #16a34a;
}

/* Spinner */
.spinner {
  width: 12px;
  height: 12px;
  border: 2px solid rgba(0,0,0,0.15);
  border-top-color: currentColor;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
  display: inline-block;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}
</style>
