<script setup lang="ts">
const config = useRuntimeConfig()

const { data, pending, error } = await useFetch(
  `${config.public.apiBase}/`
)
</script>

<template>
  <main class="min-h-screen flex flex-col items-center justify-center bg-gray-100 p-8">
    <h1 class="text-4xl font-bold text-gray-900">
      GigWiser
    </h1>

    <p class="mt-2 text-gray-600">
      Student Gig and Freelance Marketplace
    </p>

    <div class="mt-8 rounded-xl bg-white p-6 shadow-md w-full max-w-lg">
      <h2 class="text-xl font-semibold mb-4">
        Backend Connection Test
      </h2>

      <p v-if="pending" class="text-gray-500">
        Connecting to backend...
      </p>

      <p v-else-if="error" class="text-red-600">
        Backend connection failed.
      </p>

      <div v-else-if="data" class="text-green-700">
        <p class="font-semibold">Backend connected successfully!</p>
        <pre class="mt-3 rounded bg-gray-100 p-3 text-sm text-gray-800">{{ data }}</pre>
      </div>
    </div>
  </main>
</template>
