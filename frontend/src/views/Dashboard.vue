<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue'
import { useIncidentStore } from '@/stores/incidentStore'
import { useWsStore } from '@/stores/wsStore'
import FilterBar from '@/components/FilterBar.vue'
import IncidentList from '@/components/IncidentList.vue'
import type { IncidentFilters, SortField, SortOrder } from '@/types/incident'

const incidentStore = useIncidentStore()
const wsStore       = useWsStore()

onMounted(() => {
  wsStore.connect()
  incidentStore.fetchIncidents()
})

onUnmounted(() => {
  wsStore.disconnect()
})

interface FilterPayload extends IncidentFilters {
  sort_by: SortField
  order:   SortOrder
}

async function onFilterChange(payload: FilterPayload) {
  const { sort_by, order, ...filters } = payload
  await incidentStore.applySort(sort_by, order)
  await incidentStore.applyFilters(filters)
}
</script>

<template>
  <div class="dashboard">
    <!-- Connection status bar -->
    <div class="ws-status" :class="wsStore.connected ? 'ws-status--ok' : 'ws-status--reconnecting'">
      <span class="ws-dot" />
      <span v-if="wsStore.connected">Live — WebSocket connected</span>
      <span v-else>Reconnecting… (attempt {{ wsStore.retryCount }})</span>
    </div>

    <FilterBar @filter-change="onFilterChange" />
    <IncidentList />
  </div>
</template>

<style scoped>
.dashboard {
  display: flex;
  flex-direction: column;
}

.ws-status {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.4rem 1rem;
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 0.03em;
  border-radius: 0 0 6px 6px;
  margin-bottom: 0.25rem;
}

.ws-status--ok {
  background: #f0fdf4;
  color: #16a34a;
  border: 1px solid #bbf7d0;
  border-top: none;
}

.ws-status--reconnecting {
  background: #fffbeb;
  color: #d97706;
  border: 1px solid #fde68a;
  border-top: none;
}

.ws-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: currentColor;
  flex-shrink: 0;
}

.ws-status--reconnecting .ws-dot {
  animation: pulse 1s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50%       { opacity: 0.3; }
}
</style>
