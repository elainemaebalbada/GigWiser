<script setup lang="ts">
import DashboardLayout from '~/components/layout/DashboardLayout.vue'


definePageMeta({
  middleware: ['auth'],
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
  status: 'pending' | 'approved' | 'rejected' | 'cancelled'
  created_at: string
  updated_at: string
}


interface GigUpdatePayload {
  title: string
  description: string
  category: string
  min_budget: number
  max_budget: number
  deadline: string
}


const { api } = useApi()


const gigs = ref<Gig[]>([])
const loading = ref(true)
const loadError = ref('')
const actionError = ref('')
const successMessage = ref('')


const searchQuery = ref('')
const selectedStatus = ref('all')
const sortOrder = ref('newest')


const editingGig = ref<Gig | null>(null)
const savingEdit = ref(false)
const cancellingGigId = ref<number | null>(null)


const editForm = reactive({
  title: '',
  description: '',
  category: '',
  min_budget: '',
  max_budget: '',
  deadline: ''
})


const totalGigs = computed(() => gigs.value.length)


const pendingGigs = computed(() =>
  gigs.value.filter(gig => gig.status === 'pending').length
)


const approvedGigs = computed(() =>
  gigs.value.filter(gig => gig.status === 'approved').length
)


const rejectedGigs = computed(() =>
  gigs.value.filter(gig => gig.status === 'rejected').length
)


const filteredGigs = computed(() => {
  const search = searchQuery.value.trim().toLowerCase()


  const result = gigs.value.filter(gig => {
    const matchesSearch =
      !search ||
      gig.title.toLowerCase().includes(search) ||
      gig.category.toLowerCase().includes(search) ||
      gig.description.toLowerCase().includes(search)


    const matchesStatus =
      selectedStatus.value === 'all' ||
      gig.status === selectedStatus.value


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


const hasActiveFilters = computed(() =>
  searchQuery.value.trim() !== '' ||
  selectedStatus.value !== 'all' ||
  sortOrder.value !== 'newest'
)


function getErrorMessage(error: any): string {
  const detail = error?.data?.detail


  if (typeof detail === 'string') {
    return detail
  }


  if (Array.isArray(detail)) {
    return detail
      .map((item: any) => item.msg || 'Invalid input')
      .join(', ')
  }


  return error?.message || 'Something went wrong. Please try again.'
}


async function fetchGigs() {
  loading.value = true
  loadError.value = ''


  try {
    gigs.value = await api<Gig[]>('/api/gigs/my-gigs')
  } catch (error: any) {
    loadError.value = getErrorMessage(error)
  } finally {
    loading.value = false
  }
}


function formatCurrency(amount: number | string) {
  return new Intl.NumberFormat('en-PH', {
    style: 'currency',
    currency: 'PHP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(Number(amount))
}


function formatDate(value: string) {
  if (!value) return '—'


  const date = new Date(`${value.slice(0, 10)}T00:00:00+08:00`)


  return new Intl.DateTimeFormat('en-PH', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    timeZone: 'Asia/Manila'
  }).format(date)
}


function formatStatus(status: Gig['status']) {
  const labels: Record<Gig['status'], string> = {
    pending: 'Pending Review',
    approved: 'Approved',
    rejected: 'Rejected',
    cancelled: 'Cancelled'
  }


  return labels[status]
}


function getStatusClass(status: Gig['status']) {
  const classes: Record<Gig['status'], string> = {
    pending: 'status-amber',
    approved: 'status-green',
    rejected: 'status-red',
    cancelled: 'status-neutral'
  }


  return classes[status]
}


function getManilaToday() {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Manila',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit'
  }).formatToParts(new Date())


  const values = Object.fromEntries(
    parts.map(part => [part.type, part.value])
  )


  return `${values.year}-${values.month}-${values.day}`
}


function postNewGig() {
  navigateTo('/dashboard/gigs/create')
}


function openEditModal(gig: Gig) {
  actionError.value = ''
  successMessage.value = ''
  editingGig.value = gig


  editForm.title = gig.title
  editForm.description = gig.description
  editForm.category = gig.category
  editForm.min_budget = String(gig.min_budget)
  editForm.max_budget = String(gig.max_budget)
  editForm.deadline = gig.deadline.slice(0, 10)
}


function closeEditModal() {
  if (savingEdit.value) return


  editingGig.value = null
  actionError.value = ''
}


async function saveGigChanges() {
  if (!editingGig.value || savingEdit.value) return


  actionError.value = ''
  successMessage.value = ''


  const minBudget = Number(editForm.min_budget)
  const maxBudget = Number(editForm.max_budget)


  if (!editForm.title.trim() || !editForm.description.trim() || !editForm.category.trim()) {
    actionError.value = 'Please complete all required fields.'
    return
  }


  if (!Number.isFinite(minBudget) || minBudget <= 0) {
    actionError.value = 'Minimum budget must be greater than zero.'
    return
  }


  if (!Number.isFinite(maxBudget) || maxBudget <= 0) {
    actionError.value = 'Maximum budget must be greater than zero.'
    return
  }


  if (maxBudget < minBudget) {
    actionError.value = 'Maximum budget cannot be lower than minimum budget.'
    return
  }


  if (editForm.deadline <= getManilaToday()) {
    actionError.value = 'Deadline must be a future date.'
    return
  }


  const payload: GigUpdatePayload = {
    title: editForm.title.trim(),
    description: editForm.description.trim(),
    category: editForm.category.trim(),
    min_budget: minBudget,
    max_budget: maxBudget,
    deadline: editForm.deadline
  }


  savingEdit.value = true


  try {
    const updatedGig = await api<Gig>(
      `/api/gigs/${editingGig.value.id}`,
      {
        method: 'PUT',
        body: payload
      }
    )


    const index = gigs.value.findIndex(
      gig => gig.id === updatedGig.id
    )


    if (index !== -1) {
      gigs.value[index] = updatedGig
    }


    editingGig.value = null
    successMessage.value = 'Gig request updated successfully.'
  } catch (error: any) {
    actionError.value = getErrorMessage(error)
  } finally {
    savingEdit.value = false
  }
}


async function cancelGig(gig: Gig) {
  if (gig.status !== 'pending' || cancellingGigId.value !== null) return


  const confirmed = window.confirm(
    `Are you sure you want to cancel "${gig.title}"? This action cannot be undone through the current gig API.`
  )


  if (!confirmed) return


  actionError.value = ''
  successMessage.value = ''
  cancellingGigId.value = gig.id


  try {
    await api(`/api/gigs/${gig.id}/cancel`, {
      method: 'PATCH'
    })


    const target = gigs.value.find(item => item.id === gig.id)


    if (target) {
      target.status = 'cancelled'
    }


    successMessage.value = 'Gig request cancelled successfully.'
  } catch (error: any) {
    actionError.value = getErrorMessage(error)
  } finally {
    cancellingGigId.value = null
  }
}


function clearFilters() {
  searchQuery.value = ''
  selectedStatus.value = 'all'
  sortOrder.value = 'newest'
}


onMounted(fetchGigs)
</script>


<template>
  <DashboardLayout title="My Gig Requests">
    <div class="mx-auto max-w-6xl space-y-6">


      <!-- PAGE INTRODUCTION -->
      <section class="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h2 class="dashboard-heading text-xl font-bold text-[#172B52]">
            Your Posted Gigs
          </h2>
          <p class="mt-1 text-sm text-slate-500">
            Monitor and manage the gig requests you have submitted.
          </p>
        </div>


        <button
          type="button"
          @click="postNewGig"
          class="inline-flex items-center justify-center gap-2 rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-blue-700"
        >
          <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none"
            stroke="currentColor" stroke-width="2" stroke-linecap="round">
            <path d="M12 5v14M5 12h14" />
          </svg>
          Post a Gig
        </button>
      </section>


      <!-- FEEDBACK -->
      <div
        v-if="successMessage"
        class="rounded-lg border border-green-200 bg-green-50 px-4 py-3 text-sm text-green-700"
        role="status"
      >
        {{ successMessage }}
      </div>


      <div
        v-if="actionError"
        class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
        role="alert"
      >
        {{ actionError }}
      </div>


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
              <p class="summary-value">{{ totalGigs }}</p>
              <p class="summary-label">Total Posted Gigs</p>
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
              <p class="summary-value">{{ pendingGigs }}</p>
              <p class="summary-label">Pending Approval</p>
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
              <p class="summary-value">{{ approvedGigs }}</p>
              <p class="summary-label">Approved Gigs</p>
            </div>
          </div>
        </div>


        <div class="summary-card summary-red">
          <div class="summary-content">
            <div class="summary-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
                stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                <circle cx="12" cy="12" r="9" />
                <path d="m15 9-6 6m0-6 6 6" />
              </svg>
            </div>
            <div>
              <p class="summary-value">{{ rejectedGigs }}</p>
              <p class="summary-label">Rejected Gigs</p>
            </div>
          </div>
        </div>
      </section>


      <!-- SEARCH AND FILTERS -->
      <section class="form-section">
        <div>
          <h3 class="section-title text-base font-bold text-[#172B52]">
            Search & Filters
          </h3>
          <p class="mt-1 text-xs text-slate-500">
            Find and organize your posted gig requests.
          </p>
        </div>


        <div class="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-[1fr_190px_170px]">
          <div class="search-wrapper">
            <svg class="search-icon" viewBox="0 0 24 24" fill="none"
              stroke="currentColor" stroke-width="1.8" stroke-linecap="round">
              <circle cx="11" cy="11" r="7" />
              <path d="m16 16 4 4" />
            </svg>


            <input
              v-model="searchQuery"
              type="search"
              placeholder="Search title, category, or description..."
              class="filter-input search-input"
            />
          </div>


          <div class="select-wrapper">
            <select v-model="selectedStatus" class="filter-input">
              <option value="all">All Statuses</option>
              <option value="pending">Pending Review</option>
              <option value="approved">Approved</option>
              <option value="rejected">Rejected</option>
              <option value="cancelled">Cancelled</option>
            </select>


            <svg class="select-arrow" viewBox="0 0 24 24" fill="none"
              stroke="currentColor" stroke-width="2" stroke-linecap="round"
              stroke-linejoin="round" aria-hidden="true">
              <path d="m6 9 6 6 6-6" />
            </svg>
          </div>


          <div class="select-wrapper">
            <select v-model="sortOrder" class="filter-input">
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
      </section>


      <!-- GIG LISTINGS -->
      <section class="form-section">
        <div class="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
          <div>
            <h3 class="section-title text-base font-bold text-[#172B52]">
              Gig Listings
            </h3>
            <p class="mt-1 text-xs text-slate-500">
              Your gig requests and their current review status.
            </p>
          </div>


          <p v-if="!loading" class="text-xs text-slate-500">
            <span class="font-semibold text-slate-700">
              {{ filteredGigs.length }}
            </span>
            {{ filteredGigs.length === 1 ? 'gig found' : 'gigs found' }}
          </p>
        </div>


        <!-- LOADING -->
        <div
          v-if="loading"
          class="flex flex-col items-center justify-center py-16 text-center"
        >
          <div class="loading-spinner"></div>
          <p class="mt-4 text-sm font-medium text-slate-600">
            Loading your gig requests...
          </p>
        </div>


        <!-- FETCH ERROR -->
        <div
          v-else-if="loadError"
          class="mt-5 rounded-xl border border-red-200 bg-red-50 px-5 py-8 text-center"
        >
          <h4 class="text-sm font-bold text-red-800">
            Unable to load gig requests
          </h4>
          <p class="mt-2 text-xs leading-relaxed text-red-700">
            {{ loadError }}
          </p>
          <button
            type="button"
            @click="fetchGigs"
            class="mt-4 rounded-lg bg-red-600 px-4 py-2 text-xs font-semibold text-white hover:bg-red-700"
          >
            Try Again
          </button>
        </div>


        <!-- GIG LIST -->
        <div
          v-else-if="filteredGigs.length"
          class="mt-5 space-y-3"
        >
          <article
            v-for="gig in filteredGigs"
            :key="gig.id"
            class="gig-list-item rounded-xl border border-blue-200 bg-white p-5 transition duration-200 sm:p-6"
          >
            <div class="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
              <div class="min-w-0 flex-1">
                <div class="flex flex-wrap items-center gap-2">
                  <h4 class="gig-title text-sm font-bold text-[#172B52]">
                    {{ gig.title }}
                  </h4>


                  <span class="status-badge" :class="getStatusClass(gig.status)">
                    {{ formatStatus(gig.status) }}
                  </span>
                </div>


                <p class="mt-1 text-xs font-semibold text-blue-600">
                  {{ gig.category }}
                </p>


                <p class="mt-3 max-w-2xl text-xs leading-relaxed text-slate-600 whitespace-pre-line">
                  {{ gig.description }}
                </p>


                <div class="mt-4 flex flex-wrap gap-x-6 gap-y-3">
                  <div>
                    <p class="text-xs font-medium text-slate-400">Date Posted</p>
                    <p class="mt-1 text-xs font-semibold text-slate-700">
                      {{ formatDate(gig.created_at) }}
                    </p>
                  </div>


                  <div>
                    <p class="text-xs font-medium text-slate-400">Deadline</p>
                    <p class="mt-1 text-xs font-semibold text-slate-700">
                      {{ formatDate(gig.deadline) }}
                    </p>
                  </div>
                </div>
              </div>


              <div class="flex flex-col gap-3 border-t border-slate-100 pt-3 lg:w-52 lg:shrink-0 lg:border-0 lg:pt-0">
                <div>
                  <p class="text-xs font-medium text-slate-400">
                    Budget Range
                  </p>
                  <p class="mt-1 whitespace-nowrap text-sm font-bold text-[#172B52]">
                    {{ formatCurrency(gig.min_budget) }} to {{ formatCurrency(gig.max_budget) }}
                  </p>
                </div>


                <div v-if="gig.status === 'pending'" class="flex flex-wrap gap-2">
                  <button
                    type="button"
                    @click="openEditModal(gig)"
                    class="action-button action-edit"
                  >
                    Edit
                  </button>


                  <button
                    type="button"
                    :disabled="cancellingGigId === gig.id"
                    @click="cancelGig(gig)"
                    class="action-button action-cancel"
                  >
                    {{ cancellingGigId === gig.id ? 'Cancelling...' : 'Cancel Gig' }}
                  </button>
                </div>
              </div>
            </div>
          </article>
        </div>


        <!-- EMPTY STATE -->
        <div
          v-else
          class="mt-5 flex flex-col items-center justify-center px-5 py-12 text-center"
        >
          <div class="flex h-12 w-12 items-center justify-center rounded-xl bg-blue-50 text-blue-600">
            <svg class="h-6 w-6" viewBox="0 0 24 24" fill="none"
              stroke="currentColor" stroke-width="1.7" stroke-linecap="round">
              <rect x="3" y="4" width="18" height="16" rx="2" />
              <path d="M8 9h8M8 13h5" />
            </svg>
          </div>


          <h4 class="mt-3 text-sm font-bold text-[#172B52]">
            {{ gigs.length ? 'No matching gig requests' : 'No gig requests yet' }}
          </h4>


          <p class="mt-1 max-w-sm text-xs leading-relaxed text-slate-500">
            {{
              gigs.length
                ? 'Try changing your search terms or filters.'
                : 'Your posted gig requests will appear here after you submit your first gig.'
            }}
          </p>


          <button
            v-if="hasActiveFilters"
            type="button"
            @click="clearFilters"
            class="mt-4 text-xs font-semibold text-blue-600 hover:text-blue-800"
          >
            Clear Filters
          </button>


          <button
            v-else-if="!gigs.length"
            type="button"
            @click="postNewGig"
            class="mt-4 rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-blue-700"
          >
            Post Your First Gig
          </button>
        </div>
      </section>


      <!-- EDIT MODAL -->
      <Teleport to="body">
        <div
          v-if="editingGig"
          class="modal-overlay"
          @click.self="closeEditModal"
        >
          <section
            class="edit-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="edit-gig-title"
          >
            <div class="flex items-start justify-between gap-4 border-b border-slate-100 px-6 py-5">
              <div>
                <h3 id="edit-gig-title" class="text-lg font-bold text-[#172B52]">
                  Edit Gig Request
                </h3>
                <p class="mt-1 text-xs text-slate-500">
                  Update the details of your pending gig.
                </p>
              </div>


              <button
                type="button"
                :disabled="savingEdit"
                @click="closeEditModal"
                class="rounded-lg p-2 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
                aria-label="Close edit dialog"
              >
                <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none"
                  stroke="currentColor" stroke-width="2" stroke-linecap="round">
                  <path d="m18 6-12 12M6 6l12 12" />
                </svg>
              </button>
            </div>


            <form class="space-y-4 px-6 py-5" @submit.prevent="saveGigChanges">
              <div v-if="actionError" class="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
                {{ actionError }}
              </div>


              <div>
                <label for="edit-title" class="form-label">Gig Title</label>
                <input
                  id="edit-title"
                  v-model="editForm.title"
                  type="text"
                  minlength="5"
                  maxlength="150"
                  required
                  class="edit-input"
                />
                <p class="field-hint">5 to 150 characters.</p>
              </div>


              <div>
                <label for="edit-category" class="form-label">Category</label>
                <input
                  id="edit-category"
                  v-model="editForm.category"
                  type="text"
                  minlength="2"
                  maxlength="100"
                  required
                  class="edit-input"
                />
              </div>


              <div>
                <label for="edit-description" class="form-label">Description</label>
                <textarea
                  id="edit-description"
                  v-model="editForm.description"
                  minlength="20"
                  maxlength="10000"
                  rows="5"
                  required
                  class="edit-input resize-y"
                ></textarea>
                <p class="field-hint">20 to 10,000 characters.</p>
              </div>


              <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <label for="edit-min-budget" class="form-label">Minimum Budget (PHP)</label>
                  <input
                    id="edit-min-budget"
                    v-model="editForm.min_budget"
                    type="number"
                    min="0.01"
                    step="0.01"
                    required
                    class="edit-input"
                  />
                </div>


                <div>
                  <label for="edit-max-budget" class="form-label">Maximum Budget (PHP)</label>
                  <input
                    id="edit-max-budget"
                    v-model="editForm.max_budget"
                    type="number"
                    min="0.01"
                    step="0.01"
                    required
                    class="edit-input"
                  />
                </div>
              </div>


              <div>
                <label for="edit-deadline" class="form-label">Deadline</label>
                <input
                  id="edit-deadline"
                  v-model="editForm.deadline"
                  type="date"
                  :min="getManilaToday()"
                  required
                  class="edit-input"
                />
                <p class="field-hint">The deadline must be a future date in Philippine time.</p>
              </div>


              <div class="flex flex-col-reverse gap-2 border-t border-slate-100 pt-4 sm:flex-row sm:justify-end">
                <button
                  type="button"
                  :disabled="savingEdit"
                  @click="closeEditModal"
                  class="modal-secondary-button"
                >
                  Close
                </button>


                <button
                  type="submit"
                  :disabled="savingEdit"
                  class="modal-primary-button"
                >
                  {{ savingEdit ? 'Saving Changes...' : 'Save Changes' }}
                </button>
              </div>
            </form>
          </section>
        </div>
      </Teleport>


    </div>
  </DashboardLayout>
</template>


<style scoped>
.dashboard-heading,
.section-title,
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
  background: linear-gradient(110deg, #ffffff 0%, #fff1f1 100%);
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
  background: #fee9e7;
  color: #dc2626;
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


/* SECTIONS */
.form-section {
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  background: #ffffff;
  padding: 24px;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.035);
}


/* SEARCH AND FILTERS */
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


.filter-input:focus,
.edit-input:focus {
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


/* GIG LIST */
.gig-list-item {
  border-color: #bfdbfe;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.035);
}


.gig-list-item:hover {
  border-color: #60a5fa;
  box-shadow: 0 3px 10px rgba(37, 99, 235, 0.08);
}


/* STATUS BADGES */
.status-badge {
  display: inline-flex;
  width: fit-content;
  align-items: center;
  border: none;
  border-radius: 9999px;
  padding: 6px 14px;
  font-family: 'Inter', sans-serif;
  font-size: 11px;
  font-weight: 700;
  line-height: 1.4;
  white-space: nowrap;
}


.status-amber {
  background: #fffbeb;
  color: #a16207;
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


/* ACTION BUTTONS */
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


.action-button:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}


.action-edit {
  border-color: #bfdbfe;
  background: #eff6ff;
  color: #2563eb;
}


.action-edit:hover {
  background: #dbeafe;
}


.action-cancel {
  border-color: #fecaca;
  background: #fff1f2;
  color: #be123c;
}


.action-cancel:hover {
  background: #ffe4e6;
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


/* EDIT MODAL */
.modal-overlay {
  position: fixed;
  inset: 0;
  z-index: 100;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow-y: auto;
  background: rgba(15, 23, 42, 0.55);
  padding: 20px;
}


.edit-modal {
  width: 100%;
  max-width: 620px;
  max-height: calc(100vh - 40px);
  overflow-y: auto;
  border-radius: 16px;
  background: #ffffff;
  box-shadow: 0 20px 50px rgba(15, 23, 42, 0.2);
}


.form-label {
  display: block;
  margin-bottom: 7px;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  font-weight: 600;
  color: #334155;
}


.edit-input {
  box-sizing: border-box;
  display: block;
  width: 100%;
  min-height: 42px;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  background: #ffffff;
  padding: 10px 12px;
  color: #172b52;
  font-family: 'Inter', sans-serif;
  font-size: 13px;
  outline: none;
  transition: border-color 0.2s, box-shadow 0.2s;
}


.field-hint {
  margin-top: 5px;
  font-size: 11px;
  color: #94a3b8;
}


.modal-primary-button,
.modal-secondary-button {
  display: inline-flex;
  min-height: 40px;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  padding: 9px 16px;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 12px;
  font-weight: 600;
  transition: background-color 0.2s;
}


.modal-primary-button {
  background: #2563eb;
  color: #ffffff;
}


.modal-primary-button:hover {
  background: #1d4ed8;
}


.modal-secondary-button {
  border: 1px solid #cbd5e1;
  background: #ffffff;
  color: #475569;
}


.modal-secondary-button:hover {
  background: #f8fafc;
}


.modal-primary-button:disabled,
.modal-secondary-button:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}


/* RESPONSIVE */
@media (max-width: 640px) {
  .form-section {
    padding: 19px;
  }


  .modal-overlay {
    align-items: flex-start;
  }
}
</style>