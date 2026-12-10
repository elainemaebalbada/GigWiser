<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import DashboardLayout from '~/components/layout/DashboardLayout.vue'

definePageMeta({
  middleware: ['auth'],
  roles: ['admin'],
})

interface FreelancerSummary {
  id: number
  full_name: string
  username: string
}

interface GigSummary {
  id: number
  title: string
}

interface PayoutContract {
  gcash: { account_name: string, mobile_number: string } | null
  id: number
  gig_id: number
  bid_id: number
  client_id: number
  freelancer_id: number
  agreed_amount: number | string
  status: string
  approved_at: string | null
  ready_for_payout_at: string | null
  created_at: string
  freelancer: FreelancerSummary
  gig: GigSummary
}

interface Payout {
  id: number
  contract_id: number
  freelancer_id: number
  processed_by: number | null
  amount: number | string
  payout_method: string | null
  payout_reference: string | null
  status: 'pending' | 'paid' | 'failed'
  notes: string | null
  paid_at: string | null
  created_at: string
  freelancer: FreelancerSummary
  gig: GigSummary
}

type Tab = 'approved' | 'ready' | 'history'

const { api } = useApi()

const activeTab = ref<Tab>('approved')
const searchQuery = ref('')

const approvedContracts = ref<PayoutContract[]>([])
const readyContracts = ref<PayoutContract[]>([])
const payoutHistory = ref<Payout[]>([])

const loading = ref(false)
const actionLoading = ref(false)
const errorMessage = ref('')
const successMessage = ref('')

const showPayoutModal = ref(false)
const selectedContract = ref<PayoutContract | null>(null)

const payoutForm = ref({
  payout_method: '',
  payout_reference: '',
  notes: '',
})

const transferConfirmed = ref(false)

const filteredApprovedContracts = computed(() => {
  return filterContracts(approvedContracts.value)
})

const filteredReadyContracts = computed(() => {
  return filterContracts(readyContracts.value)
})

const filteredPayoutHistory = computed(() => {
  const query = searchQuery.value.trim().toLowerCase()

  if (!query) return payoutHistory.value

  return payoutHistory.value.filter((payout) => {
    return (
      payout.freelancer.full_name.toLowerCase().includes(query) ||
      payout.freelancer.username.toLowerCase().includes(query) ||
      payout.gig.title.toLowerCase().includes(query) ||
      String(payout.contract_id).includes(query) ||
      String(payout.id).includes(query) ||
      (payout.payout_reference ?? '').toLowerCase().includes(query)
    )
  })
})

const totalApprovedAmount = computed(() => {
  return approvedContracts.value.reduce(
    (total, contract) => total + Number(contract.agreed_amount),
    0,
  )
})

const totalReadyAmount = computed(() => {
  return readyContracts.value.reduce(
    (total, contract) => total + Number(contract.agreed_amount),
    0,
  )
})

const totalPaidAmount = computed(() => {
  return payoutHistory.value
    .filter((payout) => payout.status === 'paid')
    .reduce((total, payout) => total + Number(payout.amount), 0)
})

const completedPayoutCount = computed(() => {
  return payoutHistory.value.filter(
    (payout) => payout.status === 'paid',
  ).length
})

function filterContracts(contracts: PayoutContract[]) {
  const query = searchQuery.value.trim().toLowerCase()

  if (!query) return contracts

  return contracts.filter((contract) => {
    return (
      contract.freelancer.full_name.toLowerCase().includes(query) ||
      contract.freelancer.username.toLowerCase().includes(query) ||
      contract.gig.title.toLowerCase().includes(query) ||
      String(contract.id).includes(query)
    )
  })
}

function getErrorMessage(error: unknown) {
  const err = error as {
    data?: { detail?: string }
    message?: string
  }

  return (
    err?.data?.detail ||
    err?.message ||
    'Something went wrong. Please try again.'
  )
}

function formatCurrency(amount: number | string) {
  return new Intl.NumberFormat('en-PH', {
    style: 'currency',
    currency: 'PHP',
    minimumFractionDigits: 2,
  }).format(Number(amount) || 0)
}

function formatDate(date: string | null) {
  if (!date) return '—'

  return new Date(date).toLocaleDateString('en-PH', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  })
}

function formatDateTime(date: string | null) {
  if (!date) return '—'

  return new Date(date).toLocaleString('en-PH', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  })
}

function switchTab(tab: Tab) {
  activeTab.value = tab
  searchQuery.value = ''
  errorMessage.value = ''
  successMessage.value = ''
}

async function loadPayoutData() {
  loading.value = true
  errorMessage.value = ''

  try {
    const [approved, ready, history] = await Promise.all([
      api<PayoutContract[]>('/api/admin/payouts/approved'),
      api<PayoutContract[]>('/api/admin/payouts/ready'),
      api<Payout[]>('/api/admin/payouts'),
    ])

    approvedContracts.value = approved ?? []
    readyContracts.value = ready ?? []
    payoutHistory.value = history ?? []
  } catch (error) {
    errorMessage.value = getErrorMessage(error)
  } finally {
    loading.value = false
  }
}

async function markReadyForPayout(contract: PayoutContract) {
  const confirmed = window.confirm(
    `Mark Contract #${contract.id} for "${contract.gig.title}" as Ready for Payout?`,
  )

  if (!confirmed) return

  actionLoading.value = true
  errorMessage.value = ''
  successMessage.value = ''

  try {
    await api<PayoutContract>(
      `/api/admin/payouts/${contract.id}/ready`,
      {
        method: 'POST',
      },
    )

    successMessage.value = 'Contract successfully marked as Ready for Payout.'
    await loadPayoutData()
  } catch (error) {
    errorMessage.value = getErrorMessage(error)
  } finally {
    actionLoading.value = false
  }
}

function openPayoutModal(contract: PayoutContract) {
  if (!contract.gcash) return
  selectedContract.value = contract

  payoutForm.value = {
    payout_method: 'GCash',
    payout_reference: '',
    notes: '',
  }

  transferConfirmed.value = false
  errorMessage.value = ''
  showPayoutModal.value = true
}

function closePayoutModal() {
  if (actionLoading.value) return

  showPayoutModal.value = false
  selectedContract.value = null
  transferConfirmed.value = false
}

async function processPayout() {
  if (!selectedContract.value) return

  if (!transferConfirmed.value) {
    errorMessage.value = 'Please confirm that the actual transfer has been completed.'
    return
  }

  if (
    !payoutForm.value.payout_method.trim() ||
    !payoutForm.value.payout_reference.trim()
  ) {
    errorMessage.value = 'Payout method and reference number are required.'
    return
  }

  actionLoading.value = true
  errorMessage.value = ''

  try {
    await api<Payout>(
      `/api/admin/payouts/${selectedContract.value.id}/process`,
      {
        method: 'POST',
        body: {
          payout_method: payoutForm.value.payout_method.trim(),
          payout_reference: payoutForm.value.payout_reference.trim(),
          notes: payoutForm.value.notes.trim() || null,
        },
      },
    )

    showPayoutModal.value = false
    selectedContract.value = null

    successMessage.value = 'Payout successfully recorded.'
    await loadPayoutData()
    activeTab.value = 'history'
  } catch (error) {
    errorMessage.value = getErrorMessage(error)
  } finally {
    actionLoading.value = false
  }
}

function statusClass(status: Payout['status']) {
  if (status === 'paid') {
    return 'bg-emerald-50 text-emerald-700'
  }

  if (status === 'pending') {
    return 'bg-amber-50 text-amber-700'
  }

  return 'bg-red-50 text-red-700'
}

onMounted(() => {
  loadPayoutData()
})
</script>

<template>
  <DashboardLayout
    title="Payout Management"
    description="Review contracts and manage freelancer payment records."
  >
    <div class="mx-auto max-w-7xl space-y-6">

      <!-- PAGE INTRODUCTION -->
      <section class="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <p class="text-xs font-semibold uppercase tracking-[0.12em] text-[#2563EB]">
            Financial Operations
          </p>
          <h1 class="mt-1 text-xl font-bold tracking-tight text-[#172B52]">
            Payout Overview
          </h1>
          <p class="mt-1.5 max-w-2xl text-sm leading-6 text-slate-500">
            Track contracts cleared for payment and keep a record of completed freelancer transfers.
          </p>
        </div>

        <button
          type="button"
          :disabled="loading"
          class="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-[#172B52] shadow-sm transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
          @click="loadPayoutData"
        >
          <svg
            class="h-4 w-4"
            :class="{ 'animate-spin': loading }"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            stroke-width="2"
          >
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              d="M4 4v5h5M20 20v-5h-5M5.5 9A7 7 0 0118 6l2 3M18.5 15A7 7 0 016 18l-2-3"
            />
          </svg>
          Refresh Data
        </button>
      </section>

      <!-- SUMMARY CARDS -->
      <section class="summary-grid">

        <!-- APPROVED CONTRACTS -->
        <div
          class="summary-card"
          style="--card-color: #3B82F6; --card-tint: #EFF6FF;"
        >
          <div class="summary-decoration summary-decoration-top" />
          <div class="summary-decoration summary-decoration-bottom" />

          <div class="summary-icon">
            <svg class="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8">
              <path stroke-linecap="round" stroke-linejoin="round" d="M9 12l2 2 4-4m5 2a8 8 0 11-16 0 8 8 0 0116 0z" />
            </svg>
          </div>

          <div class="summary-content">
            <p class="summary-label">Approved Contracts</p>
            <p class="summary-value">{{ approvedContracts.length }}</p>
            <p class="summary-description">
              {{ formatCurrency(totalApprovedAmount) }} awaiting review
            </p>
          </div>
        </div>

        <!-- READY FOR PAYOUT -->
        <div
          class="summary-card"
          style="--card-color: #D97706; --card-tint: #FFFBEB;"
        >
          <div class="summary-decoration summary-decoration-top" />
          <div class="summary-decoration summary-decoration-bottom" />

          <div class="summary-icon">
            <svg class="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8">
              <path stroke-linecap="round" stroke-linejoin="round" d="M12 8v4l3 2m6-2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>

          <div class="summary-content">
            <p class="summary-label">Ready for Payout</p>
            <p class="summary-value">{{ readyContracts.length }}</p>
            <p class="summary-description">
              {{ formatCurrency(totalReadyAmount) }} awaiting transfer
            </p>
          </div>
        </div>

        <!-- COMPLETED PAYOUTS -->
        <div
          class="summary-card"
          style="--card-color: #299764; --card-tint: #EFF9F3;"
        >
          <div class="summary-decoration summary-decoration-top" />
          <div class="summary-decoration summary-decoration-bottom" />

          <div class="summary-icon">
            <svg class="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8">
              <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
            </svg>
          </div>

          <div class="summary-content">
            <p class="summary-label">Completed Payouts</p>
            <p class="summary-value">{{ completedPayoutCount }}</p>
            <p class="summary-description">
              Successfully recorded payments
            </p>
          </div>
        </div>

        <!-- TOTAL PAID -->
        <div
          class="summary-card"
          style="--card-color: #7C3AED; --card-tint: #F5F3FF;"
        >
          <div class="summary-decoration summary-decoration-top" />
          <div class="summary-decoration summary-decoration-bottom" />

          <div class="summary-icon">
            <svg class="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8">
              <path stroke-linecap="round" stroke-linejoin="round" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8V6m0 2v8m0 0v2m9-6a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>

          <div class="summary-content">
            <p class="summary-label">Total Paid</p>
            <p class="summary-value summary-currency">
              {{ formatCurrency(totalPaidAmount) }}
            </p>
            <p class="summary-description">
              Total amount recorded as paid
            </p>
          </div>
        </div>

      </section>

      <!-- ALERTS -->
      <div
        v-if="successMessage"
        role="status"
        class="flex items-start justify-between gap-3 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800"
      >
        <p>{{ successMessage }}</p>
        <button
          type="button"
          class="font-bold"
          aria-label="Dismiss success message"
          @click="successMessage = ''"
        >
          ×
        </button>
      </div>

      <div
        v-if="errorMessage && !showPayoutModal"
        role="alert"
        class="flex items-start justify-between gap-3 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
      >
        <p>{{ errorMessage }}</p>
        <button
          type="button"
          class="font-bold"
          aria-label="Dismiss error message"
          @click="errorMessage = ''"
        >
          ×
        </button>
      </div>

      <!-- MAIN CONTENT -->
      <section class="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">

      <!-- TABS HEADER -->
      <div class="border-b border-slate-200 bg-white p-4 sm:p-5">
        <div class="flex flex-col gap-3 sm:flex-row sm:items-center">

          <!-- TABS -->
          <div class="grid flex-1 grid-cols-3 gap-2 rounded-xl bg-[#E8EDF7] p-2">
            <button
              type="button"
              class="tab-button w-full justify-center"
              :class="activeTab === 'approved' ? 'tab-button-active' : 'tab-button-inactive'"
              @click="switchTab('approved')"
            >
              Approved
              <span
                class="tab-count"
                :class="activeTab === 'approved' ? 'tab-count-active' : 'tab-count-inactive'"
              >
                {{ approvedContracts.length }}
              </span>
            </button>

            <button
              type="button"
              class="tab-button w-full justify-center"
              :class="activeTab === 'ready' ? 'tab-button-active' : 'tab-button-inactive'"
              @click="switchTab('ready')"
            >
              Ready for Payout
              <span
                class="tab-count"
                :class="activeTab === 'ready' ? 'tab-count-active' : 'tab-count-inactive'"
              >
                {{ readyContracts.length }}
              </span>
            </button>

            <button
              type="button"
              class="tab-button w-full justify-center"
              :class="activeTab === 'history' ? 'tab-button-active' : 'tab-button-inactive'"
              @click="switchTab('history')"
            >
              Payout History
              <span
                class="tab-count"
                :class="activeTab === 'history' ? 'tab-count-active' : 'tab-count-inactive'"
              >
                {{ payoutHistory.length }}
              </span>
            </button>
          </div>

          <!-- SEARCH -->
          <div class="relative w-full sm:w-80 sm:flex-shrink-0">
            <svg
              class="pointer-events-none absolute left-3 top-1/2 h-[17px] w-[17px] -translate-y-1/2 text-slate-400"
              xmlns="http://www.w3.org/2000/svg"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <circle cx="11" cy="11" r="8" />
              <path d="m21 21-4.35-4.35" />
            </svg>

            <input
              v-model="searchQuery"
              type="search"
              placeholder="Search freelancer, gig, ID..."
              class="w-full rounded-lg border border-slate-200 bg-white py-2.5 pl-10 pr-4 text-sm text-slate-700 outline-none transition placeholder:text-slate-400 focus:border-blue-400 focus:ring-2 focus:ring-blue-100"
            />
          </div>

        </div>
      </div>


        <!-- LOADING -->
        <div
          v-if="loading"
          class="flex flex-col items-center justify-center px-6 py-20"
        >
          <div class="h-9 w-9 animate-spin rounded-full border-4 border-slate-200 border-t-[#172B52]" />
          <p class="mt-4 text-sm text-slate-500">
            Loading payout information...
          </p>
        </div>

        <template v-else>

          <!-- APPROVED CONTRACTS -->
          <div v-if="activeTab === 'approved'">
            <div
              v-if="filteredApprovedContracts.length"
              class="overflow-x-auto"
            >
              <table class="w-full min-w-[850px] text-left text-sm">
                <thead class="table-heading">
                  <tr>
                    <th class="table-cell-heading">Contract</th>
                    <th class="table-cell-heading">Freelancer</th>
                    <th class="table-cell-heading">Gig</th>
                    <th class="table-cell-heading">Amount</th>
                    <th class="table-cell-heading">Approved Date</th>
                    <th class="table-cell-heading text-right">Action</th>
                  </tr>
                </thead>

                <tbody class="divide-y divide-slate-100">
                  <tr
                    v-for="contract in filteredApprovedContracts"
                    :key="contract.id"
                    class="transition-colors hover:bg-slate-50/70"
                  >
                    <td class="table-cell font-semibold text-[#172B52]">
                      #{{ contract.id }}
                    </td>

                    <td class="table-cell">
                      <p class="font-semibold text-slate-700">
                        {{ contract.freelancer.full_name }}
                      </p>
                      <p class="mt-1 text-xs text-slate-400">
                        @{{ contract.freelancer.username }}
                      </p>
                    </td>

                    <td class="table-cell max-w-[230px]">
                      <p class="truncate font-medium text-slate-700">
                        {{ contract.gig.title }}
                      </p>
                      <p class="mt-1 text-xs text-slate-400">
                        Gig #{{ contract.gig_id }}
                      </p>
                    </td>

                    <td class="table-cell font-semibold text-[#172B52]">
                      {{ formatCurrency(contract.agreed_amount) }}
                    </td>

                    <td class="table-cell text-slate-600">
                      {{ formatDate(contract.approved_at) }}
                    </td>

                    <td class="table-cell text-right">
                      <button
                        type="button"
                        :disabled="actionLoading"
                        class="rounded-lg bg-violet-50 px-3.5 py-2 text-xs font-semibold text-violet-700 transition hover:bg-violet-100 disabled:cursor-not-allowed disabled:opacity-50"
                        @click="markReadyForPayout(contract)"
                      >
                        Mark Ready
                      </button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div
              v-else
              class="empty-state"
            >
              <div class="empty-icon bg-violet-50 text-violet-600">
                <svg class="h-7 w-7" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.7">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M9 12l2 2 4-4m5 2a8 8 0 11-16 0 8 8 0 0116 0z" />
                </svg>
              </div>
              <h3 class="mt-4 text-sm font-semibold text-[#172B52]">
                No approved contracts found
              </h3>
              <p class="mt-1 text-sm text-slate-400">
                Approved contracts awaiting payout review will appear here.
              </p>
            </div>
          </div>

          <!-- READY FOR PAYOUT -->
          <div v-else-if="activeTab === 'ready'">
            <div
              v-if="filteredReadyContracts.length"
              class="overflow-x-auto"
            >
              <table class="w-full min-w-[850px] text-left text-sm">
                <thead class="table-heading">
                  <tr>
                    <th class="table-cell-heading">Contract</th>
                    <th class="table-cell-heading">Freelancer</th>
                    <th class="table-cell-heading">Gig</th>
                    <th class="table-cell-heading">Amount</th>
                    <th class="table-cell-heading">Ready Date</th>
                    <th class="table-cell-heading text-right">Action</th>
                  </tr>
                </thead>

                <tbody class="divide-y divide-slate-100">
                  <tr
                    v-for="contract in filteredReadyContracts"
                    :key="contract.id"
                    class="transition-colors hover:bg-slate-50/70"
                  >
                    <td class="table-cell font-semibold text-[#172B52]">
                      #{{ contract.id }}
                    </td>

                    <td class="table-cell">
                      <p class="font-semibold text-slate-700">
                        {{ contract.freelancer.full_name }}
                      </p>
                      <p class="mt-1 text-xs text-slate-400">
                        @{{ contract.freelancer.username }}
                      </p>
                    </td>

                    <td class="table-cell max-w-[230px]">
                      <p class="truncate font-medium text-slate-700">
                        {{ contract.gig.title }}
                      </p>
                      <p class="mt-1 text-xs text-slate-400">
                        Gig #{{ contract.gig_id }}
                      </p>
                    </td>

                    <td class="table-cell font-semibold text-[#172B52]">
                      {{ formatCurrency(contract.agreed_amount) }}
                    </td>

                    <td class="table-cell text-slate-600">
                      {{ formatDate(contract.ready_for_payout_at) }}
                    </td>

                    <td class="table-cell text-right">
                      <button
                        type="button"
                        :disabled="actionLoading || !contract.gcash"
                        class="rounded-lg bg-[#172B52] px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-[#263F70] disabled:cursor-not-allowed disabled:opacity-50"
                        @click="openPayoutModal(contract)"
                      >
                        {{ contract.gcash ? 'Record Payout' : 'Awaiting GCash details' }}
                      </button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div
              v-else
              class="empty-state"
            >
              <div class="empty-icon bg-amber-50 text-amber-600">
                <svg class="h-7 w-7" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.7">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M12 8v4l3 2m6-2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
              <h3 class="mt-4 text-sm font-semibold text-[#172B52]">
                No payouts awaiting transfer
              </h3>
              <p class="mt-1 text-sm text-slate-400">
                Contracts marked Ready for Payout will appear here.
              </p>
            </div>
          </div>

          <!-- PAYOUT HISTORY -->
          <div v-else>
            <div
              v-if="filteredPayoutHistory.length"
              class="overflow-x-auto"
            >
              <table class="w-full min-w-[950px] text-left text-sm">
                <thead class="table-heading">
                  <tr>
                    <th class="table-cell-heading">Payout</th>
                    <th class="table-cell-heading">Freelancer</th>
                    <th class="table-cell-heading">Gig</th>
                    <th class="table-cell-heading">Amount</th>
                    <th class="table-cell-heading">Method</th>
                    <th class="table-cell-heading">Date Paid</th>
                    <th class="table-cell-heading">Status</th>
                  </tr>
                </thead>

                <tbody class="divide-y divide-slate-100">
                  <tr
                    v-for="payout in filteredPayoutHistory"
                    :key="payout.id"
                    class="transition-colors hover:bg-slate-50/70"
                  >
                    <td class="table-cell">
                      <p class="font-semibold text-[#172B52]">
                        #{{ payout.id }}
                      </p>
                      <p class="mt-1 text-xs text-slate-400">
                        Contract #{{ payout.contract_id }}
                      </p>
                    </td>

                    <td class="table-cell">
                      <p class="font-semibold text-slate-700">
                        {{ payout.freelancer.full_name }}
                      </p>
                      <p class="mt-1 text-xs text-slate-400">
                        @{{ payout.freelancer.username }}
                      </p>
                    </td>

                    <td class="table-cell max-w-[220px]">
                      <p class="truncate font-medium text-slate-700">
                        {{ payout.gig.title }}
                      </p>
                    </td>

                    <td class="table-cell font-semibold text-[#172B52]">
                      {{ formatCurrency(payout.amount) }}
                    </td>

                    <td class="table-cell">
                      <p class="font-medium text-slate-700">
                        {{ payout.payout_method || '—' }}
                      </p>
                      <p class="mt-1 max-w-[160px] truncate text-xs text-slate-400">
                        Ref: {{ payout.payout_reference || '—' }}
                      </p>
                    </td>

                    <td class="table-cell text-slate-600">
                      {{ formatDate(payout.paid_at) }}
                    </td>

                    <td class="table-cell">
                      <span
                        class="inline-flex rounded-full px-2.5 py-1 text-xs font-semibold capitalize"
                        :class="statusClass(payout.status)"
                      >
                        {{ payout.status }}
                      </span>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div
              v-else
              class="empty-state"
            >
              <div class="empty-icon bg-blue-50 text-blue-600">
                <svg class="h-7 w-7" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.7">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M8 7h8m-8 4h8m-8 4h5m-9 5h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v13a2 2 0 002 2z" />
                </svg>
              </div>
              <h3 class="mt-4 text-sm font-semibold text-[#172B52]">
                No payout records found
              </h3>
              <p class="mt-1 text-sm text-slate-400">
                Completed and recorded payouts will appear here.
              </p>
            </div>
          </div>

        </template>

        <!-- TABLE FOOTER -->
        <div
          v-if="!loading"
          class="border-t border-slate-100 px-5 py-4"
        >
          <p class="text-xs text-slate-400">
            <template v-if="activeTab === 'approved'">
              Showing {{ filteredApprovedContracts.length }} of {{ approvedContracts.length }} approved contracts
            </template>
            <template v-else-if="activeTab === 'ready'">
              Showing {{ filteredReadyContracts.length }} of {{ readyContracts.length }} contracts ready for payout
            </template>
            <template v-else>
              Showing {{ filteredPayoutHistory.length }} of {{ payoutHistory.length }} payout records
            </template>
          </p>
        </div>

      </section>
    </div>

    <!-- RECORD PAYOUT MODAL -->
    <Teleport to="body">
      <div
        v-if="showPayoutModal && selectedContract"
        class="fixed inset-0 z-[100] flex items-center justify-center overflow-y-auto bg-slate-950/50 p-4 backdrop-blur-[2px]"
        @click.self="closePayoutModal"
      >
        <div class="my-auto w-full max-w-lg overflow-hidden rounded-2xl border border-slate-100 bg-white shadow-2xl">

          <!-- MODAL HEADER -->
          <div class="flex items-start justify-between border-b border-slate-100 bg-[#172B52] px-6 py-5">
            <div>
              <h2 class="text-base font-bold text-white">
                Record Freelancer Payout
              </h2>
              <p class="mt-1 text-sm text-slate-300">
                Enter the details of the completed transfer.
              </p>
            </div>

            <button
              type="button"
              :disabled="actionLoading"
              class="rounded-lg p-2 text-slate-300 transition hover:bg-white/10 hover:text-white disabled:opacity-50"
              aria-label="Close modal"
              @click="closePayoutModal"
            >
              <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M6 6l12 12M18 6L6 18" />
              </svg>
            </button>
          </div>

          <form
            class="space-y-5 px-6 py-6"
            @submit.prevent="processPayout"
          >
            <!-- CONTRACT SUMMARY -->
            <div class="rounded-xl border border-[#F0DFC1] bg-gradient-to-br from-[#FFF8ED] to-[#FDF0DC] p-4">
              <div class="flex items-start justify-between gap-3">
                <div class="min-w-0">
                  <p class="text-xs font-semibold uppercase tracking-wider text-[#A47743]">
                    Freelancer
                  </p>
                  <p class="mt-1 text-sm font-semibold text-[#172B52]">
                    {{ selectedContract.freelancer.full_name }}
                  </p>
                  <p class="mt-0.5 text-xs text-slate-500">
                    @{{ selectedContract.freelancer.username }}
                  </p>
                </div>

                <span class="shrink-0 rounded-full bg-white/80 px-2.5 py-1 text-xs font-semibold text-[#8A5A20]">
                  Ready for Payout
                </span>
              </div>

              <div class="my-4 border-t border-[#EAD8BC]" />

              <div class="flex justify-between gap-3 text-sm">
                <span class="text-slate-500">Gig</span>
                <span class="max-w-[65%] text-right font-medium text-slate-700">
                  {{ selectedContract.gig.title }}
                </span>
              </div>

              <div class="mt-3 flex justify-between text-sm">
                <span class="text-slate-500">Contract ID</span>
                <span class="font-medium text-slate-700">
                  #{{ selectedContract.id }}
                </span>
              </div>

              <div class="mt-3 flex justify-between text-sm">
                <span class="text-slate-500">Payout Amount</span>
                <span class="font-bold text-[#244B3B]">
                  {{ formatCurrency(selectedContract.agreed_amount) }}
                </span>
              </div>
            </div>

            <div v-if="selectedContract.gcash" class="rounded-xl border border-slate-200 p-4">
              <p class="text-sm font-semibold text-slate-800">Confirmed GCash recipient</p>
              <p class="text-sm text-slate-700">{{ selectedContract.gcash.account_name }}</p>
              <p class="text-sm text-slate-700">{{ selectedContract.gcash.mobile_number }}</p>
            </div>

            <!-- REFERENCE NUMBER -->
            <div>
              <label
                for="payout-reference"
                class="mb-2 block text-sm font-semibold text-slate-700"
              >
                Transaction Reference Number
                <span class="text-red-500">*</span>
              </label>

              <input
                id="payout-reference"
                v-model="payoutForm.payout_reference"
                type="text"
                maxlength="255"
                required
                placeholder="Enter transaction reference"
                class="form-control"
              />
            </div>

            <!-- NOTES -->
            <div>
              <label
                for="payout-notes"
                class="mb-2 block text-sm font-semibold text-slate-700"
              >
                Additional Notes
                <span class="font-normal text-slate-400">(Optional)</span>
              </label>

              <textarea
                id="payout-notes"
                v-model="payoutForm.notes"
                rows="3"
                maxlength="2000"
                placeholder="Add any relevant payout details..."
                class="form-control resize-none"
              />
            </div>

            <!-- TRANSFER CONFIRMATION -->
            <label class="flex cursor-pointer items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4">
              <input
                v-model="transferConfirmed"
                type="checkbox"
                class="mt-0.5 h-4 w-4 shrink-0 rounded border-slate-300 accent-[#172B52]"
              />
              <span class="text-sm leading-relaxed text-amber-900">
                <span class="font-semibold">Confirm completed transfer.</span>
                I confirm that the actual payment has already been transferred to the freelancer. I am only recording the completed transaction.
              </span>
            </label>

            <!-- MODAL ERROR -->
            <div
              v-if="errorMessage"
              role="alert"
              class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
            >
              {{ errorMessage }}
            </div>

            <!-- MODAL ACTIONS -->
            <div class="flex flex-col-reverse gap-3 border-t border-slate-100 pt-5 sm:flex-row sm:justify-end">
              <button
                type="button"
                :disabled="actionLoading"
                class="rounded-lg border border-slate-200 px-5 py-3 text-sm font-semibold text-slate-600 transition hover:bg-slate-50 disabled:opacity-50"
                @click="closePayoutModal"
              >
                Cancel
              </button>

              <button
                type="submit"
                :disabled="actionLoading || !transferConfirmed"
                class="inline-flex items-center justify-center gap-2 rounded-lg bg-[#172B52] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[#263F70] disabled:cursor-not-allowed disabled:opacity-50"
              >
                <svg
                  v-if="actionLoading"
                  class="h-4 w-4 animate-spin"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                  stroke-width="2"
                >
                  <circle cx="12" cy="12" r="10" opacity=".25" />
                  <path stroke-linecap="round" d="M22 12a10 10 0 00-10-10" />
                </svg>
                {{ actionLoading ? 'Processing...' : 'Confirm Payout' }}
              </button>
            </div>
          </form>
        </div>
      </div>
    </Teleport>
  </DashboardLayout>
</template>

<style scoped>
.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.summary-card {
  position: relative;
  isolation: isolate;
  display: flex;
  min-height: 82px;
  align-items: center;
  gap: 12px;
  overflow: hidden;
  border: 1px solid #E2E8F0;
  border-left: 4px solid var(--card-color);
  border-radius: 11px;
  background: linear-gradient(115deg, #FFFFFF 0%, var(--card-tint) 100%);
  padding: 12px 15px;
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.summary-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 20px rgba(23, 43, 82, 0.09);
}

.summary-decoration {
  pointer-events: none;
  position: absolute;
  z-index: -1;
  border: 1px solid color-mix(in srgb, var(--card-color) 22%, transparent);
  border-radius: 9999px;
}

.summary-decoration-top {
  top: -40px;
  right: -28px;
  width: 112px;
  height: 112px;
}

.summary-decoration-bottom {
  right: 40px;
  bottom: -54px;
  width: 96px;
  height: 96px;
  opacity: 0.75;
}

.summary-icon {
  display: flex;
  width: 44px;
  height: 44px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border-radius: 9999px;
  background: color-mix(in srgb, var(--card-color) 11%, white);
  color: var(--card-color);
}

.summary-content {
  position: relative;
  min-width: 0;
}

.summary-value {
  margin-top: 3px;
  color: #172B52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 20px;
  font-weight: 800;
  line-height: 1.2;
  letter-spacing: -0.025em;
  overflow-wrap: anywhere;
}

.summary-currency {
  font-size: 18px;
}

.summary-label {
  color: #475569;
  font-size: 11px;
  font-weight: 600;
  line-height: 1.35;
}

.summary-description {
  margin-top: 4px;
  color: #64748B;
  font-size: 10px;
  line-height: 1.4;
}

.tab-button {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  border-radius: 8px;
  padding: 9px 12px;
  font-size: 12px;
  font-weight: 600;
  transition: all 0.2s ease;
}

.tab-button-active {
  background: #172B52;
  color: white;
  box-shadow: 0 2px 5px rgba(23, 43, 82, 0.12);
}

.tab-button-inactive {
  background: #F8FAFC;
  color: #64748B;
}

.tab-button-inactive:hover {
  background: #EFF6FF;
  color: #172B52;
}

.tab-count {
  border-radius: 9999px;
  padding: 2px 7px;
  font-size: 10px;
  line-height: 1.4;
}

.tab-count-active {
  background: rgba(255, 255, 255, 0.16);
  color: white;
}

.tab-count-inactive {
  background: #E2E8F0;
  color: #475569;
}

.table-heading {
  background: #F8FAFC;
  color: #64748B;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.055em;
  text-transform: uppercase;
}

.table-cell-heading {
  padding: 14px 20px;
  white-space: nowrap;
}

.table-cell {
  padding: 15px 20px;
}

.empty-state {
  padding: 64px 24px;
  text-align: center;
}

.empty-icon {
  display: flex;
  width: 56px;
  height: 56px;
  align-items: center;
  justify-content: center;
  margin: 0 auto;
  border-radius: 14px;
}

.form-control {
  width: 100%;
  border: 1px solid #CBD5E1;
  border-radius: 8px;
  background: white;
  padding: 11px 14px;
  color: #334155;
  font-size: 13px;
  outline: none;
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.form-control::placeholder {
  color: #94A3B8;
}

.form-control:focus {
  border-color: #3B82F6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}

@media (max-width: 640px) {
  .summary-grid {
    grid-template-columns: minmax(0, 1fr);
  }

  .table-cell-heading,
  .table-cell {
    padding-right: 14px;
    padding-left: 14px;
  }
}
</style>