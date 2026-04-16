<script setup lang="ts">
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <div class="app-layout">
    <header class="app-header">
      <div class="header-inner">
        <span class="brand">Traffic Incident Monitor</span>
        <nav>
          <RouterLink to="/">Dashboard</RouterLink>
          <RouterLink to="/test">Test Panel</RouterLink>
        </nav>
      </div>
    </header>

    <main class="app-main">
      <div class="page-wrapper">
        <RouterView />
      </div>
    </main>
  </div>
</template>

<style scoped>
.app-layout {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  background: #f5f6f8;
}

.app-header {
  background: #ffffff;
  border-bottom: 1px solid #e2e8f0;
  padding: 0 1.5rem;
  height: 56px;
  display: flex;
  align-items: center;
  flex-shrink: 0;
  box-shadow: 0 1px 3px rgba(0,0,0,0.06);
}

.header-inner {
  width: 70%;
  margin: 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.brand {
  font-size: 1rem;
  font-weight: 700;
  color: #1e293b;
  letter-spacing: 0.01em;
}

nav {
  display: flex;
  gap: 0.25rem;
}

nav a {
  color: #64748b;
  text-decoration: none;
  font-size: 0.875rem;
  font-weight: 500;
  padding: 0.375rem 0.875rem;
  border-radius: 6px;
  transition: background 0.15s, color 0.15s;
}

nav a:hover {
  background: #f1f5f9;
  color: #1e293b;
}

nav a.router-link-active {
  background: #eff6ff;
  color: #2563eb;
}

.app-main {
  flex: 1;
  background: #f5f6f8;
  color: #1e293b;
}

.page-wrapper {
  width: 70%;
  margin: 0 auto;
}
</style>
