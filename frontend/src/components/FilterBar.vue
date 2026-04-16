<script setup lang="ts">
import { reactive } from 'vue'
import { IncidentType, Severity, IncidentStatus } from '@/types/incident'
import type { IncidentFilters, SortField, SortOrder } from '@/types/incident'

interface FilterState extends IncidentFilters {
  sort_by: SortField
  order:   SortOrder
}

const emit = defineEmits<{
  (e: 'filter-change', payload: FilterState): void
}>()

const state = reactive<FilterState>({
  type:     null,
  severity: null,
  status:   null,
  highway:  null,
  sort_by:  'severity',
  order:    'desc',
})

function apply() {
  emit('filter-change', { ...state })
}

function clear() {
  state.type     = null
  state.severity = null
  state.status   = null
  state.highway  = null
  state.sort_by  = 'severity'
  state.order    = 'desc'
  emit('filter-change', { ...state })
}
</script>

<template>
  <div class="filter-bar">
    <!-- Type -->
    <select v-model="state.type" class="filter-select" @change="apply">
      <option :value="null">All Types</option>
      <option v-for="t in IncidentType" :key="t" :value="t">
        {{ t.replace(/_/g, ' ') }}
      </option>
    </select>

    <!-- Severity -->
    <select v-model="state.severity" class="filter-select" @change="apply">
      <option :value="null">All Severities</option>
      <option v-for="s in Severity" :key="s" :value="s">{{ s }}</option>
    </select>

    <!-- Status -->
    <select v-model="state.status" class="filter-select" @change="apply">
      <option :value="null">All Statuses</option>
      <option v-for="st in IncidentStatus" :key="st" :value="st">{{ st }}</option>
    </select>

    <!-- Highway free-text -->
    <input
      v-model="state.highway"
      class="filter-input"
      placeholder="Highway (e.g. I-95)"
      @input="apply"
    />

    <!-- Sort -->
    <select v-model="state.sort_by" class="filter-select" @change="apply">
      <option value="detected_at">Sort: Detected</option>
      <option value="created_at">Sort: Ingested</option>
      <option value="severity">Sort: Severity</option>
    </select>

    <button class="order-btn" @click="state.order = state.order === 'desc' ? 'asc' : 'desc'; apply()">
      {{ state.order === 'desc' ? '↓ Newest' : '↑ Oldest' }}
    </button>

    <button class="clear-btn" @click="clear">Clear</button>
  </div>
</template>

<style scoped>
.filter-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
  padding: 0.75rem 0;
  border-bottom: 1px solid #e2e8f0;
  margin-bottom: 0.75rem;
}

.filter-select,
.filter-input {
  background: #ffffff;
  color: #1e293b;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  padding: 0.35rem 0.65rem;
  font-size: 0.8rem;
  outline: none;
  min-width: 130px;
  transition: border-color 0.15s, box-shadow 0.15s;
}

.filter-select:focus,
.filter-input:focus {
  border-color: #2563eb;
  box-shadow: 0 0 0 3px rgba(37,99,235,0.1);
}

.filter-input {
  min-width: 150px;
}

.order-btn,
.clear-btn {
  padding: 0.35rem 0.75rem;
  border-radius: 6px;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
  border: 1px solid #cbd5e1;
  background: #ffffff;
  color: #475569;
  transition: background 0.15s, color 0.15s, border-color 0.15s;
}

.order-btn:hover {
  background: #eff6ff;
  color: #2563eb;
  border-color: #93c5fd;
}

.clear-btn {
  color: #dc2626;
  border-color: #fca5a5;
  background: #fff5f5;
}

.clear-btn:hover {
  background: #fee2e2;
  border-color: #ef4444;
}
</style>
