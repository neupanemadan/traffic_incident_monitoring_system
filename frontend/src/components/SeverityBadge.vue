<script setup lang="ts">
import { computed } from 'vue'
import { Severity } from '@/types/incident'

const props = defineProps<{ severity: Severity }>()

const colorClass = computed(() => ({
  [Severity.CRITICAL]: 'badge--critical',
  [Severity.HIGH]:     'badge--high',
  [Severity.MEDIUM]:   'badge--medium',
  [Severity.LOW]:      'badge--low',
}[props.severity]))
</script>

<template>
  <span class="badge" :class="colorClass">{{ severity }}</span>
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
.badge--critical { background: #fee2e2; color: #991b1b; border: 1px solid #fca5a5; }
.badge--high     { background: #ffedd5; color: #9a3412; border: 1px solid #fdba74; }
.badge--medium   { background: #fef9c3; color: #854d0e; border: 1px solid #fde047; }
.badge--low      { background: #dcfce7; color: #166534; border: 1px solid #86efac; }
</style>
