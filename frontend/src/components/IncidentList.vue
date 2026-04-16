<script setup lang="ts">
import { computed } from 'vue'
import { useIncidentStore } from '@/stores/incidentStore'
import IncidentCard from '@/components/IncidentCard.vue'

const store = useIncidentStore()

const totalPages = computed(() =>
  Math.max(1, Math.ceil(store.total / store.pageSize)),
)

function prev() {
  if (store.page > 1) store.setPage(store.page - 1)
}

function next() {
  if (store.page < totalPages.value) store.setPage(store.page + 1)
}
</script>

<template>
  <div class="incident-list">
    <!-- Loading overlay -->
    <div v-if="store.loading" class="list__loading">Loading…</div>

    <!-- Error -->
    <div v-else-if="store.error" class="list__error">{{ store.error }}</div>

    <!-- Empty state -->
    <div v-else-if="store.incidents.length === 0" class="list__empty">
      No incidents match the current filters.
    </div>

    <!-- Cards -->
    <template v-else>
      <IncidentCard
        v-for="incident in store.incidents"
        :key="incident.id"
        :incident="incident"
        class="list__card"
      />
    </template>

    <!-- Pagination -->
    <div v-if="!store.loading && store.incidents.length > 0" class="list__pagination">
      <button class="page-btn" :disabled="store.page <= 1" @click="prev">← Prev</button>
      <span class="page-info">Page {{ store.page }} of {{ totalPages }} &nbsp;·&nbsp; {{ store.total }} total</span>
      <button class="page-btn" :disabled="store.page >= totalPages" @click="next">Next →</button>
    </div>
  </div>
</template>

<style scoped>
.incident-list {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
  padding: 0.5rem 0 1.5rem;
  min-height: 200px;
}

.list__loading,
.list__error,
.list__empty {
  text-align: center;
  padding: 3rem 1rem;
  font-size: 0.9rem;
  color: #94a3b8;
}

.list__error {
  color: #dc2626;
}

.list__card {
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(-4px); }
  to   { opacity: 1; transform: translateY(0); }
}

.list__pagination {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  padding: 0.75rem 0 0.25rem;
}

.page-btn {
  padding: 0.3rem 0.85rem;
  border: 1px solid #cbd5e1;
  background: #ffffff;
  color: #475569;
  border-radius: 6px;
  font-size: 0.78rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s, color 0.15s, border-color 0.15s;
}

.page-btn:hover:not(:disabled) {
  background: #eff6ff;
  color: #2563eb;
  border-color: #93c5fd;
}

.page-btn:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.page-info {
  font-size: 0.78rem;
  color: #64748b;
}
</style>
