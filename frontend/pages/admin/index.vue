
<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import DashboardLayout from '~/components/layout/DashboardLayout.vue'

definePageMeta({
  middleware: ['auth'],
  roles: ['admin']
})

const { api } = useApi()
const { currentUser } = useAuth()

interface CountStats {
  total: number
  pending?: number
  approved?: number
  rejected?: number
  in_progress?: number
  cancelled?: number
  funded?: number
  submitted?: number
  ready_for_payout?: number
  paid_out?: number
  paid?: number
  expired?: number
  clients?: number
  freelancers?: number
  admins?: number
}

interface MoneyStats {
  total: number
  pending: number
  paid: number
  paid_amount: number | string
  pending_amount: number | string
}

interface AdminDashboardData {
  message: string
  admin: string
  role: string
  users: CountStats
  gigs: CountStats
  contracts: CountStats
  financial: {
    payments: MoneyStats
    payouts: MoneyStats
  }
}

const dashboard = ref<AdminDashboardData | null>(null)
const isLoading = ref(true)
const errorMessage = ref('')

const adminName = computed(() => {
  const name =
    dashboard.value?.admin ||
    currentUser.value?.first_name ||
    currentUser.value?.full_name ||
    currentUser.value?.name ||
    'Administrator'

  return name.trim().split(/\s+/)[0]
})

const formatCurrency = (amount: number | string) => {
  return new Intl.NumberFormat('en-PH', {
    style: 'currency',
    currency: 'PHP',
    minimumFractionDigits: 2
  }).format(Number(amount) || 0)
}

const formatNumber = (value?: number) => {
  return (value ?? 0).toLocaleString('en-PH')
}

const currentDate = computed(() => {
  return new Intl.DateTimeFormat('en-PH', {
    weekday: 'long',
    year: 'numeric',
    month: 'long',
    day: 'numeric'
  }).format(new Date())
})

const getErrorMessage = (error: any) => {
  const detail =
    error?.data?.detail ||
    error?.response?._data?.detail

  if (Array.isArray(detail)) {
    return detail
      .map((item: any) => item.msg || 'Invalid request')
      .join(', ')
  }

  return typeof detail === 'string'
    ? detail
    : 'Unable to retrieve dashboard information. Please try again.'
}

async function loadDashboard() {
  isLoading.value = true
  errorMessage.value = ''

  try {
    dashboard.value = await api<AdminDashboardData>(
      '/api/admin/dashboard'
    )
  } catch (error: any) {
    console.error('Admin dashboard error:', error)
    errorMessage.value = getErrorMessage(error)
  } finally {
    isLoading.value = false
  }
}

const overviewCards = computed(() => {
  if (!dashboard.value) return []

  const data = dashboard.value

  return [
    {
      label: 'Total Users',
      value: data.users.total,
      icon: 'users',
      color: '#2563EB',
      tint: '#EAF2FF'
    },
    {
      label: 'Total Gigs',
      value: data.gigs.total,
      icon: 'briefcase',
      color: '#7C3AED',
      tint: '#F1EBFF'
    },
    {
      label: 'Total Contracts',
      value: data.contracts.total,
      icon: 'file',
      color: '#0891B2',
      tint: '#E4F7FC'
    },
    {
      label: 'Pending Payouts',
      value: data.financial.payouts.pending,
      icon: 'wallet',
      color: '#D97706',
      tint: '#FFF3DF'
    }
  ]
})

const gigStatuses = computed(() => {
  if (!dashboard.value) return []

  const gigs = dashboard.value.gigs

  return [
    {
      label: 'Pending',
      value: gigs.pending ?? 0,
      tint: 'bg-amber-500'
    },
    {
      label: 'Approved',
      value: gigs.approved ?? 0,
      tint: 'bg-emerald-500'
    },
    {
      label: 'Rejected',
      value: gigs.rejected ?? 0,
      tint: 'bg-rose-500'
    },
    {
      label: 'In Progress',
      value: gigs.in_progress ?? 0,
      tint: 'bg-blue-500'
    },
    {
      label: 'Cancelled',
      value: gigs.cancelled ?? 0,
      tint: 'bg-slate-400'
    }
  ]
})

const gigProgressTotal = computed(() =>
  gigStatuses.value.reduce(
    (sum, item) => sum + item.value,
    0
  )
)

const getPercentage = (value: number, total: number) => {
  if (!total) return 0
  return (value / total) * 100
}

const contractStatuses = computed(() => {
  if (!dashboard.value) return []

  const contracts = dashboard.value.contracts

  return [
    {
      label: 'Funded',
      value: contracts.funded ?? 0,
      color: '#2563EB'
    },
    {
      label: 'Submitted',
      value: contracts.submitted ?? 0,
      color: '#7C3AED'
    },
    {
      label: 'Approved',
      value: contracts.approved ?? 0,
      color: '#0891B2'
    },
    {
      label: 'Ready for Payout',
      value: contracts.ready_for_payout ?? 0,
      color: '#D97706'
    },
    {
      label: 'Paid Out',
      value: contracts.paid_out ?? 0,
      color: '#059669'
    }
  ]
})

onMounted(loadDashboard)
</script>

<template>
  <DashboardLayout
    title="Admin Dashboard"
    description="Monitor platform activity and manage GigWiser operations."
  >
    <div class="admin-dashboard space-y-8">

      <!-- WELCOME BANNER -->
      <section class="welcome-banner relative isolate overflow-hidden rounded-2xl shadow-lg shadow-blue-950/10">
        <div class="pointer-events-none absolute -right-20 -top-28 z-[2] h-72 w-72 rounded-full bg-blue-400/25"></div>
        <div class="pointer-events-none absolute -bottom-40 right-80 z-[2] h-72 w-72 rounded-full bg-indigo-400/20"></div>

        <img
          src="/images/gigwiser-team.png"
          alt="Students collaborating around a laptop"
          class="welcome-image"
        />

        <div class="welcome-image-overlay"></div>

        <div class="welcome-content relative z-30">
          <div class="mb-4 inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-3 py-1.5">
            <span class="h-1.5 w-1.5 rounded-full bg-emerald-400"></span>
            <span class="text-[10px] font-semibold tracking-[0.12em] text-blue-100">
              ADMINISTRATOR OVERVIEW
            </span>
          </div>

          <h2 class="dashboard-heading text-2xl font-bold tracking-tight text-white sm:text-3xl lg:text-4xl">
            Welcome back,
            <span class="text-blue-300">{{ adminName }}!</span>
          </h2>

          <p class="mt-3 max-w-2xl text-sm leading-relaxed text-blue-100 sm:text-base">
            Manage platform activity, monitor transactions, and keep track of GigWiser's operations.
          </p>

          <div class="mt-6 flex flex-wrap items-center gap-x-4 gap-y-3 text-xs text-blue-100/90">
            <span class="inline-flex items-center gap-2">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" class="h-4 w-4">
                <rect x="3" y="4" width="18" height="17" rx="2"/>
                <path d="M16 2v4M8 2v4M3 10h18"/>
              </svg>
              {{ currentDate }}
            </span>

            <span class="hidden text-white/40 sm:inline">•</span>

            <span class="inline-flex items-center gap-2">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" class="h-4 w-4">
                <path d="M12 2 4 5v6c0 5 3.5 9 8 11 4.5-2 8-6 8-11V5l-8-3Z"/>
                <path d="m9 12 2 2 4-4"/>
              </svg>
              Administrator Account
            </span>
          </div>
        </div>
      </section>

      <!-- ERROR MESSAGE -->
      <section
        v-if="errorMessage"
        class="flex flex-col gap-3 rounded-xl border border-red-200 bg-red-50 p-5 sm:flex-row sm:items-center sm:justify-between"
      >
        <div class="flex items-start gap-3">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" class="mt-0.5 h-5 w-5 shrink-0 text-red-600">
            <circle cx="12" cy="12" r="9"/>
            <path d="M12 8v5M12 16h.01"/>
          </svg>

          <div>
            <h3 class="text-sm font-semibold text-red-800">
              Unable to load dashboard data
            </h3>
            <p class="mt-1 text-xs leading-relaxed text-red-700">
              {{ errorMessage }}
            </p>
          </div>
        </div>

        <button
          type="button"
          class="w-fit shrink-0 rounded-lg bg-red-700 px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-red-800"
          @click="loadDashboard"
        >
          Try Again
        </button>
      </section>

      <!-- PLATFORM OVERVIEW -->
      <section class="space-y-5">
        <div class="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
          <div>
            <h2 class="section-heading">Platform Overview</h2>
            <p class="section-description">
              A snapshot of GigWiser's overall activity and performance.
            </p>
          </div>

          <button
            type="button"
            :disabled="isLoading"
            @click="loadDashboard"
            class="inline-flex items-center justify-center gap-2 self-start rounded-lg border border-slate-200 bg-white px-4 py-2.5 text-xs font-semibold text-slate-700 shadow-sm transition hover:border-blue-300 hover:bg-blue-50 disabled:cursor-not-allowed disabled:opacity-60 sm:self-auto"
          >
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              stroke-linecap="round"
              stroke-linejoin="round"
              class="h-4 w-4"
              :class="{ 'animate-spin': isLoading }"
            >
              <path d="M20 7v5h-5"/>
              <path d="M4 17v-5h5"/>
              <path d="M5.6 9a7 7 0 0 1 11.9-2L20 12M4 12l2.5 5a7 7 0 0 0 11.9-2"/>
            </svg>
            {{ isLoading ? 'Refreshing...' : 'Refresh Data' }}
          </button>
        </div>

        <!-- LOADING CARDS -->
        <div
          v-if="isLoading && !dashboard"
          class="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4"
        >
          <div
            v-for="item in 4"
            :key="item"
            class="h-[112px] animate-pulse rounded-xl border border-slate-200 bg-white"
          ></div>
        </div>

        <template v-if="dashboard">

          <!-- SUMMARY CARDS -->
          <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <article
              v-for="card in overviewCards"
              :key="card.label"
              class="summary-card group relative flex min-h-[120px] items-center gap-4 overflow-hidden rounded-xl border border-slate-200 border-l-4 px-5 py-5"
              :style="{
                borderLeftColor: card.color,
                '--card-color': card.color,
                '--card-tint': card.tint
              }"
            >
              <div class="summary-icon relative z-10 flex h-12 w-12 shrink-0 items-center justify-center rounded-xl">
                <svg
                  v-if="card.icon === 'users'"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  class="h-6 w-6"
                  :style="{ color: card.color }"
                >
                  <path d="M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
                  <circle cx="10" cy="7" r="4"/>
                  <path d="M20 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>
                </svg>

                <svg
                  v-else-if="card.icon === 'briefcase'"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  class="h-6 w-6"
                  :style="{ color: card.color }"
                >
                  <rect x="3" y="7" width="18" height="14" rx="2"/>
                  <path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 12h18M10 12v2h4v-2"/>
                </svg>

                <svg
                  v-else-if="card.icon === 'file'"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  class="h-6 w-6"
                  :style="{ color: card.color }"
                >
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                  <path d="M14 2v6h6M8 13h8M8 17h5"/>
                </svg>

                <svg
                  v-else
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  class="h-6 w-6"
                  :style="{ color: card.color }"
                >
                  <rect x="3" y="5" width="18" height="15" rx="2"/>
                  <path d="M3 9h18M16 15h2"/>
                </svg>
              </div>

              <div class="relative z-10 min-w-0">
                <p class="dashboard-heading text-2xl font-bold tracking-tight text-[#172B52]">
                  {{ formatNumber(Number(card.value)) }}
                </p>

                <p class="mt-1 text-xs font-semibold text-slate-600">
                  {{ card.label }}
                </p>
              </div>
            </article>
          </div>

          <!-- FINANCIAL OVERVIEW -->
          <section class="space-y-5">
            <div>
              <h2 class="section-heading">Financial Overview</h2>
              <p class="section-description">
                Monitor client payments and freelancer payouts.
              </p>
            </div>

            <div class="grid grid-cols-1 gap-5 xl:grid-cols-2">

              <!-- CLIENT PAYMENTS -->
              <article class="dashboard-panel overflow-hidden rounded-xl border border-slate-200 bg-white">
                <div class="flex items-center justify-between gap-3 border-b border-slate-100 px-6 py-5">
                  <div>
                    <h3 class="panel-heading">Client Payments</h3>
                    <p class="panel-description">Successfully collected payments</p>
                  </div>

                  <div class="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-emerald-100 text-emerald-700">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" class="h-5 w-5">
                      <rect x="2" y="5" width="20" height="15" rx="2"/>
                      <path d="M2 10h20M16 15h2M6 5V4a2 2 0 0 1 2-2h10"/>
                    </svg>
                  </div>
                </div>

                <div class="p-6">
                  <p class="text-xs font-medium text-slate-500">
                    Total Successfully Paid
                  </p>
                  <p class="dashboard-heading mt-2 text-2xl font-bold tracking-tight text-[#172B52]">
                    {{ formatCurrency(dashboard.financial.payments.paid_amount) }}
                  </p>

                  <div class="mt-6 grid grid-cols-2 gap-4">
                    <div class="financial-stat financial-stat-paid">
                      <div class="financial-decoration"></div>
                      <p class="relative z-10 text-xs font-semibold text-emerald-800">
                        Paid Transactions
                      </p>
                      <p class="dashboard-heading relative z-10 mt-3 text-2xl font-bold text-emerald-950">
                        {{ formatNumber(dashboard.financial.payments.paid) }}
                      </p>
                    </div>

                    <div class="financial-stat financial-stat-pending">
                      <div class="financial-decoration"></div>
                      <p class="relative z-10 text-xs font-semibold text-amber-800">
                        Pending Transactions
                      </p>
                      <p class="dashboard-heading relative z-10 mt-3 text-2xl font-bold text-amber-950">
                        {{ formatNumber(dashboard.financial.payments.pending) }}
                      </p>
                    </div>
                  </div>

                  <div class="mt-6 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-5">
                    <p class="text-xs font-medium text-slate-500">
                      Pending Payment Amount
                    </p>
                    <p class="text-sm font-bold text-[#304969]">
                      {{ formatCurrency(dashboard.financial.payments.pending_amount) }}
                    </p>
                  </div>
                </div>
              </article>

              <!-- FREELANCER PAYOUTS -->
              <article class="dashboard-panel overflow-hidden rounded-xl border border-slate-200 bg-white">
                <div class="flex items-center justify-between gap-3 border-b border-slate-100 px-6 py-5">
                  <div>
                    <h3 class="panel-heading">Freelancer Payouts</h3>
                    <p class="panel-description">Recorded payments to freelancers</p>
                  </div>

                  <div class="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-blue-100 text-blue-700">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" class="h-5 w-5">
                      <path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>
                    </svg>
                  </div>
                </div>

                <div class="p-6">
                  <p class="text-xs font-medium text-slate-500">
                    Total Recorded Payouts
                  </p>
                  <p class="dashboard-heading mt-2 text-2xl font-bold tracking-tight text-[#172B52]">
                    {{ formatCurrency(dashboard.financial.payouts.paid_amount) }}
                  </p>

                  <div class="mt-6 grid grid-cols-2 gap-4">
                    <div class="financial-stat financial-stat-paid">
                      <div class="financial-decoration"></div>
                      <p class="relative z-10 text-xs font-semibold text-emerald-800">
                        Paid Payouts
                      </p>
                      <p class="dashboard-heading relative z-10 mt-3 text-2xl font-bold text-emerald-950">
                        {{ formatNumber(dashboard.financial.payouts.paid) }}
                      </p>
                    </div>

                    <div class="financial-stat financial-stat-pending">
                      <div class="financial-decoration"></div>
                      <p class="relative z-10 text-xs font-semibold text-amber-800">
                        Pending Payouts
                      </p>
                      <p class="dashboard-heading relative z-10 mt-3 text-2xl font-bold text-amber-950">
                        {{ formatNumber(dashboard.financial.payouts.pending) }}
                      </p>
                    </div>
                  </div>

                  <div class="mt-6 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-5">
                    <p class="text-xs font-medium text-slate-500">
                      Amount Awaiting Payout
                    </p>
                    <p class="text-sm font-bold text-[#304969]">
                      {{ formatCurrency(dashboard.financial.payouts.pending_amount) }}
                    </p>
                  </div>
                </div>
              </article>

            </div>
          </section>

          <!-- PLATFORM ACTIVITY -->
          <section class="space-y-5">
            <div>
              <h2 class="section-heading">Platform Activity</h2>
              <p class="section-description">
                Track gig listings and contract progress.
              </p>
            </div>

            <div class="grid grid-cols-1 gap-5 xl:grid-cols-2">

              <!-- GIG OVERVIEW -->
              <article class="dashboard-panel overflow-hidden rounded-xl border border-slate-200 bg-white">
                <div class="flex items-center justify-between gap-3 border-b border-slate-100 px-6 py-5">
                  <div>
                    <h3 class="panel-heading">Gig Overview</h3>
                    <p class="panel-description">Current status of all gig listings</p>
                  </div>

                  <span class="shrink-0 rounded-lg bg-blue-100 px-3 py-1.5 text-xs font-semibold text-blue-800">
                    {{ formatNumber(dashboard.gigs.total) }} total
                  </span>
                </div>

                <div class="p-6">
                  <div class="flex h-3 overflow-hidden rounded-full bg-slate-100">
                    <div
                      v-for="item in gigStatuses"
                      :key="item.label"
                      :class="item.tint"
                      :style="{ width: `${getPercentage(item.value, gigProgressTotal)}%` }"
                      :title="`${item.label}: ${item.value}`"
                    ></div>
                  </div>

                  <div class="mt-5 divide-y divide-slate-100">
                    <div
                      v-for="item in gigStatuses"
                      :key="item.label"
                      class="flex min-h-[48px] items-center justify-between gap-3 py-3"
                    >
                      <div class="flex items-center gap-3">
                        <span
                          class="h-2.5 w-2.5 shrink-0 rounded-full"
                          :class="item.tint"
                        ></span>

                        <span class="text-sm font-medium text-slate-600">
                          {{ item.label }}
                        </span>
                      </div>

                      <span class="text-sm font-semibold tabular-nums text-[#304969]">
                        {{ formatNumber(item.value) }}
                      </span>
                    </div>
                  </div>
                </div>
              </article>

              <!-- CONTRACT OVERVIEW -->
              <article class="dashboard-panel overflow-hidden rounded-xl border border-slate-200 bg-white">
                <div class="border-b border-slate-100 px-6 py-5">
                  <h3 class="panel-heading">Contract Overview</h3>
                  <p class="panel-description">Progress across the contract lifecycle</p>
                </div>

                <div class="p-6">
                  <div class="divide-y divide-slate-100">
                    <div
                      v-for="item in contractStatuses"
                      :key="item.label"
                      class="flex min-h-[48px] items-center justify-between gap-3 py-3"
                    >
                      <div class="flex items-center gap-3">
                        <span
                          class="h-2.5 w-2.5 shrink-0 rounded-full"
                          :style="{ backgroundColor: item.color }"
                        ></span>

                        <span class="text-sm font-medium text-slate-600">
                          {{ item.label }}
                        </span>
                      </div>

                      <span class="text-sm font-semibold tabular-nums text-[#304969]">
                        {{ formatNumber(item.value) }}
                      </span>
                    </div>
                  </div>
                </div>
              </article>

            </div>
          </section>

          <!-- USER DISTRIBUTION -->
          <section class="dashboard-panel overflow-hidden rounded-xl border border-slate-200 bg-white">
            <div class="border-b border-slate-100 px-6 py-5">
              <h2 class="panel-heading">User Distribution</h2>
              <p class="panel-description">Breakdown of registered GigWiser accounts</p>
            </div>

            <div class="grid grid-cols-1 gap-4 p-6 sm:grid-cols-3">

              <!-- CLIENTS -->
              <div class="user-stat-card user-stat-blue">
                <div class="flex items-center justify-between gap-3">
                  <p class="text-sm font-semibold text-blue-900">
                    Clients
                  </p>
                  <div class="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-200 text-blue-800">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" class="h-5 w-5">
                      <path d="M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
                      <circle cx="10" cy="7" r="4"/>
                      <path d="M20 21v-2a4 4 0 0 0-3-3.87"/>
                    </svg>
                  </div>
                </div>

                <p class="dashboard-heading mt-5 text-3xl font-bold tracking-tight text-[#172B52]">
                  {{ formatNumber(dashboard.users.clients) }}
                </p>
                <p class="mt-2 text-xs text-blue-800/75">
                  Registered client accounts
                </p>
              </div>

              <!-- FREELANCERS -->
              <div class="user-stat-card user-stat-violet">
                <div class="flex items-center justify-between gap-3">
                  <p class="text-sm font-semibold text-violet-900">
                    Freelancers
                  </p>
                  <div class="flex h-10 w-10 items-center justify-center rounded-xl bg-violet-200 text-violet-800">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" class="h-5 w-5">
                      <circle cx="12" cy="8" r="4"/>
                      <path d="M5 21a7 7 0 0 1 14 0"/>
                    </svg>
                  </div>
                </div>

                <p class="dashboard-heading mt-5 text-3xl font-bold tracking-tight text-[#172B52]">
                  {{ formatNumber(dashboard.users.freelancers) }}
                </p>
                <p class="mt-2 text-xs text-violet-800/75">
                  Registered freelancer accounts
                </p>
              </div>

              <!-- ADMINISTRATORS -->
              <div class="user-stat-card user-stat-slate">
                <div class="flex items-center justify-between gap-3">
                  <p class="text-sm font-semibold text-slate-800">
                    Administrators
                  </p>
                  <div class="flex h-10 w-10 items-center justify-center rounded-xl bg-slate-200 text-slate-700">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" class="h-5 w-5">
                      <path d="M12 2 4 5v6c0 5 3.5 9 8 11 4.5-2 8-6 8-11V5l-8-3Z"/>
                      <path d="m9 12 2 2 4-4"/>
                    </svg>
                  </div>
                </div>

                <p class="dashboard-heading mt-5 text-3xl font-bold tracking-tight text-[#172B52]">
                  {{ formatNumber(dashboard.users.admins) }}
                </p>
                <p class="mt-2 text-xs text-slate-600">
                  Registered administrator accounts
                </p>
              </div>

            </div>
          </section>

        </template>
      </section>
    </div>
  </DashboardLayout>
</template>

<style scoped>
.admin-dashboard {
  min-height: 100%;
  padding: 2px;
  background: #F4F7FC;
}

/* TYPOGRAPHY */
.dashboard-heading {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-weight: 700;
}

.section-heading {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 19px;
  font-weight: 700;
  line-height: 1.4;
  color: #172B52;
}

.section-description {
  margin-top: 6px;
  font-size: 12px;
  line-height: 1.7;
  color: #64748b;
}

.panel-heading {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 15px;
  font-weight: 700;
  color: #172B52;
}

.panel-description {
  margin-top: 5px;
  font-size: 12px;
  line-height: 1.6;
  color: #64748b;
}

/* WELCOME BANNER */
.welcome-banner {
  position: relative;
  min-height: 205px;
  background: linear-gradient(115deg, #102B59 0%, #17458A 58%, #2563EB 100%);
}

.welcome-content {
  position: relative;
  z-index: 30;
  width: 65%;
  padding: 2rem;
}

.welcome-image {
  position: absolute;
  top: 0;
  right: 0;
  z-index: 10;
  width: 56%;
  height: 100%;
  object-fit: cover;
  object-position: center 38%;

  -webkit-mask-image: linear-gradient(
    to left,
    black 55%,
    rgba(0, 0, 0, 0.85) 70%,
    transparent 100%
  );

  mask-image: linear-gradient(
    to left,
    black 55%,
    rgba(0, 0, 0, 0.85) 70%,
    transparent 100%
  );
}

.welcome-image-overlay {
  position: absolute;
  inset: 0;
  z-index: 20;
  pointer-events: none;
  background: linear-gradient(
    90deg,
    #102B59 0%,
    rgba(16, 43, 89, 0.96) 35%,
    rgba(23, 69, 138, 0.4) 72%,
    rgba(37, 99, 235, 0.08) 100%
  );
}

/* SUMMARY CARDS */
.summary-card {
  background: linear-gradient(
    120deg,
    #FFFFFF 0%,
    var(--card-tint) 100%
  );
  box-shadow: 0 2px 8px rgba(23, 43, 82, 0.035);
  transition:
    transform 0.2s ease,
    box-shadow 0.2s ease,
    border-color 0.2s ease;
}

.summary-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 10px 24px rgba(23, 43, 82, 0.1);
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
  opacity: 0.09;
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
  opacity: 0.075;
  transform: rotate(-25deg);
  pointer-events: none;
}

.summary-icon {
  background: color-mix(
    in srgb,
    var(--card-color) 17%,
    white
  );
}

/* FINANCIAL STAT CARDS */
.financial-stat {
  position: relative;
  isolation: isolate;
  overflow: hidden;
  min-height: 112px;
  padding: 1rem;
  border: 1px solid;
  border-radius: 0.75rem;
  transition:
    transform 0.2s ease,
    box-shadow 0.2s ease;
}

.financial-stat:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 18px rgba(23, 43, 82, 0.09);
}

.financial-decoration {
  position: absolute;
  z-index: -1;
  top: -2.5rem;
  right: -2.5rem;
  width: 7rem;
  height: 7rem;
  border: 1px solid;
  border-radius: 9999px;
  pointer-events: none;
}

.financial-stat-paid {
  border-color: #A9D9BE;
  background: linear-gradient(
    135deg,
    #E5F6EC 0%,
    #D3EFDF 55%,
    #C2E8D2 100%
  );
}

.financial-stat-paid .financial-decoration {
  border-color: #53A879;
  opacity: 0.5;
}

.financial-stat-pending {
  border-color: #EBCB98;
  background: linear-gradient(
    135deg,
    #FFF3DF 0%,
    #FCE8C7 55%,
    #F8DDB0 100%
  );
}

.financial-stat-pending .financial-decoration {
  border-color: #D99A42;
  opacity: 0.5;
}

/* DASHBOARD PANELS */
.dashboard-panel {
  border-radius: 14px;
  box-shadow: 0 2px 10px rgba(23, 43, 82, 0.045);
  transition:
    box-shadow 0.2s ease,
    border-color 0.2s ease;
}

.dashboard-panel:hover {
  box-shadow: 0 9px 24px rgba(23, 43, 82, 0.075);
  border-color: #C7D7ED;
}

/* USER STAT CARDS */
.user-stat-card {
  min-height: 165px;
  padding: 1.25rem;
  border: 1px solid;
  border-radius: 12px;
  transition:
    border-color 0.2s ease,
    box-shadow 0.2s ease,
    transform 0.2s ease;
}

.user-stat-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 9px 20px rgba(23, 43, 82, 0.08);
}

.user-stat-blue {
  border-color: #BBD3F7;
  background: linear-gradient(135deg, #FFFFFF 0%, #E3EEFF 100%);
}

.user-stat-violet {
  border-color: #D5C5F5;
  background: linear-gradient(135deg, #FFFFFF 0%, #EEE6FF 100%);
}

.user-stat-slate {
  border-color: #CCD6E3;
  background: linear-gradient(135deg, #FFFFFF 0%, #E8EEF6 100%);
}

/* RESPONSIVE */
@media (max-width: 768px) {
  .admin-dashboard {
    padding: 0;
  }

  .welcome-banner {
    min-height: 255px;
  }

  .welcome-content {
    width: 100%;
    padding: 1.5rem;
  }

  .welcome-image {
    width: 80%;
    opacity: 0.35;
    object-position: center;
  }

  .welcome-image-overlay {
    background: linear-gradient(
      90deg,
      #102B59 0%,
      rgba(16, 43, 89, 0.92) 55%,
      rgba(23, 69, 138, 0.5) 100%
    );
  }
}

/* ACCESSIBILITY */
@media (prefers-reduced-motion: reduce) {
  .summary-card,
  .financial-stat,
  .user-stat-card,
  .dashboard-panel {
    transition: none;
  }

  .summary-card:hover,
  .financial-stat:hover,
  .user-stat-card:hover {
    transform: none;
  }
}
</style>
