<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import DashboardLayout from '~/components/layout/DashboardLayout.vue'


definePageMeta({
  middleware: ['auth'],
  roles: ['client']
})


type PaymentStatus = 'pending' | 'paid' | 'expired'
type StatusFilter = PaymentStatus | 'all'
type SortOrder = 'newest' | 'oldest'


interface Payment {
  id: number
  bid_id: number
  contract_id: number | null
  gig_title: string | null
  freelancer_name: string | null
  client_id: number
  amount: number | string
  provider: string
  checkout_session_id: string | null
  checkout_url: string | null
  payment_reference: string | null
  provider_payment_id: string | null
  status: PaymentStatus
  paid_at: string | null
  created_at: string
  updated_at: string
}


interface ClientGig {
  id: number
  title: string
  status: string
}


interface Bid {
  id: number
  gig_id: number
  freelancer_id: number
  proposed_price: number | string
  status: string
}


interface SelectedBid extends Bid {
  gig_title: string
}


const { api } = useApi()


const payments = ref<Payment[]>([])
const selectedBids = ref<SelectedBid[]>([])
const isLoading = ref(true)
const isStartingBidId = ref<number | null>(null)
const reconcilingPaymentId = ref<number | null>(null)
const reconcileMessage = ref('')
const checkoutError = ref('')
const errorMessage = ref('')
const searchQuery = ref('')
const selectedStatus = ref<StatusFilter>('all')
const sortOrder = ref<SortOrder>('newest')
const selectedPayment = ref<Payment | null>(null)


function getErrorMessage(error: unknown): string {
  const apiError = error as {
    data?: { detail?: string }
    message?: string
  }


  return (
    apiError?.data?.detail ||
    apiError?.message ||
    'Unable to load your payment records. Please try again.'
  )
}


async function fetchPayments(showLoading = true) {
  if (showLoading) {
    isLoading.value = true
  }
  errorMessage.value = ''
  checkoutError.value = ''


  try {
    const [paymentData, gigs] = await Promise.all([
      api<Payment[]>('/api/payments/my-payments'),
      api<ClientGig[]>('/api/gigs/my-gigs')
    ])


    payments.value = paymentData


    const approvedGigs = gigs.filter(gig => gig.status === 'approved')
    const bidGroups = await Promise.all(
      approvedGigs.map(async gig => {
        const bids = await api<Bid[]>(`/api/bids/gig/${gig.id}`)
        return bids
          .filter(bid => bid.status === 'selected')
          .map(bid => ({ ...bid, gig_title: gig.title }))
      })
    )


    selectedBids.value = bidGroups.flat()
  } catch (error) {
    errorMessage.value = getErrorMessage(error)
  } finally {
      if (showLoading) {
        isLoading.value = false
      }
    }
  }


async function reconcilePayment(payment: Payment) {
  if (payment.status !== 'pending' || reconcilingPaymentId.value !== null) {
    return
  }

  reconcilingPaymentId.value = payment.id
  reconcileMessage.value = ''
  errorMessage.value = ''

  try {
    const result = await api<{
      payment_id: number
      payment_status: PaymentStatus
      contract_id: number | null
      message: string
    }>(`/api/payments/${payment.id}/reconcile`, {
      method: 'POST'
    })

    await fetchPayments(false)

    const updatedPayment = payments.value.find(
      item => item.id === payment.id
    )

    if (updatedPayment) {
      selectedPayment.value = selectedPayment.value?.id === payment.id
        ? updatedPayment
        : selectedPayment.value
    }

    reconcileMessage.value = result.message
  } catch (error) {
    reconcileMessage.value = getErrorMessage(error)
  } finally {
    reconcilingPaymentId.value = null
  }
}


async function fundSelectedBid(bid: SelectedBid) {
  isStartingBidId.value = bid.id
  checkoutError.value = ''


  try {
    const payment = await api<Payment>('/api/payments/', {
      method: 'POST',
      body: { bid_id: bid.id }
    })


    const existingIndex = payments.value.findIndex(item => item.id === payment.id)
    if (existingIndex >= 0) {
      payments.value[existingIndex] = payment
    } else {
      payments.value.unshift(payment)
    }


    if (!payment.checkout_url) {
      throw new Error('The payment session was created, but Xendit did not return a checkout link. Please refresh and try again.')
    }


    window.location.assign(payment.checkout_url)
  } catch (error) {
    checkoutError.value = getErrorMessage(error)
  } finally {
    isStartingBidId.value = null
  }
}

let paymentRefreshInterval: ReturnType<typeof setInterval> | null = null

onMounted(() => {
  void fetchPayments()

  paymentRefreshInterval = setInterval(() => {
    const hasPendingPayments = payments.value.some(
      payment => payment.status === 'pending'
    )

    if (hasPendingPayments) {
      void fetchPayments(false)
    }
  }, 10000)
})

onUnmounted(() => {
  if (paymentRefreshInterval) {
    clearInterval(paymentRefreshInterval)
    paymentRefreshInterval = null
  }
})


function amountValue(payment: Payment): number {
  return Number(payment.amount) || 0
}


const totalPaid = computed(() =>
  payments.value
    .filter(payment => payment.status === 'paid')
    .reduce((total, payment) => total + amountValue(payment), 0)
)


const pendingAmount = computed(() =>
  payments.value
    .filter(payment => payment.status === 'pending')
    .reduce((total, payment) => total + amountValue(payment), 0)
)


const paidCount = computed(() =>
  payments.value.filter(payment => payment.status === 'paid').length
)


const pendingCount = computed(() =>
  payments.value.filter(payment => payment.status === 'pending').length
)


const expiredCount = computed(() =>
  payments.value.filter(payment => payment.status === 'expired').length
)


const filteredPayments = computed(() => {
  const search = searchQuery.value.trim().toLowerCase()


  const result = payments.value.filter(payment => {
    const matchesSearch =
      !search ||
      String(payment.id).includes(search) ||
      String(payment.bid_id).includes(search) ||
      String(payment.contract_id ?? '').includes(search) ||
      (payment.payment_reference ?? '').toLowerCase().includes(search) ||
      (payment.provider_payment_id ?? '').toLowerCase().includes(search) ||
      payment.provider.toLowerCase().includes(search)


    const matchesStatus =
      selectedStatus.value === 'all' ||
      payment.status === selectedStatus.value


    return matchesSearch && matchesStatus
  })


  return [...result].sort((a, b) => {
    const dateA = new Date(a.created_at).getTime()
    const dateB = new Date(b.created_at).getTime()


    return sortOrder.value === 'newest'
      ? dateB - dateA
      : dateA - dateB
  })
})


function formatCurrency(amount: number | string) {
  return new Intl.NumberFormat('en-PH', {
    style: 'currency',
    currency: 'PHP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(Number(amount) || 0)
}


function formatDate(date: string | null) {
  if (!date) return 'Not available'


  const parsed = new Date(date)


  if (Number.isNaN(parsed.getTime())) return 'Not available'


  return new Intl.DateTimeFormat('en-PH', {
    timeZone: 'Asia/Manila',
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit'
  }).format(parsed)
}


function getStatusLabel(status: PaymentStatus) {
  const labels: Record<PaymentStatus, string> = {
    pending: 'Pending',
    paid: 'Paid',
    expired: 'Expired'
  }


  return labels[status]
}


function getStatusClass(status: PaymentStatus) {
  const classes: Record<PaymentStatus, string> = {
    pending: 'status-pending',
    paid: 'status-paid',
    expired: 'status-expired'
  }


  return classes[status]
}


function viewPayment(payment: Payment) {
  selectedPayment.value = payment
}


function closePaymentDetails() {
  selectedPayment.value = null
}


function clearFilters() {
  searchQuery.value = ''
  selectedStatus.value = 'all'
  sortOrder.value = 'newest'
}
</script>


<template>
  <DashboardLayout title="Payments">
    <div class="mx-auto max-w-6xl space-y-6">


      <!-- PAGE INTRODUCTION -->
      <section>
        <div>
          <h2 class="dashboard-heading text-xl font-bold text-[#172B52]">
            Payment Management
          </h2>
          <p class="mt-1 text-sm text-slate-500">
            Review your payment transactions and monitor their processing status.
          </p>
        </div>
      </section>


      <!-- SELECTED BIDS READY FOR CLIENT PAYMENT -->
      <section class="form-section space-y-4">
        <div class="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
          <div>
            <h3 class="section-title text-base font-bold text-[#172B52]">
              Selected Bids Awaiting Payment
            </h3>
            <p class="mt-1 text-xs text-slate-500">
              Fund the selected freelancer's bid to start the contract.
            </p>
          </div>
          <span class="text-xs font-semibold text-slate-500">
            {{ selectedBids.length }} {{ selectedBids.length === 1 ? 'selected bid' : 'selected bids' }}
          </span>
        </div>


        <p
          v-if="checkoutError"
          class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
        >
          {{ checkoutError }}
        </p>


        <div v-if="selectedBids.length" class="space-y-3">
          <article
            v-for="bid in selectedBids"
            :key="bid.id"
            class="flex flex-col gap-4 rounded-xl border border-blue-100 bg-blue-50/40 p-4 sm:flex-row sm:items-center sm:justify-between"
          >
            <div class="min-w-0">
              <p class="text-sm font-bold text-[#172B52]">{{ bid.gig_title }}</p>
              <p class="mt-1 text-xs text-slate-500">
                Bid #{{ bid.id }} · Freelancer ID {{ bid.freelancer_id }}
              </p>
              <p class="mt-2 text-base font-bold text-[#172B52]">
                {{ formatCurrency(bid.proposed_price) }}
              </p>
            </div>
            <button
              type="button"
              :disabled="isStartingBidId === bid.id"
              class="action-button action-checkout disabled:cursor-not-allowed disabled:opacity-60"
              @click="fundSelectedBid(bid)"
            >
              {{ isStartingBidId === bid.id ? 'Preparing Checkout...' : 'Proceed to Checkout' }}
            </button>
          </article>
        </div>


        <p v-else class="rounded-xl border border-dashed border-slate-200 px-4 py-8 text-center text-sm text-slate-500">
          No selected bids are currently awaiting payment.
        </p>
      </section>


      <!-- SUMMARY CARDS -->
      <section class="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">


        <div class="summary-card summary-blue">
          <div class="summary-content">
            <div class="summary-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
                stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <rect x="3" y="5" width="18" height="14" rx="2" />
                <path d="M3 9h18" />
                <path d="M16 14h.01" />
              </svg>
            </div>
            <div class="summary-details">
              <p class="summary-value">{{ formatCurrency(totalPaid) }}</p>
              <p class="summary-label">Total Paid</p>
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
            <div class="summary-details">
              <p class="summary-value">{{ formatCurrency(pendingAmount) }}</p>
              <p class="summary-label">Pending Amount</p>
            </div>
          </div>
        </div>


        <div class="summary-card summary-green">
          <div class="summary-content">
            <div class="summary-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
                stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                <circle cx="12" cy="12" r="9" />
                <path d="m8 12 3 3 5-6" />
              </svg>
            </div>
            <div class="summary-details">
              <p class="summary-value">{{ paidCount }}</p>
              <p class="summary-label">Paid Transactions</p>
            </div>
          </div>
        </div>


        <div class="summary-card summary-red">
          <div class="summary-content">
            <div class="summary-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
                stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                <circle cx="12" cy="12" r="9" />
                <path d="m9 9 6 6m0-6-6 6" />
              </svg>
            </div>
            <div class="summary-details">
              <p class="summary-value">{{ expiredCount }}</p>
              <p class="summary-label">Expired Transactions</p>
            </div>
          </div>
        </div>


      </section>


      <!-- PAYMENT OVERVIEW -->
      <section class="form-section">
        <div>
          <h3 class="section-title text-base font-bold text-[#172B52]">
            Payment Overview
          </h3>
          <p class="mt-1 text-xs text-slate-500">
            A summary of your recorded Xendit transactions.
          </p>
        </div>


        <div class="mt-5 grid gap-4 md:grid-cols-2">
          <div class="rounded-xl border border-blue-100 bg-blue-50/60 p-5">
            <p class="text-xs font-semibold text-slate-600">Successfully Paid</p>
            <p class="mt-3 text-2xl font-bold text-[#172B52]">
              {{ formatCurrency(totalPaid) }}
            </p>
            <p class="mt-2 text-xs leading-relaxed text-slate-500">
              Total amount of payments confirmed as paid by the backend.
            </p>
          </div>


          <div class="rounded-xl border border-amber-100 bg-amber-50/50 p-5">
            <p class="text-xs font-semibold text-slate-600">Awaiting Payment</p>
            <p class="mt-3 text-2xl font-bold text-[#172B52]">
              {{ formatCurrency(pendingAmount) }}
            </p>
            <p class="mt-2 text-xs leading-relaxed text-slate-500">
              Total amount of payment records that are still pending.
            </p>
          </div>
        </div>


        <div class="mt-5 flex items-start gap-3 rounded-lg border border-slate-200 bg-slate-50 p-4">
          <svg viewBox="0 0 24 24" class="mt-0.5 h-5 w-5 shrink-0 text-blue-600"
            fill="none" stroke="currentColor" stroke-width="1.8"
            stroke-linecap="round" stroke-linejoin="round">
            <circle cx="12" cy="12" r="9" />
            <path d="M12 11v5M12 8h.01" />
          </svg>
          <p class="text-xs leading-relaxed text-slate-600">
            <span class="font-semibold text-[#172B52]">Payment processing:</span>
            Payments are initiated through Xendit checkout. A payment is marked as paid
            after the backend receives and verifies the payment confirmation.
            Freelancer payouts are managed separately through the platform's payout process.
          </p>
        </div>
      </section>


      <!-- TRANSACTION HISTORY -->
      <section class="form-section">
        <div>
          <h3 class="section-title text-base font-bold text-[#172B52]">
            Transaction History
          </h3>
          <p class="mt-1 text-xs text-slate-500">
            View your payment records and their associated bid and contract references.
          </p>
        </div>


        <!-- SEARCH AND FILTERS -->
        <div class="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-[1fr_190px_170px]">
          <div class="search-wrapper">
            <svg class="search-icon" viewBox="0 0 24 24" fill="none"
              stroke="currentColor" stroke-width="1.8"
              stroke-linecap="round" stroke-linejoin="round">
              <circle cx="11" cy="11" r="7" />
              <path d="m16 16 4 4" />
            </svg>
            <input
              v-model="searchQuery"
              type="text"
              aria-label="Search payment transactions"
              placeholder="Search payment, bid, or reference..."
              class="filter-input search-input"
            />
          </div>


          <div class="select-wrapper">
            <select v-model="selectedStatus" class="filter-input" aria-label="Filter by status">
              <option value="all">All Statuses</option>
              <option value="pending">Pending</option>
              <option value="paid">Paid</option>
              <option value="expired">Expired</option>
            </select>


            <svg class="select-arrow" viewBox="0 0 24 24" fill="none"
              stroke="currentColor" stroke-width="2" stroke-linecap="round"
              stroke-linejoin="round" aria-hidden="true">
              <path d="m6 9 6 6 6-6" />
            </svg>
          </div>


          <div class="select-wrapper">
            <select v-model="sortOrder" class="filter-input" aria-label="Sort transactions">
              <option value="newest">Newest First</option>
              <option value="oldest">Oldest First</option>
            </select>


            <svg class="select-arrow" viewBox="0 0 24 24" fill="none"
              stroke="currentColor" stroke-width="2" stroke-linecap="round"
              stroke-linejoin="round" aria-hidden="true">
              <path d="m6 9 6 6 6-6" />
            </svg>
          </div>
        </div>


        <div class="mt-3 flex justify-end">
          <button
            type="button"
            @click="clearFilters"
            class="text-xs font-semibold text-blue-600 transition hover:text-blue-800"
          >
            Clear Filters
          </button>
        </div>


        <div class="mt-5 flex items-center justify-between border-b border-slate-100 pb-3">
          <h4 class="text-sm font-bold text-[#172B52]">Payment Records</h4>
          <p class="text-xs text-slate-500">
            <span class="font-semibold text-slate-700">{{ filteredPayments.length }}</span>
            {{ filteredPayments.length === 1 ? 'transaction' : 'transactions' }}
          </p>
        </div>


        <p
          v-if="reconcileMessage"
          class="mt-4 rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-800"
          role="status"
        >
          {{ reconcileMessage }}
        </p>


        <!-- LOADING -->
        <div v-if="isLoading" class="flex flex-col items-center py-12 text-center">
          <div class="loading-spinner"></div>
          <p class="mt-3 text-sm text-slate-500">Loading payment records...</p>
        </div>


        <!-- ERROR -->
        <div v-else-if="errorMessage" class="mt-5 rounded-xl border border-red-200 bg-red-50 p-5">
          <p class="text-sm font-semibold text-red-700">Unable to load payments</p>
          <p class="mt-1 text-xs text-red-600">{{ errorMessage }}</p>
          <button
            type="button"
            @click="fetchPayments"
            class="mt-3 rounded-lg bg-red-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-red-700"
          >
            Try Again
          </button>
        </div>


        <!-- TRANSACTION LIST -->
        <div v-else-if="filteredPayments.length > 0" class="mt-4 space-y-3">
          <article
            v-for="payment in filteredPayments"
            :key="payment.id"
            class="transaction-item rounded-xl border border-slate-200 bg-white p-4 transition duration-200 sm:p-5"
          >
            <div class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div class="min-w-0 flex-1">
                <div class="flex flex-wrap items-center gap-2">
                  <h4 class="text-sm font-bold text-[#172B52]">
                    Payment #{{ payment.id }}
                  </h4>
                  <span class="status-badge" :class="getStatusClass(payment.status)">
                    {{ getStatusLabel(payment.status) }}
                  </span>
                </div>


                <div class="mt-2 space-y-1 text-xs text-slate-500">
                  <p>
                    Gig:
                    <span class="font-medium text-slate-700">
                      {{ payment.gig_title || 'Gig details unavailable' }}
                    </span>
                  </p>


                  <p>
                    Freelancer:
                    <span class="font-medium text-slate-700">
                      {{ payment.freelancer_name || 'Name unavailable' }}
                    </span>
                  </p>


                  <p>
                    Bid #{{ payment.bid_id }}
                    <span v-if="payment.contract_id !== null">
                      · Contract #{{ payment.contract_id }}
                    </span>
                  </p>
                </div>


                <div class="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-400">
                  <span>{{ formatDate(payment.created_at) }}</span>
                  <span>{{ payment.provider.toUpperCase() }}</span>
                  <span v-if="payment.payment_reference">
                    {{ payment.payment_reference }}
                  </span>
                </div>
              </div>


              <div class="flex items-center justify-between gap-4 border-t border-slate-100 pt-3 sm:w-48 sm:shrink-0 sm:flex-col sm:items-end sm:border-0 sm:pt-0">
                <div class="sm:text-right">
                  <p class="text-xs text-slate-400">Payment Amount</p>
                  <p class="mt-1 text-base font-bold text-[#172B52]">
                    {{ formatCurrency(payment.amount) }}
                  </p>
                </div>


                <div class="flex flex-wrap justify-end gap-2">
                  <button
                    v-if="payment.status === 'pending'"
                    type="button"
                    :disabled="reconcilingPaymentId !== null"
                    @click="reconcilePayment(payment)"
                    class="action-button action-view disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    {{ reconcilingPaymentId === payment.id ? 'Checking...' : 'Check Status' }}
                  </button>
                  <a
                    v-if="payment.status === 'pending' && payment.checkout_url"
                    :href="payment.checkout_url"
                    target="_blank"
                    rel="noopener noreferrer"
                    class="action-button action-checkout"
                  >
                    Continue Checkout
                  </a>
                  <button
                    type="button"
                    @click="viewPayment(payment)"
                    class="action-button action-view"
                  >
                    View Details
                  </button>
                </div>
              </div>
            </div>
          </article>
        </div>


        <!-- EMPTY STATE -->
        <div v-else class="mt-5 flex flex-col items-center justify-center px-5 py-12 text-center">
          <div class="flex h-12 w-12 items-center justify-center rounded-xl bg-blue-50 text-blue-600">
            <svg viewBox="0 0 24 24" class="h-6 w-6" fill="none"
              stroke="currentColor" stroke-width="1.7"
              stroke-linecap="round" stroke-linejoin="round">
              <rect x="2" y="5" width="20" height="14" rx="2" />
              <path d="M2 10h20M6 15h4" />
            </svg>
          </div>


          <h4 class="mt-3 text-sm font-bold text-[#172B52]">
            {{ payments.length === 0 ? 'No payment records yet' : 'No transactions found' }}
          </h4>
          <p class="mt-1 max-w-sm text-xs leading-relaxed text-slate-500">
            {{
              payments.length === 0
                ? 'Your payment transactions will appear here after you initiate checkout for a selected bid.'
                : 'There are no payment records matching your search or selected filters.'
            }}
          </p>
          <button
            v-if="searchQuery || selectedStatus !== 'all' || sortOrder !== 'newest'"
            type="button"
            @click="clearFilters"
            class="mt-4 text-xs font-semibold text-blue-600 transition hover:text-blue-800"
          >
            Clear Filters
          </button>
        </div>
      </section>


      <!-- PAYMENT DETAILS MODAL -->
      <Teleport to="body">
        <div
          v-if="selectedPayment"
          class="modal-overlay"
          @click.self="closePaymentDetails"
          @keydown.esc.window="closePaymentDetails"
        >
          <div
            class="payment-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="payment-modal-title"
          >
            <div class="flex items-start justify-between gap-4 border-b border-slate-100 pb-4">
              <div>
                <h3 id="payment-modal-title" class="text-base font-bold text-[#172B52]">
                  Payment Details
                </h3>
                <p class="mt-1 text-xs text-slate-500">
                  Payment #{{ selectedPayment.id }}
                </p>
              </div>


              <button
                type="button"
                @click="closePaymentDetails"
                aria-label="Close payment details"
                class="rounded-lg p-2 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
              >
                <svg viewBox="0 0 24 24" class="h-5 w-5" fill="none"
                  stroke="currentColor" stroke-width="2" stroke-linecap="round">
                  <path d="m18 6-12 12M6 6l12 12" />
                </svg>
              </button>
            </div>


            <div class="mt-5 rounded-xl bg-slate-50 p-4 text-center">
              <p class="text-xs font-medium text-slate-500">Payment Amount</p>
              <p class="mt-2 text-2xl font-bold text-[#172B52]">
                {{ formatCurrency(selectedPayment.amount) }}
              </p>
              <span class="status-badge mt-3" :class="getStatusClass(selectedPayment.status)">
                {{ getStatusLabel(selectedPayment.status) }}
              </span>
            </div>


            <div class="mt-5 space-y-4">
              <div class="detail-row">
                <span>Payment ID</span>
                <strong>{{ selectedPayment.id }}</strong>
              </div>
              <div class="detail-row">
                <span>Gig Title</span>
                <strong>{{ selectedPayment.gig_title || 'Not available' }}</strong>
              </div>


              <div class="detail-row">
                <span>Freelancer</span>
                <strong>{{ selectedPayment.freelancer_name || 'Not available' }}</strong>
              </div>


              <div class="detail-row">
                <span>Bid ID</span>
                <strong>{{ selectedPayment.bid_id }}</strong>
              </div>
              <div class="detail-row">
                <span>Contract ID</span>
                <strong>{{ selectedPayment.contract_id ?? 'Not assigned' }}</strong>
              </div>
              <div class="detail-row">
                <span>Payment Provider</span>
                <strong>{{ selectedPayment.provider.toUpperCase() }}</strong>
              </div>
              <div class="detail-row">
                <span>Payment Reference</span>
                <strong>{{ selectedPayment.payment_reference ?? 'Not available' }}</strong>
              </div>
              <div class="detail-row">
                <span>Provider Payment ID</span>
                <strong>{{ selectedPayment.provider_payment_id ?? 'Not available' }}</strong>
              </div>
              <div class="detail-row">
                <span>Checkout Session</span>
                <strong>{{ selectedPayment.checkout_session_id ?? 'Not available' }}</strong>
              </div>
              <div class="detail-row">
                <span>Created At</span>
                <strong>{{ formatDate(selectedPayment.created_at) }}</strong>
              </div>
              <div class="detail-row">
                <span>Paid At</span>
                <strong>{{ formatDate(selectedPayment.paid_at) }}</strong>
              </div>
            </div>


            <div class="mt-6 border-t border-slate-100 pt-4">
              <button
                v-if="selectedPayment.status === 'pending'"
                type="button"
                :disabled="reconcilingPaymentId !== null"
                @click="reconcilePayment(selectedPayment)"
                class="mb-3 block w-full rounded-lg border border-blue-200 bg-blue-50 px-4 py-2.5 text-center text-sm font-semibold text-blue-700 transition hover:bg-blue-100 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {{ reconcilingPaymentId === selectedPayment.id ? 'Checking Status...' : 'Check Payment Status' }}
              </button>
              <a
                v-if="selectedPayment.status === 'pending' && selectedPayment.checkout_url"
                :href="selectedPayment.checkout_url"
                target="_blank"
                rel="noopener noreferrer"
                class="mb-3 block w-full rounded-lg bg-blue-600 px-4 py-2.5 text-center text-sm font-semibold text-white transition hover:bg-blue-700"
              >
                Continue Xendit Checkout
              </a>
              <button
                type="button"
                @click="closePaymentDetails"
                class="w-full rounded-lg border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-600 transition hover:bg-slate-50"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      </Teleport>


    </div>
  </DashboardLayout>
</template>


<style scoped>
.dashboard-heading,
.section-title {
  font-family: 'Plus Jakarta Sans', sans-serif;
}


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


.summary-blue {
  border-left-color: #2563eb;
  background: linear-gradient(110deg, #ffffff 0%, #eff5ff 100%);
}


.summary-yellow {
  border-left-color: #d97706;
  background: linear-gradient(110deg, #ffffff 0%, #fff8e9 100%);
}


.summary-green {
  border-left-color: #059669;
  background: linear-gradient(110deg, #ffffff 0%, #edfbf5 100%);
}


.summary-red {
  border-left-color: #dc2626;
  background: linear-gradient(110deg, #ffffff 0%, #fef2f2 100%);
}


.summary-blue::before,
.summary-blue::after {
  border: 22px solid #dbeafe;
}


.summary-yellow::before,
.summary-yellow::after {
  border: 22px solid #fdecc8;
}


.summary-green::before,
.summary-green::after {
  border: 22px solid #d1fae5;
}


.summary-red::before,
.summary-red::after {
  border: 22px solid #fee2e2;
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


.summary-green .summary-icon {
  background: #dff5eb;
  color: #059669;
}


.summary-red .summary-icon {
  background: #fee2e2;
  color: #dc2626;
}


.summary-details {
  min-width: 0;
}


.summary-value {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 21px;
  font-weight: 700;
  line-height: 1.2;
  letter-spacing: -0.5px;
  color: #172b52;
}


.summary-label {
  margin-top: 5px;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  font-weight: 500;
  color: #334155;
}


.form-section {
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  background: #ffffff;
  padding: 24px;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.035);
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
  transition: border-color 0.2s, box-shadow 0.2s;
}


.filter-input::placeholder {
  color: #94a3b8;
}


.filter-input:focus {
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


.select-wrapper {
  position: relative;
  width: 100%;
  min-width: 0;
}


select.filter-input {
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


.transaction-item {
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.035);
}


.transaction-item:hover {
  border-color: #cbd5e1;
  box-shadow: 0 3px 10px rgba(15, 23, 42, 0.05);
}


.status-badge {
  display: inline-flex;
  align-items: center;
  border: 1px solid transparent;
  border-radius: 6px;
  padding: 4px 9px;
  font-family: 'Inter', sans-serif;
  font-size: 11px;
  font-weight: 600;
  line-height: 1.4;
  white-space: nowrap;
}


.status-pending {
  border-color: #fde68a;
  background: #fffbeb;
  color: #b45309;
}


.status-paid {
  border-color: #bbf7d0;
  background: #f0fdf4;
  color: #15803d;
}


.status-expired {
  border-color: #fecaca;
  background: #fef2f2;
  color: #b91c1c;
}


.action-button {
  display: inline-flex;
  min-height: 34px;
  align-items: center;
  justify-content: center;
  border: 1px solid;
  border-radius: 8px;
  padding: 7px 12px;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 12px;
  font-weight: 600;
  transition: background-color 0.2s, color 0.2s;
}


.action-view {
  border-color: #bfdbfe;
  background: #eff6ff;
  color: #2563eb;
}


.action-view:hover {
  background: #dbeafe;
}


.action-checkout {
  border-color: #2563eb;
  background: #2563eb;
  color: #ffffff;
}


.action-checkout:hover {
  background: #1d4ed8;
}


.loading-spinner {
  width: 30px;
  height: 30px;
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


.modal-overlay {
  position: fixed;
  inset: 0;
  z-index: 100;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow-y: auto;
  background: rgba(15, 23, 42, 0.48);
  padding: 20px;
}


.payment-modal {
  width: 100%;
  max-width: 480px;
  max-height: calc(100vh - 40px);
  overflow-y: auto;
  border: 1px solid #e2e8f0;
  border-radius: 16px;
  background: #ffffff;
  padding: 24px;
  box-shadow: 0 20px 50px rgba(15, 23, 42, 0.18);
}


.detail-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  font-size: 12px;
}


.detail-row span {
  flex-shrink: 0;
  color: #64748b;
}


.detail-row strong {
  max-width: 65%;
  overflow-wrap: anywhere;
  text-align: right;
  color: #172b52;
  font-weight: 600;
}


@media (max-width: 640px) {
  .form-section {
    padding: 19px;
  }


  .payment-modal {
    padding: 19px;
  }
}
</style>