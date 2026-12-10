
<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import DashboardLayout from '~/components/layout/DashboardLayout.vue'

definePageMeta({
  middleware: ['auth'],
  roles: ['admin']
})

const { api } = useApi()

type GigStatus =
  | 'pending'
  | 'approved'
  | 'rejected'
  | 'in_progress'
  | 'cancelled'

interface GigClient {
  full_name: string
  username: string | null
  profile_picture_url: string | null
  location: string | null
}

interface Gig {
  id: number
  client_id: number
  title: string
  description: string
  category: string
  min_budget: number | string
  max_budget: number | string
  deadline: string
  status: GigStatus
  created_at: string
  updated_at: string
  client: GigClient
}

interface GigStats {
  total: number
  pending: number
  approved: number
  rejected: number
  in_progress: number
  cancelled: number
}

interface GigListResponse {
  items: Gig[]
  total: number
  skip: number
  limit: number
  stats: GigStats
}

const gigs = ref<Gig[]>([])
const stats = ref<GigStats>({
  total: 0,
  pending: 0,
  approved: 0,
  rejected: 0,
  in_progress: 0,
  cancelled: 0
})

const searchQuery = ref('')
const selectedStatus = ref('all')
const currentPage = ref(1)
const pageSize = 10

const totalGigs = ref(0)
const isLoading = ref(true)
const errorMessage = ref('')
const selectedGig = ref<Gig | null>(null)

let searchTimeout: ReturnType<typeof setTimeout> | undefined

const totalPages = computed(() =>
  Math.max(1, Math.ceil(totalGigs.value / pageSize))
)

const pageStart = computed(() =>
  totalGigs.value === 0 ? 0 : (currentPage.value - 1) * pageSize + 1
)

const pageEnd = computed(() =>
  Math.min(currentPage.value * pageSize, totalGigs.value)
)

const statusOptions = [
  { label: 'All Gigs', value: 'all' },
  { label: 'Pending', value: 'pending' },
  { label: 'Approved', value: 'approved' },
  { label: 'Rejected', value: 'rejected' },
  { label: 'In Progress', value: 'in_progress' },
  { label: 'Cancelled', value: 'cancelled' }
]

const formatCurrency = (amount: number | string) =>
  new Intl.NumberFormat('en-PH', {
    style: 'currency',
    currency: 'PHP',
    minimumFractionDigits: 2
  }).format(Number(amount) || 0)

const formatDate = (value: string) => {
  if (!value) return 'Not available'

  const date = new Date(`${value.slice(0, 10)}T00:00:00`)

  if (Number.isNaN(date.getTime())) return 'Not available'

  return new Intl.DateTimeFormat('en-PH', {
    month: 'short',
    day: 'numeric',
    year: 'numeric'
  }).format(date)
}

const formatDateTime = (value: string) => {
  if (!value) return 'Not available'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return 'Not available'

  return new Intl.DateTimeFormat('en-PH', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit'
  }).format(date)
}

const formatStatus = (status: string) => {
  const labels: Record<string, string> = {
    pending: 'Pending',
    approved: 'Approved',
    rejected: 'Rejected',
    in_progress: 'In Progress',
    cancelled: 'Cancelled'
  }

  return labels[status] || status
}

const statusClass = (status: string) => {
  const classes: Record<string, string> = {
    pending: 'status-pending',
    approved: 'status-approved',
    rejected: 'status-rejected',
    in_progress: 'status-progress',
    cancelled: 'status-cancelled'
  }

  return classes[status] || 'status-default'
}

const getErrorMessage = (error: any) => {
  const detail = error?.data?.detail || error?.response?._data?.detail

  if (Array.isArray(detail)) {
    return detail.map((item: any) => item.msg || 'Invalid request').join(', ')
  }

  return typeof detail === 'string'
    ? detail
    : 'Something went wrong. Please try again.'
}

async function loadGigs() {
  isLoading.value = true
  errorMessage.value = ''

  try {
    const params = new URLSearchParams({
      search: searchQuery.value.trim(),
      status: selectedStatus.value,
      skip: String((currentPage.value - 1) * pageSize),
      limit: String(pageSize)
    })

    const response = await api<GigListResponse>(
      `/api/admin/gigs?${params.toString()}`
    )

    gigs.value = response.items
    totalGigs.value = response.total
    stats.value = response.stats
  } catch (error: any) {
    console.error('All gigs error:', error)
    errorMessage.value = getErrorMessage(error)
  } finally {
    isLoading.value = false
  }
}

function refreshGigs() {
  loadGigs()
}

function openGigDetails(gig: Gig) {
  selectedGig.value = gig
}

function closeGigDetails() {
  selectedGig.value = null
}

function goToPage(page: number) {
  if (page < 1 || page > totalPages.value) return

  currentPage.value = page
  loadGigs()
}

function selectStatus(status: string) {
  selectedStatus.value = status
  currentPage.value = 1
}

watch([searchQuery, selectedStatus], () => {
  currentPage.value = 1

  if (searchTimeout) {
    clearTimeout(searchTimeout)
  }

  searchTimeout = setTimeout(() => {
    loadGigs()
  }, 350)
})

onMounted(loadGigs)

onBeforeUnmount(() => {
  if (searchTimeout) {
    clearTimeout(searchTimeout)
  }
})
</script>

<template>
  <DashboardLayout>
    <div class="gigs-page space-y-6">

      <!-- PAGE TITLE AND DESCRIPTION -->
      <section class="space-y-1">
        <h1 class="dashboard-heading text-xl font-bold tracking-tight text-[#172B52]">
          All Gig Requests
        </h1>

        <p class="text-sm text-slate-500">
          Monitor and review all gig submissions across GigWiser.
        </p>
      </section>

      <!-- SUMMARY CARDS -->
      <section class="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-3">

        <!-- TOTAL GIGS -->
        <div
          class="summary-card group relative flex min-h-[82px] items-center gap-3 overflow-hidden rounded-xl border border-slate-200 border-l-4 bg-white px-4 py-3"
          style="--card-color: #2563EB; --card-tint: #EFF6FF; border-left-color: #2563EB;"
        >
          <div class="summary-icon relative z-10 flex h-11 w-11 shrink-0 items-center justify-center rounded-full">
            <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <rect x="4" y="4" width="16" height="16" rx="2" />
              <path stroke-linecap="round" d="M8 9h8M8 13h8M8 17h4" />
            </svg>
          </div>
          <div class="relative z-10 min-w-0">
            <p class="dashboard-heading text-xl font-bold tracking-tight text-[#172B52]">
              {{ stats.total }}
            </p>
            <p class="mt-0.5 text-xs font-medium text-slate-600">
              Total Gigs
            </p>
          </div>
        </div>

        <!-- PENDING -->
        <div
          class="summary-card group relative flex min-h-[82px] items-center gap-3 overflow-hidden rounded-xl border border-slate-200 border-l-4 bg-white px-4 py-3"
          style="--card-color: #D97706; --card-tint: #FFFBEB; border-left-color: #D97706;"
        >
          <div class="summary-icon relative z-10 flex h-11 w-11 shrink-0 items-center justify-center rounded-full">
            <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <circle cx="12" cy="12" r="9" />
              <path stroke-linecap="round" d="M12 7v5l3 2" />
            </svg>
          </div>
          <div class="relative z-10 min-w-0">
            <p class="dashboard-heading text-xl font-bold tracking-tight text-[#172B52]">
              {{ stats.pending }}
            </p>
            <p class="mt-0.5 text-xs font-medium text-slate-600">
              Pending Review
            </p>
          </div>
        </div>

        <!-- APPROVED -->
        <div
          class="summary-card group relative flex min-h-[82px] items-center gap-3 overflow-hidden rounded-xl border border-slate-200 border-l-4 bg-white px-4 py-3"
          style="--card-color: #16A34A; --card-tint: #F0FDF4; border-left-color: #16A34A;"
        >
          <div class="summary-icon relative z-10 flex h-11 w-11 shrink-0 items-center justify-center rounded-full">
            <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <circle cx="12" cy="12" r="9" />
              <path stroke-linecap="round" stroke-linejoin="round" d="m8 12 3 3 5-6" />
            </svg>
          </div>
          <div class="relative z-10 min-w-0">
            <p class="dashboard-heading text-xl font-bold tracking-tight text-[#172B52]">
              {{ stats.approved }}
            </p>
            <p class="mt-0.5 text-xs font-medium text-slate-600">
              Approved
            </p>
          </div>
        </div>

        <!-- IN PROGRESS -->
        <div
          class="summary-card group relative flex min-h-[82px] items-center gap-3 overflow-hidden rounded-xl border border-slate-200 border-l-4 bg-white px-4 py-3"
          style="--card-color: #0891B2; --card-tint: #ECFEFF; border-left-color: #0891B2;"
        >
          <div class="summary-icon relative z-10 flex h-11 w-11 shrink-0 items-center justify-center rounded-full">
            <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <circle cx="12" cy="12" r="9" />
              <path stroke-linecap="round" stroke-linejoin="round" d="M12 7v5l3 2" />
            </svg>
          </div>
          <div class="relative z-10 min-w-0">
            <p class="dashboard-heading text-xl font-bold tracking-tight text-[#172B52]">
              {{ stats.in_progress }}
            </p>
            <p class="mt-0.5 text-xs font-medium text-slate-600">
              In Progress
            </p>
          </div>
        </div>

        <!-- REJECTED -->
        <div
          class="summary-card group relative flex min-h-[82px] items-center gap-3 overflow-hidden rounded-xl border border-slate-200 border-l-4 bg-white px-4 py-3"
          style="--card-color: #E11D48; --card-tint: #FFF1F2; border-left-color: #E11D48;"
        >
          <div class="summary-icon relative z-10 flex h-11 w-11 shrink-0 items-center justify-center rounded-full">
            <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <circle cx="12" cy="12" r="9" />
              <path stroke-linecap="round" d="m9 9 6 6m0-6-6 6" />
            </svg>
          </div>
          <div class="relative z-10 min-w-0">
            <p class="dashboard-heading text-xl font-bold tracking-tight text-[#172B52]">
              {{ stats.rejected }}
            </p>
            <p class="mt-0.5 text-xs font-medium text-slate-600">
              Rejected
            </p>
          </div>
        </div>

        <!-- CANCELLED -->
        <div
          class="summary-card group relative flex min-h-[82px] items-center gap-3 overflow-hidden rounded-xl border border-slate-200 border-l-4 bg-white px-4 py-3"
          style="--card-color: #64748B; --card-tint: #F1F5F9; border-left-color: #64748B;"
        >
          <div class="summary-icon relative z-10 flex h-11 w-11 shrink-0 items-center justify-center rounded-full">
            <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <circle cx="12" cy="12" r="9" />
              <path stroke-linecap="round" d="m9 9 6 6m0-6-6 6" />
            </svg>
          </div>
          <div class="relative z-10 min-w-0">
            <p class="dashboard-heading text-xl font-bold tracking-tight text-[#172B52]">
              {{ stats.cancelled }}
            </p>
            <p class="mt-0.5 text-xs font-medium text-slate-600">
              Cancelled
            </p>
          </div>
        </div>

      </section>

      <!-- FILTERS -->
      <section class="filter-panel space-y-4">
        <div class="flex w-full flex-row items-center gap-3">

          <!-- SEARCH -->
          <div class="relative min-w-0 flex-1">
            <svg
              class="pointer-events-none absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
            >
              <circle cx="11" cy="11" r="7" />
              <path stroke-linecap="round" d="m16 16 4 4" />
            </svg>

            <input
              v-model="searchQuery"
              type="search"
              placeholder="Search gig requests..."
              class="filter-input search-input w-full"
            />
          </div>

          <!-- ALL GIGS DROPDOWN -->
          <div class="status-select-wrapper relative w-[140px] shrink-0 sm:w-48">
            <select
              v-model="selectedStatus"
              class="filter-input status-select w-full"
            >
              <option
                v-for="option in statusOptions"
                :key="option.value"
                :value="option.value"
              >
                {{ option.label }}
              </option>
            </select>

            <svg
              class="pointer-events-none absolute right-5 top-1/2 h-4 w-4 -translate-y-1/2 -translate-x-2 text-slate-500"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
            >
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                d="m7 10 5 5 5-5"
              />
            </svg>
          </div>

        </div>
      </section>

      <!-- ERROR MESSAGE -->
      <div
        v-if="errorMessage"
        class="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700"
      >
        <div class="flex items-start justify-between gap-3">
          <p>{{ errorMessage }}</p>
          <button
            type="button"
            @click="refreshGigs"
            class="shrink-0 font-semibold underline"
          >
            Try again
          </button>
        </div>
      </div>

      <!-- RESULTS HEADER -->
      <section class="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h3 class="section-heading text-lg font-bold text-[#172B52]">
            Gig Submissions
          </h3>
          <p class="mt-1 text-xs text-slate-500">
            Showing {{ pageStart }}–{{ pageEnd }} of {{ totalGigs }} gigs
          </p>
        </div>

        <div class="flex items-center gap-3">
          <span class="text-xs font-medium text-slate-400">
            Sorted by newest submissions
          </span>

          <button
            type="button"
            @click="refreshGigs"
            :disabled="isLoading"
            class="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-[#172B52] shadow-sm transition hover:border-blue-300 hover:bg-blue-50 disabled:cursor-not-allowed disabled:opacity-60"
          >
            <svg
              class="h-4 w-4"
              :class="{ 'animate-spin': isLoading }"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
            >
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                d="M20 7v5h-5M4 17v-5h5M5.5 9a7 7 0 0112-2L20 12M4 12l2.5 5a7 7 0 0012-2"
              />
            </svg>
            Refresh
          </button>
        </div>
      </section>

      <!-- LOADING -->
      <section
        v-if="isLoading"
        class="empty-panel"
      >
        <div class="mx-auto h-9 w-9 animate-spin rounded-full border-4 border-blue-100 border-t-[#174A8B]"></div>
        <p class="mt-4 text-sm font-medium text-slate-500">
          Loading gig submissions...
        </p>
      </section>

      <!-- EMPTY STATE -->
      <section
        v-else-if="!errorMessage && gigs.length === 0"
        class="empty-panel"
      >
        <div class="empty-icon bg-blue-50 text-blue-700">
          <svg class="h-7 w-7" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
            <rect x="4" y="4" width="16" height="16" rx="2" />
            <path stroke-linecap="round" d="M8 9h8M8 13h8M8 17h4" />
          </svg>
        </div>

        <h3 class="mt-4 text-base font-bold text-[#172B52]">
          No gig requests found
        </h3>

        <p class="mx-auto mt-2 max-w-sm text-sm leading-relaxed text-slate-500">
          No gigs match your current search or status filter.
          Try changing your filters.
        </p>

        <button
          type="button"
          @click="searchQuery = ''; selectStatus('all')"
          class="mt-5 rounded-lg bg-[#172B52] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-[#234477]"
        >
          Clear filters
        </button>
      </section>

      <!-- GIG LIST -->
      <section
        v-else
        class="space-y-4"
      >
        <article
          v-for="gig in gigs"
          :key="gig.id"
          class="gig-card"
        >
          <div class="flex flex-col gap-4 p-5 sm:p-6">
            <div class="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
              <div class="min-w-0 flex-1">
                <div class="mb-2 flex flex-wrap items-center gap-2">
                  <span class="category-tag">
                    {{ gig.category }}
                  </span>

                  <span
                    class="status-tag"
                    :class="statusClass(gig.status)"
                  >
                    {{ formatStatus(gig.status) }}
                  </span>
                </div>

                <h3 class="text-sm font-bold text-[#172B52]">
                  {{ gig.title }}
                </h3>

                <p class="mt-2 gig-description text-sm leading-relaxed text-slate-500">
                  {{ gig.description }}
                </p>
              </div>

              <div class="shrink-0 sm:text-right">
                <p class="text-xs font-semibold text-slate-400">
                  Budget Range
                </p>
                <p class="mt-1 text-sm font-bold text-[#172B52]">
                  {{ formatCurrency(gig.min_budget) }}
                  - {{ formatCurrency(gig.max_budget) }}
                </p>
              </div>
            </div>

            <div class="grid grid-cols-1 gap-4 border-t border-slate-100 pt-4 sm:grid-cols-3">
              <div>
                <p class="detail-label">Client</p>
                <div class="mt-2 flex items-center gap-2.5">
                  <img
                    v-if="gig.client?.profile_picture_url"
                    :src="gig.client.profile_picture_url"
                    :alt="gig.client.full_name"
                    class="h-9 w-9 rounded-full border border-slate-200 object-cover"
                  />
                  <div
                    v-else
                    class="flex h-9 w-9 items-center justify-center rounded-full bg-blue-50 text-xs font-bold text-[#174A8B]"
                  >
                    {{ (gig.client?.full_name || 'C').charAt(0).toUpperCase() }}
                  </div>

                  <div class="min-w-0">
                    <p class="truncate text-xs font-semibold text-slate-700">
                      {{ gig.client?.full_name || 'Unknown client' }}
                    </p>
                    <p class="truncate text-[11px] text-slate-400">
                      {{ gig.client?.username ? `@${gig.client.username}` : 'Client' }}
                    </p>
                  </div>
                </div>
              </div>

              <div>
                <p class="detail-label">Deadline</p>
                <p class="mt-2 text-xs font-semibold text-slate-700">
                  {{ formatDate(gig.deadline) }}
                </p>
              </div>

              <div>
                <p class="detail-label">Date Submitted</p>
                <p class="mt-2 text-xs font-semibold text-slate-700">
                  {{ formatDateTime(gig.created_at) }}
                </p>
              </div>
            </div>

            <div class="flex flex-col justify-between gap-3 border-t border-slate-100 pt-4 sm:flex-row sm:items-center">
              <p class="text-[11px] text-slate-400">
                Gig ID: #{{ gig.id }}
              </p>

              <button
                type="button"
                @click="openGigDetails(gig)"
                class="action-button border border-[#2563EB] bg-[#2563EB] text-white hover:border-[#1D4ED8] hover:bg-[#1D4ED8]"
              >
                View Details
              </button>
            </div>
          </div>
        </article>

        <!-- PAGINATION -->
        <div
          v-if="totalPages > 1"
          class="flex flex-col justify-between gap-3 rounded-xl border border-slate-200 bg-white px-4 py-4 shadow-sm sm:flex-row sm:items-center"
        >
          <p class="text-xs text-slate-500">
            Page {{ currentPage }} of {{ totalPages }}
          </p>

          <div class="flex items-center gap-2">
            <button
              type="button"
              @click="goToPage(currentPage - 1)"
              :disabled="currentPage === 1 || isLoading"
              class="rounded-lg border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-600 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
            >
              Previous
            </button>

            <button
              v-for="page in totalPages"
              :key="page"
              v-show="Math.abs(page - currentPage) <= 2 || page === 1 || page === totalPages"
              type="button"
              @click="goToPage(page)"
              :disabled="isLoading"
              class="h-9 min-w-9 rounded-lg border px-3 text-xs font-semibold transition"
              :class="currentPage === page
                ? 'border-[#172B52] bg-[#172B52] text-white'
                : 'border-slate-200 bg-white text-slate-600 hover:bg-blue-50'"
            >
              {{ page }}
            </button>

            <button
              type="button"
              @click="goToPage(currentPage + 1)"
              :disabled="currentPage === totalPages || isLoading"
              class="rounded-lg border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-600 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      </section>

      <!-- GIG DETAILS MODAL -->
      <Teleport to="body">
        <div
          v-if="selectedGig"
          class="modal-backdrop"
          @click.self="closeGigDetails"
        >
          <section
            class="details-modal w-full max-w-2xl overflow-hidden rounded-xl bg-white shadow-2xl"
            role="dialog"
            aria-modal="true"
            aria-labelledby="gig-details-title"
          >
            <div class="flex items-start justify-between gap-4 border-b border-slate-100 px-6 py-5">
              <div>
                <p class="text-[10px] font-bold uppercase tracking-[0.14em] text-blue-700">
                  Gig Request Details
                </p>
                <h2
                  id="gig-details-title"
                  class="mt-1 text-base font-bold text-[#172B52]"
                >
                  {{ selectedGig.title }}
                </h2>
                <p class="mt-1 text-xs text-slate-400">
                  Gig ID: #{{ selectedGig.id }}
                </p>
              </div>

              <button
                type="button"
                @click="closeGigDetails"
                aria-label="Close details"
                class="rounded-lg p-2 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
              >
                <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
                  <path stroke-linecap="round" d="M6 6l12 12M18 6L6 18" />
                </svg>
              </button>
            </div>

            <div class="max-h-[70vh] space-y-6 overflow-y-auto p-6">
              <div class="flex flex-wrap items-center gap-2">
                <span class="category-tag">
                  {{ selectedGig.category }}
                </span>
                <span
                  class="status-tag"
                  :class="statusClass(selectedGig.status)"
                >
                  {{ formatStatus(selectedGig.status) }}
                </span>
              </div>

              <div>
                <p class="detail-label">Description</p>
                <p class="mt-2 whitespace-pre-wrap text-sm leading-relaxed text-slate-600">
                  {{ selectedGig.description }}
                </p>
              </div>

              <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div class="rounded-lg bg-slate-50 p-4">
                  <p class="detail-label">Minimum Budget</p>
                  <p class="mt-2 text-sm font-bold text-[#172B52]">
                    {{ formatCurrency(selectedGig.min_budget) }}
                  </p>
                </div>

                <div class="rounded-lg bg-slate-50 p-4">
                  <p class="detail-label">Maximum Budget</p>
                  <p class="mt-2 text-sm font-bold text-[#172B52]">
                    {{ formatCurrency(selectedGig.max_budget) }}
                  </p>
                </div>

                <div class="rounded-lg bg-slate-50 p-4">
                  <p class="detail-label">Deadline</p>
                  <p class="mt-2 text-sm font-semibold text-slate-700">
                    {{ formatDate(selectedGig.deadline) }}
                  </p>
                </div>

                <div class="rounded-lg bg-slate-50 p-4">
                  <p class="detail-label">Client ID</p>
                  <p class="mt-2 text-sm font-semibold text-slate-700">
                    #{{ selectedGig.client_id }}
                  </p>
                </div>
              </div>

              <div>
                <p class="detail-label">Client Information</p>
                <div class="mt-3 flex items-center gap-3 rounded-lg border border-slate-200 p-4">
                  <img
                    v-if="selectedGig.client?.profile_picture_url"
                    :src="selectedGig.client.profile_picture_url"
                    :alt="selectedGig.client.full_name"
                    class="h-11 w-11 rounded-full border border-slate-200 object-cover"
                  />
                  <div
                    v-else
                    class="flex h-11 w-11 items-center justify-center rounded-full bg-blue-50 font-bold text-[#174A8B]"
                  >
                    {{ (selectedGig.client?.full_name || 'C').charAt(0).toUpperCase() }}
                  </div>

                  <div class="min-w-0">
                    <p class="text-sm font-bold text-[#172B52]">
                      {{ selectedGig.client?.full_name || 'Unknown client' }}
                    </p>
                    <p class="mt-0.5 text-xs text-slate-400">
                      {{ selectedGig.client?.username ? `@${selectedGig.client.username}` : 'Client' }}
                    </p>
                    <p
                      v-if="selectedGig.client?.location"
                      class="mt-1 text-xs text-slate-500"
                    >
                      {{ selectedGig.client.location }}
                    </p>
                  </div>
                </div>
              </div>

              <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <p class="detail-label">Date Submitted</p>
                  <p class="mt-2 text-xs font-medium text-slate-600">
                    {{ formatDateTime(selectedGig.created_at) }}
                  </p>
                </div>

                <div>
                  <p class="detail-label">Last Updated</p>
                  <p class="mt-2 text-xs font-medium text-slate-600">
                    {{ formatDateTime(selectedGig.updated_at) }}
                  </p>
                </div>
              </div>
            </div>

            <div class="flex justify-end border-t border-slate-100 bg-slate-50 px-6 py-4">
              <button
                type="button"
                @click="closeGigDetails"
                class="action-button border border-[#2563EB] bg-[#2563EB] text-white hover:border-[#1D4ED8] hover:bg-[#1D4ED8]"
              >
                Close
              </button>
            </div>
          </section>
        </div>
      </Teleport>

    </div>
  </DashboardLayout>
</template>

<style scoped>
.gigs-page {
  min-height: 100%;
  background:
    radial-gradient(circle at 94% 3%, rgba(37, 99, 235, 0.055), transparent 22rem),
    radial-gradient(circle at 2% 42%, rgba(59, 130, 246, 0.035), transparent 18rem),
    #EEF4FC;
}

.section-heading,
.dashboard-heading {
  font-family: 'Plus Jakarta Sans', sans-serif;
}

/* SUMMARY CARDS */
.summary-card {
  background: linear-gradient(
    115deg,
    #FFFFFF 0%,
    var(--card-tint) 100%
  );
  box-shadow: 0 3px 12px rgba(23, 43, 82, 0.035);
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.summary-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 20px rgba(23, 43, 82, 0.09);
}

.summary-card::before {
  content: '';
  position: absolute;
  width: 145px;
  height: 100px;
  right: -20px;
  bottom: -42px;
  border-radius: 50%;
  background: var(--card-color);
  opacity: 0.045;
  transform: rotate(-20deg);
  pointer-events: none;
}

.summary-card::after {
  content: '';
  position: absolute;
  width: 110px;
  height: 75px;
  right: 28px;
  bottom: -43px;
  border: 18px solid var(--card-color);
  border-radius: 50%;
  opacity: 0.035;
  transform: rotate(-25deg);
  pointer-events: none;
}

.summary-icon {
  color: var(--card-color);
  background: color-mix(in srgb, var(--card-color) 11%, white);
}

/* FILTERS */
.filter-panel,
.gig-card,
.empty-panel {
  border: 1px solid #E2E8F0;
  border-radius: 0.75rem;
  background: white;
  box-shadow: 0 3px 12px rgba(23, 43, 82, 0.035);
}

.filter-panel {
  padding: 1rem;
}

.filter-input {
  min-height: 42px;
  border: 1px solid #E2E8F0;
  border-radius: 0.5rem;
  background: #F8FAFC;
  padding: 0.625rem 0.875rem;
  font-size: 0.8125rem;
  color: #334155;
  outline: none;
  transition:
    border-color 0.2s ease,
    background 0.2s ease,
    box-shadow 0.2s ease;
}

.filter-input:focus {
  border-color: #60A5FA;
  background: white;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}

.search-input {
  padding-left: 2.75rem;
}

.status-select {
  appearance: none;
  -webkit-appearance: none;
  padding-right: 2.75rem;
  cursor: pointer;
}

/* GIG CARDS */
.gig-card {
  overflow: hidden;
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.gig-card:hover {
  border-color: #CBDCF2;
  box-shadow: 0 8px 20px rgba(23, 43, 82, 0.065);
}

/* TAGS */
.category-tag,
.status-tag {
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
  border-radius: 0.375rem;
  padding: 0.35rem 0.625rem;
  font-size: 0.65rem;
  font-weight: 700;
}

.category-tag {
  background: #EEF4FC;
  color: #174A8B;
}

.status-pending {
  background: #FFF7E8;
  color: #A16207;
}

.status-approved {
  background: #ECFDF5;
  color: #047857;
}

.status-rejected {
  background: #FFF1F2;
  color: #BE123C;
}

.status-progress {
  background: #EFF6FF;
  color: #1D4ED8;
}

.status-cancelled {
  background: #F1F5F9;
  color: #475569;
}

.status-default {
  background: #F1F5F9;
  color: #475569;
}

.gig-description {
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 3;
  overflow: hidden;
}

.detail-label {
  color: #94A3B8;
  font-size: 0.65rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

/* ACTION BUTTON */
.action-button {
  display: inline-flex;
  min-height: 40px;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  border-radius: 0.5rem;
  padding: 0.625rem 1rem;
  font-size: 0.75rem;
  font-weight: 700;
  transition: background 0.2s ease, border-color 0.2s ease;
}

/* EMPTY STATE */
.empty-panel {
  padding: 4rem 1.5rem;
  text-align: center;
}

.empty-icon {
  display: flex;
  width: 64px;
  height: 64px;
  align-items: center;
  justify-content: center;
  margin: 0 auto;
  border-radius: 9999px;
}

/* MODAL */
.modal-backdrop {
  position: fixed;
  inset: 0;
  z-index: 1000;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(15, 23, 42, 0.55);
  padding: 1rem;
  backdrop-filter: blur(3px);
}

/* ACCESSIBILITY */
button:focus-visible,
input:focus-visible,
select:focus-visible {
  outline: 2px solid #3B82F6;
  outline-offset: 2px;
}

/* RESPONSIVE */
@media (max-width: 640px) {
  .filter-panel {
    padding: 0.875rem;
  }
}

/* REDUCED MOTION */
@media (prefers-reduced-motion: reduce) {
  .summary-card,
  .gig-card {
    transition: none;
  }

  .summary-card:hover {
    transform: none;
  }
}
</style>