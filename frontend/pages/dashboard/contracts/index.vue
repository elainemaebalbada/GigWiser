

<script setup lang="ts">
import DashboardLayout from '~/components/layout/DashboardLayout.vue'


definePageMeta({
  middleware: ['auth'],
  roles: ['client', 'freelancer']
})


interface ContractParticipant {
  id: number
  full_name: string
  username: string | null
  profile_picture_url: string | null
}


interface ContractGig {
  id: number
  title: string
  category: string
  deadline: string | null
  status: string
}


interface ContractBid {
  id: number
  proposed_price: number | string
  proposal: string
  status: string
  created_at: string
}


interface Contract {
  id: number
  gig_id: number
  bid_id: number
  client_id: number
  freelancer_id: number
  agreed_amount: number | string
  status: 'funded' | 'submitted' | 'approved' | 'ready_for_payout' | 'paid_out'
  deliverable_url: string | null
  submitted_at: string | null
  approved_at: string | null
  ready_for_payout_at: string | null
  paid_out_at: string | null
  created_at: string
  updated_at: string
  gig: ContractGig | null
  bid: ContractBid | null
  client: ContractParticipant | null
  freelancer: ContractParticipant | null
}


interface Payment {
  id: number
  bid_id: number
  contract_id: number | null
  amount: number | string
  provider: string
  status: 'pending' | 'paid' | 'expired'
  payment_reference?: string | null
  paid_at?: string | null
  created_at: string
  updated_at: string
}


const { api } = useApi()
const { isClient } = useAuth()


const contracts = ref<Contract[]>([])
const payments = ref<Payment[]>([])
const loading = ref(true)
const errorMessage = ref('')
const searchQuery = ref('')
const selectedStatus = ref('all')
const sortOrder = ref('newest')


async function fetchContracts() {
  loading.value = true
  errorMessage.value = ''


  try {
    const [contractData, paymentData] = await Promise.all([
      api<Contract[]>('/api/contracts/my-contracts'),
      api<Payment[]>('/api/payments/my-payments')
    ])


    contracts.value = contractData
    payments.value = paymentData
  } catch (error: unknown) {
    const apiError = error as {
      data?: { detail?: string }
      message?: string
    }


    errorMessage.value =
      apiError.data?.detail ||
      apiError.message ||
      'Unable to load your contracts. Please try again.'
  } finally {
    loading.value = false
  }
}


onMounted(fetchContracts)


const paymentMap = computed(() => {
  return new Map(
    payments.value
      .filter(payment => payment.contract_id !== null)
      .map(payment => [payment.contract_id, payment])
  )
})


function getPayment(contractId: number) {
  return paymentMap.value.get(contractId) ?? null
}


function getOtherParty(contract: Contract) {
  return isClient.value
    ? contract.freelancer
    : contract.client
}


function getOtherPartyLabel() {
  return isClient.value ? 'Freelancer' : 'Client'
}


function getInitials(name: string | null | undefined) {
  if (!name?.trim()) return '?'


  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map(part => part.charAt(0).toUpperCase())
    .join('')
}


function formatCurrency(amount: number | string) {
  return `₱${new Intl.NumberFormat('en-PH', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(Number(amount))}`
}


function formatDate(date: string | null) {
  if (!date) return '—'


  return new Date(date).toLocaleDateString('en-PH', {
    year: 'numeric',
    month: 'short',
    day: 'numeric'
  })
}


function formatStatus(status: string) {
  return status
    .replace(/_/g, ' ')
    .replace(/\b\w/g, character => character.toUpperCase())
}


function getStatusClass(status: string) {
  switch (status) {
    case 'funded':
      return 'status-blue'
    case 'submitted':
      return 'status-amber'
    case 'approved':
    case 'ready_for_payout':
      return 'status-purple'
    case 'paid_out':
      return 'status-green'
    default:
      return 'status-neutral'
  }
}


function getBidStatusClass(status: string) {
  switch (status) {
    case 'accepted':
      return 'status-green'
    case 'pending':
      return 'status-amber'
    case 'rejected':
      return 'status-red'
    default:
      return 'status-neutral'
  }
}


function getPaymentClass(status: string) {
  if (status === 'paid') return 'status-green'
  if (status === 'expired') return 'status-red'
  return 'status-amber'
}


const availableStatuses = computed(() => {
  return [...new Set(contracts.value.map(contract => contract.status))]
})


const filteredContracts = computed(() => {
  const query = searchQuery.value.trim().toLowerCase()


  const result = contracts.value.filter(contract => {
    const payment = getPayment(contract.id)
    const otherParty = getOtherParty(contract)


    const searchableText = [
      contract.id,
      contract.gig_id,
      contract.bid_id,
      contract.client_id,
      contract.freelancer_id,
      contract.gig?.title ?? '',
      contract.gig?.category ?? '',
      contract.gig?.status ?? '',
      contract.bid?.proposed_price ?? '',
      contract.bid?.proposal ?? '',
      contract.bid?.status ?? '',
      contract.client?.full_name ?? '',
      contract.client?.username ?? '',
      contract.freelancer?.full_name ?? '',
      contract.freelancer?.username ?? '',
      otherParty?.full_name ?? '',
      otherParty?.username ?? '',
      contract.status,
      contract.agreed_amount,
      contract.deliverable_url ?? '',
      payment?.id ?? '',
      payment?.status ?? '',
      payment?.provider ?? '',
      payment?.payment_reference ?? ''
    ].join(' ').toLowerCase()


    const matchesSearch =
      !query || searchableText.includes(query)


    const matchesStatus =
      selectedStatus.value === 'all' ||
      contract.status === selectedStatus.value


    return matchesSearch && matchesStatus
  })


  return result.sort((a, b) => {
    if (sortOrder.value === 'newest') {
      return new Date(b.created_at).getTime() -
        new Date(a.created_at).getTime()
    }


    if (sortOrder.value === 'oldest') {
      return new Date(a.created_at).getTime() -
        new Date(b.created_at).getTime()
    }


    if (sortOrder.value === 'highest') {
      return Number(b.agreed_amount) - Number(a.agreed_amount)
    }


    return Number(a.agreed_amount) - Number(b.agreed_amount)
  })
})


const contractSummary = computed(() => ({
  total: contracts.value.length,
  funded: contracts.value.filter(item => item.status === 'funded').length,
  submitted: contracts.value.filter(item => item.status === 'submitted').length,
  awaitingPayout: contracts.value.filter(item =>
    ['approved', 'ready_for_payout'].includes(item.status)
  ).length,
  paidOut: contracts.value.filter(item => item.status === 'paid_out').length
}))


const totalContractValue = computed(() => {
  return contracts.value.reduce(
    (total, contract) => total + Number(contract.agreed_amount),
    0
  )
})


function viewContract(contractId: number) {
  navigateTo(`/dashboard/contracts/${contractId}`)
}


function clearFilters() {
  searchQuery.value = ''
  selectedStatus.value = 'all'
  sortOrder.value = 'newest'
}
</script>


<template>
  <DashboardLayout title="Contracts">
    <div class="mx-auto max-w-6xl space-y-6">


      <!-- PAGE INTRODUCTION -->
      <section>
        <h1 class="dashboard-heading text-xl font-bold text-[#172B52]">
          Your Project Contracts
        </h1>
        <p class="mt-1 text-sm leading-6 text-slate-500">
          Review your agreements, deliverables, and contract progress.
        </p>
      </section>


      <!-- SUMMARY CARDS -->
      <section class="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">


        <div class="summary-card summary-blue">
          <div class="summary-content">
            <div class="summary-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
                stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                <rect x="3" y="7" width="18" height="14" rx="2" />
                <path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 12h18" />
              </svg>
            </div>
            <div>
              <p class="summary-value">{{ contractSummary.total }}</p>
              <p class="summary-label">Total Contracts</p>
            </div>
          </div>
        </div>


        <div class="summary-card summary-yellow">
          <div class="summary-content">
            <div class="summary-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
                stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                <circle cx="12" cy="12" r="9" />
                <path d="M12 7v5l3 2" />
              </svg>
            </div>
            <div>
              <p class="summary-value">{{ contractSummary.funded }}</p>
              <p class="summary-label">Funded / In Progress</p>
            </div>
          </div>
        </div>


        <div class="summary-card summary-purple">
          <div class="summary-content">
            <div class="summary-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
                stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                <path d="M8 3h8a2 2 0 0 1 2 2v16H6V5a2 2 0 0 1 2-2Z" />
                <path d="M9 8h6M9 12h6M9 16h4" />
              </svg>
            </div>
            <div>
              <p class="summary-value">{{ contractSummary.submitted }}</p>
              <p class="summary-label">Awaiting Client Review</p>
            </div>
          </div>
        </div>


        <div class="summary-card summary-green">
          <div class="summary-content">
            <div class="summary-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
                stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                <path d="M20 6 9 17l-5-5" />
                <circle cx="12" cy="12" r="9" />
              </svg>
            </div>
            <div>
              <p class="summary-value">{{ contractSummary.paidOut }}</p>
              <p class="summary-label">Paid Out</p>
            </div>
          </div>
        </div>


      </section>


      <!-- TOTAL CONTRACT VALUE -->
      <section class="contract-value-card">
        <div class="contract-value-decoration" aria-hidden="true">
          ₱
        </div>


        <div class="relative z-10">
          <p class="text-xs font-semibold text-blue-700">
            Total Agreed Contract Value
          </p>


          <p class="mt-3 text-2xl font-bold tracking-tight text-[#172B52] sm:text-3xl">
            {{ formatCurrency(totalContractValue) }}
          </p>


          <p class="mt-1 text-xs text-slate-500">
            Combined agreed amounts across your contracts
          </p>
        </div>
      </section>


      <!-- SEARCH AND FILTERS -->
      <section class="form-section">
        <div>
          <h2 class="section-heading">Find Contracts</h2>
          <p class="section-description">
            Search by gig title, category, participant name, bid details, or payment reference.
          </p>
        </div>


        <div class="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-[minmax(0,1fr)_190px_190px] sm:items-end">


          <!-- SEARCH INPUT -->
          <div class="min-w-0">
            <label class="filter-label" for="contract-search">
              Search Contracts
            </label>


            <div class="search-wrapper">
              <svg class="search-icon" viewBox="0 0 24 24" fill="none"
                stroke="currentColor" stroke-width="1.8" stroke-linecap="round">
                <circle cx="11" cy="11" r="7" />
                <path d="m16 16 4 4" />
              </svg>


              <input
                id="contract-search"
                v-model="searchQuery"
                type="search"
                placeholder="Search contracts..."
                class="contract-input search-input"
              />
            </div>
          </div>


          <!-- STATUS FILTER -->
          <div class="min-w-0">
            <label class="filter-label" for="contract-status">
              Contract Status
            </label>


            <div class="select-wrapper">
              <select
                id="contract-status"
                v-model="selectedStatus"
                class="contract-input select-input"
              >
                <option value="all">All Statuses</option>
                <option
                  v-for="status in availableStatuses"
                  :key="status"
                  :value="status"
                >
                  {{ formatStatus(status) }}
                </option>
              </select>


              <svg class="select-arrow" viewBox="0 0 24 24" fill="none"
                stroke="currentColor" stroke-width="2" stroke-linecap="round"
                stroke-linejoin="round" aria-hidden="true">
                <path d="m6 9 6 6 6-6" />
              </svg>
            </div>
          </div>


          <!-- SORT FILTER -->
          <div class="min-w-0">
            <label class="filter-label" for="contract-sort">
              Sort By
            </label>


            <div class="select-wrapper">
              <select
                id="contract-sort"
                v-model="sortOrder"
                class="contract-input select-input"
              >
                <option value="newest">Newest First</option>
                <option value="oldest">Oldest First</option>
                <option value="highest">Highest Amount</option>
                <option value="lowest">Lowest Amount</option>
              </select>


              <svg class="select-arrow" viewBox="0 0 24 24" fill="none"
                stroke="currentColor" stroke-width="2" stroke-linecap="round"
                stroke-linejoin="round" aria-hidden="true">
                <path d="m6 9 6 6 6-6" />
              </svg>
            </div>
          </div>


        </div>


        <div class="mt-4 flex justify-end border-t border-slate-100 pt-3">
          <button
            type="button"
            class="clear-button"
            @click="clearFilters"
          >
            Clear Filters
          </button>
        </div>
      </section>


      <!-- CONTRACT LISTINGS -->
      <section>
        <div class="mb-4 flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
          <div>
            <h2 class="section-heading text-base">Your Contracts</h2>
            <p class="section-description">
              Contract information retrieved from your account.
            </p>
          </div>


          <p v-if="!loading" class="text-xs text-slate-500">
            <span class="font-semibold text-slate-700">
              {{ filteredContracts.length }}
            </span>
            {{ filteredContracts.length === 1 ? 'contract found' : 'contracts found' }}
          </p>
        </div>


        <!-- LOADING -->
        <div v-if="loading" class="form-section py-14 text-center">
          <div class="loading-spinner mx-auto"></div>
          <p class="mt-4 text-sm font-medium text-slate-600">
            Loading your contracts...
          </p>
        </div>


        <!-- ERROR -->
        <div  
          v-else-if="errorMessage"
          class="form-section py-10 text-center"
        >
          <div class="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-red-50 text-red-600">
            <svg class="h-6 w-6" viewBox="0 0 24 24" fill="none"
              stroke="currentColor" stroke-width="1.8" stroke-linecap="round">
              <circle cx="12" cy="12" r="9" />
              <path d="M12 8v5m0 3h.01" />
            </svg>
          </div>


          <h3 class="mt-3 text-sm font-bold text-red-700">
            Unable to Load Contracts
          </h3>


          <p class="mt-2 text-xs text-red-600">
            {{ errorMessage }}
          </p>


          <button
            class="primary-button mt-4"
            type="button"
            @click="fetchContracts"
          >
            Try Again
          </button>
        </div>


        <!-- CONTRACT CARDS -->
        <div v-else-if="filteredContracts.length" class="space-y-4">
          <article
            v-for="contract in filteredContracts"
            :key="contract.id"
            class="contract-card"
          >
            <!-- NAVY CONTRACT HEADER -->
            <div class="contract-card-header">


              <!-- LEFT: CONTRACT INFORMATION -->
              <div class="contract-header-main">
                <div class="flex flex-wrap items-center gap-2">
                  <span class="contract-id">
                    Contract #{{ contract.id }}
                  </span>


                  <span
                    class="status-badge"
                    :class="getStatusClass(contract.status)"
                  >
                    {{ formatStatus(contract.status) }}
                  </span>
                </div>


                <div class="mt-3">
                  <h3 class="gig-title text-base font-bold text-white">
                    {{ contract.gig?.title || `Gig #${contract.gig_id}` }}
                  </h3>


                  <div class="mt-2 flex flex-wrap items-center gap-x-2 gap-y-2">
                    <span class="text-xs font-semibold text-blue-200">
                      {{ contract.gig?.category || 'Uncategorized' }}
                    </span>


                    <span class="text-blue-200/60">·</span>


                    <span class="text-xs text-slate-300">
                      Bid:
                      {{ formatCurrency(contract.bid?.proposed_price ?? contract.agreed_amount) }}
                    </span>


                    <span
                      v-if="contract.bid?.status"
                      class="status-badge"
                      :class="getBidStatusClass(contract.bid.status)"
                    >
                      {{ formatStatus(contract.bid.status) }}
                    </span>
                  </div>
                </div>
              </div>


              <!-- RIGHT: AGREED AMOUNT -->
              <div class="contract-amount-box">
                <p class="amount-label">
                  Agreed Amount
                </p>


                <p class="amount-value">
                  {{ formatCurrency(contract.agreed_amount) }}
                </p>
              </div>


            </div>


            <!-- WHITE CONTRACT CONTENT -->
            <div class="contract-card-body">


              <!-- CONTRACT DETAILS -->
              <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">


                <!-- OTHER PARTY -->
                <div class="detail-box">
                  <p class="detail-label">
                    {{ getOtherPartyLabel() }}
                  </p>


                  <div
                    v-if="getOtherParty(contract)"
                    class="mt-3 flex min-w-0 items-center gap-3"
                  >
                    <img
                      v-if="getOtherParty(contract)?.profile_picture_url"
                      :src="getOtherParty(contract)!.profile_picture_url!"
                      :alt="getOtherParty(contract)!.full_name"
                      class="h-10 w-10 shrink-0 rounded-full border border-blue-100 object-cover"
                    />


                    <div
                      v-else
                      class="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-blue-50 text-xs font-bold text-blue-700"
                    >
                      {{ getInitials(getOtherParty(contract)?.full_name) }}
                    </div>


                    <div class="min-w-0">
                      <p class="truncate text-sm font-bold text-[#172B52]">
                        {{ getOtherParty(contract)?.full_name }}
                      </p>


                      <p
                        v-if="getOtherParty(contract)?.username"
                        class="truncate text-xs text-slate-500"
                      >
                        @{{ getOtherParty(contract)?.username }}
                      </p>
                    </div>
                  </div>


                  <p v-else class="detail-value">
                    Participant information unavailable
                  </p>
                </div>


                <!-- PAYMENT STATUS -->
                <div class="detail-box">
                  <p class="detail-label">Payment Status</p>


                  <span
                    v-if="getPayment(contract.id)"
                    class="status-badge mt-3"
                    :class="getPaymentClass(getPayment(contract.id)!.status)"
                  >
                    {{ formatStatus(getPayment(contract.id)!.status) }}
                  </span>


                  <p v-else class="detail-value">
                    No linked payment record
                  </p>
                </div>


                <!-- DELIVERABLE -->
                <div class="detail-box">
                  <p class="detail-label">Deliverable</p>


                  <div class="mt-2 flex items-center gap-2">
                    <span
                      class="detail-indicator"
                      :class="contract.deliverable_url ? 'indicator-green' : 'indicator-neutral'"
                    ></span>


                    <p class="detail-value">
                      {{ contract.deliverable_url ? 'Submitted' : 'Not submitted' }}
                    </p>
                  </div>
                </div>


                <!-- LAST UPDATED -->
                <div class="detail-box">
                  <p class="detail-label">Last Updated</p>
                  <p class="detail-value mt-2">
                    {{ formatDate(contract.updated_at) }}
                  </p>
                </div>


              </div>
            </div>


            <!-- BOTTOM ROW: CREATED DATE AND VIEW DETAILS -->
            <div class="contract-card-footer">
              <p class="created-date">
                Created {{ formatDate(contract.created_at) }}
              </p>


              <button
                type="button"
                class="primary-button"
                @click="viewContract(contract.id)"
              >
                View Details
              </button>
            </div>
          </article>
        </div>


        <!-- EMPTY STATE -->
        <div v-else class="form-section px-6 py-12 text-center">
          <div class="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-blue-50 text-blue-600">
            <svg class="h-6 w-6" viewBox="0 0 24 24" fill="none"
              stroke="currentColor" stroke-width="1.7" stroke-linecap="round">
              <rect x="3" y="4" width="18" height="16" rx="2" />
              <path d="M8 9h8M8 13h5" />
            </svg>
          </div>


          <h3 class="mt-3 text-sm font-bold text-[#172B52]">
            No Contracts Found
          </h3>


          <p class="mx-auto mt-2 max-w-sm text-xs leading-relaxed text-slate-500">
            {{
              contracts.length === 0
                ? 'You do not have any contracts yet. A contract will appear here after a successful client payment is verified.'
                : 'No contracts match your current search or status filter.'
            }}
          </p>


          <button
            v-if="contracts.length"
            type="button"
            class="clear-button mt-4"
            @click="clearFilters"
          >
            Clear Filters
          </button>
        </div>
      </section>


    </div>
  </DashboardLayout>
</template>


<style scoped>
.dashboard-heading,
.section-heading,
.gig-title {
  font-family: 'Plus Jakarta Sans', sans-serif;
}


/* SUMMARY CARDS */
.summary-card {
  position: relative;
  min-height: 88px;
  overflow: hidden;
  border: 1px solid #e2e8f0;
  border-left-width: 4px;
  border-radius: 14px;
  padding: 16px 18px;
  isolation: isolate;
}


.summary-card::before,
.summary-card::after {
  position: absolute;
  z-index: -1;
  content: '';
  border-radius: 9999px;
  pointer-events: none;
}


.summary-card::before {
  width: 150px;
  height: 150px;
  right: -5px;
  top: 24px;
  opacity: 0.34;
}


.summary-card::after {
  width: 105px;
  height: 105px;
  right: 26px;
  top: 53px;
  opacity: 0.25;
}


/* SUMMARY CARD COLORS */
.summary-blue {
  border-left-color: #2563eb;
  background: linear-gradient(110deg, #ffffff 0%, #eff5ff 100%);
}


.summary-yellow {
  border-left-color: #d97706;
  background: linear-gradient(110deg, #ffffff 0%, #fff8e9 100%);
}


.summary-purple {
  border-left-color: #7c3aed;
  background: linear-gradient(110deg, #ffffff 0%, #f7f3ff 100%);
}


.summary-green {
  border-left-color: #059669;
  background: linear-gradient(110deg, #ffffff 0%, #edfbf5 100%);
}


/* DECORATIVE CIRCLES */
.summary-blue::before,
.summary-blue::after {
  border: 22px solid #dbeafe;
}


.summary-yellow::before,
.summary-yellow::after {
  border: 22px solid #fdecc8;
}


.summary-purple::before,
.summary-purple::after {
  border: 22px solid #e9ddff;
}


.summary-green::before,
.summary-green::after {
  border: 22px solid #d1fae5;
}


.summary-content {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  gap: 15px;
}


.summary-icon {
  display: flex;
  width: 48px;
  height: 48px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border-radius: 9999px;
}


.summary-icon svg {
  width: 23px;
  height: 23px;
}


.summary-blue .summary-icon {
  background: #e3edff;
  color: #2563eb;
}


.summary-yellow .summary-icon {
  background: #fff0d8;
  color: #d97706;
}


.summary-purple .summary-icon {
  background: #eee6ff;
  color: #7c3aed;
}


.summary-green .summary-icon {
  background: #dff5eb;
  color: #059669;
}


.summary-value {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 25px;
  font-weight: 700;
  line-height: 1.15;
  color: #172b52;
}


.summary-label {
  margin-top: 5px;
  font-family: 'Inter', sans-serif;
  font-size: 13px;
  font-weight: 500;
  color: #334155;
}


/* TOTAL CONTRACT VALUE */
.contract-value-card {
  position: relative;
  overflow: hidden;
  isolation: isolate;
  border: 1px solid #bfdbfe;
  border-radius: 14px;
  padding: 22px 24px;
  background: linear-gradient(110deg, #ffffff 0%, #eff5ff 65%, #e5efff 100%);
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.035);
}


.contract-value-decoration {
  position: absolute;
  z-index: -1;
  top: -38px;
  right: 28px;
  color: #2563eb;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 180px;
  font-weight: 700;
  line-height: 1;
  opacity: 0.075;
  pointer-events: none;
  transform: rotate(-12deg);
}


/* SECTIONS */
.form-section {
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  background: #ffffff;
  padding: 24px;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.035);
}


.section-heading {
  color: #172b52;
  font-size: 16px;
  font-weight: 700;
}


.section-description {
  margin-top: 5px;
  color: #64748b;
  font-size: 12px;
}


/* SEARCH AND FILTERS */
.contract-input {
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
  transition: border-color 0.2s, box-shadow 0.2s;
}


.contract-input::placeholder {
  color: #94a3b8;
}


.contract-input:focus {
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.12);
}


.search-wrapper {
  position: relative;
  width: 100%;
  min-width: 0;
}


.search-icon {
  position: absolute;
  top: 50%;
  left: 13px;
  width: 18px;
  height: 18px;
  color: #94a3b8;
  transform: translateY(-50%);
  pointer-events: none;
}


.search-input {
  padding-left: 40px;
}


.filter-label {
  display: block;
  margin-bottom: 7px;
  color: #334155;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  font-weight: 600;
}


.select-wrapper {
  position: relative;
  width: 100%;
  min-width: 0;
}


.select-input {
  appearance: none;
  cursor: pointer;
  padding-right: 42px;
}


.select-arrow {
  position: absolute;
  top: 50%;
  right: 16px;
  width: 17px;
  height: 17px;
  color: #64748b;
  transform: translateY(-50%);
  pointer-events: none;
}


.clear-button {
  color: #2563eb;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  font-weight: 600;
  transition: color 0.2s;
}


.clear-button:hover {
  color: #1d4ed8;
}


/* CONTRACT CARDS */
.contract-card {
  overflow: hidden;
  border: 1px solid #bfdbfe;
  border-radius: 14px;
  background: #ffffff;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.035);
  transition: border-color 0.2s, box-shadow 0.2s;
}


.contract-card:hover {
  border-color: #60a5fa;
  box-shadow: 0 3px 10px rgba(37, 99, 235, 0.08);
}


/* NAVY CONTRACT HEADER */
.contract-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 20px 22px;
  background: #172b52;
}


.contract-header-main {
  flex: 1;
  min-width: 0;
}


.contract-id {
  display: inline-flex;
  align-items: center;
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 7px;
  background: rgba(255, 255, 255, 0.1);
  padding: 6px 10px;
  color: #ffffff;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 12px;
  font-weight: 700;
}


/* AGREED AMOUNT CONTAINER */
.contract-amount-box {
  display: flex;
  min-width: 170px;
  flex-shrink: 0;
  flex-direction: column;
  justify-content: center;
  gap: 7px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.12);
  padding: 14px 18px;
}


.amount-label {
  color: #cbd5e1;
  font-family: 'Inter', sans-serif;
  font-size: 11px;
  font-weight: 500;
}


.amount-value {
  color: #ffffff;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 20px;
  font-weight: 700;
  line-height: 1.3;
  overflow-wrap: anywhere;
}


/* WHITE BODY */
.contract-card-body {
  padding: 20px 22px;
  background: #ffffff;
}


/* CONTRACT DETAILS */
.detail-box {
  min-width: 0;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  background: #ffffff;
  padding: 14px 15px;
  transition: border-color 0.2s, background-color 0.2s;
}


.detail-box:hover {
  border-color: #bfdbfe;
  background: #fcfdff;
}


.detail-label {
  color: #64748b;
  font-family: 'Inter', sans-serif;
  font-size: 11px;
  font-weight: 500;
}


.detail-value {
  margin-top: 6px;
  overflow-wrap: anywhere;
  color: #172b52;
  font-family: 'Inter', sans-serif;
  font-size: 13px;
  font-weight: 600;
}


.detail-indicator {
  display: inline-block;
  width: 7px;
  height: 7px;
  flex-shrink: 0;
  border-radius: 9999px;
}


.indicator-green {
  background: #059669;
}


.indicator-neutral {
  background: #94a3b8;
}


/* BOTTOM FOOTER */
.contract-card-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  border-top: 1px solid #e2e8f0;
  background: #f8fafc;
  padding: 14px 22px;
}


.created-date {
  color: #64748b;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  font-weight: 500;
}


/* STATUS BADGES */
.status-badge {
  display: inline-flex;
  width: fit-content;
  align-items: center;
  border: none;
  border-radius: 9999px;
  padding: 6px 11px;
  font-family: 'Inter', sans-serif;
  font-size: 11px;
  font-weight: 700;
  line-height: 1.4;
  white-space: nowrap;
}


.status-blue {
  background: #eff6ff;
  color: #2563eb;
}


.status-amber {
  background: #fffbeb;
  color: #a16207;
}


.status-purple {
  background: #f5f3ff;
  color: #6d28d9;
}


.status-green {
  background: #ecfdf5;
  color: #059669;
}


.status-red {
  background: #fef2f2;
  color: #b91c1c;
}


.status-neutral {
  background: #f1f5f9;
  color: #475569;
}


/* PRIMARY BUTTON - UNCHANGED */
.primary-button {
  display: inline-flex;
  min-height: 36px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border: 1px solid #2563eb;
  border-radius: 8px;
  background: #2563eb;
  padding: 9px 15px;
  color: #ffffff;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 12px;
  font-weight: 600;
  transition: background-color 0.2s, border-color 0.2s;
}


.primary-button:hover {
  border-color: #1d4ed8;
  background: #1d4ed8;
}


/* LOADING */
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


/* RESPONSIVE */
@media (max-width: 640px) {
  .form-section {
    padding: 19px;
  }


  .contract-value-decoration {
    top: -15px;
    right: 10px;
    font-size: 130px;
  }


  .contract-card-header,
  .contract-card-body {
    padding: 17px;
  }


  .contract-card-header {
    flex-direction: column;
    align-items: stretch;
    gap: 18px;
  }


  .contract-amount-box {
    width: fit-content;
    min-width: 170px;
    max-width: 100%;
  }


  .contract-card-footer {
    padding: 13px 17px;
  }


  .created-date {
    font-size: 11px;
  }


  .primary-button {
    padding: 8px 11px;
    font-size: 11px;
  }
}


@media (max-width: 380px) {
  .contract-card-footer {
    align-items: flex-start;
    flex-direction: column;
  }


  .contract-card-footer .primary-button {
    width: 100%;
  }
}
</style>