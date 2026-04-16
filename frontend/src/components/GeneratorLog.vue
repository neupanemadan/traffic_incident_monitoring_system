<script setup lang="ts">
import SeverityBadge from '@/components/SeverityBadge.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import type { Incident } from '@/types/incident'

defineProps<{ items: Incident[] }>()

function formatDate(iso: string): string {
  return new Date(iso).toLocaleTimeString(undefined, {
    hour: '2-digit', minute: '2-digit', second: '2-digit',
  })
}
</script>

<template>
  <div class="gen-log">
    <div v-if="items.length === 0" class="gen-log__empty">
      No incidents generated yet — click the button above.
    </div>
    <div v-for="item in items" :key="item.id" class="gen-log__row">
      <span class="gen-log__type">{{ item.type.replace(/_/g, ' ') }}</span>
      <SeverityBadge :severity="item.severity" />
      <StatusBadge   :status="item.status" />
      <span class="gen-log__highway">{{ item.highway }}</span>
      <span class="gen-log__time">{{ formatDate(item.detected_at) }}</span>
    </div>
  </div>
</template>

<style scoped>
.gen-log {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  max-height: 360px;
  overflow-y: auto;
}

.gen-log__empty {
  color: #94a3b8;
  font-size: 0.82rem;
  text-align: center;
  padding: 2rem 0;
}

.gen-log__row {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
  padding: 0.45rem 0.7rem;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  font-size: 0.78rem;
  box-shadow: 0 1px 2px rgba(0,0,0,0.03);
  animation: fadeIn 0.25s ease;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(-3px); }
  to   { opacity: 1; transform: translateY(0); }
}

.gen-log__type {
  color: #1e293b;
  font-weight: 600;
  min-width: 120px;
  text-transform: capitalize;
}

.gen-log__highway {
  color: #2563eb;
  font-weight: 600;
  margin-left: auto;
}

.gen-log__time {
  color: #94a3b8;
  font-family: monospace;
  font-size: 0.72rem;
}
</style>
