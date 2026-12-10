
<script setup lang="ts">
import AppSidebar from '~/components/layout/AppSidebar.vue'
import DashboardHeader from '~/components/layout/DashboardHeader.vue'

const props = withDefaults(
  defineProps<{
    title?: string
    description?: string
  }>(),
  {
    title: 'Dashboard',
    description: ''
  }
)
</script>

<template>
  <div class="min-h-screen bg-[#EEF4FC]">
    <AppSidebar />

    <main class="min-h-screen min-w-0 bg-[#EEF4FC] md:ml-72">
      <DashboardHeader
        :title="props.title"
        :description="props.description"
      />

      <div class="p-4 sm:p-6 lg:p-10">
        <slot />
      </div>
    </main>
  </div>
</template>