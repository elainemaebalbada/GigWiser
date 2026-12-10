<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import DashboardLayout from '~/components/layout/DashboardLayout.vue'

definePageMeta({
  middleware: ['auth'],
  roles: ['admin'],
})

const { api } = useApi()

type ContractStatus =
  | 'funded'
  | 'submitted'
  | 'approved'
  | 'ready_for_payout'
  | 'paid_out'

interface Person {
  id: number
  full_name: string
  username: string | null
  email: string
  profile_picture_url: string | null
}

interface Payment {
  id: number
  status: string
  provider: string
  amount: number
  payment_reference: string | null
  provider_payment_id: string | null
  paid_at: string | null
}

interface Payout {
  id: number
  status: string
  payout_method: string | null
  payout_reference: string | null
  processed_by: number | null
  paid_at: string | null
}

interface EscrowItem {
  id: number
  gig_id: number
  bid_id: number
  client_id: number
  freelancer_id: number
  agreed_amount: number
  status: ContractStatus
  deliverable_url: string | null
  submitted_at: string | null
  approved_at: string | null
  ready_for_payout_at: string | null
  paid_out_at: string | null
  created_at: string
  updated_at: string
  gig: {
    id: number
    title: string
  }
  client: Person
  freelancer: Person
  payment: Payment | null
  payout: Payout | null
}

interface Stats {
  total: number
  funded: number
  submitted: number
  approved: number
  ready_for_payout: number
  paid_out: number
}

interface ResponseData {
  items: EscrowItem[]
  total: number
  skip: number
  limit: number
  stats: Stats
}

const emptyStats: Stats = {
  total: 0,
  funded: 0,
  submitted: 0,
  approved: 0,
  ready_for_payout: 0,
  paid_out: 0,
}

const items = ref<EscrowItem[]>([])
const stats = ref<Stats>({ ...emptyStats })

const search = ref('')
const selectedStatus = ref('all')
const currentPage = ref(1)
const pageSize = 10
const total = ref(0)

const loading = ref(true)
const errorMessage = ref('')

const selectedItem = ref<EscrowItem | null>(null)
const showDetailsModal = ref(false)

const totalPages = computed(() =>
  Math.max(1, Math.ceil(total.value / pageSize))
)

const paginationStart = computed(() =>
  total.value === 0 ? 0 : (currentPage.value - 1) * pageSize + 1
)

const paginationEnd = computed(() =>
  Math.min(currentPage.value * pageSize, total.value)
)

const summaryCards = computed(() => [
  {
    label: 'Total Contracts',
    value: stats.value.total,
    color: '#2563EB',
    tint: '#EFF6FF',
    icon: 'files',
  },
  {
    label: 'Funded',
    value: stats.value.funded,
    color: '#D97706',
    tint: '#FFFBEB',
    icon: 'wallet',
  },
  {
    label: 'Submitted',
    value: stats.value.submitted,
    color: '#7C3AED',
    tint: '#F5F3FF',
    icon: 'file-check',
  },
  {
    label: 'Approved',
    value: stats.value.approved,
    color: '#16A34A',
    tint: '#F0FDF4',
    icon: 'check-circle',
  },
  {
    label: 'Ready for Payout',
    value: stats.value.ready_for_payout,
    color: '#0891B2',
    tint: '#ECFEFF',
    icon: 'clock',
  },
  {
    label: 'Paid Out',
    value: stats.value.paid_out,
    color: '#059669',
    tint: '#ECFDF5',
    icon: 'banknote',
  },
])

const statusOptions = [
  { label: 'All Contracts', value: 'all' },
  { label: 'Funded', value: 'funded' },
  { label: 'Submitted', value: 'submitted' },
  { label: 'Approved', value: 'approved' },
  { label: 'Ready for Payout', value: 'ready_for_payout' },
  { label: 'Paid Out', value: 'paid_out' },
]

const fundedAmount = computed(() =>
  items.value
    .filter(item =>
      item.status !== 'paid_out' &&
      item.payment?.status === 'paid'
    )
    .reduce(
      (sum, item) =>
        sum + Number(item.payment?.amount ?? item.agreed_amount),
      0
    )
)

const paymentPendingCount = computed(() =>
  items.value.filter(item => item.payment?.status === 'pending').length
)

const paymentExpiredCount = computed(() =>
  items.value.filter(item => item.payment?.status === 'expired').length
)

function formatCurrency(value: number | string | null | undefined) {
  return new Intl.NumberFormat('en-PH', {
    style: 'currency',
    currency: 'PHP',
  }).format(Number(value ?? 0))
}

function formatDate(value: string | null | undefined) {
  if (!value) return '—'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return '—'

  return new Intl.DateTimeFormat('en-PH', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  }).format(date)
}

function statusLabel(value: string | null | undefined) {
  const labels: Record<string, string> = {
    funded: 'Funded',
    submitted: 'Submitted',
    approved: 'Approved',
    ready_for_payout: 'Ready for Payout',
    paid_out: 'Paid Out',
    paid: 'Paid',
    pending: 'Pending',
    expired: 'Expired',
  }

  return labels[value ?? ''] ?? value ?? 'Unknown'
}

function contractStatusClass(value: string) {
  const classes: Record<string, string> = {
    funded: 'bg-blue-50 text-blue-700 border-blue-200',
    submitted: 'bg-purple-50 text-purple-700 border-purple-200',
    approved: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    ready_for_payout: 'bg-orange-50 text-orange-700 border-orange-200',
    paid_out: 'bg-teal-50 text-teal-700 border-teal-200',
  }

  return classes[value] ?? 'bg-slate-100 text-slate-600 border-slate-200'
}

function paymentStatusClass(value: string | null | undefined) {
  const classes: Record<string, string> = {
    paid: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    pending: 'bg-amber-50 text-amber-700 border-amber-200',
    expired: 'bg-red-50 text-red-700 border-red-200',
  }

  return classes[value ?? ''] ?? 'bg-slate-100 text-slate-600 border-slate-200'
}

function initials(name: string | null | undefined) {
  if (!name) return '?'

  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map(part => part.charAt(0).toUpperCase())
    .join('')
}

function getErrorMessage(error: any) {
  return (
    error?.data?.detail ||
    error?.response?._data?.detail ||
    error?.message ||
    'Something went wrong. Please try again.'
  )
}

async function loadEscrow() {
  loading.value = true
  errorMessage.value = ''

  try {
    const response = await api<ResponseData>('/api/admin/contracts', {
      query: {
        search: search.value.trim() || undefined,
        status: selectedStatus.value,
        skip: (currentPage.value - 1) * pageSize,
        limit: pageSize,
      },
    })

    items.value = response.items ?? []
    total.value = response.total ?? 0
    stats.value = response.stats ?? { ...emptyStats }
  } catch (error: any) {
    errorMessage.value = getErrorMessage(error)
    items.value = []
    total.value = 0
    stats.value = { ...emptyStats }
  } finally {
    loading.value = false
  }
}

let searchTimeout: ReturnType<typeof setTimeout> | undefined

watch(search, () => {
  if (searchTimeout) clearTimeout(searchTimeout)

  searchTimeout = setTimeout(() => {
    currentPage.value = 1
    loadEscrow()
  }, 400)
})

watch(selectedStatus, () => {
  currentPage.value = 1
  loadEscrow()
})

function changePage(page: number) {
  if (page < 1 || page > totalPages.value) return

  currentPage.value = page
  loadEscrow()
}

function openDetails(item: EscrowItem) {
  selectedItem.value = item
  showDetailsModal.value = true
}

function closeDetails() {
  showDetailsModal.value = false
  selectedItem.value = null
}

onMounted(() => {
  loadEscrow()
})
</script>

<template>
  <DashboardLayout
    title="Escrow Management"
    description="Monitor funded contracts, payment confirmations, and escrow activity."
  >
    <div class="mx-auto max-w-6xl space-y-6 font-['Inter']">

      <!-- PAGE INTRODUCTION -->
      <section class="space-y-1">
        <h1 class="font-['Plus_Jakarta_Sans'] text-lg font-bold text-[#172B52]">
          Escrow Records
        </h1>

        <p class="max-w-2xl text-xs leading-5 text-slate-500">
          Review confirmed client payments and monitor funded contracts
          throughout the process until freelancer payouts are completed.
        </p>
      </section>

      <!-- SUMMARY CARDS -->
      <section class="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <div
          v-for="card in summaryCards"
          :key="card.label"
          class="summary-card relative flex min-h-[82px] items-center gap-3 overflow-hidden rounded-xl border border-slate-200 border-l-4 bg-white px-4 py-3 text-left transition"
          :style="{
            borderLeftColor: card.color,
            '--card-color': card.color,
            '--card-tint': card.tint,
          }"
        >
          <div class="summary-icon relative z-10 flex h-11 w-11 shrink-0 items-center justify-center rounded-full">
            <svg
              v-if="card.icon === 'files'"
              class="h-5 w-5"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              stroke-width="1.8"
            >
              <path stroke-linecap="round" stroke-linejoin="round" d="M8 7V4a1 1 0 011-1h9l3 3v13a1 1 0 01-1 1h-3M8 7h9l3 3M8 7H5a2 2 0 00-2 2v11a1 1 0 001 1h12a1 1 0 001-1v-3" />
            </svg>

            <svg
              v-else-if="card.icon === 'wallet'"
              class="h-5 w-5"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              stroke-width="1.8"
            >
              <path stroke-linecap="round" stroke-linejoin="round" d="M3 6.5A2.5 2.5 0 015.5 4H20v16H5.5A2.5 2.5 0 013 17.5v-11zM3 7h17M16 13h4" />
              <path stroke-linecap="round" stroke-linejoin="round" d="M16 13h.01" />
            </svg>

            <svg
              v-else-if="card.icon === 'file-check'"
              class="h-5 w-5"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              stroke-width="1.8"
            >
              <path stroke-linecap="round" stroke-linejoin="round" d="M7 3h7l5 5v12a1 1 0 01-1 1H7a2 2 0 01-2-2V5a2 2 0 012-2zM14 3v5h5M8 15l2.5 2.5L16 12" />
            </svg>

            <svg
              v-else-if="card.icon === 'check-circle'"
              class="h-5 w-5"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              stroke-width="1.8"
            >
              <path stroke-linecap="round" stroke-linejoin="round" d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              <path stroke-linecap="round" stroke-linejoin="round" d="m8 12 2.5 2.5L16 9" />
            </svg>

            <svg
              v-else-if="card.icon === 'clock'"
              class="h-5 w-5"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              stroke-width="1.8"
            >
              <circle cx="12" cy="12" r="9" />
              <path stroke-linecap="round" stroke-linejoin="round" d="M12 7v5l3 2" />
            </svg>

            <svg
              v-else
              class="h-5 w-5"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              stroke-width="1.8"
            >
              <rect x="3" y="6" width="18" height="13" rx="2" />
              <path stroke-linecap="round" stroke-linejoin="round" d="M3 10h18M7 15h3" />
            </svg>
          </div>

          <div class="relative z-10 min-w-0">
            <p class="font-['Plus_Jakarta_Sans'] text-xl font-bold tracking-tight text-[#172B52]">
              {{ card.value }}
            </p>

            <p class="mt-0.5 text-xs font-medium text-slate-600">
              {{ card.label }}
            </p>
          </div>
        </div>
      </section>

      <!-- PAYMENT OVERVIEW -->
      <section>
        <div class="mb-3">
          <h2 class="font-['Plus_Jakarta_Sans'] text-sm font-bold text-[#172B52]">
            Payment Overview
          </h2>

          <p class="mt-1 text-xs text-slate-500">
            Payment figures based on the currently loaded escrow records.
          </p>
        </div>

        <div class="grid grid-cols-1 gap-4 lg:grid-cols-3">
          <div class="financial-card financial-card-green">
            <div class="flex items-center gap-2 text-xs font-medium text-[#527A68]">
              <span class="financial-icon">
                <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M3 6.5A2.5 2.5 0 015.5 4H20v16H5.5A2.5 2.5 0 013 17.5v-11zM3 7h17M16 13h4" />
                </svg>
              </span>
              Confirmed Funded Amount
            </div>

            <p class="mt-3 font-['Plus_Jakarta_Sans'] text-xl font-bold tracking-tight text-[#244B3B]">
              {{ formatCurrency(fundedAmount) }}
            </p>

            <p class="mt-1.5 text-xs leading-5 text-[#668B78]">
              Paid payments for contracts not yet marked as paid out.
            </p>
          </div>

          <div class="financial-card financial-card-amber">
            <div class="flex items-center gap-2 text-xs font-medium text-[#8A5A20]">
              <span class="financial-icon">
                <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
                  <circle cx="12" cy="12" r="9" />
                  <path stroke-linecap="round" stroke-linejoin="round" d="M12 7v5l3 2" />
                </svg>
              </span>
              Pending Payments
            </div>

            <p class="mt-3 font-['Plus_Jakarta_Sans'] text-xl font-bold tracking-tight text-[#754719]">
              {{ paymentPendingCount }}
            </p>

            <p class="mt-1.5 text-xs leading-5 text-[#A47743]">
              Payments awaiting provider confirmation.
            </p>
          </div>

          <div class="financial-card financial-card-red">
            <div class="flex items-center gap-2 text-xs font-medium text-red-700">
              <span class="financial-icon">
                <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
                  <circle cx="12" cy="12" r="9" />
                  <path stroke-linecap="round" stroke-linejoin="round" d="m9 9 6 6m0-6-6 6" />
                </svg>
              </span>
              Expired Payments
            </div>

            <p class="mt-3 font-['Plus_Jakarta_Sans'] text-xl font-bold tracking-tight text-red-800">
              {{ paymentExpiredCount }}
            </p>

            <p class="mt-1.5 text-xs leading-5 text-red-600">
              Checkout sessions that have expired.
            </p>
          </div>
        </div>
      </section>

      <!-- FILTER SECTION -->
      <section class="filter-card">
        <div>
          <h2 class="font-['Plus_Jakarta_Sans'] text-base font-bold text-[#172B52]">
            Find Escrow Records
          </h2>

          <p class="mt-1 text-sm text-slate-500">
            Search by gig, contract, client, or freelancer.
          </p>
        </div>

        <div class="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-[1fr_auto]">
          <div>
            <label for="escrow-search" class="filter-label">
              Search Records
            </label>

            <div class="search-wrapper">
              <svg
                class="search-icon"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <circle cx="11" cy="11" r="7" />
                <path d="m20 20-4-4" />
              </svg>

              <input
                id="escrow-search"
                v-model="search"
                type="search"
                placeholder="Search gig title, contract, client, or freelancer..."
                class="filter-input search-input"
              />
            </div>
          </div>

          <div class="sm:w-56">
            <label for="escrow-status" class="filter-label">
              Contract Status
            </label>

            <div class="select-wrapper">
              <select
                id="escrow-status"
                v-model="selectedStatus"
                class="filter-input filter-select"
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
                class="select-icon"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
              >
                <path d="m6 9 6 6 6-6" />
              </svg>
            </div>
          </div>
        </div>
      </section>

      <!-- ERROR STATE -->
      <section v-if="errorMessage" class="state-card">
        <div class="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-red-50 text-red-600">
          <svg class="h-7 w-7" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 9v4m0 4h.01M10.3 3.9 2.5 17.4A2 2 0 004.2 20h15.6a2 2 0 001.7-2.6L13.7 3.9a2 2 0 00-3.4 0Z" />
          </svg>
        </div>

        <h2 class="mt-4 font-['Plus_Jakarta_Sans'] text-lg font-bold text-[#172B52]">
          Unable to Load Escrow Records
        </h2>

        <p class="mt-2 text-sm text-red-600">
          {{ errorMessage }}
        </p>

        <button type="button" class="primary-button mt-5" @click="loadEscrow">
          Try Again
        </button>
      </section>

      <!-- LOADING STATE -->
      <section v-else-if="loading" class="state-card">
        <div class="loading-spinner mx-auto" />

        <p class="mt-4 text-sm font-semibold text-[#172B52]">
          Loading escrow records...
        </p>

        <p class="mt-1 text-xs text-slate-400">
          Please wait while payment records are retrieved.
        </p>
      </section>

      <!-- EMPTY STATE -->
      <section v-else-if="items.length === 0" class="state-card">
        <div class="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-blue-50 text-blue-600">
          <svg class="h-7 w-7" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
            <path stroke-linecap="round" stroke-linejoin="round" d="M3 6.5A2.5 2.5 0 015.5 4H20v16H5.5A2.5 2.5 0 013 17.5v-11zM3 7h17M16 13h4" />
          </svg>
        </div>

        <h2 class="mt-4 font-['Plus_Jakarta_Sans'] text-lg font-bold text-[#172B52]">
          {{ search || selectedStatus !== 'all' ? 'No Matching Escrow Records' : 'No Escrow Records Yet' }}
        </h2>

        <p class="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-500">
          {{
            search || selectedStatus !== 'all'
              ? 'Try changing your search term or contract status filter.'
              : 'Payment-linked contracts will appear here when escrow records are created.'
          }}
        </p>

        <button
          v-if="search || selectedStatus !== 'all'"
          type="button"
          class="clear-button mt-4"
          @click="search = ''; selectedStatus = 'all'"
        >
          Clear Filters
        </button>
      </section>

      <!-- ESCROW RECORDS -->
      <section v-else class="space-y-4">
        <div class="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
          <div>
            <h2 class="font-['Plus_Jakarta_Sans'] text-lg font-bold text-[#172B52]">
              Escrow Records
            </h2>

            <p class="mt-1 text-sm text-slate-500">
              Review contract funding and payment information.
            </p>
          </div>

          <span class="text-xs font-medium text-slate-400">
            {{ total }} {{ total === 1 ? 'record' : 'records' }} found
          </span>
        </div>

        <article
          v-for="item in items"
          :key="item.id"
          class="escrow-card"
        >
          <!-- CARD HEADER -->
          <div class="escrow-card-header">
            <div class="flex min-w-0 flex-col justify-between gap-4 sm:flex-row sm:items-start">
              <div class="min-w-0">
                <h3 class="break-words font-['Plus_Jakarta_Sans'] text-base font-bold text-[#172B52]">
                  {{ item.gig?.title || 'Untitled Gig' }}
                </h3>

                <div class="mt-2 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                  <span>Created {{ formatDate(item.created_at) }}</span>
                </div>
              </div>

              <span
                class="status-badge"
                :class="contractStatusClass(item.status)"
              >
                {{ statusLabel(item.status) }}
              </span>
            </div>
          </div>

          <!-- RECORD DETAILS -->
          <div class="escrow-details">
            <!-- CLIENT -->
            <div class="participant-detail">
              <p class="detail-label">
                Client
              </p>

              <div class="flex min-w-0 items-center gap-3">
                <img
                  v-if="item.client?.profile_picture_url"
                  :src="item.client.profile_picture_url"
                  :alt="item.client.full_name || 'Client profile'"
                  class="h-10 w-10 shrink-0 rounded-full border border-slate-200 object-cover"
                />

                <div
                  v-else
                  class="participant-avatar participant-avatar-client"
                >
                  {{ initials(item.client?.full_name) }}
                </div>

                <div class="min-w-0">
                  <p class="detail-value truncate">
                    {{ item.client?.full_name || 'Unknown Client' }}
                  </p>

                  <p class="mt-1 truncate text-xs text-slate-500">
                    {{ item.client?.username ? `@${item.client.username}` : item.client?.email || '—' }}
                  </p>
                </div>
              </div>
            </div>

            <!-- FREELANCER -->
            <div class="participant-detail">
              <p class="detail-label">
                Freelancer
              </p>

              <div class="flex min-w-0 items-center gap-3">
                <img
                  v-if="item.freelancer?.profile_picture_url"
                  :src="item.freelancer.profile_picture_url"
                  :alt="item.freelancer.full_name || 'Freelancer profile'"
                  class="h-10 w-10 shrink-0 rounded-full border border-slate-200 object-cover"
                />

                <div
                  v-else
                  class="participant-avatar participant-avatar-freelancer"
                >
                  {{ initials(item.freelancer?.full_name) }}
                </div>

                <div class="min-w-0">
                  <p class="detail-value truncate">
                    {{ item.freelancer?.full_name || 'Unknown Freelancer' }}
                  </p>

                  <p class="mt-1 truncate text-xs text-slate-500">
                    {{ item.freelancer?.username ? `@${item.freelancer.username}` : item.freelancer?.email || '—' }}
                  </p>
                </div>
              </div>
            </div>

            <!-- AMOUNT -->
            <div>
              <p class="detail-label">
                Payment Amount
              </p>

              <p class="detail-value font-['Plus_Jakarta_Sans'] text-base">
                {{ formatCurrency(item.payment?.amount ?? item.agreed_amount) }}
              </p>

              <p class="mt-1 text-xs text-slate-400">
                {{ item.payment?.provider?.toUpperCase() || 'No payment provider' }}
              </p>
            </div>

            <!-- PAYMENT STATUS -->
            <div>
              <p class="detail-label">
                Payment Status
              </p>

              <span
                v-if="item.payment"
                class="status-badge"
                :class="paymentStatusClass(item.payment.status)"
              >
                {{ statusLabel(item.payment.status) }}
              </span>

              <span v-else class="text-xs text-slate-400">
                No payment record
              </span>

              <p class="mt-1.5 text-xs text-slate-400">
                {{ item.payment?.paid_at ? `Confirmed ${formatDate(item.payment.paid_at)}` : 'Not yet confirmed' }}
              </p>
            </div>
          </div>

          <!-- CARD FOOTER -->
          <div class="escrow-footer">
            <div class="flex flex-wrap items-center gap-x-5 gap-y-2">
              <div class="flex items-center gap-1.5">
                <svg
                  class="h-4 w-4 text-slate-400"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                >
                  <circle cx="12" cy="12" r="9" />
                  <path stroke-linecap="round" stroke-linejoin="round" d="M12 7v5l3 2" />
                </svg>

                <span class="text-xs text-slate-500">
                  Updated {{ formatDate(item.updated_at) }}
                </span>
              </div>

              <span
                v-if="item.payout"
                class="text-xs font-medium text-emerald-700"
              >
                Payout: {{ statusLabel(item.payout.status) }}
              </span>

              <span
                v-else
                class="text-xs text-slate-400"
              >
                No payout recorded
              </span>
            </div>

            <button
              type="button"
              class="primary-button"
              @click="openDetails(item)"
            >
              View Details
            </button>
          </div>
        </article>
      </section>

      <!-- PAGINATION -->
      <div
        v-if="!loading && !errorMessage && total > 0"
        class="flex flex-col items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white px-5 py-4 sm:flex-row"
      >
        <p class="text-sm text-slate-500">
          Showing
          <span class="font-semibold text-[#172B52]">
            {{ paginationStart }}–{{ paginationEnd }}
          </span>
          of
          <span class="font-semibold text-[#172B52]">
            {{ total }}
          </span>
          records
        </p>

        <div class="flex items-center gap-2">
          <button
            type="button"
            class="pagination-button"
            :disabled="currentPage <= 1"
            @click="changePage(currentPage - 1)"
          >
            Previous
          </button>

          <span class="px-2 text-sm font-semibold text-[#172B52]">
            {{ currentPage }} / {{ totalPages }}
          </span>

          <button
            type="button"
            class="pagination-button"
            :disabled="currentPage >= totalPages"
            @click="changePage(currentPage + 1)"
          >
            Next
          </button>
        </div>
      </div>
    </div>

    <!-- ESCROW DETAILS MODAL -->
    <Teleport to="body">
      <div
        v-if="showDetailsModal && selectedItem"
        class="fixed inset-0 z-[100] flex items-center justify-center overflow-y-auto bg-[#0D1B35]/60 p-4 backdrop-blur-sm"
        @click.self="closeDetails"
      >
        <div class="my-auto flex max-h-[90vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-slate-100 bg-white shadow-2xl">

          <!-- MODAL HEADER -->
          <div class="flex items-start justify-between bg-[#172B52] px-6 py-6 text-white">
            <div class="min-w-0">
              <p class="text-xs font-semibold uppercase tracking-widest text-blue-200">
                Escrow Record
              </p>

              <h3 class="mt-2 font-['Plus_Jakarta_Sans'] text-xl font-bold">
                Contract #{{ selectedItem.id }}
              </h3>

              <p class="mt-1 break-words text-sm text-blue-100">
                {{ selectedItem.gig?.title || 'Contract Details' }}
                · Bid #{{ selectedItem.bid_id }}
              </p>
            </div>

            <button
              type="button"
              class="ml-3 shrink-0 rounded-lg p-2 text-white/70 transition hover:bg-white/10 hover:text-white"
              aria-label="Close escrow details"
              @click="closeDetails"
            >
              <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="m18 6-12 12M6 6l12 12" />
              </svg>
            </button>
          </div>

          <!-- MODAL CONTENT -->
          <div class="min-h-0 flex-1 space-y-6 overflow-y-auto p-6">

            <!-- CONTRACT INFORMATION -->
            <section>
              <h4 class="mb-3 font-['Plus_Jakarta_Sans'] font-bold text-[#172B52]">
                Contract Information
              </h4>

              <div class="flex flex-col justify-between gap-3 rounded-xl bg-[#F5F8FD] p-4 sm:flex-row sm:items-center">
                <div>
                  <p class="text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Contract Status
                  </p>

                  <span
                    class="mt-2 inline-flex rounded-full border px-3 py-1 text-xs font-semibold"
                    :class="contractStatusClass(selectedItem.status)"
                  >
                    {{ statusLabel(selectedItem.status) }}
                  </span>
                </div>

                <div class="sm:text-right">
                  <p class="text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Agreed Amount
                  </p>

                  <p class="mt-1 font-['Plus_Jakarta_Sans'] text-xl font-bold text-[#172B52]">
                    {{ formatCurrency(selectedItem.agreed_amount) }}
                  </p>
                </div>
              </div>

              <div class="mt-3 grid gap-3 sm:grid-cols-2">
                <div class="detail-box">
                  <p class="detail-label">Contract ID</p>
                  <p class="detail-value">#{{ selectedItem.id }}</p>
                </div>

                <div class="detail-box">
                  <p class="detail-label">Gig ID</p>
                  <p class="detail-value">#{{ selectedItem.gig_id }}</p>
                </div>

                <div class="detail-box">
                  <p class="detail-label">Bid ID</p>
                  <p class="detail-value">#{{ selectedItem.bid_id }}</p>
                </div>

                <div class="detail-box">
                  <p class="detail-label">Created At</p>
                  <p class="detail-value">{{ formatDate(selectedItem.created_at) }}</p>
                </div>

                <div class="detail-box">
                  <p class="detail-label">Last Updated</p>
                  <p class="detail-value">{{ formatDate(selectedItem.updated_at) }}</p>
                </div>
              </div>
            </section>

            <!-- PARTICIPANTS -->
            <section>
              <h4 class="mb-3 font-['Plus_Jakarta_Sans'] font-bold text-[#172B52]">
                Parties Involved
              </h4>

              <div class="grid gap-3 sm:grid-cols-2">
                <!-- CLIENT -->
                <div class="detail-box">
                  <p class="text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Client
                  </p>

                  <div class="mt-3 flex items-center gap-3">
                    <img
                      v-if="selectedItem.client?.profile_picture_url"
                      :src="selectedItem.client.profile_picture_url"
                      :alt="selectedItem.client.full_name || 'Client profile'"
                      class="h-12 w-12 shrink-0 rounded-full border border-slate-200 object-cover"
                    />

                    <div
                      v-else
                      class="participant-avatar participant-avatar-client !h-12 !w-12"
                    >
                      {{ initials(selectedItem.client?.full_name) }}
                    </div>

                    <div class="min-w-0">
                      <p class="truncate text-sm font-bold text-[#172B52]">
                        {{ selectedItem.client?.full_name || 'Unknown Client' }}
                      </p>

                      <p class="mt-1 break-all text-xs text-slate-500">
                        {{ selectedItem.client?.email || '—' }}
                      </p>

                      <p class="mt-1 text-xs text-slate-400">
                        {{ selectedItem.client?.username ? `@${selectedItem.client.username}` : '' }}
                      </p>
                    </div>
                  </div>

                  <p class="mt-3 text-xs text-slate-400">
                    User #{{ selectedItem.client?.id ?? '—' }}
                  </p>
                </div>

                <!-- FREELANCER -->
                <div class="detail-box">
                  <p class="text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Freelancer
                  </p>

                  <div class="mt-3 flex items-center gap-3">
                    <img
                      v-if="selectedItem.freelancer?.profile_picture_url"
                      :src="selectedItem.freelancer.profile_picture_url"
                      :alt="selectedItem.freelancer.full_name || 'Freelancer profile'"
                      class="h-12 w-12 shrink-0 rounded-full border border-slate-200 object-cover"
                    />

                    <div
                      v-else
                      class="participant-avatar participant-avatar-freelancer !h-12 !w-12"
                    >
                      {{ initials(selectedItem.freelancer?.full_name) }}
                    </div>

                    <div class="min-w-0">
                      <p class="truncate text-sm font-bold text-[#172B52]">
                        {{ selectedItem.freelancer?.full_name || 'Unknown Freelancer' }}
                      </p>

                      <p class="mt-1 break-all text-xs text-slate-500">
                        {{ selectedItem.freelancer?.email || '—' }}
                      </p>

                      <p class="mt-1 text-xs text-slate-400">
                        {{ selectedItem.freelancer?.username ? `@${selectedItem.freelancer.username}` : '' }}
                      </p>
                    </div>
                  </div>

                  <p class="mt-3 text-xs text-slate-400">
                    User #{{ selectedItem.freelancer?.id ?? '—' }}
                  </p>
                </div>
              </div>
            </section>

            <!-- PAYMENT INFORMATION -->
            <section>
              <h4 class="mb-3 font-['Plus_Jakarta_Sans'] font-bold text-[#172B52]">
                Payment Information
              </h4>

              <div
                v-if="selectedItem.payment"
                class="space-y-3 rounded-xl border border-slate-200 bg-[#F8FAFC] p-4"
              >
                <div class="flex items-center justify-between gap-3">
                  <span class="text-sm text-slate-500">Payment Status</span>

                  <span
                    class="status-badge"
                    :class="paymentStatusClass(selectedItem.payment.status)"
                  >
                    {{ statusLabel(selectedItem.payment.status) }}
                  </span>
                </div>

                <div class="detail-row">
                  <span>Payment ID</span>
                  <strong>#{{ selectedItem.payment.id }}</strong>
                </div>

                <div class="detail-row">
                  <span>Payment Provider</span>
                  <strong class="uppercase">{{ selectedItem.payment.provider }}</strong>
                </div>

                <div class="detail-row">
                  <span>Payment Amount</span>
                  <strong>{{ formatCurrency(selectedItem.payment.amount) }}</strong>
                </div>

                <div class="border-t border-slate-200 pt-3">
                  <p class="text-xs font-semibold text-slate-400">
                    Payment Reference
                  </p>

                  <p class="mt-1 break-all text-sm font-medium text-[#40516D]">
                    {{ selectedItem.payment.payment_reference || 'Not available' }}
                  </p>
                </div>

                <div class="border-t border-slate-200 pt-3">
                  <p class="text-xs font-semibold text-slate-400">
                    Provider Payment ID
                  </p>

                  <p class="mt-1 break-all text-sm font-medium text-[#40516D]">
                    {{ selectedItem.payment.provider_payment_id || 'Not available' }}
                  </p>
                </div>

                <div class="detail-row border-t border-slate-200 pt-3">
                  <span>Confirmed At</span>
                  <strong>{{ formatDate(selectedItem.payment.paid_at) }}</strong>
                </div>
              </div>

              <div
                v-else
                class="rounded-xl border border-dashed border-slate-200 bg-slate-50 px-5 py-8 text-center"
              >
                <p class="text-sm font-semibold text-slate-600">
                  No payment record linked
                </p>

                <p class="mt-1 text-xs text-slate-400">
                  Payment information is not available for this contract.
                </p>
              </div>
            </section>

            <!-- CONTRACT MILESTONES -->
            <section>
              <h4 class="mb-3 font-['Plus_Jakarta_Sans'] font-bold text-[#172B52]">
                Contract Milestones
              </h4>

              <div class="space-y-3 rounded-xl border border-slate-200 p-4">
                <div class="detail-row">
                  <span>Work Submitted</span>
                  <strong>{{ formatDate(selectedItem.submitted_at) }}</strong>
                </div>

                <div class="detail-row">
                  <span>Approved At</span>
                  <strong>{{ formatDate(selectedItem.approved_at) }}</strong>
                </div>

                <div class="detail-row">
                  <span>Ready for Payout</span>
                  <strong>{{ formatDate(selectedItem.ready_for_payout_at) }}</strong>
                </div>

                <div class="detail-row">
                  <span>Paid Out At</span>
                  <strong>{{ formatDate(selectedItem.paid_out_at) }}</strong>
                </div>
              </div>
            </section>

            <!-- PAYOUT INFORMATION -->
            <section>
              <h4 class="mb-3 font-['Plus_Jakarta_Sans'] font-bold text-[#172B52]">
                Payout Information
              </h4>

              <div
                v-if="selectedItem.payout"
                class="space-y-3 rounded-xl border border-slate-200 p-4"
              >
                <div class="detail-row">
                  <span>Payout ID</span>
                  <strong>#{{ selectedItem.payout.id }}</strong>
                </div>

                <div class="detail-row">
                  <span>Payout Status</span>
                  <strong>{{ statusLabel(selectedItem.payout.status) }}</strong>
                </div>

                <div class="detail-row">
                  <span>Payout Method</span>
                  <strong>{{ selectedItem.payout.payout_method || '—' }}</strong>
                </div>

                <div class="border-t border-slate-100 pt-3">
                  <p class="text-xs font-semibold text-slate-400">
                    Payout Reference
                  </p>

                  <p class="mt-1 break-all text-sm font-medium text-[#40516D]">
                    {{ selectedItem.payout.payout_reference || '—' }}
                  </p>
                </div>

                <div class="detail-row border-t border-slate-100 pt-3">
                  <span>Processed At</span>
                  <strong>{{ formatDate(selectedItem.payout.paid_at) }}</strong>
                </div>

                <div class="detail-row">
                  <span>Processed By</span>
                  <strong>{{ selectedItem.payout.processed_by ?? '—' }}</strong>
                </div>
              </div>

              <div
                v-else
                class="rounded-xl border border-dashed border-slate-200 bg-slate-50 px-5 py-8 text-center"
              >
                <p class="text-sm font-semibold text-slate-600">
                  No payout recorded
                </p>

                <p class="mt-1 text-xs text-slate-400">
                  A payout has not yet been recorded for this contract.
                </p>
              </div>
            </section>

            <!-- DELIVERABLE -->
            <section v-if="selectedItem.deliverable_url">
              <h4 class="mb-3 font-['Plus_Jakarta_Sans'] font-bold text-[#172B52]">
                Submitted Deliverable
              </h4>

              <div class="rounded-xl border border-slate-200 bg-[#F8FAFC] p-4">
                <p class="text-xs text-slate-500">
                  The freelancer submitted an external deliverable link.
                </p>

                <a
                  :href="selectedItem.deliverable_url"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="mt-3 inline-flex items-center gap-2 break-all text-sm font-semibold text-blue-700 hover:underline"
                >
                  View Deliverable
                  <svg class="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M14 3h7v7m-1-6L10 14M19 13v6a2 2 0 01-2 2H5a2 2 0 01-2-2V7a2 2 0 012-2h6" />
                  </svg>
                </a>
              </div>
            </section>
          </div>

          <!-- MODAL FOOTER -->
          <div class="flex items-center justify-between border-t border-slate-100 bg-slate-50 px-6 py-4">
            <p class="text-xs text-slate-400">
              Administrator view · Escrow monitoring
            </p>

            <button
              type="button"
              class="rounded-lg border border-slate-200 bg-white px-5 py-2.5 text-sm font-semibold text-slate-600 transition hover:bg-slate-100"
              @click="closeDetails"
            >
              Close
            </button>
          </div>
        </div>
      </div>
    </Teleport>
  </DashboardLayout>
</template>

<style scoped>
/* SUMMARY CARDS */
.summary-card {
  isolation: isolate;
  background: linear-gradient(
    115deg,
    #ffffff 0%,
    var(--card-tint) 100%
  );
  transition:
    transform 0.2s ease,
    box-shadow 0.2s ease,
    border-color 0.2s ease;
}

.summary-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 20px rgba(23, 43, 82, 0.09);
}

.summary-card::before {
  content: '';
  position: absolute;
  z-index: -1;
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
  z-index: -1;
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
  background: color-mix(in srgb, var(--card-color) 11%, white);
  color: var(--card-color);
}

/* FINANCIAL OVERVIEW */
.financial-card {
  position: relative;
  overflow: hidden;
  min-height: 125px;
  border: 1px solid;
  border-radius: 14px;
  padding: 16px;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.035);
}

.financial-card::after {
  position: absolute;
  right: -28px;
  bottom: -60px;
  width: 150px;
  height: 130px;
  border: 18px solid currentColor;
  border-radius: 50%;
  content: '';
  opacity: 0.045;
  pointer-events: none;
}

.financial-card-green {
  border-color: #d5e7dd;
  background: linear-gradient(115deg, #e8f5ef 0%, #dcefe5 55%, #cfe7da 100%);
  color: #8bbca2;
}

.financial-card-amber {
  border-color: #f0dfc1;
  background: linear-gradient(115deg, #fff5e5 0%, #fceed9 55%, #f6e5c8 100%);
  color: #d5ad70;
}

.financial-card-red {
  border-color: #f3d5d5;
  background: linear-gradient(115deg, #fff5f5 0%, #feecec 55%, #fbdede 100%);
  color: #d98d8d;
}

.financial-icon {
  display: flex;
  width: 30px;
  height: 30px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.65);
}

/* FILTER SECTION */
.filter-card {
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  background: #ffffff;
  padding: 22px;
}

.filter-label {
  display: block;
  margin-bottom: 7px;
  color: #64748b;
  font-size: 11px;
  font-weight: 600;
}

.filter-input {
  box-sizing: border-box;
  display: block;
  width: 100%;
  min-width: 0;
  height: 44px;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  background: #ffffff;
  padding: 0 12px;
  color: #172b52;
  font-family: 'Inter', sans-serif;
  font-size: 13px;
  outline: none;
  transition:
    border-color 0.2s,
    box-shadow 0.2s;
}

.filter-input:focus {
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}

.search-wrapper,
.select-wrapper {
  position: relative;
  width: 100%;
  min-width: 0;
}

.search-input {
  padding-left: 40px;
  padding-right: 12px;
}

.search-icon {
  position: absolute;
  top: 50%;
  left: 13px;
  width: 17px;
  height: 17px;
  color: #64748b;
  transform: translateY(-50%);
  pointer-events: none;
}

.filter-select {
  appearance: none;
  padding-right: 38px;
  cursor: pointer;
}

.select-icon {
  position: absolute;
  top: 50%;
  right: 13px;
  width: 16px;
  height: 16px;
  color: #64748b;
  transform: translateY(-50%);
  pointer-events: none;
}

/* ESCROW RECORD CARDS */
.escrow-card {
  overflow: hidden;
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  background: #ffffff;
  transition:
    border-color 0.2s,
    box-shadow 0.2s;
}

.escrow-card:hover {
  border-color: #c5d1e3;
  box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
}

.escrow-card-header {
  border-bottom: 1px solid #e8edf4;
  padding: 20px 22px;
}

.escrow-details {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
  margin: 0 22px;
  border-bottom: 1px solid #f1f5f9;
  padding: 20px 0;
}

.participant-detail {
  min-width: 0;
}

.detail-label {
  display: block;
  margin-bottom: 8px;
  color: #64748b;
  font-size: 11px;
  font-weight: 600;
}

.detail-value {
  color: #172b52;
  font-size: 13px;
  font-weight: 700;
  overflow-wrap: anywhere;
}

.participant-avatar {
  display: flex;
  width: 40px;
  height: 40px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  font-size: 12px;
  font-weight: 800;
}

.participant-avatar-client {
  background: #dbeafe;
  color: #1d4ed8;
}

.participant-avatar-freelancer {
  background: #e8e1f5;
  color: #6d4ca1;
}

/* STATUS BADGES */
.status-badge {
  display: inline-flex;
  width: fit-content;
  flex-shrink: 0;
  align-items: center;
  border: 1px solid;
  border-radius: 20px;
  padding: 6px 10px;
  font-size: 11px;
  font-weight: 700;
}

/* CARD FOOTER */
.escrow-footer {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 14px;
  background: #fafbfd;
  padding: 15px 22px;
}

/* DETAILS MODAL */
.detail-box {
  min-width: 0;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  background: #ffffff;
  padding: 15px;
}

.detail-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
  font-size: 13px;
}

.detail-row span {
  color: #64748b;
}

.detail-row strong {
  color: #172b52;
  font-weight: 600;
  text-align: right;
  overflow-wrap: anywhere;
}

/* BUTTONS */
.primary-button {
  display: inline-flex;
  width: fit-content;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border-radius: 8px;
  background: #2563eb;
  padding: 10px 15px;
  color: #ffffff;
  font-size: 12px;
  font-weight: 600;
  transition: background 0.2s ease;
}

.primary-button:hover {
  background: #1d4ed8;
}

.clear-button {
  color: #2563eb;
  font-size: 12px;
  font-weight: 600;
}

.clear-button:hover {
  color: #1d4ed8;
}

/* LOADING AND EMPTY STATES */
.state-card {
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  background: #ffffff;
  padding: 55px 20px;
  text-align: center;
}

.loading-spinner {
  width: 32px;
  height: 32px;
  border: 3px solid #dbeafe;
  border-top-color: #2563eb;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

/* PAGINATION */
.pagination-button {
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  background: #ffffff;
  padding: 8px 13px;
  color: #475569;
  font-size: 12px;
  font-weight: 600;
  transition: background 0.2s ease;
}

.pagination-button:hover:not(:disabled) {
  background: #f8fafc;
}

.pagination-button:disabled {
  cursor: not-allowed;
  opacity: 0.4;
}

/* RESPONSIVE */
@media (min-width: 640px) {
  .escrow-footer {
    flex-direction: row;
    align-items: center;
  }
}

@media (max-width: 640px) {
  .escrow-details {
    grid-template-columns: 1fr;
    gap: 18px;
    margin-right: 17px;
    margin-left: 17px;
    padding: 17px 0;
  }

  .escrow-card-header {
    padding: 17px;
  }

  .escrow-footer {
    padding: 15px 17px;
  }

  .filter-card {
    padding: 18px;
  }
}
</style>