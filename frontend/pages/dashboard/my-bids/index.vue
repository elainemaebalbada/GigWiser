<script setup lang="ts">
import DashboardLayout from '~/components/layout/DashboardLayout.vue'


definePageMeta({
  middleware: 'auth',
  roles: ['freelancer']
})


type BidStatus =
  | 'pending'
  | 'selected'
  | 'accepted'
  | 'rejected'
  | 'withdrawn'
  | 'payment_failed'


interface Bid {
  id: number
  gig_id: number
  freelancer_id: number
  proposed_price: number | string
  proposal: string
  status: BidStatus
  created_at: string
  updated_at: string
}


interface MyBid extends Bid {
  gig: Gig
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
  status: string
  created_at: string
  updated_at: string
}


interface BidWithGig {
  bid: Bid
  gig: Gig | null
}


const { api } = useApi()


const bids = ref<MyBid[]>([])


const loading = ref(true)
const errorMessage = ref('')
const actionError = ref('')
const successMessage = ref('')
const processingBidId = ref<number | null>(null)


const searchQuery = ref('')
const selectedStatus = ref('all')
const sortOrder = ref('newest')


const showEditModal = ref(false)
const editingBid = ref<Bid | null>(null)
const editPrice = ref('')
const editProposal = ref('')
const savingEdit = ref(false)


const statusOptions = [
  { label: 'All Statuses', value: 'all' },
  { label: 'Pending', value: 'pending' },
  { label: 'Selected', value: 'selected' },
  { label: 'Accepted', value: 'accepted' },
  { label: 'Rejected', value: 'rejected' },
  { label: 'Withdrawn', value: 'withdrawn' },
  { label: 'Payment Failed', value: 'payment_failed' }
]


const bidsWithGigs = computed<BidWithGig[]>(() =>
  bids.value.map(bid => ({
    bid,
    gig: bid.gig
  }))
)


const summary = computed(() => ({
  total: bids.value.length,
  pending: bids.value.filter(bid => bid.status === 'pending').length,
  selected: bids.value.filter(bid => bid.status === 'selected').length,
  rejected: bids.value.filter(bid => bid.status === 'rejected').length,
  withdrawn: bids.value.filter(bid => bid.status === 'withdrawn').length
}))


const filteredBids = computed(() => {
  let result = [...bidsWithGigs.value]


  const query = searchQuery.value.trim().toLowerCase()


  if (query) {
    result = result.filter(({ bid, gig }) => {
      const searchableText = [
        gig?.title ?? '',
        gig?.category ?? '',
        gig?.description ?? '',
        bid.proposal,
        bid.status
      ].join(' ').toLowerCase()


      return searchableText.includes(query)
    })
  }


  if (selectedStatus.value !== 'all') {
    result = result.filter(
      ({ bid }) => bid.status === selectedStatus.value
    )
  }


  if (sortOrder.value === 'newest') {
    result.sort(
      (a, b) =>
        new Date(b.bid.created_at).getTime() -
        new Date(a.bid.created_at).getTime()
    )
  } else if (sortOrder.value === 'oldest') {
    result.sort(
      (a, b) =>
        new Date(a.bid.created_at).getTime() -
        new Date(b.bid.created_at).getTime()
    )
  } else if (sortOrder.value === 'highest-price') {
    result.sort(
      (a, b) =>
        Number(b.bid.proposed_price) -
        Number(a.bid.proposed_price)
    )
  } else if (sortOrder.value === 'lowest-price') {
    result.sort(
      (a, b) =>
        Number(a.bid.proposed_price) -
        Number(b.bid.proposed_price)
    )
  }


  return result
})


function formatCurrency(amount: number | string) {
  return new Intl.NumberFormat('en-PH', {
    style: 'currency',
    currency: 'PHP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(Number(amount) || 0)
}


function formatDate(date: string) {
  if (!date) return '—'


  const parsedDate = new Date(date)


  if (Number.isNaN(parsedDate.getTime())) return '—'


  return parsedDate.toLocaleDateString('en-PH', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    timeZone: 'Asia/Manila'
  })
}


function getStatusLabel(status: BidStatus) {
  const labels: Record<BidStatus, string> = {
    pending: 'Pending',
    selected: 'Selected',
    accepted: 'Accepted',
    rejected: 'Rejected',
    withdrawn: 'Withdrawn',
    payment_failed: 'Payment Failed'
  }


  return labels[status] ?? status
}


function getStatusClass(status: BidStatus) {
  const classes: Record<BidStatus, string> = {
    pending: 'status-pending',
    selected: 'status-selected',
    accepted: 'status-accepted',
    rejected: 'status-rejected',
    withdrawn: 'status-withdrawn',
    payment_failed: 'status-failed'
  }


  return classes[status] ?? 'status-withdrawn'
}


function clearFilters() {
  searchQuery.value = ''
  selectedStatus.value = 'all'
  sortOrder.value = 'newest'
}


async function loadPage() {
  loading.value = true
  errorMessage.value = ''
  actionError.value = ''
  successMessage.value = ''


  try {
    bids.value = await api<MyBid[]>('/api/bids/my-bids')
  } catch (error: any) {
    errorMessage.value =
      error?.data?.detail ||
      error?.message ||
      'Unable to load your bids. Please try again.'
  } finally {
    loading.value = false
  }
}


function openEditModal(bid: Bid) {
  if (bid.status !== 'pending') return


  editingBid.value = bid
  editPrice.value = String(bid.proposed_price)
  editProposal.value = bid.proposal
  actionError.value = ''
  showEditModal.value = true
}


function closeEditModal() {
  if (savingEdit.value) return


  showEditModal.value = false
  editingBid.value = null
  editPrice.value = ''
  editProposal.value = ''
}


async function saveBidChanges() {
  if (!editingBid.value || savingEdit.value) return


  const price = Number(editPrice.value)
  const proposal = editProposal.value.trim()


  if (!Number.isFinite(price) || price <= 0) {
    actionError.value = 'Please enter a valid proposed price.'
    return
  }


  if (!/^\d+(\.\d{1,2})?$/.test(editPrice.value.trim())) {
    actionError.value = 'The proposed price can have up to two decimal places.'
    return
  }


  if (proposal.length < 20 || proposal.length > 5000) {
    actionError.value = 'Your proposal must be between 20 and 5,000 characters.'
    return
  }


  const gig = bids.value.find(bid => bid.id === editingBid.value?.id)?.gig


  if (!gig) {
    actionError.value =
      'The associated gig is no longer available for editing.'
    return
  }


  if (
    price < Number(gig.min_budget) ||
    price > Number(gig.max_budget)
  ) {
    actionError.value =
      `Your proposed price must be between ${formatCurrency(gig.min_budget)} and ${formatCurrency(gig.max_budget)}.`
    return
  }


  savingEdit.value = true
  actionError.value = ''
  successMessage.value = ''


  try {
    const updatedBid = await api<Bid>(
      `/api/bids/${editingBid.value.id}`,
      {
        method: 'PATCH',
        body: {
          proposed_price: price,
          proposal
        }
      }
    )


    bids.value = bids.value.map(bid =>
      bid.id === updatedBid.id ? { ...bid, ...updatedBid } : bid
    )


    closeEditModal()
    successMessage.value = 'Your bid has been updated successfully.'
  } catch (error: any) {
    actionError.value =
      error?.data?.detail ||
      error?.message ||
      'Unable to update your bid. Please try again.'
  } finally {
    savingEdit.value = false
  }
}


async function withdrawBid(bid: Bid) {
  if (bid.status !== 'pending' || processingBidId.value !== null) {
    return
  }


  const gig = bids.value.find(item => item.id === bid.id)?.gig
  const gigTitle = gig?.title ?? `Gig #${bid.gig_id}`


  if (!window.confirm(
    `Are you sure you want to withdraw your bid for "${gigTitle}"? This action cannot be undone.`
  )) {
    return
  }


  processingBidId.value = bid.id
  actionError.value = ''
  successMessage.value = ''


  try {
    const updatedBid = await api<Bid>(
      `/api/bids/${bid.id}/withdraw`,
      { method: 'PATCH' }
    )


    bids.value = bids.value.map(item =>
      item.id === updatedBid.id ? { ...item, ...updatedBid } : item
    )


    successMessage.value = 'Your bid has been withdrawn.'
  } catch (error: any) {
    actionError.value =
      error?.data?.detail ||
      error?.message ||
      'Unable to withdraw your bid. Please try again.'
  } finally {
    processingBidId.value = null
  }
}


function browseGigs() {
  navigateTo('/dashboard/gigs/browse')
}


onMounted(loadPage)
</script>


<template>
  <DashboardLayout title="My Bids">
    <div class="bids-page mx-auto max-w-6xl space-y-6">


      <!-- PAGE HEADING: OUTSIDE ANY CONTAINER -->
      <section class="flex flex-col gap-3">
        <div>
          <h2 class="page-heading text-xl font-bold text-[#172B52]">
            Track Your Bids &amp; Proposals
          </h2>
          <p class="mt-1 text-sm text-slate-500">
            Keep track of the gigs you've applied for and manage your submitted proposals.
          </p>
        </div>
      </section>


      <!-- SUMMARY CARDS -->
      <section class="summary-grid">


        <article class="summary-card summary-blue">
          <div class="summary-content">
            <div class="summary-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
                stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                <rect x="4" y="3" width="16" height="18" rx="2" />
                <path d="M8 8h8M8 12h8M8 16h5" />
              </svg>
            </div>
            <div>
              <p class="summary-value">{{ summary.total }}</p>
              <p class="summary-label">Total Bids</p>
            </div>
          </div>
        </article>


        <article class="summary-card summary-yellow">
          <div class="summary-content">
            <div class="summary-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
                stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                <circle cx="12" cy="12" r="9" />
                <path d="M12 7v5l3 2" />
              </svg>
            </div>
            <div>
              <p class="summary-value">{{ summary.pending }}</p>
              <p class="summary-label">Pending</p>
            </div>
          </div>
        </article>


        <article class="summary-card summary-purple">
          <div class="summary-content">
            <div class="summary-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
                stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                <circle cx="12" cy="12" r="9" />
                <path d="m8 12 2.5 2.5L16 9" />
              </svg>
            </div>
            <div>
              <p class="summary-value">{{ summary.selected }}</p>
              <p class="summary-label">Selected</p>
            </div>
          </div>
        </article>


        <article class="summary-card summary-red">
          <div class="summary-content">
            <div class="summary-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
                stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                <circle cx="12" cy="12" r="9" />
                <path d="m9 9 6 6m0-6-6 6" />
              </svg>
            </div>
            <div>
              <p class="summary-value">{{ summary.rejected }}</p>
              <p class="summary-label">Rejected</p>
            </div>
          </div>
        </article>


        <article class="summary-card summary-gray">
          <div class="summary-content">
            <div class="summary-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
                stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                <path d="M9 14 4 9l5-5" />
                <path d="M4 9h10a6 6 0 0 1 0 12h-2" />
              </svg>
            </div>
            <div>
              <p class="summary-value">{{ summary.withdrawn }}</p>
              <p class="summary-label">Withdrawn</p>
            </div>
          </div>
        </article>


      </section>


      <!-- NOTIFICATIONS -->
      <div v-if="successMessage" class="message-box message-success" role="status">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
          stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="m5 12 4 4L19 6" />
        </svg>
        <p>{{ successMessage }}</p>
      </div>


      <div v-if="actionError" class="message-box message-error" role="alert">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
          stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="12" cy="12" r="9" />
          <path d="M12 8v5m0 3h.01" />
        </svg>
        <p>{{ actionError }}</p>
      </div>


      <!-- SEARCH AND FILTERS -->
      <section class="form-section">
        <div>
          <h2 class="section-heading">Find Your Bids</h2>
          <p class="section-description">
            Search your submitted proposals or filter them by bid status.
          </p>
        </div>


        <div class="filter-grid mt-4">


          <div class="min-w-0">
            <label for="bid-search" class="filter-label">
              Search Bids
            </label>


            <div class="search-wrapper">
              <svg class="search-icon" viewBox="0 0 24 24" fill="none"
                stroke="currentColor" stroke-width="1.8" stroke-linecap="round">
                <circle cx="11" cy="11" r="7" />
                <path d="m16 16 4 4" />
              </svg>


              <input
                id="bid-search"
                v-model="searchQuery"
                type="search"
                placeholder="Search gig title, category, or proposal..."
                class="filter-input search-input"
              />
            </div>
          </div>


          <div class="min-w-0">
            <label for="bid-status" class="filter-label">
              Bid Status
            </label>


            <div class="select-wrapper">
              <select
                id="bid-status"
                v-model="selectedStatus"
                class="filter-input"
              >
                <option
                  v-for="option in statusOptions"
                  :key="option.value"
                  :value="option.value"
                >
                  {{ option.label }}
                </option>
              </select>


              <svg class="select-arrow" viewBox="0 0 24 24" fill="none"
                stroke="currentColor" stroke-width="2" stroke-linecap="round"
                stroke-linejoin="round" aria-hidden="true">
                <path d="m6 9 6 6 6-6" />
              </svg>
            </div>
          </div>


          <div class="min-w-0">
            <label for="bid-sort" class="filter-label">
              Sort By
            </label>


            <div class="select-wrapper">
              <select
                id="bid-sort"
                v-model="sortOrder"
                class="filter-input"
              >
                <option value="newest">Newest First</option>
                <option value="oldest">Oldest First</option>
                <option value="highest-price">Highest Price</option>
                <option value="lowest-price">Lowest Price</option>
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
          <button type="button" class="clear-button" @click="clearFilters">
            Clear Filters
          </button>
        </div>
      </section>


      <!-- SUBMITTED PROPOSALS HEADING: OUTSIDE THE CARDS -->
      <section>
        <div class="mb-4 flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
          <div>
            <h2 class="section-heading text-base">
              Your Submitted Proposals
            </h2>
            <p class="section-description">
              Review the details and status of each bid you have submitted.
            </p>
          </div>


          <p v-if="!loading" class="text-xs text-slate-500">
            <span class="font-semibold text-slate-700">
              {{ filteredBids.length }}
            </span>
            {{ filteredBids.length === 1 ? 'proposal found' : 'proposals found' }}
          </p>
        </div>


        <!-- LOADING -->
        <div v-if="loading" class="state-card">
          <div class="loading-spinner mx-auto"></div>
          <p class="mt-4 text-sm font-medium text-slate-600">
            Loading your bids...
          </p>
        </div>


        <!-- ERROR -->
        <div v-else-if="errorMessage" class="state-card">
          <div class="state-icon state-icon-error">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
              stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
              <circle cx="12" cy="12" r="9" />
              <path d="M12 8v5m0 3h.01" />
            </svg>
          </div>


          <h3 class="mt-3 text-sm font-bold text-red-700">
            Unable to Load Your Bids
          </h3>
          <p class="mt-2 text-xs text-red-600">
            {{ errorMessage }}
          </p>
          <button type="button" class="primary-button mt-4" @click="loadPage">
            Try Again
          </button>
        </div>


        <!-- EACH PROPOSAL HAS ITS OWN CARD -->
        <div v-else-if="filteredBids.length" class="bid-list">


          <article
            v-for="item in filteredBids"
            :key="item.bid.id"
            class="bid-card"
          >


            <!-- NAVY HEADER -->
            <div class="bid-card-header">


              <div class="bid-header-main">
                <div class="bid-title-row">
                  <h3 class="gig-title">
                    {{ item.gig?.title || `Gig #${item.bid.gig_id}` }}
                  </h3>


                  <span
                    class="status-tag"
                    :class="getStatusClass(item.bid.status)"
                  >
                    {{ getStatusLabel(item.bid.status) }}
                  </span>
                </div>


                <p class="gig-description">
                  {{ item.gig?.description || 'No gig description available.' }}
                </p>


                <p class="submitted-date">
                  Submitted {{ formatDate(item.bid.created_at) }}
                </p>
              </div>


              <!-- WHITE PRICE BOX -->
              <div class="proposed-price-box">
                <p class="proposed-price-label">
                  Your Proposed Price
                </p>
                <p class="proposed-price-value">
                  {{ formatCurrency(item.bid.proposed_price) }}
                </p>
              </div>


            </div>


            <!-- WHITE CARD BODY -->
            <div class="bid-card-body">


              <div class="bid-meta-grid">
                <div v-if="item.gig?.category" class="bid-meta-item">
                  <p class="detail-label">Category</p>
                  <p class="detail-value">{{ item.gig.category }}</p>
                </div>


                <div v-if="item.gig" class="bid-meta-item">
                  <p class="detail-label">Gig Budget</p>
                  <p class="detail-value">
                    {{ formatCurrency(item.gig.min_budget) }}
                    –
                    {{ formatCurrency(item.gig.max_budget) }}
                  </p>
                </div>


                <div v-if="item.gig?.deadline" class="bid-meta-item">
                  <p class="detail-label">Gig Deadline</p>
                  <p class="detail-value">
                    {{ formatDate(item.gig.deadline) }}
                  </p>
                </div>


                <div class="bid-meta-item">
                  <p class="detail-label">Last Updated</p>
                  <p class="detail-value">
                    {{ formatDate(item.bid.updated_at) }}
                  </p>
                </div>
              </div>


              <!-- ACTUAL FREELANCER MESSAGE -->
              <div class="proposal-content">
                <p class="detail-label">Your Proposal</p>
                <p class="proposal-message">
                  {{ item.bid.proposal }}
                </p>
              </div>


            </div>


            <!-- INDIVIDUAL CARD FOOTER WITH BLUE BUTTONS -->
            <div class="bid-card-footer">
              <p class="bid-reference">
                Bid Reference #{{ item.bid.id }}
              </p>


              <div class="bid-actions">


                <button
                  v-if="item.bid.status === 'pending'"
                  type="button"
                  class="primary-button"
                  @click="openEditModal(item.bid)"
                >
                  <svg viewBox="0 0 24 24" fill="none"
                    stroke="currentColor" stroke-width="1.8"
                    stroke-linecap="round" stroke-linejoin="round">
                    <path d="m16 4 4 4L9 19l-5 1 1-5L16 4Z" />
                    <path d="m14 6 4 4" />
                  </svg>
                  Edit Bid
                </button>


                <button
                  v-if="item.bid.status === 'pending'"
                  type="button"
                  class="primary-button"
                  :disabled="processingBidId === item.bid.id"
                  @click="withdrawBid(item.bid)"
                >
                  <span
                    v-if="processingBidId === item.bid.id"
                    class="button-spinner"
                  ></span>


                  <svg
                    v-else
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="1.8"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                  >
                    <path d="M9 14 4 9l5-5" />
                    <path d="M4 9h10a6 6 0 0 1 0 12h-2" />
                  </svg>


                  {{ processingBidId === item.bid.id ? 'Withdrawing...' : 'Withdraw Bid' }}
                </button>


                <span
                  v-if="item.bid.status !== 'pending'"
                  class="status-note"
                >
                  {{ item.bid.status === 'selected'
                    ? 'Your bid has been selected.'
                    : item.bid.status === 'accepted'
                      ? 'Your proposal has been accepted.'
                      : item.bid.status === 'rejected'
                        ? 'This bid was not selected.'
                        : item.bid.status === 'withdrawn'
                          ? 'You withdrew this bid.'
                          : 'The payment for this bid was unsuccessful.' }}
                </span>


              </div>
            </div>


          </article>


        </div>


        <!-- EMPTY STATE -->
        <div v-else class="state-card">
          <div class="state-icon state-icon-blue">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
              stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
              <rect x="4" y="3" width="16" height="18" rx="2" />
              <path d="M8 8h8M8 12h8M8 16h5" />
            </svg>
          </div>


          <h3 class="mt-4 text-base font-bold text-[#172B52]">
            {{ bids.length ? 'No Matching Proposals' : 'No Bids Submitted Yet' }}
          </h3>


          <p class="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-500">
            {{ bids.length
              ? 'No bids match your current search or status filter. Try adjusting your filters.'
              : 'You have not submitted any bids yet. Browse available gigs and submit a proposal to get started.' }}
          </p>


          <div class="mt-5 flex flex-wrap justify-center gap-3">
            <button
              v-if="bids.length"
              type="button"
              class="secondary-button"
              @click="clearFilters"
            >
              Clear Filters
            </button>


            <button type="button" class="primary-button" @click="browseGigs">
              Browse Available Gigs
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
                stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M5 12h14m-6-6 6 6-6 6" />
              </svg>
            </button>
          </div>
        </div>
      </section>


      <!-- BROWSE MORE GIGS -->
      <div
        v-if="!loading && !errorMessage && bids.length"
        class="browse-more-row"
      >
        <button type="button" class="primary-button" @click="browseGigs">
          Browse More Gigs
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
            stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M5 12h14m-6-6 6 6-6 6" />
          </svg>
        </button>
      </div>


    </div>


    <!-- EDIT BID MODAL -->
    <div
      v-if="showEditModal"
      class="modal-overlay"
      @click.self="closeEditModal"
    >
      <div
        class="edit-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="edit-bid-title"
      >
        <div class="modal-header">
          <div>
            <p class="modal-eyebrow">Manage Your Proposal</p>
            <h2 id="edit-bid-title" class="modal-title">Edit Bid</h2>
            <p class="modal-description">
              Update your proposed price and proposal message.
            </p>
          </div>


          <button
            type="button"
            class="modal-close"
            aria-label="Close modal"
            :disabled="savingEdit"
            @click="closeEditModal"
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
              stroke-width="2" stroke-linecap="round">
              <path d="m18 6-12 12M6 6l12 12" />
            </svg>
          </button>
        </div>


        <div class="modal-body">


          <div v-if="actionError" class="message-box message-error">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
              stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <circle cx="12" cy="12" r="9" />
              <path d="M12 8v5m0 3h.01" />
            </svg>
            <p>{{ actionError }}</p>
          </div>


          <div>
            <label for="edit-price" class="modal-label">
              Proposed Price (₱)
            </label>
            <input
              id="edit-price"
              v-model="editPrice"
              type="number"
              min="0.01"
              step="0.01"
              placeholder="Enter your proposed price"
              class="modal-input"
            />
            <p class="modal-hint">
              Your price must stay within the gig's budget.
            </p>
          </div>


          <div>
            <label for="edit-proposal" class="modal-label">
              Your Proposal
            </label>
            <textarea
              id="edit-proposal"
              v-model="editProposal"
              rows="7"
              maxlength="5000"
              placeholder="Describe how you will complete the project..."
              class="modal-input modal-textarea"
            ></textarea>


            <div class="mt-2 flex justify-between gap-3">
              <p class="modal-hint">
                Minimum 20 characters; maximum 5,000 characters.
              </p>
              <p class="modal-counter">
                {{ editProposal.length }}/5000
              </p>
            </div>
          </div>


        </div>


        <div class="modal-footer">
          <button
            type="button"
            class="secondary-button"
            :disabled="savingEdit"
            @click="closeEditModal"
          >
            Cancel
          </button>


          <button
            type="button"
            class="primary-button"
            :disabled="savingEdit"
            @click="saveBidChanges"
          >
            <span v-if="savingEdit" class="button-spinner"></span>
            {{ savingEdit ? 'Saving Changes...' : 'Save Changes' }}
          </button>
        </div>
      </div>
    </div>


  </DashboardLayout>
</template>


<style scoped>
/* TYPOGRAPHY */
.bids-page {
  font-family: 'Inter', sans-serif;
}


.page-heading,
.section-heading,
.gig-title,
.summary-value,
.proposed-price-value,
.modal-title {
  font-family: 'Plus Jakarta Sans', sans-serif;
}


/* SUMMARY CARDS */
.summary-grid {
  display: grid;
  grid-template-columns: repeat(1, minmax(0, 1fr));
  gap: 16px;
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


.summary-purple {
  border-left-color: #7c3aed;
  background: linear-gradient(110deg, #ffffff 0%, #f7f3ff 100%);
}


.summary-green {
  border-left-color: #059669;
  background: linear-gradient(110deg, #ffffff 0%, #edfbf5 100%);
}


.summary-red {
  border-left-color: #dc2626;
  background: linear-gradient(110deg, #ffffff 0%, #fff1f2 100%);
}


.summary-gray {
  border-left-color: #64748b;
  background: linear-gradient(110deg, #ffffff 0%, #f1f5f9 100%);
}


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


.summary-red::before,
.summary-red::after {
  border: 22px solid #ffe0e3;
}


.summary-gray::before,
.summary-gray::after {
  border: 22px solid #dbe3ed;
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


.summary-red .summary-icon {
  background: #ffe4e6;
  color: #dc2626;
}


.summary-gray .summary-icon {
  background: #e2e8f0;
  color: #64748b;
}


.summary-value {
  color: #172b52;
  font-size: 25px;
  font-weight: 700;
  line-height: 1.15;
}


.summary-label {
  margin-top: 5px;
  color: #334155;
  font-family: 'Inter', sans-serif;
  font-size: 13px;
  font-weight: 500;
}


/* SECTION */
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


/* FILTERS */
.filter-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 190px 170px;
  align-items: end;
  gap: 12px;
}


.filter-label {
  display: block;
  margin-bottom: 7px;
  color: #334155;
  font-size: 12px;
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
  transition: border-color 0.2s, box-shadow 0.2s;
}


.filter-input::placeholder {
  color: #94a3b8;
}


.filter-input:focus {
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}


.search-wrapper {
  position: relative;
  width: 100%;
  min-width: 0;
}


.search-input {
  padding-left: 40px;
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


.clear-button {
  color: #2563eb;
  font-size: 12px;
  font-weight: 600;
  transition: color 0.2s;
}


.clear-button:hover {
  color: #1d4ed8;
}


/* MESSAGES */
.message-box {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  border: 1px solid;
  border-radius: 10px;
  padding: 12px 14px;
  font-size: 12px;
  line-height: 1.6;
}


.message-box svg {
  width: 17px;
  height: 17px;
  flex-shrink: 0;
  margin-top: 1px;
}


.message-success {
  border-color: #bbf7d0;
  background: #f0fdf4;
  color: #166534;
}


.message-error {
  border-color: #fecaca;
  background: #fef2f2;
  color: #b91c1c;
}


/* INDIVIDUAL PROPOSAL CARDS */
.bid-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}


.bid-card {
  overflow: hidden;
  border: 1px solid #bfdbfe;
  border-radius: 14px;
  background: #ffffff;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.035);
  transition: border-color 0.2s, box-shadow 0.2s;
}


.bid-card:hover {
  border-color: #60a5fa;
  box-shadow: 0 3px 10px rgba(37, 99, 235, 0.08);
}


/* NAVY HEADER */
.bid-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 20px 22px;
  background: #172b52;
}


.bid-header-main {
  flex: 1;
  min-width: 0;
}


.bid-title-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}


.gig-title {
  min-width: 0;
  color: #ffffff;
  font-size: 18px;
  font-weight: 700;
  line-height: 1.4;
  overflow-wrap: anywhere;
}


.gig-description {
  margin-top: 10px;
  color: #e2e8f0;
  font-size: 13px;
  line-height: 1.7;
  overflow-wrap: anywhere;
  white-space: pre-line;
}


.submitted-date {
  margin-top: 12px;
  color: #bfdbfe;
  font-size: 11px;
  font-weight: 500;
}


/* STATUS BADGES */
.status-tag {
  display: inline-flex;
  width: fit-content;
  align-items: center;
  border: 1px solid transparent;
  border-radius: 9999px;
  padding: 5px 10px;
  font-size: 10px;
  font-weight: 700;
  line-height: 1.4;
  white-space: nowrap;
}


.status-pending {
  border-color: #fde68a;
  background: #fffbeb;
  color: #a16207;
}


.status-selected {
  border-color: #ddd6fe;
  background: #f5f3ff;
  color: #7c3aed;
}


.status-accepted {
  border-color: #bbf7d0;
  background: #ecfdf5;
  color: #15803d;
}


.status-rejected {
  border-color: #fecaca;
  background: #fef2f2;
  color: #b91c1c;
}


.status-withdrawn {
  border-color: #cbd5e1;
  background: #f1f5f9;
  color: #475569;
}


.status-failed {
  border-color: #fed7aa;
  background: #fff7ed;
  color: #c2410c;
}


/* WHITE PROPOSED PRICE BOX */
.proposed-price-box {
  display: flex;
  min-width: 190px;
  max-width: 230px;
  flex-shrink: 0;
  flex-direction: column;
  justify-content: center;
  gap: 7px;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  background: #ffffff;
  padding: 15px 18px;
}


.proposed-price-label {
  color: #64748b;
  font-size: 11px;
  font-weight: 600;
}


.proposed-price-value {
  color: #172b52;
  font-size: 21px;
  font-weight: 800;
  line-height: 1.3;
  overflow-wrap: anywhere;
}


/* WHITE CARD BODY */
.bid-card-body {
  padding: 20px 22px;
  background: #ffffff;
}


.bid-meta-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}


.bid-meta-item {
  min-width: 0;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  background: #ffffff;
  padding: 13px 14px;
}


.detail-label {
  color: #64748b;
  font-size: 11px;
  font-weight: 500;
}


.detail-value {
  margin-top: 6px;
  overflow-wrap: anywhere;
  color: #172b52;
  font-size: 13px;
  font-weight: 600;
}


/* YOUR PROPOSAL */
.proposal-content {
  margin-top: 16px;
  border: 1px solid #dbeafe;
  border-radius: 10px;
  background: #f8fbff;
  padding: 16px;
}


.proposal-message {
  margin-top: 9px;
  color: #334155;
  font-size: 13px;
  line-height: 1.75;
  overflow-wrap: anywhere;
  white-space: pre-line;
}


/* INDIVIDUAL CARD FOOTER */
.bid-card-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  border-top: 1px solid #e2e8f0;
  background: #f8fafc;
  padding: 14px 22px;
}


.bid-reference {
  color: #64748b;
  font-size: 11px;
  font-weight: 500;
}


.bid-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 9px;
}


.status-note {
  color: #64748b;
  font-size: 11px;
  font-weight: 500;
}


/* BUTTONS */
.primary-button,
.secondary-button {
  display: inline-flex;
  min-height: 36px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border-radius: 8px;
  padding: 9px 15px;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 12px;
  font-weight: 600;
  transition: background-color 0.2s, border-color 0.2s, color 0.2s;
}


.primary-button {
  border: 1px solid #2563eb;
  background: #2563eb;
  color: #ffffff;
}


.primary-button:hover:not(:disabled) {
  border-color: #1d4ed8;
  background: #1d4ed8;
}


.primary-button:disabled,
.secondary-button:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}


.primary-button svg,
.secondary-button svg {
  width: 15px;
  height: 15px;
  flex-shrink: 0;
}


.secondary-button {
  border: 1px solid #cbd5e1;
  background: #ffffff;
  color: #334155;
}


.secondary-button:hover:not(:disabled) {
  border-color: #94a3b8;
  background: #f8fafc;
}


/* LOADING AND EMPTY STATES */
.state-card {
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  background: #ffffff;
  padding: 55px 20px;
  text-align: center;
}


.state-icon {
  display: flex;
  width: 54px;
  height: 54px;
  align-items: center;
  justify-content: center;
  margin: 0 auto;
  border-radius: 14px;
}


.state-icon svg {
  width: 27px;
  height: 27px;
}


.state-icon-blue {
  background: #eff6ff;
  color: #2563eb;
}


.state-icon-error {
  background: #fef2f2;
  color: #dc2626;
}


.loading-spinner {
  width: 32px;
  height: 32px;
  border: 3px solid #dbeafe;
  border-top-color: #2563eb;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}


.button-spinner {
  display: inline-block;
  width: 13px;
  height: 13px;
  flex-shrink: 0;
  border: 2px solid currentColor;
  border-right-color: transparent;
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}


@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}


/* BROWSE MORE */
.browse-more-row {
  display: flex;
  justify-content: flex-end;
}


/* EDIT MODAL */
.modal-overlay {
  position: fixed;
  z-index: 100;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow-y: auto;
  background: rgba(15, 23, 42, 0.58);
  padding: 20px;
}


.edit-modal {
  width: 100%;
  max-width: 560px;
  max-height: calc(100vh - 40px);
  overflow-y: auto;
  border: 1px solid #e2e8f0;
  border-radius: 16px;
  background: #ffffff;
  box-shadow: 0 20px 50px rgba(15, 23, 42, 0.2);
}


.modal-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  border-bottom: 1px solid #e2e8f0;
  padding: 21px 23px;
}


.modal-eyebrow {
  color: #2563eb;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}


.modal-title {
  margin-top: 5px;
  color: #172b52;
  font-size: 19px;
  font-weight: 800;
}


.modal-description {
  margin-top: 5px;
  color: #64748b;
  font-size: 12px;
  line-height: 1.6;
}


.modal-close {
  display: flex;
  width: 34px;
  height: 34px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  color: #64748b;
  transition: background-color 0.2s, color 0.2s;
}


.modal-close:hover:not(:disabled) {
  background: #f1f5f9;
  color: #172b52;
}


.modal-close:disabled {
  cursor: not-allowed;
  opacity: 0.5;
}


.modal-close svg {
  width: 18px;
  height: 18px;
}


.modal-body {
  display: flex;
  flex-direction: column;
  gap: 19px;
  padding: 22px 23px;
}


.modal-label {
  display: block;
  margin-bottom: 8px;
  color: #334155;
  font-size: 12px;
  font-weight: 700;
}


.modal-input {
  box-sizing: border-box;
  display: block;
  width: 100%;
  min-width: 0;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  background: #ffffff;
  padding: 11px 12px;
  color: #172b52;
  font-size: 13px;
  outline: none;
  transition: border-color 0.2s, box-shadow 0.2s;
}


.modal-input::placeholder {
  color: #94a3b8;
}


.modal-input:focus {
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}


.modal-textarea {
  min-height: 150px;
  resize: vertical;
  line-height: 1.65;
}


.modal-hint {
  color: #64748b;
  font-size: 10px;
  line-height: 1.5;
}


.modal-counter {
  flex-shrink: 0;
  color: #64748b;
  font-size: 10px;
}


.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  border-top: 1px solid #e2e8f0;
  background: #f8fafc;
  padding: 15px 23px;
}


/* RESPONSIVE */
@media (min-width: 640px) {
  .summary-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}


@media (min-width: 1280px) {
  .summary-grid {
    grid-template-columns: repeat(5, minmax(0, 1fr));
  }
}


@media (max-width: 900px) {
  .filter-grid {
    grid-template-columns: minmax(0, 1fr) 190px;
  }


  .filter-grid > :first-child {
    grid-column: 1 / -1;
  }
}


@media (max-width: 640px) {
  .filter-grid {
    grid-template-columns: minmax(0, 1fr);
  }


  .filter-grid > :first-child {
    grid-column: auto;
  }


  .form-section {
    padding: 19px;
  }


  .bid-card-header {
    flex-direction: column;
    align-items: stretch;
    gap: 18px;
    padding: 17px;
  }


  .proposed-price-box {
    width: 100%;
    max-width: none;
    min-width: 0;
  }


  .bid-card-body {
    padding: 17px;
  }


  .bid-meta-grid {
    grid-template-columns: minmax(0, 1fr);
  }


  .bid-card-footer {
    align-items: flex-start;
    flex-direction: column;
    padding: 14px 17px;
  }


  .bid-actions {
    width: 100%;
    justify-content: flex-start;
  }


  .browse-more-row {
    justify-content: stretch;
  }


  .browse-more-row .primary-button {
    width: 100%;
  }
}


@media (max-width: 380px) {
  .bid-actions {
    align-items: stretch;
    flex-direction: column;
  }


  .bid-actions button {
    width: 100%;
  }


  .modal-overlay {
    align-items: flex-start;
    padding: 10px;
  }


  .edit-modal {
    max-height: calc(100vh - 20px);
  }


  .modal-header,
  .modal-body {
    padding: 17px;
  }


  .modal-footer {
    padding: 13px 17px;
  }


  .modal-footer button {
    flex: 1;
  }
}
</style>