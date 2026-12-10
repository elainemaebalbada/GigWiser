

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import DashboardLayout from '~/components/layout/DashboardLayout.vue'


definePageMeta({
  middleware: ['auth'],
  roles: ['freelancer']
})


const { role } = useAuth()
const { api } = useApi()


interface Gig {
  id: number
  client_id: number
  title: string
  description: string
  category: string
  min_budget: string | number
  max_budget: string | number
  deadline: string
  status: string
  created_at: string
  updated_at?: string
  bid_count?: number
  client?: {
    full_name: string
    username: string | null
    profile_picture_url: string | null
    location: string | null
  }
}


interface Bid {
  id: number
  gig_id: number
  freelancer_id: number
  proposed_price: string | number
  proposal: string
  status: string
  created_at: string
  updated_at?: string
}


const isLoading = ref(true)
const isSubmitting = ref(false)
const errorMessage = ref('')
const successMessage = ref('')


const gigs = ref<Gig[]>([])
const myBids = ref<Bid[]>([])


const searchQuery = ref('')
const selectedCategory = ref('')
const minBudget = ref('')
const maxBudget = ref('')
const sortBy = ref('newest')


const selectedGig = ref<Gig | null>(null)
const showDetails = ref(false)
const showApplyForm = ref(false)


const proposedPrice = ref('')
const proposal = ref('')
const applicationError = ref('')


const isFreelancer = computed(() => role.value === 'freelancer')


const pageTitle = computed(() => 'Browse Gigs')


const pageDescription = computed(
  () => 'Discover approved projects and find your next opportunity.'
)


const categories = computed(() => {
  const values = gigs.value
    .map(gig => gig.category?.trim())
    .filter((category): category is string => Boolean(category))


  return [...new Set(values)].sort((a, b) => a.localeCompare(b))
})


const filteredGigs = computed(() => {
  let results = [...gigs.value]


  const query = searchQuery.value.trim().toLowerCase()


  if (query) {
    results = results.filter(gig =>
      [
        gig.title,
        gig.description,
        gig.category,
        gig.client?.full_name,
        gig.client?.username,
        gig.client?.location
      ].some(value => value?.toLowerCase().includes(query))
    )
  }


  if (selectedCategory.value) {
    results = results.filter(
      gig => gig.category === selectedCategory.value
    )
  }


  if (minBudget.value !== '') {
    results = results.filter(
      gig => Number(gig.max_budget) >= Number(minBudget.value)
    )
  }


  if (maxBudget.value !== '') {
    results = results.filter(
      gig => Number(gig.min_budget) <= Number(maxBudget.value)
    )
  }


  if (sortBy.value === 'newest') {
    results.sort(
      (a, b) =>
        new Date(b.created_at).getTime() -
        new Date(a.created_at).getTime()
    )
  } else if (sortBy.value === 'oldest') {
    results.sort(
      (a, b) =>
        new Date(a.created_at).getTime() -
        new Date(b.created_at).getTime()
    )
  } else if (sortBy.value === 'deadline') {
    results.sort(
      (a, b) =>
        new Date(a.deadline).getTime() -
        new Date(b.deadline).getTime()
    )
  } else if (sortBy.value === 'budget_high') {
    results.sort(
      (a, b) => Number(b.max_budget) - Number(a.max_budget)
    )
  } else if (sortBy.value === 'budget_low') {
    results.sort(
      (a, b) => Number(a.min_budget) - Number(b.min_budget)
    )
  }


  return results
})


const appliedGigIds = computed(() =>
  new Set(myBids.value.map(bid => bid.gig_id))
)


const selectedGigBid = computed(() => {
  if (!selectedGig.value) return null


  return myBids.value.find(
    bid => bid.gig_id === selectedGig.value?.id
  ) || null
})


const formatCurrency = (amount: number | string) => {
  return new Intl.NumberFormat('en-PH', {
    style: 'currency',
    currency: 'PHP',
    minimumFractionDigits: 2
  }).format(Number(amount) || 0)
}


const formatDate = (date: string) => {
  if (!date) return 'Date unavailable'


  const parsedDate = new Date(date)


  if (Number.isNaN(parsedDate.getTime())) {
    return 'Date unavailable'
  }


  return new Intl.DateTimeFormat('en-PH', {
    year: 'numeric',
    month: 'short',
    day: 'numeric'
  }).format(parsedDate)
}


const getClientInitial = (gig: Gig | null) => {
  return gig?.client?.full_name?.trim()?.charAt(0).toUpperCase() || 'C'
}


const getErrorMessage = (error: any) => {
  const detail = error?.data?.detail || error?.response?._data?.detail


  if (Array.isArray(detail)) {
    return detail.map((item: any) => item.msg || 'Invalid request').join(', ')
  }


  if (typeof detail === 'string') {
    return detail
  }


  return 'Something went wrong. Please try again.'
}


const clearFilters = () => {
  searchQuery.value = ''
  selectedCategory.value = ''
  minBudget.value = ''
  maxBudget.value = ''
  sortBy.value = 'newest'
}


async function loadPage() {
  isLoading.value = true
  errorMessage.value = ''
  successMessage.value = ''


  try {
    if (isFreelancer.value) {
      const [approvedGigs, bids] = await Promise.all([
        api<Gig[]>('/api/gigs/'),
        api<Bid[]>('/api/bids/my-bids')
      ])


      gigs.value = approvedGigs
      myBids.value = bids
    }
  } catch (error: any) {
    console.error('Gig page loading error:', error)
    errorMessage.value = getErrorMessage(error)
  } finally {
    isLoading.value = false
  }
}


function openGigDetails(gig: Gig) {
  selectedGig.value = gig
  showDetails.value = true
  showApplyForm.value = false
  proposedPrice.value = ''
  proposal.value = ''
  applicationError.value = ''
}


function closeGigDetails() {
  if (isSubmitting.value) return


  showDetails.value = false
  showApplyForm.value = false
  selectedGig.value = null
  applicationError.value = ''
}


function startApplication() {
  if (!selectedGig.value) return


  if (appliedGigIds.value.has(selectedGig.value.id)) {
    return
  }


  showApplyForm.value = true
  applicationError.value = ''
}


async function submitApplication() {
  if (!selectedGig.value) return


  applicationError.value = ''


  const price = Number(proposedPrice.value)
  const gig = selectedGig.value


  if (!proposedPrice.value || !Number.isFinite(price) || price <= 0) {
    applicationError.value = 'Enter a valid proposed price.'
    return
  }


  if (
    price < Number(gig.min_budget) ||
    price > Number(gig.max_budget)
  ) {
    applicationError.value =
      'Your proposed price must be within the gig budget range.'
    return
  }


  const trimmedProposal = proposal.value.trim()


  if (trimmedProposal.length < 20) {
    applicationError.value =
      'Your proposal must contain at least 20 characters.'
    return
  }


  if (trimmedProposal.length > 5000) {
    applicationError.value =
      'Your proposal cannot exceed 5,000 characters.'
    return
  }


  isSubmitting.value = true


  try {
    const newBid = await api<Bid>('/api/bids/', {
      method: 'POST',
      body: {
        gig_id: gig.id,
        proposed_price: price,
        proposal: trimmedProposal
      }
    })


    myBids.value = [newBid, ...myBids.value]
    successMessage.value = 'Your application has been submitted successfully.'


    showDetails.value = false
    showApplyForm.value = false
    selectedGig.value = null
    applicationError.value = ''
  } catch (error: any) {
    console.error('Gig application error:', error)
    applicationError.value = getErrorMessage(error)
  } finally {
    isSubmitting.value = false
  }
}


onMounted(loadPage)
</script>


<template>
  <DashboardLayout
    :title="pageTitle"
    :description="pageDescription"
  >
    <div class="gig-page space-y-6">


      <!-- FREELANCER BROWSE GIGS -->
      <template v-if="isFreelancer">


        <!-- PAGE INTRODUCTION -->
        <section class="flex flex-col gap-3">
          <div>
            <h2 class="page-heading text-xl font-bold text-[#172B52]">
              Find Your Next Opportunity
            </h2>
            <p class="mt-1 text-sm text-slate-500">
              Explore approved projects and submit proposals that match your skills.
            </p>
          </div>
        </section>


        <!-- SUCCESS MESSAGE -->
        <div
          v-if="successMessage"
          class="flex items-start justify-between gap-3 rounded-xl border border-emerald-200 bg-emerald-50 px-5 py-4"
        >
          <div class="flex items-start gap-3">
            <span class="mt-0.5 text-emerald-700">✓</span>
            <p class="text-sm font-medium text-emerald-800">
              {{ successMessage }}
            </p>
          </div>


          <button
            type="button"
            class="text-sm font-bold text-emerald-700 hover:text-emerald-900"
            @click="successMessage = ''"
          >
            ✕
          </button>
        </div>


        <!-- ERROR MESSAGE -->
        <section
          v-if="errorMessage"
          class="flex flex-col gap-3 rounded-xl border border-red-200 bg-red-50 px-5 py-4 sm:flex-row sm:items-center sm:justify-between"
        >
          <div>
            <h3 class="text-sm font-bold text-red-800">
              Unable to load gigs
            </h3>
            <p class="mt-1 text-xs text-red-700">
              {{ errorMessage }}
            </p>
          </div>


          <button
            type="button"
            class="w-fit rounded-lg bg-red-700 px-4 py-2 text-xs font-semibold text-white transition hover:bg-red-800"
            @click="loadPage"
          >
            Try Again
          </button>
        </section>


        <!-- FILTERS -->
        <section class="filter-panel rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div class="mb-5 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 class="page-heading text-base font-bold text-[#172B52]">
                Search and Filter
              </h3>
              <p class="mt-0.5 text-xs text-slate-500">
                Narrow down projects based on your preferences.
              </p>
            </div>


            <button
              type="button"
              class="text-xs font-semibold text-blue-700 transition hover:text-blue-900"
              @click="clearFilters"
            >
              Clear filters
            </button>
          </div>


          <!-- FIRST ROW: SEARCH AND CATEGORY -->
          <div class="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div>
              <label for="gig-search" class="filter-label">
                Search Gigs
              </label>


              <!-- SEARCH BAR: MATCHES CLIENT-SIDE SEARCH STYLE -->
              <div class="search-wrapper">
                <svg
                  class="search-icon"
                  xmlns="http://www.w3.org/2000/svg"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <circle cx="11" cy="11" r="8" />
                  <path d="m21 21-4.35-4.35" />
                </svg>


                <input
                  id="gig-search"
                  v-model="searchQuery"
                  type="search"
                  placeholder="Search by title, description, client..."
                  class="filter-input search-input"
                />
              </div>
            </div>


            <div>
              <label for="gig-category" class="filter-label">
                Category
              </label>


              <select
                id="gig-category"
                v-model="selectedCategory"
                class="filter-input filter-select"
              >
                <option value="">All Categories</option>
                <option
                  v-for="category in categories"
                  :key="category"
                  :value="category"
                >
                  {{ category }}
                </option>
              </select>
            </div>
          </div>


          <!-- SECOND ROW: SORT AND BUDGET -->
          <div class="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div>
              <label for="gig-sort" class="filter-label">
                Sort By
              </label>


              <select
                id="gig-sort"
                v-model="sortBy"
                class="filter-input filter-select"
              >
                <option value="newest">Newest First</option>
                <option value="oldest">Oldest First</option>
                <option value="deadline">Nearest Deadline</option>
                <option value="budget_high">Highest Budget</option>
                <option value="budget_low">Lowest Budget</option>
              </select>
            </div>


            <div>
              <label for="gig-min-budget" class="filter-label">
                Minimum Budget
              </label>


              <input
                id="gig-min-budget"
                v-model="minBudget"
                type="number"
                min="0"
                placeholder="₱ Minimum"
                class="filter-input"
              />
            </div>


            <div>
              <label for="gig-max-budget" class="filter-label">
                Maximum Budget
              </label>


              <input
                id="gig-max-budget"
                v-model="maxBudget"
                type="number"
                min="0"
                placeholder="₱ Maximum"
                class="filter-input"
              />
            </div>
          </div>
        </section>


        <!-- LOADING -->
        <section
          v-if="isLoading"
          class="grid grid-cols-1 gap-4 xl:grid-cols-2"
        >
          <div
            v-for="item in 4"
            :key="item"
            class="h-64 animate-pulse rounded-xl border border-slate-200 bg-white"
          ></div>
        </section>


        <!-- GIG LIST -->
        <section
          v-else-if="!errorMessage && filteredGigs.length"
          class="grid grid-cols-1 items-stretch gap-4 xl:grid-cols-2"
        >
          <article
            v-for="gig in filteredGigs"
            :key="gig.id"
            class="gig-card"
          >
            <!-- CATEGORY AND STATUS -->
            <div class="flex items-start justify-between gap-3">
              <span class="rounded-full bg-blue-50 px-3 py-1 text-[11px] font-semibold text-blue-700">
                {{ gig.category || 'Uncategorized' }}
              </span>


              <span
                v-if="appliedGigIds.has(gig.id)"
                class="rounded-full bg-emerald-50 px-3 py-1 text-[11px] font-semibold text-emerald-700"
              >
                {{ myBids.find(bid => bid.gig_id === gig.id)?.status === 'withdrawn'
                  ? 'Previously Applied'
                  : 'Applied'
                }}
              </span>


              <span
                v-else
                class="rounded-full bg-slate-100 px-3 py-1 text-[11px] font-semibold text-slate-600"
              >
                Open for Bids
              </span>
            </div>


            <!-- GIG TITLE -->
            <h3 class="page-heading mt-4 break-words text-lg font-bold text-[#172B52]">
              {{ gig.title }}
            </h3>


            <!-- DIVIDER BETWEEN TITLE AND CLIENT INFORMATION -->
            <div class="mt-3 border-t border-slate-100"></div>


            <!-- CLIENT PREVIEW -->
            <div class="mt-3 flex items-center gap-2.5">
              <div class="flex h-10 w-10 shrink-0 items-center justify-center overflow-hidden rounded-full bg-blue-100">
                <img
                  v-if="gig.client?.profile_picture_url"
                  :src="gig.client.profile_picture_url"
                  :alt="`${gig.client.full_name}'s profile picture`"
                  class="h-full w-full object-cover"
                />


                <span
                  v-else
                  class="text-sm font-bold text-[#172B52]"
                >
                  {{ getClientInitial(gig) }}
                </span>
              </div>


              <div class="min-w-0">
                <p class="text-[10px] font-medium uppercase tracking-wide text-slate-400">
                  Posted by
                </p>


                <p class="truncate text-xs font-semibold text-[#172B52]">
                  {{ gig.client?.full_name || 'Client' }}
                </p>


                <p
                  v-if="gig.client?.username"
                  class="truncate text-[11px] text-slate-500"
                >
                  @{{ gig.client.username }}
                </p>


                <p
                  v-if="gig.client?.location"
                  class="mt-1 flex items-center gap-1 text-[11px] text-slate-500"
                >
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="1.8"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    class="h-3 w-3 shrink-0"
                  >
                    <path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z"/>
                    <circle cx="12" cy="10" r="2.5"/>
                  </svg>
                  {{ gig.client.location }}
                </p>
              </div>
            </div>


            <!-- DESCRIPTION -->
            <p class="gig-description mt-3 line-clamp-3 text-sm leading-relaxed text-slate-600">
              {{ gig.description }}
            </p>


            <!-- BUDGET AND DEADLINE -->
            <div class="mt-5 grid grid-cols-2 gap-3 rounded-lg bg-[#F5F8FD] p-3">
              <div class="min-w-0">
                <p class="text-[10px] font-semibold uppercase tracking-wide text-slate-400">
                  Budget range
                </p>


                <p class="mt-1 break-words text-sm font-bold text-[#172B52]">
                  {{ formatCurrency(gig.min_budget) }}
                </p>


                <p class="break-words text-xs text-slate-500">
                  to {{ formatCurrency(gig.max_budget) }}
                </p>
              </div>


              <div class="min-w-0">
                <p class="text-[10px] font-semibold uppercase tracking-wide text-slate-400">
                  Deadline
                </p>


                <p class="mt-1 break-words text-sm font-bold text-[#172B52]">
                  {{ formatDate(gig.deadline) }}
                </p>


                <p class="text-xs text-slate-500">
                  {{ gig.bid_count ?? 0 }} {{ gig.bid_count === 1 ? 'bid' : 'bids' }}
                </p>
              </div>
            </div>


            <!-- POSTED DATE AND ACTION -->
            <div class="mt-auto flex items-center justify-between gap-3 border-t border-slate-100 pt-4">
              <p class="text-[11px] text-slate-400">
                Posted {{ formatDate(gig.created_at) }}
              </p>


              <button
                type="button"
                class="shrink-0 rounded-lg bg-[#2563EB] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-[#1D4ED8]"
                @click="openGigDetails(gig)"
              >
                View Details
              </button>
            </div>
          </article>
        </section>


        <!-- EMPTY RESULTS -->
        <section
          v-else-if="!isLoading && !errorMessage"
          class="rounded-xl border border-slate-200 bg-white px-6 py-14 text-center shadow-sm"
        >
          <div class="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-blue-50">
            <svg
              xmlns="http://www.w3.org/2000/svg"
              viewBox="0 0 24 24"
              fill="none"
              stroke="#2563EB"
              stroke-width="1.7"
              stroke-linecap="round"
              stroke-linejoin="round"
              class="h-8 w-8"
            >
              <circle cx="11" cy="11" r="8"/>
              <path d="m21 21-4.35-4.35"/>
            </svg>
          </div>


          <h3 class="page-heading mt-4 text-lg font-bold text-[#172B52]">
            {{ gigs.length ? 'No matching gigs found' : 'No approved gigs available yet' }}
          </h3>


          <p class="mx-auto mt-2 max-w-md text-sm leading-relaxed text-slate-500">
            {{ gigs.length
              ? 'Try adjusting your search or filters to find other opportunities.'
              : 'Approved project requests will appear here when they become available.'
            }}
          </p>


          <button
            v-if="gigs.length"
            type="button"
            class="mt-5 rounded-lg bg-[#2563EB] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-[#1D4ED8]"
            @click="clearFilters"
          >
            Clear Filters
          </button>
        </section>
      </template>


      <!-- NON-FREELANCER FALLBACK -->
      <section
        v-else
        class="rounded-xl border border-slate-200 bg-white px-6 py-12 text-center"
      >
        <h2 class="page-heading text-lg font-bold text-[#172B52]">
          This page is for freelancers
        </h2>


        <p class="mt-2 text-sm text-slate-500">
          Return to the dashboard to access your available tools.
        </p>


        <NuxtLink
          to="/dashboard"
          class="mt-5 inline-flex rounded-lg bg-[#172B52] px-4 py-2.5 text-xs font-semibold text-white"
        >
          Back to Dashboard
        </NuxtLink>
      </section>
    </div>


    <!-- GIG DETAILS AND APPLICATION MODAL -->
    <Teleport to="body">
      <div
        v-if="showDetails && selectedGig"
        class="modal-backdrop fixed inset-0 z-[100] flex items-center justify-center overflow-y-auto p-4"
        @click.self="closeGigDetails"
      >
        <section class="my-auto w-full max-w-2xl overflow-hidden rounded-2xl bg-white shadow-2xl">


          <!-- MODAL HEADER -->
          <div class="flex items-start justify-between gap-4 border-b border-slate-100 px-6 py-5">
            <div class="min-w-0">
              <span class="rounded-full bg-blue-50 px-3 py-1 text-[11px] font-semibold text-blue-700">
                {{ selectedGig.category }}
              </span>


              <h2 class="page-heading mt-3 text-xl font-bold text-[#172B52]">
                {{ selectedGig.title }}
              </h2>
            </div>


            <button
              type="button"
              aria-label="Close details"
              class="rounded-lg p-2 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
              :disabled="isSubmitting"
              @click="closeGigDetails"
            >
              ✕
            </button>
          </div>


          <div class="max-h-[70vh] space-y-5 overflow-y-auto px-6 py-5">


            <!-- CLIENT INFORMATION -->
            <div class="rounded-xl border border-slate-200 bg-[#F8FAFD] p-4">
              <h3 class="page-heading text-sm font-bold text-[#172B52]">
                Client Information
              </h3>


              <div class="mt-3 flex items-center gap-3">
                <div class="flex h-12 w-12 shrink-0 items-center justify-center overflow-hidden rounded-full bg-blue-100">
                  <img
                    v-if="selectedGig.client?.profile_picture_url"
                    :src="selectedGig.client.profile_picture_url"
                    :alt="`${selectedGig.client.full_name}'s profile picture`"
                    class="h-full w-full object-cover"
                  />


                  <span
                    v-else
                    class="text-base font-bold text-[#172B52]"
                  >
                    {{ getClientInitial(selectedGig) }}
                  </span>
                </div>


                <div class="min-w-0">
                  <p class="text-sm font-semibold text-[#172B52]">
                    {{ selectedGig.client?.full_name || 'Client' }}
                  </p>


                  <p
                    v-if="selectedGig.client?.username"
                    class="mt-0.5 text-xs text-slate-500"
                  >
                    @{{ selectedGig.client.username }}
                  </p>


                  <p
                    v-if="selectedGig.client?.location"
                    class="mt-1 flex items-center gap-1 text-xs text-slate-500"
                  >
                    <svg
                      xmlns="http://www.w3.org/2000/svg"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      stroke-width="1.8"
                      stroke-linecap="round"
                      stroke-linejoin="round"
                      class="h-3.5 w-3.5 shrink-0"
                    >
                      <path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z"/>
                      <circle cx="12" cy="10" r="2.5"/>
                    </svg>
                    {{ selectedGig.client.location }}
                  </p>
                </div>
              </div>
            </div>


            <!-- GIG SUMMARY -->
            <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div class="rounded-lg bg-[#F5F8FD] p-4">
                <p class="text-[10px] font-semibold uppercase tracking-wide text-slate-400">
                  Budget range
                </p>


                <p class="mt-1 text-sm font-bold text-[#172B52]">
                  {{ formatCurrency(selectedGig.min_budget) }}
                  –
                  {{ formatCurrency(selectedGig.max_budget) }}
                </p>
              </div>


              <div class="rounded-lg bg-[#F5F8FD] p-4">
                <p class="text-[10px] font-semibold uppercase tracking-wide text-slate-400">
                  Project deadline
                </p>


                <p class="mt-1 text-sm font-bold text-[#172B52]">
                  {{ formatDate(selectedGig.deadline) }}
                </p>
              </div>
            </div>


            <!-- PROJECT DESCRIPTION -->
            <div>
              <h3 class="page-heading text-sm font-bold text-[#172B52]">
                Project Description
              </h3>


              <p class="mt-2 whitespace-pre-line text-sm leading-relaxed text-slate-600">
                {{ selectedGig.description }}
              </p>
            </div>


            <div class="border-t border-slate-100 pt-4">


              <!-- ALREADY APPLIED -->
              <div
                v-if="selectedGigBid"
                class="rounded-xl border border-emerald-200 bg-emerald-50 p-4"
              >
                <h3 class="page-heading text-sm font-bold text-emerald-800">
                  You have already applied to this gig
                </h3>


                <p class="mt-1 text-xs text-emerald-700">
                  Your application status:
                  {{ selectedGigBid.status.replaceAll('_', ' ') }}
                </p>


                <p class="mt-2 text-xs text-emerald-700">
                  Proposed price: {{ formatCurrency(selectedGigBid.proposed_price) }}
                </p>
              </div>


              <!-- APPLY BUTTON -->
              <template v-else-if="!showApplyForm">
                <button
                  type="button"
                  class="w-full rounded-lg bg-[#2563EB] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[#1D4ED8]"
                  @click="startApplication"
                >
                  Apply for this Gig
                </button>
              </template>


              <!-- APPLICATION FORM -->
              <form
                v-else
                class="space-y-4"
                @submit.prevent="submitApplication"
              >
                <div>
                  <h3 class="page-heading text-base font-bold text-[#172B52]">
                    Submit Your Proposal
                  </h3>


                  <p class="mt-1 text-xs leading-relaxed text-slate-500">
                    Introduce yourself, explain your approach, and provide your proposed price.
                  </p>
                </div>


                <div>
                  <label for="proposed-price" class="filter-label">
                    Proposed Price (PHP)
                  </label>


                  <input
                    id="proposed-price"
                    v-model="proposedPrice"
                    type="number"
                    :min="Number(selectedGig.min_budget)"
                    :max="Number(selectedGig.max_budget)"
                    step="0.01"
                    placeholder="Enter your proposed price"
                    class="filter-input"
                    required
                  />


                  <p class="mt-1 text-xs text-slate-500">
                    Allowed range:
                    {{ formatCurrency(selectedGig.min_budget) }}
                    – {{ formatCurrency(selectedGig.max_budget) }}
                  </p>
                </div>


                <div>
                  <div class="flex items-center justify-between gap-2">
                    <label for="proposal" class="filter-label">
                      Your Proposal
                    </label>


                    <span class="text-xs text-slate-400">
                      {{ proposal.trim().length }}/5000
                    </span>
                  </div>


                  <textarea
                    id="proposal"
                    v-model="proposal"
                    rows="6"
                    minlength="20"
                    maxlength="5000"
                    placeholder="Explain why you're a good fit for this project..."
                    class="filter-input resize-y"
                    required
                  ></textarea>


                  <p class="mt-1 text-xs text-slate-500">
                    Minimum 20 characters.
                  </p>
                </div>


                <div
                  v-if="applicationError"
                  class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-700"
                >
                  {{ applicationError }}
                </div>


                <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
                  <button
                    type="button"
                    class="rounded-lg border border-slate-200 px-4 py-2.5 text-xs font-semibold text-slate-600 transition hover:bg-slate-50"
                    :disabled="isSubmitting"
                    @click="showApplyForm = false"
                  >
                    Back
                  </button>


                  <button
                    type="submit"
                    class="rounded-lg bg-[#2563EB] px-5 py-2.5 text-xs font-semibold text-white transition hover:bg-[#1D4ED8] disabled:cursor-not-allowed disabled:opacity-60"
                    :disabled="isSubmitting"
                  >
                    {{ isSubmitting ? 'Submitting...' : 'Submit Application' }}
                  </button>
                </div>
              </form>
            </div>
          </div>
        </section>
      </div>
    </Teleport>
  </DashboardLayout>
</template>


<style scoped>
.gig-page {
  min-height: 100%;
  background:
    radial-gradient(circle at 95% 3%, rgba(37, 99, 235, 0.045), transparent 22rem),
    #EEF4FC;
}


.page-heading {
  font-family: 'Plus Jakarta Sans', sans-serif;
}


.filter-panel {
  box-shadow: 0 5px 18px rgba(23, 43, 82, 0.045);
}


/* GIG CARDS */
.gig-card {
  display: flex;
  height: 100%;
  min-width: 0;
  flex-direction: column;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  background: #ffffff;
  padding: 20px;
  box-shadow: 0 5px 18px rgba(23, 43, 82, 0.045);
  transition:
    transform 0.2s ease,
    box-shadow 0.2s ease,
    border-color 0.2s ease;
}


.gig-card:hover {
  transform: translateY(-2px);
  border-color: #bfdbfe;
  box-shadow: 0 9px 24px rgba(23, 43, 82, 0.08);
}


/* DESCRIPTION AREA */
.gig-description {
  flex: 1 1 auto;
  min-width: 0;
}


/* FILTER LABELS */
.filter-label {
  display: block;
  margin-bottom: 0.4rem;
  color: #475569;
  font-size: 0.72rem;
  font-weight: 600;
}


/* FILTER INPUTS */
.filter-input {
  width: 100%;
  min-height: 42px;
  border: 1px solid #CBD5E1;
  border-radius: 0.5rem;
  background: #FFFFFF;
  padding: 0.6rem 0.75rem;
  color: #172B52;
  font-size: 0.78rem;
  outline: none;
  transition:
    border-color 0.2s ease,
    box-shadow 0.2s ease;
}


.filter-input::placeholder {
  color: #94A3B8;
}


.filter-input:focus {
  border-color: #3B82F6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.12);
}


/* SEARCH BAR - MATCHES CLIENT-SIDE SEARCH STYLE */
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


/* SELECT DROPDOWN */
.filter-select {
  appearance: none;
  -webkit-appearance: none;
  padding-right: 42px;
  cursor: pointer;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%2364748b' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 16px center;
  background-size: 14px;
}


/* MODAL */
.modal-backdrop {
  background: rgba(15, 23, 42, 0.58);
  backdrop-filter: blur(3px);
}


/* REDUCED MOTION */
@media (prefers-reduced-motion: reduce) {
  .gig-card {
    transition: none;
  }


  .gig-card:hover {
    transform: none;
  }
}
</style>