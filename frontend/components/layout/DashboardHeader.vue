
<script setup lang="ts">
import NotificationBell from '~/components/notifications/NotificationBell.vue'

defineProps<{
  title: string
  description: string
}>()
</script>

<template>
  <header class="dashboard-header sticky top-0 z-40 flex w-full items-center justify-between overflow-visible px-8 py-4 lg:px-10">
    <!-- HEADER CONTENT -->
    <div class="relative z-10 flex items-center gap-4">
      <div class="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-blue-50 text-blue-600">
        <svg
          xmlns="http://www.w3.org/2000/svg"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="1.8"
          stroke-linecap="round"
          stroke-linejoin="round"
          class="h-6 w-6"
        >
          <rect x="3" y="3" width="7" height="8" rx="1.5"/>
          <rect x="14" y="3" width="7" height="5" rx="1.5"/>
          <rect x="14" y="12" width="7" height="9" rx="1.5"/>
          <rect x="3" y="15" width="7" height="6" rx="1.5"/>
        </svg>
      </div>

      <div>
        <h1 class="dashboard-heading text-xl font-bold tracking-tight text-[#172B52] sm:text-2xl">
          {{ title }}
        </h1>
      </div>
    </div>

    <!-- HEADER ACTIONS -->
    <div class="relative z-20 flex items-center">
      <NotificationBell />
    </div>

    <!-- DECORATIVE CIRCLES -->
    <div class="pointer-events-none absolute inset-0 overflow-hidden">
      <div class="header-decoration absolute -right-8 -top-12 h-36 w-36 rounded-full"></div>
      <div class="header-decoration-secondary absolute -bottom-16 right-24 h-28 w-28 rounded-full"></div>
    </div>
  </header>
</template>

<style scoped>
.dashboard-header {
  background: #EEF4FC;
  isolation: isolate;
}

.dashboard-header::after {
  content: '';
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  height: 3px;
  background: linear-gradient(90deg, #3B82F6, #1D4ED8);
}

.dashboard-heading {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-weight: 700;
}

.header-decoration {
  background: rgba(59, 130, 246, 0.055);
}

.header-decoration-secondary {
  border: 16px solid rgba(59, 130, 246, 0.045);
}
</style>