
<script setup lang="ts">
import DashboardLayout from '~/components/layout/DashboardLayout.vue'

definePageMeta({
  middleware: 'auth',
  roles: ['client']
})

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

type BidStatus =
  | 'pending'
  | 'selected'
  | 'accepted'
  | 'approved'
  | 'rejected'
  | 'withdrawn'
  | 'payment_failed'
  | (string & {})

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

interface FreelancerProfile {
  user_id: number
  full_name: string
  username: string | null
  bio: string | null
  location: string | null
  profile_picture_url: string | null
  skills: string[]
  province_name: string | null
  city_name: string | null
}

interface GigGroup {
  gig: Gig
  bids: Bid[]
}

const { api } = useApi()

const gigs = ref<Gig[]>([])
const bidsByGig = ref<Record<number, Bid[]>>({})
const freelancerProfiles = ref<Record<number, FreelancerProfile>>({})

const loading = ref(true)
const errorMessage = ref('')
const actionError = ref('')
const successMessage = ref('')
const processingBidId = ref<number | null>(null)

const searchQuery = ref('')
const selectedStatus = ref('all')
const sortOrder = ref('newest')

const expandedGigIds = ref<number[]>([])
const expandedBidIds = ref<number[]>([])

const statusOptions = [
  { label: 'All Statuses', value: 'all' },
  { label: 'Pending', value: 'pending' },
  { label: 'Selected', value: 'selected' },
  { label: 'Accepted', value: 'accepted' },
  { label: 'Approved', value: 'approved' },
  { label: 'Rejected', value: 'rejected' },
  { label: 'Withdrawn', value: 'withdrawn' },
  { label: 'Payment Failed', value: 'payment_failed' }
]

const allBids = computed(() =>
  Object.values(bidsByGig.value).flat()
)

const proposalSummary = computed(() => ({
  total: allBids.value.length,
  pending: allBids.value.filter(bid => bid.status === 'pending').length,
  selected: allBids.value.filter(bid => bid.status === 'selected').length,
  rejected: allBids.value.filter(bid => bid.status === 'rejected').length
}))

const groupedGigs = computed<GigGroup[]>(() => {
  let result = gigs.value
    .map(gig => ({
      gig,
      bids: bidsByGig.value[gig.id] ?? []
    }))
    .filter(group => group.bids.length > 0)

  const query = searchQuery.value.trim().toLowerCase()

  if (query) {
    result = result
      .map(group => ({
        ...group,
        bids: group.bids.filter(bid => {
          const profile = freelancerProfiles.value[bid.freelancer_id]
          const freelancerName =
            profile?.full_name ?? `Freelancer ${bid.freelancer_id}`

          const searchableText = [
            group.gig.title,
            group.gig.category,
            bid.proposal,
            freelancerName,
            profile?.username ?? '',
            ...(profile?.skills ?? [])
          ].join(' ').toLowerCase()

          return searchableText.includes(query)
        })
      }))
      .filter(group => group.bids.length > 0)
  }

  if (selectedStatus.value !== 'all') {
    result = result
      .map(group => ({
        ...group,
        bids: group.bids.filter(
          bid => bid.status === selectedStatus.value
        )
      }))
      .filter(group => group.bids.length > 0)
  }

  if (sortOrder.value === 'newest') {
    result.sort(
      (a, b) =>
        new Date(b.gig.created_at).getTime() -
        new Date(a.gig.created_at).getTime()
    )
  } else if (sortOrder.value === 'oldest') {
    result.sort(
      (a, b) =>
        new Date(a.gig.created_at).getTime() -
        new Date(b.gig.created_at).getTime()
    )
  } else if (sortOrder.value === 'most-bids') {
    result.sort((a, b) => b.bids.length - a.bids.length)
  }

  return result
})

const totalDisplayedBids = computed(() =>
  groupedGigs.value.reduce(
    (total, group) => total + group.bids.length,
    0
  )
)

function getFreelancerName(freelancerId: number) {
  return (
    freelancerProfiles.value[freelancerId]?.full_name ??
    `Freelancer #${freelancerId}`
  )
}

function getFreelancerLocation(freelancerId: number) {
  const profile = freelancerProfiles.value[freelancerId]

  if (!profile) return 'Location not provided'

  const parts = [
    profile.city_name,
    profile.province_name
  ].filter(Boolean)

  return parts.length
    ? [...new Set(parts)].join(', ')
    : profile.location || 'Location not provided'
}

function getInitials(name: string) {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map(part => part.charAt(0))
    .join('')
    .toUpperCase()
}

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

function getStatusLabel(status: string) {
  const labels: Record<string, string> = {
    pending: 'Pending',
    selected: 'Selected',
    accepted: 'Accepted',
    approved: 'Approved',
    rejected: 'Rejected',
    withdrawn: 'Withdrawn',
    payment_failed: 'Payment Failed'
  }

  return labels[status] ??
    status.replace(/_/g, ' ').replace(/\b\w/g, char => char.toUpperCase())
}

function getStatusClass(status: string) {
  const classes: Record<string, string> = {
    pending: 'status-pending',
    selected: 'status-selected',
    accepted: 'status-accepted',
    approved: 'status-accepted',
    rejected: 'status-rejected',
    withdrawn: 'status-withdrawn',
    payment_failed: 'status-failed'
  }

  return classes[status] ?? 'status-other'
}

function getPendingCount(bids: Bid[]) {
  return bids.filter(bid => bid.status === 'pending').length
}

function getSelectedCount(bids: Bid[]) {
  return bids.filter(bid => bid.status === 'selected').length
}

function toggleGig(gigId: number) {
  expandedGigIds.value = expandedGigIds.value.includes(gigId)
    ? expandedGigIds.value.filter(id => id !== gigId)
    : [...expandedGigIds.value, gigId]
}

function isGigExpanded(gigId: number) {
  return expandedGigIds.value.includes(gigId)
}

function toggleBid(bidId: number) {
  expandedBidIds.value = expandedBidIds.value.includes(bidId)
    ? expandedBidIds.value.filter(id => id !== bidId)
    : [...expandedBidIds.value, bidId]
}

function isBidExpanded(bidId: number) {
  return expandedBidIds.value.includes(bidId)
}

function clearFilters() {
  searchQuery.value = ''
  selectedStatus.value = 'all'
  sortOrder.value = 'newest'
}

async function fetchBidsForGig(gigId: number) {
  const bids = await api<Bid[]>(`/api/bids/gig/${gigId}`)
  bidsByGig.value = {
    ...bidsByGig.value,
    [gigId]: bids
  }

  return bids
}

async function fetchFreelancerProfiles(bids: Bid[]) {
  const freelancerIds = [
    ...new Set(bids.map(bid => bid.freelancer_id))
  ]

  await Promise.all(
    freelancerIds.map(async freelancerId => {
      if (freelancerProfiles.value[freelancerId]) return

      try {
        const profile = await api<FreelancerProfile>(
          `/api/profiles/freelancers/${freelancerId}`
        )

        freelancerProfiles.value = {
          ...freelancerProfiles.value,
          [freelancerId]: profile
        }
      } catch {
        // Keep the bid visible even if its public profile is unavailable.
      }
    })
  )
}

async function loadPage() {
  loading.value = true
  errorMessage.value = ''
  actionError.value = ''
  successMessage.value = ''

  try {
    gigs.value = await api<Gig[]>('/api/gigs/my-gigs')

    const results = await Promise.all(
      gigs.value.map(gig => fetchBidsForGig(gig.id))
    )

    const bids = results.flat()
    await fetchFreelancerProfiles(bids)
  } catch (error: any) {
    errorMessage.value =
      error?.data?.detail ||
      error?.message ||
      'Unable to load your bids and proposals. Please try again.'
  } finally {
    loading.value = false
  }
}

async function decideOnBid(
  bid: Bid,
  decision: 'selected' | 'rejected'
) {
  const canSelect =
    bid.status === 'pending' ||
    bid.status === 'payment_failed'

  const canReject = bid.status === 'pending'

  if (
    processingBidId.value !== null ||
    (decision === 'selected' && !canSelect) ||
    (decision === 'rejected' && !canReject)
  ) {
    return
  }

  const freelancerName = getFreelancerName(bid.freelancer_id)

  const confirmationMessage =
    decision === 'selected'
      ? bid.status === 'payment_failed'
        ? `The previous checkout for ${freelancerName}'s bid expired. Select this freelancer again to start a new payment attempt?`
        : `Select ${freelancerName} for this gig? This will mark the bid as selected. Payment is a separate step.`
      : `Are you sure you want to reject ${freelancerName}'s bid?`

  if (!window.confirm(confirmationMessage)) return

  processingBidId.value = bid.id
  actionError.value = ''
  successMessage.value = ''

  try {
    await api<Bid>(`/api/bids/${bid.id}/decision`, {
      method: 'PATCH',
      body: { status: decision }
    })

    await fetchBidsForGig(bid.gig_id)

    successMessage.value =
      decision === 'selected'
        ? `${freelancerName}'s bid has been selected. Continue with the payment process separately.`
        : `${freelancerName}'s bid has been rejected.`
  } catch (error: any) {
    actionError.value =
      error?.data?.detail ||
      error?.message ||
      'The bid could not be updated. Please try again.'
  } finally {
    processingBidId.value = null
  }
}

function viewProfile(freelancerId: number) {
  navigateTo(`/dashboard/freelancers/${freelancerId}`)
}

onMounted(loadPage)
</script>

<template>
  <DashboardLayout title="Bids & Proposals">
    <div class="bids-page mx-auto max-w-6xl space-y-6">
      <section class="page-intro">
        <div>
          <h2 class="dashboard-heading text-xl font-bold text-[#172B52]">
            Review and manage freelancer bids
          </h2>
          <p class="mt-1 text-sm text-slate-500">
            Compare proposals, review freelancer profiles, and make a decision for each gig.
          </p>
        </div>
      </section>

      <!-- Summary Cards -->
      <section class="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <!-- Total Bids -->
        <div
          class="summary-card"
          style="--card-color: #2563EB; --card-tint: #EFF6FF"
        >
          <div class="summary-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <path stroke-linecap="round" stroke-linejoin="round" d="M8 4h8l4 4v12H4V4h4Z" />
              <path stroke-linecap="round" stroke-linejoin="round" d="M8 4v5h8V4M8 13h8M8 17h5" />
            </svg>
          </div>

          <div class="summary-content">
            <p class="summary-value">{{ proposalSummary.total }}</p>
            <p class="summary-label">Total Bids</p>
          </div>
        </div>

        <!-- Pending -->
        <div
          class="summary-card"
          style="--card-color: #D97706; --card-tint: #FFFBEB"
        >
          <div class="summary-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <circle cx="12" cy="12" r="9" />
              <path stroke-linecap="round" stroke-linejoin="round" d="M12 7v5l3 2" />
            </svg>
          </div>

          <div class="summary-content">
            <p class="summary-value">{{ proposalSummary.pending }}</p>
            <p class="summary-label">Pending</p>
          </div>
        </div>

        <!-- Selected -->
        <div
          class="summary-card"
          style="--card-color: #7C3AED; --card-tint: #F5F3FF"
        >
          <div class="summary-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <circle cx="12" cy="12" r="9" />
              <path stroke-linecap="round" stroke-linejoin="round" d="m8 12 2.5 2.5L16 9" />
            </svg>
          </div>

          <div class="summary-content">
            <p class="summary-value">{{ proposalSummary.selected }}</p>
            <p class="summary-label">Selected</p>
          </div>
        </div>

        <!-- Rejected -->
        <div
          class="summary-card"
          style="--card-color: #DC2626; --card-tint: #FEF2F2"
        >
          <div class="summary-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <circle cx="12" cy="12" r="9" />
              <path stroke-linecap="round" stroke-linejoin="round" d="m9 9 6 6m0-6-6 6" />
            </svg>
          </div>

          <div class="summary-content">
            <p class="summary-value">{{ proposalSummary.rejected }}</p>
            <p class="summary-label">Rejected</p>
          </div>
        </div>
      </section>

      <div
        v-if="successMessage"
        class="notice notice-success"
        role="status"
      >
        {{ successMessage }}
      </div>

      <div
        v-if="actionError"
        class="notice notice-error"
        role="alert"
      >
        {{ actionError }}
      </div>

      <section class="form-section">
        <div>
          <h2 class="section-heading">Find Proposals</h2>
          <p class="section-description">
            Search by gig title, freelancer name, proposal message, or skill.
          </p>
        </div>

        <div class="filter-grid mt-4">
          <div class="search-box">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <circle cx="11" cy="11" r="7" />
              <path stroke-linecap="round" d="m16 16 4 4" />
            </svg>

            <input
              v-model="searchQuery"
              type="search"
              placeholder="Search bids and freelancers..."
              aria-label="Search bids"
            />
          </div>

          <select v-model="selectedStatus" aria-label="Filter by bid status">
            <option
              v-for="option in statusOptions"
              :key="option.value"
              :value="option.value"
            >
              {{ option.label }}
            </option>
          </select>

          <select v-model="sortOrder" aria-label="Sort gigs">
            <option value="newest">Newest First</option>
            <option value="oldest">Oldest First</option>
            <option value="most-bids">Most Bids</option>
          </select>
        </div>

        <div class="mt-3 flex justify-end">
          <button class="clear-button" type="button" @click="clearFilters">
            Clear Filters
          </button>
        </div>
      </section>

      <section class="form-section">
        <div class="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
          <div>
            <h2 class="section-heading">Your Gig Proposals</h2>
            <p class="section-description">
              Review the bids submitted for your gigs.
            </p>
          </div>

          <span class="text-xs font-medium text-slate-500">
            {{ groupedGigs.length }} gigs · {{ totalDisplayedBids }} bids
          </span>
        </div>

        <div v-if="loading" class="state-container">
          <div class="loading-spinner"></div>
          <p>Loading your gigs and bids...</p>
        </div>

        <div v-else-if="errorMessage" class="state-container">
          <p class="font-semibold text-red-600">Unable to load proposals</p>
          <p class="mt-1">{{ errorMessage }}</p>
          <button class="primary-button mt-4" type="button" @click="loadPage">
            Try Again
          </button>
        </div>

        <div v-else-if="groupedGigs.length" class="mt-5 space-y-4">
          <article
            v-for="group in groupedGigs"
            :key="group.gig.id"
            class="gig-card"
          >
            <div class="flex flex-col justify-between gap-4 p-5 sm:flex-row sm:items-start">
              <div class="min-w-0 flex-1">
                <div class="flex flex-wrap items-center gap-2">
                  <span class="category-tag">{{ group.gig.category }}</span>

                  <span
                    v-if="getPendingCount(group.bids)"
                    class="status-tag status-pending"
                  >
                    {{ getPendingCount(group.bids) }} Pending
                  </span>

                  <span
                    v-if="getSelectedCount(group.bids)"
                    class="status-tag status-selected"
                  >
                    {{ getSelectedCount(group.bids) }} Selected
                  </span>
                </div>

                <h3 class="gig-title mt-3">{{ group.gig.title }}</h3>

                <p class="mt-2 text-xs text-slate-500">
                  Posted {{ formatDate(group.gig.created_at) }}
                  <span class="mx-1">·</span>
                  Deadline {{ formatDate(group.gig.deadline) }}
                  <span class="mx-1">·</span>
                  {{ group.bids.length }}
                  {{ group.bids.length === 1 ? 'bid' : 'bids' }}
                </p>

                <p class="mt-3 line-clamp-2 text-sm leading-relaxed text-slate-600">
                  {{ group.gig.description }}
                </p>

                <p class="mt-2 text-xs font-medium text-slate-500">
                  Budget:
                  {{ formatCurrency(group.gig.min_budget) }}
                  –
                  {{ formatCurrency(group.gig.max_budget) }}
                </p>
              </div>

              <button
                type="button"
                class="primary-button shrink-0"
                @click="toggleGig(group.gig.id)"
              >
                {{ isGigExpanded(group.gig.id) ? 'Hide Bids' : 'View Bids' }}
                ({{ group.bids.length }})
              </button>
            </div>

            <div
              v-if="isGigExpanded(group.gig.id)"
              class="border-t border-slate-200 bg-[#F3F7FF] p-4 sm:p-5"
            >
              <h4 class="dashboard-heading text-sm text-[#172B52]">
                Freelancer Bids
              </h4>

              <div class="mt-4 space-y-3">
                <article
                  v-for="bid in group.bids"
                  :key="bid.id"
                  class="bid-card"
                >
                  <div class="flex flex-col justify-between gap-4 p-4 lg:flex-row lg:items-center">
                    <div class="flex min-w-0 items-center gap-3">
                      <img
                        v-if="freelancerProfiles[bid.freelancer_id]?.profile_picture_url"
                        :src="freelancerProfiles[bid.freelancer_id].profile_picture_url!"
                        :alt="getFreelancerName(bid.freelancer_id)"
                        class="h-12 w-12 shrink-0 rounded-xl object-cover"
                      />

                      <div
                        v-else
                        class="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-blue-100 text-sm font-bold text-blue-700"
                      >
                        {{ getInitials(getFreelancerName(bid.freelancer_id)) }}
                      </div>

                      <div class="min-w-0">
                        <p class="truncate text-sm font-semibold text-[#172B52]">
                          {{ getFreelancerName(bid.freelancer_id) }}
                        </p>

                        <p class="mt-1 text-xs text-slate-500">
                          {{ getFreelancerLocation(bid.freelancer_id) }}
                        </p>

                        <p class="mt-1 text-xs text-slate-400">
                          Submitted {{ formatDate(bid.created_at) }}
                        </p>
                      </div>
                    </div>

                    <div class="flex flex-wrap items-center gap-3">
                      <div>
                        <p class="text-xs text-slate-500">Proposed Price</p>
                        <p class="mt-1 text-sm font-bold text-[#172B52]">
                          {{ formatCurrency(bid.proposed_price) }}
                        </p>
                      </div>

                      <span
                        class="status-tag"
                        :class="getStatusClass(bid.status)"
                      >
                        {{ getStatusLabel(bid.status) }}
                      </span>

                      <button
                        type="button"
                        class="secondary-button"
                        @click="toggleBid(bid.id)"
                      >
                        {{ isBidExpanded(bid.id) ? 'Hide Details' : 'View Details' }}
                      </button>
                    </div>
                  </div>

                  <div
                    v-if="isBidExpanded(bid.id)"
                    class="border-t border-slate-200 bg-white p-4 sm:p-5"
                  >
                    <div class="grid gap-4 sm:grid-cols-2">
                      <div class="detail-panel">
                        <p class="detail-label">Proposed Price</p>
                        <p class="mt-1 text-lg font-bold text-blue-700">
                          {{ formatCurrency(bid.proposed_price) }}
                        </p>
                      </div>

                      <div class="detail-panel">
                        <p class="detail-label">Bid Status</p>
                        <span
                          class="status-tag mt-2 inline-flex"
                          :class="getStatusClass(bid.status)"
                        >
                          {{ getStatusLabel(bid.status) }}
                        </span>
                      </div>
                    </div>

                    <div class="mt-4">
                      <h5 class="detail-heading">Proposal Message</h5>
                      <p class="proposal-message">{{ bid.proposal }}</p>
                    </div>

                    <div class="mt-4">
                      <h5 class="detail-heading">Freelancer Skills</h5>

                      <div
                        v-if="freelancerProfiles[bid.freelancer_id]?.skills?.length"
                        class="mt-2 flex flex-wrap gap-2"
                      >
                        <span
                          v-for="skill in freelancerProfiles[bid.freelancer_id].skills"
                          :key="skill"
                          class="skill-tag"
                        >
                          {{ skill }}
                        </span>
                      </div>

                      <p v-else class="mt-2 text-xs text-slate-400">
                        No skills provided.
                      </p>
                    </div>

                    <div class="mt-5 flex flex-col justify-between gap-3 border-t border-slate-200 pt-4 sm:flex-row sm:items-center">
                      <button
                        type="button"
                        class="profile-link"
                        @click="viewProfile(bid.freelancer_id)"
                      >
                        View Freelancer Profile
                      </button>

                      <!-- Pending bids can be selected or rejected.
                           Payment-failed bids can only be selected again. -->
                      <div
                        v-if="bid.status === 'pending' || bid.status === 'payment_failed'"
                        class="flex flex-col gap-2 sm:flex-row"
                      >
                        <button
                          v-if="bid.status === 'pending'"
                          type="button"
                          class="reject-button"
                          :disabled="processingBidId !== null"
                          @click="decideOnBid(bid, 'rejected')"
                        >
                          {{ processingBidId === bid.id ? 'Processing...' : 'Reject Bid' }}
                        </button>

                        <button
                          type="button"
                          class="primary-button"
                          :disabled="processingBidId !== null"
                          @click="decideOnBid(bid, 'selected')"
                        >
                          {{
                            processingBidId === bid.id
                              ? 'Processing...'
                              : bid.status === 'payment_failed'
                                ? 'Select Again'
                                : 'Select Freelancer'
                          }}
                        </button>
                      </div>

                      <p
                        v-else-if="bid.status === 'selected'"
                        class="text-xs font-semibold text-violet-700"
                      >
                        This bid has been selected. Payment is the next separate step.
                      </p>

                      <p
                        v-else-if="bid.status === 'payment_failed'"
                        class="text-xs text-orange-700"
                      >
                        The previous payment attempt expired. You can select this freelancer again to retry checkout.
                      </p>

                      <p
                        v-else
                        class="text-xs text-slate-500"
                      >
                        No further actions are available for this bid.
                      </p>
                    </div>
                  </div>
                </article>
              </div>
            </div>
          </article>
        </div>

        <div v-else class="state-container">
          <div class="empty-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6">
              <path stroke-linecap="round" stroke-linejoin="round" d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01" />
            </svg>
          </div>

          <h3 class="mt-4 font-semibold text-[#172B52]">
            No bids found
          </h3>

          <p class="mt-2 max-w-md text-sm leading-relaxed text-slate-500">
            There are no bids matching your current search and filters. Bids will appear here when freelancers submit proposals for your gigs.
          </p>

          <button
            v-if="searchQuery || selectedStatus !== 'all'"
            type="button"
            class="secondary-button mt-4"
            @click="clearFilters"
          >
            Clear Filters
          </button>
        </div>
      </section>

      <p class="text-xs leading-relaxed text-slate-500">
        Bid information and statuses are retrieved from GigWiser. Selecting a freelancer updates the bid status; payment and contract processing are handled separately.
      </p>
    </div>
  </DashboardLayout>
</template>

<style scoped>
.bids-page {
  min-height: 100%;
  padding-top: 1px;
  color: #172B52;
  font-family: 'Inter', sans-serif;
}

.dashboard-heading,
.section-heading,
.gig-title {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-weight: 700;
}

.page-intro {
  display: flex;
  align-items: center;
}

/* Dashboard-style summary cards */
.summary-card {
  position: relative;
  display: flex;
  min-height: 82px;
  align-items: center;
  gap: 12px;
  overflow: hidden;
  border: 1px solid #e2e8f0;
  border-left: 4px solid var(--card-color);
  border-radius: 12px;
  background: linear-gradient(
    115deg,
    #ffffff 0%,
    var(--card-tint) 100%
  );
  padding: 12px 16px;
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.summary-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 20px rgba(23, 43, 82, 0.09);
}

.summary-card::before {
  position: absolute;
  right: -20px;
  bottom: -42px;
  width: 145px;
  height: 100px;
  border-radius: 50%;
  background: var(--card-color);
  opacity: 0.045;
  content: '';
  pointer-events: none;
  transform: rotate(-20deg);
}

.summary-card::after {
  position: absolute;
  right: 28px;
  bottom: -43px;
  width: 110px;
  height: 75px;
  border: 18px solid var(--card-color);
  border-radius: 50%;
  opacity: 0.035;
  content: '';
  pointer-events: none;
  transform: rotate(-25deg);
}

.summary-icon {
  position: relative;
  z-index: 1;
  display: flex;
  width: 44px;
  height: 44px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: color-mix(in srgb, var(--card-color) 11%, white);
  color: var(--card-color);
}

.summary-icon svg {
  width: 24px;
  height: 24px;
}

.summary-content {
  position: relative;
  z-index: 1;
  min-width: 0;
}

.summary-value {
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 20px;
  font-weight: 700;
  letter-spacing: -0.025em;
}

.summary-label {
  margin-top: 2px;
  color: #64748b;
  font-size: 12px;
  font-weight: 500;
}

.form-section {
  padding: 24px;
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  background: #fff;
  box-shadow: 0 1px 3px rgba(15, 23, 42, .035);
}

.section-heading {
  color: #172b52;
  font-size: 16px;
}

.section-description {
  margin-top: 4px;
  color: #64748b;
  font-size: 12px;
  line-height: 1.6;
}

.filter-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 190px 170px;
  gap: 12px;
}

.search-box {
  position: relative;
}

.search-box svg {
  position: absolute;
  top: 50%;
  left: 13px;
  width: 18px;
  height: 18px;
  transform: translateY(-50%);
  color: #94a3b8;
  pointer-events: none;
}

.search-box input,
.filter-grid select {
  width: 100%;
  height: 44px;
  border: 1px solid #cbd5e1;
  border-radius: 9px;
  background: #fff;
  color: #172b52;
  font-size: 13px;
  outline: none;
}

.search-box input {
  padding: 0 13px 0 41px;
}

.filter-grid select {
  appearance: none;
  -webkit-appearance: none;
  padding: 0 42px 0 12px;
  cursor: pointer;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%2364748b' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 16px center;
  background-size: 14px;
}

.search-box input:focus,
.filter-grid select:focus {
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, .1);
}

.clear-button,
.profile-link {
  color: #2563eb;
  font-size: 12px;
  font-weight: 600;
}

.clear-button:hover,
.profile-link:hover {
  color: #1d4ed8;
}

.gig-card,
.bid-card {
  overflow: hidden;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  background: #fff;
}

.gig-card {
  transition: border-color .2s ease, box-shadow .2s ease;
}

.gig-card:hover,
.bid-card:hover {
  border-color: #cbd5e1;
  box-shadow: 0 3px 10px rgba(23, 43, 82, .045);
}

.gig-title {
  color: #172b52;
  font-size: 15px;
  line-height: 1.5;
}

.category-tag,
.skill-tag {
  display: inline-flex;
  align-items: center;
  border-radius: 6px;
  background: #eff6ff;
  padding: 5px 9px;
  color: #1d4ed8;
  font-size: 11px;
  font-weight: 600;
}

.status-tag {
  display: inline-flex;
  width: fit-content;
  align-items: center;
  border: 1px solid transparent;
  border-radius: 6px;
  padding: 5px 9px;
  font-size: 11px;
  font-weight: 600;
  white-space: nowrap;
}

/* Pending - Amber */
.status-pending {
  border-color: #fde68a;
  background: #fffbeb;
  color: #92400e;
}

/* Selected - Purple */
.status-selected {
  border-color: #ddd6fe;
  background: #f3e8ff;
  color: #7c3aed;
}

/* Accepted / Approved - Green */
.status-accepted {
  border-color: #bbf7d0;
  background: #f0fdf4;
  color: #15803d;
}

/* Rejected - Red */
.status-rejected {
  border-color: #fecaca;
  background: #fef2f2;
  color: #b91c1c;
}

/* Withdrawn - Gray */
.status-withdrawn,
.status-other {
  border-color: #e2e8f0;
  background: #f8fafc;
  color: #64748b;
}

/* Payment Failed - Orange */
.status-failed {
  border-color: #fed7aa;
  background: #fff7ed;
  color: #c2410c;
}

.primary-button,
.secondary-button,
.reject-button {
  display: inline-flex;
  min-height: 38px;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  padding: 9px 14px;
  font-size: 12px;
  font-weight: 600;
  transition: background .2s ease, border-color .2s ease;
}

.primary-button {
  background: #2563eb;
  color: #fff;
}

.primary-button:hover:not(:disabled) {
  background: #1d4ed8;
}

.secondary-button {
  border: 1px solid #bfdbfe;
  background: #fff;
  color: #1d4ed8;
}

.secondary-button:hover:not(:disabled) {
  background: #eff6ff;
}

.reject-button {
  border: 1px solid #fecaca;
  background: #fff;
  color: #dc2626;
}

.reject-button:hover:not(:disabled) {
  background: #fef2f2;
}

.primary-button:disabled,
.secondary-button:disabled,
.reject-button:disabled {
  cursor: not-allowed;
  opacity: .55;
}

.detail-panel {
  border: 1px solid #e2e8f0;
  border-radius: 9px;
  background: #f8fafc;
  padding: 13px;
}

.detail-label {
  color: #64748b;
  font-size: 11px;
  font-weight: 500;
}

.detail-heading {
  color: #172b52;
  font-size: 13px;
  font-weight: 700;
}

.proposal-message {
  margin-top: 9px;
  border: 1px solid #e2e8f0;
  border-radius: 9px;
  background: #f8fafc;
  padding: 14px;
  color: #475569;
  font-size: 13px;
  line-height: 1.7;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.notice {
  border: 1px solid;
  border-radius: 10px;
  padding: 12px 15px;
  font-size: 13px;
  line-height: 1.5;
}

.notice-success {
  border-color: #a7f3d0;
  background: #ecfdf5;
  color: #047857;
}

.notice-error {
  border-color: #fecaca;
  background: #fef2f2;
  color: #b91c1c;
}

.state-container {
  display: flex;
  min-height: 230px;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 32px 16px;
  text-align: center;
  color: #64748b;
  font-size: 13px;
}

.empty-icon {
  display: flex;
  width: 54px;
  height: 54px;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: #eff6ff;
  color: #3b82f6;
}

.empty-icon svg {
  width: 26px;
  height: 26px;
}

.loading-spinner {
  width: 30px;
  height: 30px;
  margin-bottom: 13px;
  border: 3px solid #dbeafe;
  border-top-color: #2563eb;
  border-radius: 50%;
  animation: spin .8s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 900px) {
  .filter-grid {
    grid-template-columns: minmax(0, 1fr) 1fr;
  }

  .search-box {
    grid-column: 1 / -1;
  }
}

@media (max-width: 640px) {
  .form-section {
    padding: 18px;
  }

  .filter-grid {
    grid-template-columns: 1fr;
  }

  .search-box {
    grid-column: auto;
  }
}
</style>
