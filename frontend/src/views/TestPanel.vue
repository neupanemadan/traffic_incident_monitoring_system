<script setup lang="ts">
import { ref } from 'vue'
import { useIncidentApi } from '@/composables/useIncidentApi'
import GeneratorLog from '@/components/GeneratorLog.vue'
import { IncidentType, Severity } from '@/types/incident'
import type { Incident } from '@/types/incident'

const api = useIncidentApi()

const selectedType     = ref<IncidentType | null>(null)
const selectedSeverity = ref<Severity | null>(null)
const generating       = ref(false)
const error            = ref<string | null>(null)
const log              = ref<Incident[]>([])

async function generate() {
  generating.value = true
  error.value      = null
  try {
    const incident = await api.generateFakeIncident({
      type:     selectedType.value     ?? undefined,
      severity: selectedSeverity.value ?? undefined,
    })
    log.value = [incident, ...log.value].slice(0, 10)
  } catch (e: unknown) {
    error.value = e instanceof Error ? e.message : 'Failed to generate incident'
  } finally {
    generating.value = false
  }
}
</script>

<template>
  <div class="test-panel">
    <div class="test-panel__header">
      <h2 class="test-panel__title">Fake Incident Generator</h2>
      <p class="test-panel__subtitle">
        Generated incidents are saved to the database and broadcast via WebSocket —
        they will appear on the Dashboard in real time.
      </p>
    </div>

    <div class="test-panel__controls">
      <!-- Type override -->
      <div class="control-group">
        <label class="control-label">Incident Type</label>
        <select v-model="selectedType" class="control-select">
          <option :value="null">Random</option>
          <option v-for="t in IncidentType" :key="t" :value="t">
            {{ t.replace(/_/g, ' ') }}
          </option>
        </select>
      </div>

      <!-- Severity override -->
      <div class="control-group">
        <label class="control-label">Severity</label>
        <select v-model="selectedSeverity" class="control-select">
          <option :value="null">Random</option>
          <option v-for="s in Severity" :key="s" :value="s">{{ s }}</option>
        </select>
      </div>

      <!-- Generate button -->
      <button class="generate-btn" :disabled="generating" @click="generate">
        <span v-if="generating" class="spinner" />
        <span v-else>Generate Incident</span>
      </button>
    </div>

    <!-- Error -->
    <div v-if="error" class="test-panel__error">{{ error }}</div>

    <!-- Log section -->
    <div class="test-panel__log">
      <h3 class="log-title">Recent Generated Incidents</h3>
      <GeneratorLog :items="log" />
    </div>
  </div>
</template>

<style scoped>
.test-panel {
  padding: 1.75rem 0;
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.test-panel__header {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.test-panel__title {
  margin: 0;
  font-size: 1.15rem;
  font-weight: 700;
  color: #1e293b;
}

.test-panel__subtitle {
  margin: 0;
  font-size: 0.82rem;
  color: #64748b;
  line-height: 1.5;
}

.test-panel__controls {
  display: flex;
  gap: 0.75rem;
  align-items: flex-end;
  flex-wrap: wrap;
  padding: 1.1rem 1.25rem;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.04);
}

.control-group {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.control-label {
  font-size: 0.7rem;
  font-weight: 700;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.control-select {
  background: #f8fafc;
  color: #1e293b;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  padding: 0.38rem 0.7rem;
  font-size: 0.82rem;
  outline: none;
  min-width: 160px;
  transition: border-color 0.15s, box-shadow 0.15s;
}

.control-select:focus {
  border-color: #2563eb;
  box-shadow: 0 0 0 3px rgba(37,99,235,0.1);
}

.generate-btn {
  padding: 0.42rem 1.25rem;
  background: #2563eb;
  color: #ffffff;
  border: none;
  border-radius: 6px;
  font-size: 0.85rem;
  font-weight: 700;
  cursor: pointer;
  min-width: 160px;
  min-height: 34px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: background 0.15s;
}

.generate-btn:hover:not(:disabled) {
  background: #1d4ed8;
}

.generate-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.test-panel__error {
  color: #dc2626;
  font-size: 0.82rem;
  padding: 0.6rem 0.85rem;
  background: #fef2f2;
  border: 1px solid #fca5a5;
  border-radius: 6px;
}

.test-panel__log {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}

.log-title {
  margin: 0;
  font-size: 0.78rem;
  font-weight: 700;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.06em;
}

/* Spinner */
.spinner {
  width: 14px;
  height: 14px;
  border: 2px solid rgba(255,255,255,0.4);
  border-top-color: #ffffff;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
  display: inline-block;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}
</style>
