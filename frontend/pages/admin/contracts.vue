

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import DashboardLayout from '~/components/layout/DashboardLayout.vue'


definePageMeta({
  middleware: ['auth'],
  roles: ['admin'],
})


const { api } = useApi()


// ============================================================
// TYPES
// ============================================================


type ContractStatus =
  | 'funded'
  | 'submitted'
  | 'approved'
  | 'ready_for_payout'
  | 'paid_out'


interface ContractPerson {
  id: number
  full_name: string
  username: string | null
  email: string
  profile_picture_url: string | null
}


interface ContractPayment {
  id: number
  status: string
  provider: string
  amount: number
  payment_reference: string | null
  provider_payment_id: string | null
  paid_at: string | null
}


interface ContractPayout {
  id: number
  status: string
  payout_method: string | null
  payout_reference: string | null
  processed_by: number | null
  paid_at: string | null
}


interface ContractItem {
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
  client: ContractPerson
  freelancer: ContractPerson
  payment: ContractPayment | null
  payout: ContractPayout | null
}


interface ContractStats {
  total: number
  funded: number
  submitted: number
  approved: number
  ready_for_payout: number
  paid_out: number
}


interface ContractResponse {
  items: ContractItem[]
  total: number
  skip: number
  limit: number
  stats: ContractStats
}


// ============================================================
// STATE
// ============================================================


const contracts = ref<ContractItem[]>([])


const stats = ref<ContractStats>({
  total: 0,
  funded: 0,
  submitted: 0,
  approved: 0,
  ready_for_payout: 0,
  paid_out: 0,
})


const search = ref('')
const selectedStatus = ref('all')


const currentPage = ref(1)
const pageSize = 10
const total = ref(0)


const loading = ref(true)
const errorMessage = ref('')
const actionError = ref('')
const actionSuccess = ref('')


const selectedContract = ref<ContractItem | null>(null)


const showDetailsModal = ref(false)
const showPayoutModal = ref(false)


const processingAction = ref(false)


// Payout form
const payoutMethod = ref('')
const payoutReference = ref('')
const payoutNotes = ref('')


const totalPages = computed(() =>
  Math.max(1, Math.ceil(total.value / pageSize))
)


const paginationStart = computed(() => {
  if (total.value === 0) return 0
  return (currentPage.value - 1) * pageSize + 1
})


const paginationEnd = computed(() =>
  Math.min(currentPage.value * pageSize, total.value)
)


// ============================================================
// STATUS CONFIGURATION
// ============================================================


const statusOptions = [
  { label: 'All Contracts', value: 'all' },
  { label: 'Funded', value: 'funded' },
  { label: 'Submitted', value: 'submitted' },
  { label: 'Approved', value: 'approved' },
  { label: 'Ready for Payout', value: 'ready_for_payout' },
  { label: 'Paid Out', value: 'paid_out' },
]


// Colors follow the Client/Freelancer Contracts page
const summaryCards = computed(() => [
  {
    label: 'Total Contracts',
    value: stats.value.total,
    status: 'all',
    icon: 'briefcase',
    color: '#2563EB',
    tint: '#EFF6FF',
  },
  {
    label: 'Funded',
    value: stats.value.funded,
    status: 'funded',
    icon: 'wallet',
    color: '#D97706',
    tint: '#FFFBEB',
  },
  {
    label: 'Submitted',
    value: stats.value.submitted,
    status: 'submitted',
    icon: 'file',
    color: '#7C3AED',
    tint: '#F5F3FF',
  },
  {
    label: 'Approved',
    value: stats.value.approved,
    status: 'approved',
    icon: 'check',
    color: '#16A34A',
    tint: '#F0FDF4',
  },
  {
    label: 'Ready for Payout',
    value: stats.value.ready_for_payout,
    status: 'ready_for_payout',
    icon: 'clock',
    color: '#0891B2',
    tint: '#ECFEFF',
  },
  {
    label: 'Paid Out',
    value: stats.value.paid_out,
    status: 'paid_out',
    icon: 'receipt',
    color: '#059669',
    tint: '#ECFDF5',
  },
])


// ============================================================
// FORMATTING
// ============================================================


function formatCurrency(amount: number | string | null | undefined) {
  const value = Number(amount ?? 0)


  return new Intl.NumberFormat('en-PH', {
    style: 'currency',
    currency: 'PHP',
  }).format(Number.isFinite(value) ? value : 0)
}


function formatDate(value: string | null | undefined) {
  if (!value) return '—'


  const date = new Date(value)


  if (Number.isNaN(date.getTime())) return '—'


  return new Intl.DateTimeFormat('en-PH', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  }).format(date)
}


function formatDateTime(value: string | null | undefined) {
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


function formatStatus(value: string) {
  const labels: Record<string, string> = {
    funded: 'Funded',
    submitted: 'Submitted',
    approved: 'Approved',
    ready_for_payout: 'Ready for Payout',
    paid_out: 'Paid Out',
  }


  return labels[value] ?? value
}


function statusClass(value: string) {
  const classes: Record<string, string> = {
    funded: 'bg-blue-50 text-blue-700 border-blue-200',
    submitted: 'bg-purple-50 text-purple-700 border-purple-200',
    approved: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    ready_for_payout: 'bg-cyan-50 text-cyan-700 border-cyan-200',
    paid_out: 'bg-green-50 text-green-700 border-green-200',
  }


  return classes[value] ?? 'bg-slate-100 text-slate-600 border-slate-200'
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


// ============================================================
// LOAD CONTRACTS
// ============================================================


async function loadContracts() {
  loading.value = true
  errorMessage.value = ''


  try {
    const response = await api<ContractResponse>('/api/admin/contracts', {
      query: {
        search: search.value.trim() || undefined,
        status: selectedStatus.value,
        skip: (currentPage.value - 1) * pageSize,
        limit: pageSize,
      },
    })


    contracts.value = response.items ?? []
    total.value = response.total ?? 0


    stats.value = response.stats ?? {
      total: 0,
      funded: 0,
      submitted: 0,
      approved: 0,
      ready_for_payout: 0,
      paid_out: 0,
    }
  } catch (error: any) {
    errorMessage.value = getErrorMessage(error)
    contracts.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}


// ============================================================
// FILTERS AND PAGINATION
// ============================================================


let searchTimeout: ReturnType<typeof setTimeout> | undefined


watch(search, () => {
  if (searchTimeout) clearTimeout(searchTimeout)


  searchTimeout = setTimeout(() => {
    currentPage.value = 1
    loadContracts()
  }, 400)
})


watch(selectedStatus, () => {
  currentPage.value = 1
  loadContracts()
})


function selectStatus(status: string) {
  selectedStatus.value = status
}


function previousPage() {
  if (currentPage.value <= 1) return


  currentPage.value--
  loadContracts()
}


function nextPage() {
  if (currentPage.value >= totalPages.value) return


  currentPage.value++
  loadContracts()
}


function retryLoading() {
  loadContracts()
}


// ============================================================
// CONTRACT DETAILS
// ============================================================


function openDetails(contract: ContractItem) {
  selectedContract.value = contract
  showDetailsModal.value = true
  actionError.value = ''
}


function closeDetails() {
  if (processingAction.value) return


  showDetailsModal.value = false
  selectedContract.value = null
}


function openDeliverable() {
  const url = selectedContract.value?.deliverable_url


  if (url) {
    window.open(url, '_blank', 'noopener,noreferrer')
  }
}


// ============================================================
// READY FOR PAYOUT
// ============================================================


async function markReadyForPayout(contract: ContractItem) {
  const confirmed = window.confirm(
    `Mark Contract #${contract.id} as Ready for Payout?\n\n` +
    `This will allow the administrator to process the freelancer's payout.`
  )


  if (!confirmed) return


  processingAction.value = true
  actionError.value = ''
  actionSuccess.value = ''


  try {
    await api(`/api/admin/payouts/${contract.id}/ready`, {
      method: 'POST',
    })


    actionSuccess.value =
      `Contract #${contract.id} has been marked Ready for Payout.`


    showDetailsModal.value = false
    selectedContract.value = null


    await loadContracts()
  } catch (error: any) {
    actionError.value = getErrorMessage(error)
  } finally {
    processingAction.value = false
  }
}


// ============================================================
// PROCESS PAYOUT
// ============================================================


function openPayoutModal(contract: ContractItem) {
  selectedContract.value = contract


  payoutMethod.value = ''
  payoutReference.value = ''
  payoutNotes.value = ''


  actionError.value = ''
  showPayoutModal.value = true
}


function closePayoutModal() {
  if (processingAction.value) return


  showPayoutModal.value = false
  selectedContract.value = null
}


async function processPayout() {
  if (!selectedContract.value) return


  const method = payoutMethod.value.trim()
  const reference = payoutReference.value.trim()


  if (method.length < 2 || method.length > 50) {
    actionError.value =
      'Payout method must contain between 2 and 50 characters.'
    return
  }


  if (!reference || reference.length > 255) {
    actionError.value =
      'Please provide a valid payout reference number.'
    return
  }


  if (payoutNotes.value.length > 2000) {
    actionError.value =
      'Notes cannot exceed 2,000 characters.'
    return
  }


  const confirmed = window.confirm(
    `Confirm payout for Contract #${selectedContract.value.id}?\n\n` +
    `Amount: ${formatCurrency(selectedContract.value.agreed_amount)}\n` +
    `Method: ${method}\n` +
    `Reference: ${reference}\n\n` +
    `This action will mark the contract as Paid Out.`
  )


  if (!confirmed) return


  processingAction.value = true
  actionError.value = ''


  try {
    await api(
      `/api/admin/payouts/${selectedContract.value.id}/process`,
      {
        method: 'POST',
        body: {
          payout_method: method,
          payout_reference: reference,
          notes: payoutNotes.value.trim() || null,
        },
      },
    )


    actionSuccess.value =
      `Payout for Contract #${selectedContract.value.id} was recorded successfully.`


    showPayoutModal.value = false
    showDetailsModal.value = false
    selectedContract.value = null


    await loadContracts()
  } catch (error: any) {
    actionError.value = getErrorMessage(error)
  } finally {
    processingAction.value = false
  }
}


// ============================================================
// LIFECYCLE
// ============================================================


onMounted(() => {
  loadContracts()
})
</script>


<template>
  <DashboardLayout
    title="Contract Management"
    description="Monitor contracts, review deliverables, and manage freelancer payouts."
  >
    <div class="space-y-6 font-['Inter']">


      <!-- SUCCESS MESSAGE -->
      <div
        v-if="actionSuccess"
        class="flex items-center justify-between rounded-xl border border-emerald-200 bg-emerald-50 px-5 py-4 text-sm text-emerald-800"
      >
        <div class="flex items-center gap-3">
          <svg class="h-5 w-5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="m5 12 4 4L19 6" />
          </svg>
          <span>{{ actionSuccess }}</span>
        </div>


        <button
          type="button"
          class="font-semibold hover:text-emerald-950"
          @click="actionSuccess = ''"
        >
          Dismiss
        </button>
      </div>


      <!-- ERROR MESSAGE -->
      <div
        v-if="errorMessage"
        class="flex items-center justify-between rounded-xl border border-red-200 bg-red-50 px-5 py-4 text-sm text-red-700"
      >
        <span>{{ errorMessage }}</span>


        <button
          type="button"
          class="font-semibold underline"
          @click="retryLoading"
        >
          Retry
        </button>
      </div>


      <!-- SUMMARY CARDS -->
      <section>
        <div class="mb-4">
          <h3 class="font-['Plus_Jakarta_Sans'] text-lg font-bold text-[#172B52]">
            Contract Statistics
          </h3>
          <p class="mt-1 text-sm text-slate-500">
            Overview of contracts across the platform.
          </p>
        </div>


        <div class="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-3">
          <button
            v-for="card in summaryCards"
            :key="card.status"
            type="button"
            class="summary-card group relative flex min-h-[82px] items-center gap-3 overflow-hidden rounded-xl border border-slate-200 border-l-4 bg-white px-4 py-3 text-left transition"
            :class="selectedStatus === card.status
              ? 'ring-2 ring-[#172B52]/15'
              : ''"
            :style="{
              borderLeftColor: card.color,
              '--card-color': card.color,
              '--card-tint': card.tint,
            }"
            @click="selectStatus(card.status)"
          >
            <div
              class="summary-icon relative z-10 flex h-11 w-11 shrink-0 items-center justify-center rounded-full"
              :style="{
                color: card.color,
                backgroundColor: `color-mix(in srgb, ${card.color} 11%, white)`,
              }"
            >
              <svg
                v-if="card.icon === 'briefcase'"
                class="h-5 w-5"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
              >
                <rect x="3" y="7" width="18" height="14" rx="2" />
                <path d="M8 7V4h8v3M3 12h18" />
              </svg>


              <svg
                v-else-if="card.icon === 'wallet'"
                class="h-5 w-5"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
              >
                <rect x="3" y="5" width="18" height="15" rx="2" />
                <path d="M3 9h18M16 15h2" />
              </svg>


              <svg
                v-else-if="card.icon === 'file'"
                class="h-5 w-5"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
              >
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                <path d="M14 2v6h6M8 13h8M8 17h8" />
              </svg>


              <svg
                v-else-if="card.icon === 'check'"
                class="h-5 w-5"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
              >
                <path d="m5 12 4 4L19 6" />
                <circle cx="12" cy="12" r="10" />
              </svg>


              <svg
                v-else-if="card.icon === 'clock'"
                class="h-5 w-5"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
              >
                <circle cx="12" cy="12" r="9" />
                <path d="M12 7v5l3 2" />
              </svg>


              <svg
                v-else
                class="h-5 w-5"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
              >
                <rect x="4" y="3" width="16" height="18" rx="2" />
                <path d="M8 7h8M8 11h8M8 15h5" />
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


            <span
              v-if="selectedStatus === card.status"
              class="relative z-10 ml-auto text-[10px] font-semibold uppercase tracking-wide text-slate-500"
            >
              Selected
            </span>
          </button>
        </div>
      </section>


      <!-- CONTRACT LIST -->
      <section class="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">


        <!-- SECTION HEADER -->
        <div class="border-b border-slate-100 px-6 py-5">
          <div class="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
            <div>
              <h3 class="font-['Plus_Jakarta_Sans'] text-lg font-bold text-[#172B52]">
                All Contracts
              </h3>


              <p class="mt-1 text-sm text-slate-500">
                Search and manage all platform contracts.
              </p>
            </div>


            <button
              type="button"
              class="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-200 px-4 py-2.5 text-sm font-semibold text-slate-600 transition hover:border-[#172B52] hover:bg-slate-50 hover:text-[#172B52] disabled:cursor-not-allowed disabled:opacity-50"
              :disabled="loading"
              @click="loadContracts"
            >
              <svg
                class="h-4 w-4"
                :class="{ 'animate-spin': loading }"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
              >
                <path d="M20 11a8 8 0 0 0-14-5L4 8" />
                <path d="M4 4v4h4M4 13a8 8 0 0 0 14 5l2-2" />
                <path d="M20 20v-4h-4" />
              </svg>


              Refresh
            </button>
          </div>


          <!-- SEARCH AND FILTER -->
          <div class="mt-5 flex flex-col gap-3 md:flex-row">
            <div class="search-wrapper relative flex-1">
              <svg
                class="absolute left-3.5 top-1/2 h-5 w-5 -translate-y-1/2 text-slate-400"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
              >
                <circle cx="11" cy="11" r="7" />
                <path d="m20 20-4-4" />
              </svg>


              <input
                v-model="search"
                type="text"
                placeholder="Search contract ID, gig, client, or freelancer..."
                class="contract-input w-full rounded-lg border border-slate-200 bg-white py-3 pl-11 pr-4 text-sm text-slate-700 outline-none transition placeholder:text-slate-400 focus:border-[#344B75] focus:ring-2 focus:ring-[#344B75]/10"
              />
            </div>


            <div class="select-wrapper relative md:w-56">
              <select
                v-model="selectedStatus"
                class="contract-input w-full appearance-none rounded-lg border border-slate-200 bg-white px-4 py-3 pr-10 text-sm text-slate-700 outline-none transition focus:border-[#344B75] focus:ring-2 focus:ring-[#344B75]/10"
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
                class="pointer-events-none absolute right-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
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


        <!-- LOADING -->
        <div
          v-if="loading"
          class="flex flex-col items-center justify-center px-6 py-20"
        >
          <div class="h-9 w-9 animate-spin rounded-full border-4 border-blue-100 border-t-[#172B52]" />
          <p class="mt-4 text-sm font-medium text-slate-500">
            Loading contracts...
          </p>
        </div>


        <!-- EMPTY STATE -->
        <div
          v-else-if="contracts.length === 0"
          class="flex flex-col items-center justify-center px-6 py-20 text-center"
        >
          <div class="flex h-16 w-16 items-center justify-center rounded-2xl bg-slate-100 text-slate-400">
            <svg class="h-8 w-8" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
              <rect x="3" y="7" width="18" height="14" rx="2" />
              <path d="M8 7V4h8v3M3 12h18" />
            </svg>
          </div>


          <h4 class="mt-5 font-['Plus_Jakarta_Sans'] text-lg font-bold text-[#172B52]">
            No contracts found
          </h4>


          <p class="mt-2 max-w-sm text-sm leading-6 text-slate-500">
            There are no contracts matching your current search or status filter.
          </p>


          <button
            v-if="search || selectedStatus !== 'all'"
            type="button"
            class="mt-5 rounded-lg bg-[#172B52] px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-[#243E70]"
            @click="search = ''; selectedStatus = 'all'"
          >
            Clear Filters
          </button>
        </div>


        <!-- CONTRACT CARDS -->
        <div v-else class="space-y-5 bg-[#F5F7FB] p-5 md:p-6">
          <article
            v-for="contract in contracts"
            :key="contract.id"
            class="contract-card overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition hover:-translate-y-0.5 hover:border-[#C5D1E3] hover:shadow-md"
          >
            <!-- NAVY CONTRACT HEADER -->
            <div class="contract-card-header flex flex-col justify-between gap-4 bg-[#172B52] px-5 py-5 text-white md:flex-row md:items-center md:px-6">
              <div class="min-w-0 flex-1">
                <div class="flex flex-wrap items-center gap-2">
                  <span class="text-xs font-semibold uppercase tracking-wider text-blue-200">
                    Contract #{{ contract.id }}
                  </span>


                  <span
                    class="rounded-full border border-white/20 bg-white/10 px-3 py-1 text-xs font-semibold text-white"
                  >
                    {{ formatStatus(contract.status) }}
                  </span>
                </div>


                <h4 class="mt-2 break-words font-['Plus_Jakarta_Sans'] text-base font-bold text-white">
                  {{ contract.gig.title }}
                </h4>

              </div>


              <div class="flex shrink-0 items-center justify-between gap-5 rounded-xl border border-white/15 bg-white/10 px-4 py-3 md:min-w-[190px] md:justify-end md:text-right">
                <div class="md:text-right">
                  <p class="text-[10px] font-semibold uppercase tracking-wider text-blue-200">
                    Agreed Amount
                  </p>


                  <p class="mt-1 font-['Plus_Jakarta_Sans'] text-xl font-bold text-white">
                    {{ formatCurrency(contract.agreed_amount) }}
                  </p>
                </div>
              </div>
            </div>


            <!-- CONTRACT BODY -->
            <div class="space-y-4 px-5 py-5 md:px-6">


              <!-- PEOPLE -->
              <div class="grid gap-3 md:grid-cols-2">


                <!-- CLIENT -->
                <div class="detail-box rounded-xl border border-slate-200 bg-white p-4">
                  <p class="mb-3 text-[11px] font-bold uppercase tracking-wider text-slate-400">
                    Client
                  </p>


                  <div class="flex items-center gap-3">
                    <img
                      v-if="contract.client.profile_picture_url"
                      :src="contract.client.profile_picture_url"
                      :alt="contract.client.full_name"
                      class="h-10 w-10 shrink-0 rounded-full border border-slate-100 object-cover"
                    />


                    <div
                      v-else
                      class="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-[#DCE7F8] text-sm font-bold text-[#172B52]"
                    >
                      {{ initials(contract.client.full_name) }}
                    </div>


                    <div class="min-w-0">
                      <p class="truncate text-sm font-semibold text-[#172B52]">
                        {{ contract.client.full_name }}
                      </p>


                      <p class="truncate text-xs text-slate-500">
                        {{ contract.client.username ? `@${contract.client.username}` : contract.client.email }}
                      </p>
                    </div>
                  </div>
                </div>


                <!-- FREELANCER -->
                <div class="detail-box rounded-xl border border-slate-200 bg-white p-4">
                  <p class="mb-3 text-[11px] font-bold uppercase tracking-wider text-slate-400">
                    Freelancer
                  </p>


                  <div class="flex items-center gap-3">
                    <img
                      v-if="contract.freelancer.profile_picture_url"
                      :src="contract.freelancer.profile_picture_url"
                      :alt="contract.freelancer.full_name"
                      class="h-10 w-10 shrink-0 rounded-full border border-slate-100 object-cover"
                    />


                    <div
                      v-else
                      class="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-[#E6E2F8] text-sm font-bold text-purple-700"
                    >
                      {{ initials(contract.freelancer.full_name) }}
                    </div>


                    <div class="min-w-0">
                      <p class="truncate text-sm font-semibold text-[#172B52]">
                        {{ contract.freelancer.full_name }}
                      </p>


                      <p class="truncate text-xs text-slate-500">
                        {{ contract.freelancer.username ? `@${contract.freelancer.username}` : contract.freelancer.email }}
                      </p>
                    </div>
                  </div>
                </div>
              </div>


              <!-- CONTRACT DETAILS -->
              <div class="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div class="rounded-lg bg-[#F5F8FD] px-4 py-3">
                  <p class="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                    Created
                  </p>
                  <p class="mt-1.5 text-sm font-semibold text-[#172B52]">
                    {{ formatDate(contract.created_at) }}
                  </p>
                </div>


                <div class="rounded-lg bg-[#F5F8FD] px-4 py-3">
                  <p class="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                    Escrow Payment
                  </p>
                  <p
                    class="mt-1.5 text-sm font-semibold capitalize"
                    :class="contract.payment?.status === 'paid'
                      ? 'text-emerald-600'
                      : contract.payment
                        ? 'text-amber-600'
                        : 'text-slate-500'"
                  >
                    {{ contract.payment?.status || 'No payment record' }}
                  </p>
                </div>


                <div class="rounded-lg bg-[#F5F8FD] px-4 py-3">
                  <p class="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                    Freelancer Payout
                  </p>
                  <p
                    class="mt-1.5 text-sm font-semibold capitalize"
                    :class="contract.payout?.status
                      ? 'text-emerald-600'
                      : 'text-slate-500'"
                  >
                    {{ contract.payout?.status || 'Not yet recorded' }}
                  </p>
                </div>
              </div>
            </div>


            <!-- CONTRACT FOOTER -->
            <div class="flex flex-col justify-between gap-3 border-t border-slate-100 bg-slate-50 px-5 py-4 sm:flex-row sm:items-center md:px-6">
              <p class="text-xs text-slate-500">
                <span class="font-semibold text-slate-600">Last updated:</span>
                {{ formatDate(contract.updated_at) }}
              </p>


              <div class="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  class="rounded-lg bg-[#2563EB] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
                  @click="openDetails(contract)"
                >
                  View Details
                </button>


                <button
                  v-if="contract.status === 'approved'"
                  type="button"
                  class="rounded-lg bg-[#2563EB] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
                  :disabled="processingAction"
                  @click="markReadyForPayout(contract)"
                >
                  Mark Ready for Payout
                </button>


                <button
                  v-else-if="contract.status === 'ready_for_payout' && !contract.payout"
                  type="button"
                  class="rounded-lg bg-emerald-600 px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-50"
                  :disabled="processingAction"
                  @click="openPayoutModal(contract)"
                >
                  Process Payout
                </button>
              </div>
            </div>
          </article>
        </div>


        <!-- PAGINATION -->
        <div
          v-if="!loading && total > 0"
          class="flex flex-col items-center justify-between gap-4 border-t border-slate-100 px-6 py-5 sm:flex-row"
        >
          <p class="text-sm text-slate-500">
            Showing
            <span class="font-semibold text-[#172B52]">{{ paginationStart }}–{{ paginationEnd }}</span>
            of
            <span class="font-semibold text-[#172B52]">{{ total }}</span>
            contracts
          </p>


          <div class="flex items-center gap-2">
            <button
              type="button"
              class="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-600 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
              :disabled="currentPage <= 1"
              @click="previousPage"
            >
              Previous
            </button>


            <span class="px-2 text-sm font-semibold text-[#172B52]">
              {{ currentPage }} / {{ totalPages }}
            </span>


            <button
              type="button"
              class="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-600 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
              :disabled="currentPage >= totalPages"
              @click="nextPage"
            >
              Next
            </button>
          </div>
        </div>
      </section>
    </div>


    <!-- ================================================== -->
    <!-- CONTRACT DETAILS MODAL -->
    <!-- ================================================== -->


    <Teleport to="body">
      <div
        v-if="showDetailsModal && selectedContract"
        class="fixed inset-0 z-[100] flex items-center justify-center overflow-y-auto bg-[#0D1B35]/60 p-4 backdrop-blur-sm"
        @click.self="closeDetails"
      >
        <div class="my-auto w-full max-w-3xl overflow-hidden rounded-2xl bg-white shadow-2xl">


          <!-- MODAL HEADER -->
          <div class="flex items-start justify-between bg-[#172B52] px-6 py-6 text-white">
            <div>
              <p class="text-xs font-semibold uppercase tracking-widest text-blue-200">
                Contract Details
              </p>


              <h3 class="mt-2 font-['Plus_Jakarta_Sans'] text-xl font-bold">
                Contract #{{ selectedContract.id }}
              </h3>


              <p class="mt-1 text-sm text-blue-100">
                {{ selectedContract.gig.title }}
              </p>
            </div>


            <button
              type="button"
              class="rounded-lg p-2 text-white/70 transition hover:bg-white/10 hover:text-white"
              @click="closeDetails"
            >
              <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="m18 6-12 12M6 6l12 12" />
              </svg>
            </button>
          </div>


          <div class="max-h-[75vh] space-y-6 overflow-y-auto p-6">


            <!-- STATUS AND AMOUNT -->
            <div class="flex flex-col justify-between gap-4 rounded-xl bg-[#F5F8FD] p-5 sm:flex-row sm:items-center">
              <div>
                <p class="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Current Status
                </p>


                <span
                  class="mt-2 inline-flex rounded-full border px-3 py-1.5 text-xs font-semibold"
                  :class="statusClass(selectedContract.status)"
                >
                  {{ formatStatus(selectedContract.status) }}
                </span>
              </div>


              <div class="sm:text-right">
                <p class="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Agreed Amount
                </p>


                <p class="mt-1 font-['Plus_Jakarta_Sans'] text-2xl font-bold text-[#172B52]">
                  {{ formatCurrency(selectedContract.agreed_amount) }}
                </p>
              </div>
            </div>


            <!-- CONTRACT INFORMATION -->
            <section>
              <h4 class="mb-3 font-['Plus_Jakarta_Sans'] font-bold text-[#172B52]">
                Contract Information
              </h4>


              <div class="grid gap-4 rounded-xl border border-slate-200 p-4 sm:grid-cols-2">
                <div>
                  <p class="text-xs text-slate-400">Contract ID</p>
                  <p class="mt-1 text-sm font-semibold text-slate-700">
                    #{{ selectedContract.id }}
                  </p>
                </div>


                <div>
                  <p class="text-xs text-slate-400">Gig ID</p>
                  <p class="mt-1 text-sm font-semibold text-slate-700">
                    #{{ selectedContract.gig_id }}
                  </p>
                </div>


                <div>
                  <p class="text-xs text-slate-400">Bid ID</p>
                  <p class="mt-1 text-sm font-semibold text-slate-700">
                    #{{ selectedContract.bid_id }}
                  </p>
                </div>


                <div>
                  <p class="text-xs text-slate-400">Created At</p>
                  <p class="mt-1 text-sm font-semibold text-slate-700">
                    {{ formatDateTime(selectedContract.created_at) }}
                  </p>
                </div>


                <div>
                  <p class="text-xs text-slate-400">Last Updated</p>
                  <p class="mt-1 text-sm font-semibold text-slate-700">
                    {{ formatDateTime(selectedContract.updated_at) }}
                  </p>
                </div>
              </div>
            </section>


            <!-- CLIENT AND FREELANCER -->
            <section>
              <h4 class="mb-3 font-['Plus_Jakarta_Sans'] font-bold text-[#172B52]">
                Parties Involved
              </h4>

              <div class="grid gap-3 sm:grid-cols-2">
                <!-- CLIENT -->
                <div class="rounded-xl border border-slate-200 bg-white p-4">
                  <p class="mb-4 text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Client
                  </p>

                  <div class="flex items-center gap-3">
                    <img
                      v-if="selectedContract.client.profile_picture_url"
                      :src="selectedContract.client.profile_picture_url"
                      :alt="selectedContract.client.full_name"
                      class="h-14 w-14 shrink-0 rounded-full border-2 border-slate-100 object-cover shadow-sm"
                    />

                    <div
                      v-else
                      class="flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-[#DCE7F8] text-lg font-bold text-[#172B52]"
                    >
                      {{ initials(selectedContract.client.full_name) }}
                    </div>

                    <div class="min-w-0">
                      <p class="truncate text-sm font-bold text-[#172B52]">
                        {{ selectedContract.client.full_name }}
                      </p>

                      <p class="mt-1 truncate text-xs text-slate-500">
                        {{ selectedContract.client.username
                          ? `@${selectedContract.client.username}`
                          : 'No username' }}
                      </p>
                    </div>
                  </div>

                  <div class="mt-4 space-y-2 border-t border-slate-100 pt-3">
                    <div>
                      <p class="text-[11px] font-medium text-slate-400">Email Address</p>
                      <p class="mt-0.5 break-all text-xs text-slate-600">
                        {{ selectedContract.client.email }}
                      </p>
                    </div>

                    <p class="text-xs text-slate-400">
                      User ID: #{{ selectedContract.client.id }}
                    </p>
                  </div>
                </div>

                <!-- FREELANCER -->
                <div class="rounded-xl border border-slate-200 bg-white p-4">
                  <p class="mb-4 text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Freelancer
                  </p>

                  <div class="flex items-center gap-3">
                    <img
                      v-if="selectedContract.freelancer.profile_picture_url"
                      :src="selectedContract.freelancer.profile_picture_url"
                      :alt="selectedContract.freelancer.full_name"
                      class="h-14 w-14 shrink-0 rounded-full border-2 border-slate-100 object-cover shadow-sm"
                    />

                    <div
                      v-else
                      class="flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-[#E6E2F8] text-lg font-bold text-purple-700"
                    >
                      {{ initials(selectedContract.freelancer.full_name) }}
                    </div>

                    <div class="min-w-0">
                      <p class="truncate text-sm font-bold text-[#172B52]">
                        {{ selectedContract.freelancer.full_name }}
                      </p>

                      <p class="mt-1 truncate text-xs text-slate-500">
                        {{ selectedContract.freelancer.username
                          ? `@${selectedContract.freelancer.username}`
                          : 'No username' }}
                      </p>
                    </div>
                  </div>

                  <div class="mt-4 space-y-2 border-t border-slate-100 pt-3">
                    <div>
                      <p class="text-[11px] font-medium text-slate-400">Email Address</p>
                      <p class="mt-0.5 break-all text-xs text-slate-600">
                        {{ selectedContract.freelancer.email }}
                      </p>
                    </div>

                    <p class="text-xs text-slate-400">
                      User ID: #{{ selectedContract.freelancer.id }}
                    </p>
                  </div>
                </div>
              </div>
            </section>

            <!-- DELIVERABLE -->
            <section>
              <h4 class="mb-3 font-['Plus_Jakarta_Sans'] font-bold text-[#172B52]">
                Submitted Deliverable
              </h4>


              <div class="rounded-xl border border-slate-200 p-4">
                <template v-if="selectedContract.deliverable_url">
                  <p class="break-all text-sm text-blue-700">
                    {{ selectedContract.deliverable_url }}
                  </p>


                  <button
                    type="button"
                    class="mt-3 inline-flex items-center gap-2 rounded-lg bg-blue-50 px-4 py-2 text-xs font-semibold text-blue-700 transition hover:bg-blue-100"
                    @click="openDeliverable"
                  >
                    Open Deliverable
                    <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                      <path d="M14 3h7v7M10 14 21 3" />
                      <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />
                    </svg>
                  </button>
                </template>


                <p v-else class="text-sm text-slate-400">
                  No deliverable has been submitted yet.
                </p>
              </div>
            </section>


            <!-- PAYMENT -->
            <section>
              <h4 class="mb-3 font-['Plus_Jakarta_Sans'] font-bold text-[#172B52]">
                Escrow Payment
              </h4>


              <div class="rounded-xl border border-slate-200 p-4">
                <template v-if="selectedContract.payment">
                  <div class="grid gap-4 sm:grid-cols-2">
                    <div>
                      <p class="text-xs text-slate-400">Payment ID</p>
                      <p class="mt-1 text-sm font-semibold text-slate-700">
                        #{{ selectedContract.payment.id }}
                      </p>
                    </div>


                    <div>
                      <p class="text-xs text-slate-400">Payment Status</p>
                      <p class="mt-1 text-sm font-semibold capitalize text-slate-700">
                        {{ selectedContract.payment.status }}
                      </p>
                    </div>


                    <div>
                      <p class="text-xs text-slate-400">Payment Provider</p>
                      <p class="mt-1 text-sm font-semibold capitalize text-slate-700">
                        {{ selectedContract.payment.provider }}
                      </p>
                    </div>


                    <div>
                      <p class="text-xs text-slate-400">Payment Amount</p>
                      <p class="mt-1 text-sm font-semibold text-slate-700">
                        {{ formatCurrency(selectedContract.payment.amount) }}
                      </p>
                    </div>


                    <div>
                      <p class="text-xs text-slate-400">Payment Reference</p>
                      <p class="mt-1 break-all text-sm font-semibold text-slate-700">
                        {{ selectedContract.payment.payment_reference || '—' }}
                      </p>
                    </div>


                    <div>
                      <p class="text-xs text-slate-400">Paid At</p>
                      <p class="mt-1 text-sm font-semibold text-slate-700">
                        {{ formatDateTime(selectedContract.payment.paid_at) }}
                      </p>
                    </div>
                  </div>
                </template>


                <p v-else class="text-sm text-slate-400">
                  No linked payment record was found.
                </p>
              </div>
            </section>


            <!-- PAYOUT -->
            <section>
              <h4 class="mb-3 font-['Plus_Jakarta_Sans'] font-bold text-[#172B52]">
                Freelancer Payout
              </h4>


              <div class="rounded-xl border border-slate-200 p-4">
                <template v-if="selectedContract.payout">
                  <div class="grid gap-4 sm:grid-cols-2">
                    <div>
                      <p class="text-xs text-slate-400">Payout ID</p>
                      <p class="mt-1 text-sm font-semibold text-slate-700">
                        #{{ selectedContract.payout.id }}
                      </p>
                    </div>


                    <div>
                      <p class="text-xs text-slate-400">Payout Status</p>
                      <p class="mt-1 text-sm font-semibold capitalize text-emerald-600">
                        {{ selectedContract.payout.status }}
                      </p>
                    </div>


                    <div>
                      <p class="text-xs text-slate-400">Payout Method</p>
                      <p class="mt-1 text-sm font-semibold text-slate-700">
                        {{ selectedContract.payout.payout_method || '—' }}
                      </p>
                    </div>


                    <div>
                      <p class="text-xs text-slate-400">Reference Number</p>
                      <p class="mt-1 break-all text-sm font-semibold text-slate-700">
                        {{ selectedContract.payout.payout_reference || '—' }}
                      </p>
                    </div>


                    <div>
                      <p class="text-xs text-slate-400">Processed By (Admin ID)</p>
                      <p class="mt-1 text-sm font-semibold text-slate-700">
                        {{ selectedContract.payout.processed_by ? `#${selectedContract.payout.processed_by}` : '—' }}
                      </p>
                    </div>


                    <div>
                      <p class="text-xs text-slate-400">Paid At</p>
                      <p class="mt-1 text-sm font-semibold text-slate-700">
                        {{ formatDateTime(selectedContract.payout.paid_at) }}
                      </p>
                    </div>
                  </div>
                </template>


                <p v-else class="text-sm text-slate-400">
                  No payout has been recorded for this contract.
                </p>
              </div>
            </section>


            <!-- CONTRACT TIMELINE -->
            <section>
              <h4 class="mb-4 font-['Plus_Jakarta_Sans'] font-bold text-[#172B52]">
                Contract Timeline
              </h4>

              <div class="rounded-xl border border-slate-200 bg-white p-5">
                <div class="relative space-y-0">
                  <div
                    v-for="(item, index) in [
                      { label: 'Contract Created / Funded', date: selectedContract.created_at },
                      { label: 'Deliverable Submitted', date: selectedContract.submitted_at },
                      { label: 'Client Approved', date: selectedContract.approved_at },
                      { label: 'Ready for Payout', date: selectedContract.ready_for_payout_at },
                      { label: 'Payout Completed', date: selectedContract.paid_out_at },
                    ]"
                    :key="item.label"
                    class="relative flex gap-4"
                  >
                    <!-- CONNECTING LINE -->
                    <div class="relative flex w-5 shrink-0 justify-center">
                      <div
                        v-if="index !== 4"
                        class="absolute top-5 h-full w-0.5"
                        :class="item.date ? 'bg-emerald-300' : 'bg-slate-200'"
                      />

                      <!-- TIMELINE MARKER -->
                      <div
                        class="relative z-10 mt-1 flex h-3.5 w-3.5 shrink-0 items-center justify-center rounded-full border-2"
                        :class="item.date
                          ? 'border-emerald-500 bg-emerald-500'
                          : 'border-slate-300 bg-white'"
                      >
                        <div
                          v-if="item.date"
                          class="h-1 w-1 rounded-full bg-white"
                        />
                      </div>
                    </div>

                    <!-- TIMELINE CONTENT -->
                    <div class="flex min-w-0 flex-1 justify-between gap-3 pb-7">
                      <div class="min-w-0">
                        <p
                          class="text-sm font-semibold"
                          :class="item.date ? 'text-[#172B52]' : 'text-slate-400'"
                        >
                          {{ item.label }}
                        </p>

                        <p class="mt-1 text-xs text-slate-400">
                          {{ item.date ? formatDateTime(item.date) : 'Not yet reached' }}
                        </p>
                      </div>

                      <span
                        class="mt-0.5 shrink-0 text-[10px] font-semibold uppercase tracking-wide"
                        :class="item.date ? 'text-emerald-600' : 'text-slate-400'"
                      >
                        {{ item.date ? 'Completed' : 'Pending' }}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            </section>

            <!-- ACTION ERROR -->
            <div
              v-if="actionError"
              class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
            >
              {{ actionError }}
            </div>
          </div>


          <!-- MODAL FOOTER -->
          <div class="flex flex-col-reverse justify-between gap-3 border-t border-slate-100 bg-slate-50 px-6 py-4 sm:flex-row sm:items-center">
            <button
              type="button"
              class="rounded-lg border border-slate-200 bg-white px-5 py-2.5 text-sm font-semibold text-slate-600 transition hover:bg-slate-100"
              @click="closeDetails"
            >
              Close
            </button>


            <div class="flex flex-col gap-2 sm:flex-row">
              <button
                v-if="selectedContract.status === 'approved'"
                type="button"
                class="rounded-lg bg-[#2563EB] px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:opacity-50"
                :disabled="processingAction"
                @click="markReadyForPayout(selectedContract)"
              >
                {{ processingAction ? 'Processing...' : 'Mark Ready for Payout' }}
              </button>


              <button
                v-else-if="selectedContract.status === 'ready_for_payout' && !selectedContract.payout"
                type="button"
                class="rounded-lg bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-emerald-700"
                @click="openPayoutModal(selectedContract)"
              >
                Process Payout
              </button>
            </div>
          </div>
        </div>
      </div>
    </Teleport>


    <!-- ================================================== -->
    <!-- PROCESS PAYOUT MODAL -->
    <!-- ================================================== -->


    <Teleport to="body">
      <div
        v-if="showPayoutModal && selectedContract"
        class="fixed inset-0 z-[110] flex items-center justify-center overflow-y-auto bg-[#0D1B35]/60 p-4 backdrop-blur-sm"
        @click.self="closePayoutModal"
      >
        <div class="my-auto w-full max-w-lg overflow-hidden rounded-2xl bg-white shadow-2xl">


          <!-- HEADER -->
          <div class="flex items-start justify-between bg-[#172B52] px-6 py-6 text-white">
            <div>
              <p class="text-xs font-semibold uppercase tracking-widest text-blue-200">
                Manual Transaction
              </p>


              <h3 class="mt-2 font-['Plus_Jakarta_Sans'] text-xl font-bold">
                Process Freelancer Payout
              </h3>


              <p class="mt-1 text-sm text-blue-100">
                Contract #{{ selectedContract.id }}
              </p>
            </div>


            <button
              type="button"
              class="rounded-lg p-2 text-white/70 transition hover:bg-white/10 hover:text-white"
              :disabled="processingAction"
              @click="closePayoutModal"
            >
              <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="m18 6-12 12M6 6l12 12" />
              </svg>
            </button>
          </div>


          <!-- FORM -->
          <form class="space-y-5 p-6" @submit.prevent="processPayout">


            <div class="rounded-xl border border-emerald-200 bg-emerald-50 p-4">
              <p class="text-xs font-semibold uppercase tracking-wider text-emerald-700">
                Payout Amount
              </p>


              <p class="mt-1 font-['Plus_Jakarta_Sans'] text-2xl font-bold text-emerald-800">
                {{ formatCurrency(selectedContract.agreed_amount) }}
              </p>


              <p class="mt-2 text-xs text-emerald-700">
                Freelancer: {{ selectedContract.freelancer.full_name }}
              </p>
            </div>


            <div>
              <label class="mb-2 block text-sm font-semibold text-slate-700">
                Payout Method
                <span class="text-red-500">*</span>
              </label>


              <input
                v-model="payoutMethod"
                type="text"
                maxlength="50"
                required
                placeholder="e.g. GCash, Bank Transfer"
                class="contract-input w-full rounded-lg border border-slate-200 px-4 py-3 text-sm text-slate-700 outline-none transition placeholder:text-slate-400 focus:border-[#344B75] focus:ring-2 focus:ring-[#344B75]/10"
              />


              <p class="mt-1 text-xs text-slate-400">
                Enter the payment channel used to send the payout.
              </p>
            </div>


            <div>
              <label class="mb-2 block text-sm font-semibold text-slate-700">
                Payout Reference Number
                <span class="text-red-500">*</span>
              </label>


              <input
                v-model="payoutReference"
                type="text"
                maxlength="255"
                required
                placeholder="Enter transaction reference number"
                class="contract-input w-full rounded-lg border border-slate-200 px-4 py-3 text-sm text-slate-700 outline-none transition placeholder:text-slate-400 focus:border-[#344B75] focus:ring-2 focus:ring-[#344B75]/10"
              />


              <p class="mt-1 text-xs text-slate-400">
                Record the transaction reference for verification and auditing.
              </p>
            </div>


            <div>
              <div class="mb-2 flex items-center justify-between">
                <label class="block text-sm font-semibold text-slate-700">
                  Admin Notes
                </label>


                <span class="text-xs text-slate-400">
                  {{ payoutNotes.length }}/2000
                </span>
              </div>


              <textarea
                v-model="payoutNotes"
                rows="3"
                maxlength="2000"
                placeholder="Optional notes about this payout..."
                class="contract-input w-full resize-none rounded-lg border border-slate-200 px-4 py-3 text-sm text-slate-700 outline-none transition placeholder:text-slate-400 focus:border-[#344B75] focus:ring-2 focus:ring-[#344B75]/10"
              />
            </div>


            <div
              v-if="actionError"
              class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
            >
              {{ actionError }}
            </div>


            <div class="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-xs leading-5 text-amber-800">
              <strong>Important:</strong>
              Only record this payout after the actual transfer has been completed.
              Submitting this form marks the contract as Paid Out.
            </div>


            <div class="flex flex-col-reverse gap-3 border-t border-slate-100 pt-5 sm:flex-row sm:justify-end">
              <button
                type="button"
                class="rounded-lg border border-slate-200 px-5 py-3 text-sm font-semibold text-slate-600 transition hover:bg-slate-50 disabled:opacity-50"
                :disabled="processingAction"
                @click="closePayoutModal"
              >
                Cancel
              </button>


              <button
                type="submit"
                class="rounded-lg bg-emerald-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-50"
                :disabled="processingAction"
              >
                {{ processingAction ? 'Recording Payout...' : 'Confirm Payout' }}
              </button>
            </div>
          </form>
        </div>
      </div>
    </Teleport>
  </DashboardLayout>
</template>


<style scoped>
/* ============================================================
   SUMMARY CARDS
   Matches the compact gradient cards used across GigWiser
   ============================================================ */


.summary-card {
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


/* ============================================================
   INPUTS
   ============================================================ */


.contract-input {
  min-height: 44px;
  font-family: 'Inter', sans-serif;
}


.contract-input:focus {
  outline: none;
}


/* ============================================================
   CONTRACT CARDS
   ============================================================ */


.contract-card {
  transition: background-color 0.2s ease;
}


.detail-box {
  transition:
    border-color 0.2s ease,
    box-shadow 0.2s ease;
}


.detail-box:hover {
  border-color: #cbd5e1;
  box-shadow: 0 3px 10px rgba(23, 43, 82, 0.04);
}


/* ============================================================
   RESPONSIVE
   ============================================================ */


@media (max-width: 640px) {
  .summary-card {
    min-height: 76px;
  }


  .contract-card-header {
    padding: 1rem;
  }
}
</style>