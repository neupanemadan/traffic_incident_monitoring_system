<script setup lang="ts">
import { computed } from 'vue'
import { IncidentStatus } from '@/types/incident'

const props = defineProps<{ status: IncidentStatus }>()

const colorClass = computed(() => ({
  [IncidentStatus.NEW]:          'badge--new',
  [IncidentStatus.ACKNOWLEDGED]: 'badge--acknowledged',
  [IncidentStatus.RESOLVED]:     'badge--resolved',
}[props.status]))
</script>

<template>
  <span class="badge" :class="colorClass">{{ status }}</span>
</template>

<style scoped>
.badge {
  display: inline-flex;
  align-items: center;
  padding: 0.2rem 0.55rem;
  border-radius: 9999px;
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  white-space: nowrap;
}
.badge--new          { background: #eff6ff; color: #1d4ed8; border: 1px solid #93c5fd; }
.badge--acknowledged { background: #f5f3ff; color: #6d28d9; border: 1px solid #c4b5fd; }
.badge--resolved     { background: #f1f5f9; color: #475569; border: 1px solid #cbd5e1; }
</style>
