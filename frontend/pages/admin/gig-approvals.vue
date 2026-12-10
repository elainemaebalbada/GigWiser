<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import DashboardLayout from '~/components/layout/DashboardLayout.vue'

definePageMeta({
  middleware: ['auth'],
  roles: ['admin']
})

const { api } = useApi()

interface Gig {
  id: number
  client_id: number
  client_full_name: string
  client_profile_picture_url: string | null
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

type ApprovalStatus = 'approved' | 'rejected'

const gigs = ref<Gig[]>([])
const isLoading = ref(true)
const errorMessage = ref('')
const successMessage = ref('')

const searchQuery = ref('')
const selectedCategory = ref('all')

const selectedGig = ref<Gig | null>(null)
const approvalAction = ref<ApprovalStatus | null>(null)
const isSubmitting = ref(false)

const formatCurrency = (amount: number | string) =>
  new Intl.NumberFormat('en-PH', {
    style: 'currency',
    currency: 'PHP',
    minimumFractionDigits: 2
  }).format(Number(amount) || 0)

const formatDate = (value: string) => {
  if (!value) return 'Not available'

  const date = new Date(`${value.slice(0, 10)}T00:00:00`)

  if (Number.isNaN(date.getTime())) return 'Not available'

  return new Intl.DateTimeFormat('en-PH', {
    month: 'short',
    day: 'numeric',
    year: 'numeric'
  }).format(date)
}

const formatDateTime = (value: string) => {
  if (!value) return 'Not available'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return 'Not available'

  return new Intl.DateTimeFormat('en-PH', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit'
  }).format(date)
}

const getErrorMessage = (error: any) => {
  const detail = error?.data?.detail || error?.response?._data?.detail

  if (Array.isArray(detail)) {
    return detail.map((item: any) => item.msg || 'Invalid request').join(', ')
  }

  return typeof detail === 'string'
    ? detail
    : 'Something went wrong. Please try again.'
}

async function loadPendingGigs() {
  isLoading.value = true
  errorMessage.value = ''
  successMessage.value = ''

  try {
    gigs.value = await api<Gig[]>('/api/admin/gigs/pending')
  } catch (error: any) {
    console.error('Pending gigs error:', error)
    errorMessage.value = getErrorMessage(error)
  } finally {
    isLoading.value = false
  }
}

const categories = computed(() =>
  [...new Set(gigs.value.map(gig => gig.category))]
    .sort((a, b) => a.localeCompare(b))
)

const filteredGigs = computed(() => {
  const query = searchQuery.value.trim().toLowerCase()

  return gigs.value.filter(gig => {
    const matchesSearch =
      !query ||
      gig.title.toLowerCase().includes(query) ||
      gig.description.toLowerCase().includes(query) ||
      gig.category.toLowerCase().includes(query) ||
      (gig.client_full_name || '').toLowerCase().includes(query)

    const matchesCategory =
      selectedCategory.value === 'all' ||
      gig.category === selectedCategory.value

    return matchesSearch && matchesCategory
  })
})

function openApprovalDialog(gig: Gig, action: ApprovalStatus) {
  selectedGig.value = gig
  approvalAction.value = action
}

function closeApprovalDialog() {
  if (isSubmitting.value) return

  selectedGig.value = null
  approvalAction.value = null
}

async function confirmApproval() {
  if (!selectedGig.value || !approvalAction.value) return

  const gig = selectedGig.value
  const action = approvalAction.value

  isSubmitting.value = true
  errorMessage.value = ''
  successMessage.value = ''

  try {
    await api<Gig>(`/api/admin/gigs/${gig.id}/approval`, {
      method: 'PATCH',
      body: { status: action }
    })

    gigs.value = gigs.value.filter(item => item.id !== gig.id)

    successMessage.value = action === 'approved'
      ? `"${gig.title}" has been approved successfully.`
      : `"${gig.title}" has been rejected.`

    selectedGig.value = null
    approvalAction.value = null
  } catch (error: any) {
    console.error('Gig approval error:', error)
    errorMessage.value = getErrorMessage(error)
  } finally {
    isSubmitting.value = false
  }
}

onMounted(loadPendingGigs)
</script>

<template>
  <DashboardLayout
    title="Gig Approvals"
    description="Review and manage gig submissions from clients."
  >
    <div class="approval-page">

      <!-- PAGE INTRODUCTION -->
      <section class="page-intro">
        <div>
          <h2 class="section-heading">
            Review Client Submissions
          </h2>

          <p>
            Review client-submitted gigs, check their details, and decide
            which projects meet GigWiser's requirements before they become
            available on the platform.
          </p>
        </div>
      </section>

      <!-- SUCCESS MESSAGE -->
      <div
        v-if="successMessage"
        class="feedback-message success-message"
        role="status"
      >
        <span class="feedback-icon success-icon">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="m5 12 4 4L19 6" />
          </svg>
        </span>

        <p>{{ successMessage }}</p>

        <button
          type="button"
          @click="successMessage = ''"
          aria-label="Dismiss success message"
          class="dismiss-button"
        >
          ✕
        </button>
      </div>

      <!-- ERROR MESSAGE -->
      <div
        v-if="errorMessage"
        class="feedback-message error-message"
        role="alert"
      >
        <div class="error-content">
          <p class="feedback-title">
            Unable to load or update submissions
          </p>

          <p class="feedback-description">
            {{ errorMessage }}
          </p>
        </div>

        <button
          type="button"
          @click="loadPendingGigs"
          class="retry-button"
        >
          Try Again
        </button>
      </div>

      <!-- SUMMARY CARDS -->
      <section class="summary-grid">

        <!-- PENDING SUBMISSIONS -->
        <article
          class="summary-card"
          style="--card-color: #D97706; --card-tint: #FFFBEB;"
        >
          <div class="summary-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <circle cx="12" cy="12" r="9" />
              <path d="M12 7v5l3 2" />
            </svg>
          </div>

          <div class="summary-content">
            <p class="summary-value">{{ gigs.length }}</p>
            <p class="summary-label">Pending Submissions</p>
            <p class="summary-description">Gigs awaiting your review</p>
          </div>
        </article>

        <!-- CATEGORIES REPRESENTED -->
        <article
          class="summary-card"
          style="--card-color: #7C3AED; --card-tint: #F5F3FF;"
        >
          <div class="summary-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <rect x="3" y="4" width="7" height="7" rx="1.5" />
              <rect x="14" y="4" width="7" height="7" rx="1.5" />
              <rect x="3" y="15" width="7" height="6" rx="1.5" />
              <rect x="14" y="15" width="7" height="6" rx="1.5" />
            </svg>
          </div>

          <div class="summary-content">
            <p class="summary-value">{{ categories.length }}</p>
            <p class="summary-label">Categories Represented</p>
            <p class="summary-description">Across pending submissions</p>
          </div>
        </article>

      </section>

      <!-- SEARCH AND FILTER -->
      <section class="filter-panel">
        <div class="filter-controls">

          <div class="search-wrapper">
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              stroke-linecap="round"
              stroke-linejoin="round"
              class="search-icon"
              aria-hidden="true"
            >
              <circle cx="11" cy="11" r="7" />
              <path d="m20 20-4-4" />
            </svg>

            <input
              v-model="searchQuery"
              type="text"
              placeholder="Search gig title, client name, description..."
              class="filter-input search-input"
            />
          </div>

          <div class="category-select-wrapper">
            <select
              v-model="selectedCategory"
              class="filter-input category-select"
              aria-label="Filter by category"
            >
              <option value="all">All Categories</option>

              <option
                v-for="category in categories"
                :key="category"
                :value="category"
              >
                {{ category }}
              </option>
            </select>

            <svg
              class="category-select-arrow"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <path d="m6 9 6 6 6-6" />
            </svg>
          </div>

        </div>
      </section>

      <!-- SUBMISSIONS HEADER AND REFRESH -->
      <section class="submissions-heading">
        <div>
          <h3 class="section-heading">
            Pending Gig Submissions
          </h3>

          <p class="results-count">
            {{ filteredGigs.length }}
            result{{ filteredGigs.length === 1 ? '' : 's' }}
          </p>
        </div>

        <button
          type="button"
          @click="loadPendingGigs"
          :disabled="isLoading"
          class="refresh-button"
        >
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="1.8"
            stroke-linecap="round"
            stroke-linejoin="round"
            :class="{ 'animate-spin': isLoading }"
          >
            <path d="M20 7v5h-5" />
            <path d="M4 17v-5h5" />
            <path d="M5.6 9a7 7 0 0 1 11.9-2L20 12M4 12l2.5 5a7 7 0 0 0 11.9-2" />
          </svg>

          {{ isLoading ? 'Refreshing...' : 'Refresh Submissions' }}
        </button>
      </section>

      <!-- LOADING -->
      <section
        v-if="isLoading && gigs.length === 0"
        class="loading-list"
      >
        <div
          v-for="item in 3"
          :key="item"
          class="loading-card"
        ></div>
      </section>

      <!-- EMPTY -->
      <section
        v-else-if="!isLoading && gigs.length === 0 && !errorMessage"
        class="empty-panel"
      >
        <div class="empty-icon empty-success">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
            <path d="m5 12 4 4L19 6" />
          </svg>
        </div>

        <h3 class="section-heading empty-title">
          You're all caught up
        </h3>

        <p class="empty-description">
          There are no pending gig submissions to review right now.
        </p>
      </section>

      <!-- NO SEARCH RESULTS -->
      <section
        v-else-if="!isLoading && filteredGigs.length === 0"
        class="empty-panel"
      >
        <div class="empty-icon empty-neutral">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
            <circle cx="11" cy="11" r="7" />
            <path d="m20 20-4-4" />
          </svg>
        </div>

        <h3 class="section-heading empty-title">
          No matching submissions
        </h3>

        <p class="empty-description">
          Try changing your search or category filter.
        </p>

        <button
          type="button"
          @click="searchQuery = ''; selectedCategory = 'all'"
          class="clear-filters-button"
        >
          Clear filters
        </button>
      </section>

      <!-- GIG SUBMISSIONS -->
      <section v-else class="gig-list">
        <article
          v-for="gig in filteredGigs"
          :key="gig.id"
          class="gig-card"
        >
          <div class="gig-card-content">

            <!-- GIG TITLE -->
            <div class="gig-heading">
              <div class="gig-heading-main">

                <div class="gig-tags">
                  <span class="category-tag">
                    {{ gig.category }}
                  </span>

                  <span class="pending-tag">
                    <span class="pending-dot"></span>
                    Pending review
                  </span>
                </div>

                <h4 class="section-heading gig-title">
                  {{ gig.title }}
                </h4>

                <p class="submission-date">
                  Submitted {{ formatDateTime(gig.created_at) }}
                </p>
              </div>

              <span class="gig-reference">
                Reference #{{ gig.id }}
              </span>
            </div>

            <!-- CLIENT -->
            <div class="client-information">
              <img
                v-if="gig.client_profile_picture_url"
                :src="gig.client_profile_picture_url"
                :alt="`${gig.client_full_name}'s profile picture`"
                class="client-avatar"
              />

              <div
                v-else
                class="client-avatar client-avatar-fallback"
              >
                {{ gig.client_full_name?.charAt(0)?.toUpperCase() || 'C' }}
              </div>

              <div class="client-details">
                <p class="client-label">Submitted by</p>
                <p class="client-name">
                  {{ gig.client_full_name }}
                </p>
              </div>
            </div>

            <!-- DESCRIPTION -->
            <div class="description-section">
              <p class="content-label">Gig Description</p>

              <p class="gig-description">
                {{ gig.description }}
              </p>
            </div>

            <!-- DETAILS -->
            <div class="gig-details">
              <div>
                <p class="detail-label">Budget Range</p>

                <p class="detail-value budget-value">
                  {{ formatCurrency(gig.min_budget) }}
                  <span>to</span>
                  {{ formatCurrency(gig.max_budget) }}
                </p>
              </div>

              <div>
                <p class="detail-label">Project Deadline</p>

                <p class="detail-value">
                  {{ formatDate(gig.deadline) }}
                </p>
              </div>
            </div>

            <!-- ACTIONS -->
            <div class="gig-actions">
              <button
                type="button"
                @click="openApprovalDialog(gig, 'rejected')"
                class="action-button reject-button"
              >
                Reject Gig
              </button>

              <button
                type="button"
                @click="openApprovalDialog(gig, 'approved')"
                class="action-button approve-button"
              >
                Approve Gig

                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                >
                  <path d="m5 12 4 4L19 6" />
                </svg>
              </button>
            </div>

          </div>
        </article>
      </section>

      <!-- CONFIRMATION DIALOG -->
      <Teleport to="body">
        <div
          v-if="selectedGig && approvalAction"
          class="modal-backdrop"
          @click.self="closeApprovalDialog"
        >
          <section
            class="approval-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="approval-dialog-title"
          >
            <div class="modal-content">

              <div
                class="modal-icon"
                :class="approvalAction === 'approved'
                  ? 'modal-icon-approve'
                  : 'modal-icon-reject'"
              >
                <svg
                  v-if="approvalAction === 'approved'"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                >
                  <path d="m5 12 4 4L19 6" />
                </svg>

                <svg
                  v-else
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                >
                  <path d="M18 6 6 18M6 6l12 12" />
                </svg>
              </div>

              <h3
                id="approval-dialog-title"
                class="section-heading modal-title"
              >
                {{ approvalAction === 'approved' ? 'Approve this gig?' : 'Reject this gig?' }}
              </h3>

              <p class="modal-description">
                You are about to
                <span class="modal-emphasis">{{ approvalAction }}</span>
                the gig
                <span class="modal-emphasis">"{{ selectedGig.title }}"</span>
                submitted by
                <span class="modal-emphasis">{{ selectedGig.client_full_name }}</span>.
              </p>

              <div class="modal-reference">
                <p>Gig reference</p>
                <span>#{{ selectedGig.id }}</span>
              </div>

              <!-- MODAL ACTIONS -->
              <div class="modal-actions">
                <button
                  type="button"
                  @click="closeApprovalDialog"
                  :disabled="isSubmitting"
                  class="modal-button cancel-button"
                >
                  Cancel
                </button>

                <button
                  type="button"
                  @click="confirmApproval"
                  :disabled="isSubmitting"
                  class="modal-button confirm-button"
                  :class="approvalAction === 'approved'
                    ? 'confirm-approve'
                    : 'confirm-reject'"
                >
                  {{
                    isSubmitting
                      ? 'Processing...'
                      : approvalAction === 'approved'
                        ? 'Confirm Approval'
                        : 'Confirm Rejection'
                  }}
                </button>
              </div>

            </div>
          </section>
        </div>
      </Teleport>

    </div>
  </DashboardLayout>
</template>

<style scoped>
.approval-page {
  display: flex;
  min-height: 100%;
  flex-direction: column;
  gap: 20px;
  color: #172B52;
  background:
    radial-gradient(circle at 94% 3%, rgba(37, 99, 235, 0.055), transparent 22rem),
    radial-gradient(circle at 2% 42%, rgba(59, 130, 246, 0.035), transparent 18rem),
    #EEF4FC;
}

.section-heading {
  font-family: 'Plus Jakarta Sans', sans-serif;
}

/* PAGE INTRODUCTION */
.page-intro h2 {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 20px;
  font-weight: 700;
  color: #172B52;
}

.page-intro p {
  margin-top: 4px;
  font-size: 14px;
  line-height: normal;
  color: #64748B;
}

/* FEEDBACK MESSAGES */
.feedback-message {
  display: flex;
  align-items: center;
  gap: 12px;
  border: 1px solid;
  border-radius: 10px;
  padding: 12px 15px;
}

.success-message {
  border-color: #A7F3D0;
  background: #ECFDF5;
  color: #065F46;
}

.error-message {
  justify-content: space-between;
  border-color: #FECACA;
  background: #FEF2F2;
  color: #991B1B;
}

.feedback-icon {
  display: flex;
  width: 32px;
  height: 32px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
}

.feedback-icon svg {
  width: 16px;
  height: 16px;
}

.success-icon {
  background: #D1FAE5;
  color: #047857;
}

.success-message > p {
  flex: 1;
  font-size: 12px;
  font-weight: 600;
}

.dismiss-button {
  padding: 4px;
  color: #047857;
  transition: color 0.2s ease;
}

.dismiss-button:hover {
  color: #064E3B;
}

.feedback-title {
  font-size: 12px;
  font-weight: 700;
}

.feedback-description {
  margin-top: 4px;
  font-size: 11px;
  color: #B91C1C;
}

.retry-button {
  flex-shrink: 0;
  border-radius: 7px;
  background: #B91C1C;
  padding: 9px 14px;
  color: white;
  font-size: 11px;
  font-weight: 700;
  transition: background 0.2s ease;
}

.retry-button:hover {
  background: #991B1B;
}

/* SUMMARY CARDS */
.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.summary-card {
  position: relative;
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

.summary-card::before {
  position: absolute;
  right: -20px;
  bottom: -42px;
  width: 145px;
  height: 100px;
  border-radius: 50%;
  background: var(--card-color);
  opacity: 0.045;
  transform: rotate(-20deg);
  content: '';
  pointer-events: none;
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
  transform: rotate(-25deg);
  content: '';
  pointer-events: none;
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
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 20px;
  font-weight: 700;
  letter-spacing: -0.025em;
  line-height: 1.2;
  color: #172B52;
}

.summary-label {
  margin-top: 2px;
  font-size: 11px;
  font-weight: 600;
  color: #475569;
}

.summary-description {
  margin-top: 4px;
  font-size: 10px;
  color: #64748B;
}

/* SEARCH AND FILTER */
.filter-panel,
.gig-card,
.empty-panel {
  border: 1px solid #E2E8F0;
  border-radius: 12px;
  background: white;
  box-shadow: 0 3px 12px rgba(23, 43, 82, 0.035);
}

.filter-panel {
  padding: 14px;
}

.filter-controls {
  display: flex;
  align-items: center;
  gap: 12px;
}

.search-wrapper {
  position: relative;
  flex: 1;
  min-width: 0;
}

.search-icon {
  position: absolute;
  top: 50%;
  left: 14px;
  width: 16px;
  height: 16px;
  color: #94A3B8;
  transform: translateY(-50%);
  pointer-events: none;
}

.filter-input {
  min-height: 40px;
  border: 1px solid #DCE4EF;
  border-radius: 8px;
  outline: none;
  background: #FFFFFF;
  padding: 0 12px;
  color: #405574;
  font-family: inherit;
  font-size: 11px;
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.filter-input:focus {
  border-color: #60A5FA;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}

.filter-input::placeholder {
  color: #94A3B8;
}

.search-input {
  width: 100%;
  padding-left: 40px;
}

.category-select-wrapper {
  position: relative;
  width: 190px;
  flex-shrink: 0;
}

.category-select {
  width: 100%;
  appearance: none;
  -webkit-appearance: none;
  padding-right: 36px;
  cursor: pointer;
}

.category-select-arrow {
  position: absolute;
  top: 50%;
  right: 12px;
  width: 14px;
  height: 14px;
  color: #405574;
  pointer-events: none;
  transform: translateY(-50%);
}

/* SUBMISSIONS HEADER */
.submissions-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.submissions-heading h3 {
  font-size: 15px;
  font-weight: 700;
  color: #172B52;
}

.results-count {
  margin-top: 4px;
  font-size: 11px;
  color: #64748B;
}

.refresh-button {
  display: inline-flex;
  min-height: 38px;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border: 1px solid #DCE4EF;
  border-radius: 8px;
  background: white;
  padding: 0 13px;
  color: #172B52;
  font-size: 11px;
  font-weight: 700;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
  transition: border-color 0.2s ease, background 0.2s ease;
}

.refresh-button:hover:not(:disabled) {
  border-color: #BFDBFE;
  background: #EFF6FF;
}

.refresh-button:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.refresh-button svg {
  width: 15px;
  height: 15px;
}

/* LOADING */
.loading-list,
.gig-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.loading-card {
  height: 220px;
  border: 1px solid #E2E8F0;
  border-radius: 12px;
  background: white;
  animation: pulse 1.5s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
  }

  50% {
    opacity: 0.55;
  }
}

/* GIG CARDS */
.gig-card {
  overflow: hidden;
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.gig-card:hover {
  border-color: #CBDCF2;
  box-shadow: 0 8px 20px rgba(23, 43, 82, 0.065);
}

.gig-card-content {
  padding: 20px;
}

.gig-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
}

.gig-heading-main {
  min-width: 0;
}

.gig-tags {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 7px;
  margin-bottom: 11px;
}

.category-tag,
.pending-tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  border-radius: 5px;
  padding: 5px 9px;
  font-size: 10px;
  font-weight: 700;
}

.category-tag {
  background: #EEF4FC;
  color: #174A8B;
}

.pending-tag {
  background: #FFFBEB;
  color: #A16207;
}

.pending-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #F59E0B;
}

.gig-title {
  font-size: 17px;
  font-weight: 700;
  line-height: 1.4;
  color: #172B52;
  overflow-wrap: anywhere;
}

.submission-date {
  margin-top: 6px;
  font-size: 10px;
  color: #94A3B8;
}

.gig-reference {
  flex-shrink: 0;
  border-radius: 7px;
  background: #F8FAFC;
  padding: 8px 10px;
  color: #64748B;
  font-size: 10px;
}

/* CLIENT */
.client-information {
  display: flex;
  align-items: center;
  gap: 11px;
  margin-top: 17px;
  border: 1px solid #E9EEF5;
  border-radius: 9px;
  background: #F8FAFD;
  padding: 11px;
}

.client-avatar {
  width: 42px;
  height: 42px;
  flex-shrink: 0;
  border: 1px solid #E2E8F0;
  border-radius: 50%;
  object-fit: cover;
}

.client-avatar-fallback {
  display: flex;
  align-items: center;
  justify-content: center;
  border-color: transparent;
  background: #E4EDF9;
  color: #174A8B;
  font-size: 14px;
  font-weight: 700;
}

.client-details {
  min-width: 0;
}

.client-label {
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #94A3B8;
}

.client-name {
  overflow: hidden;
  margin-top: 3px;
  color: #172B52;
  font-size: 12px;
  font-weight: 700;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* DESCRIPTION */
.description-section {
  margin-top: 17px;
}

.content-label {
  margin-bottom: 7px;
  color: #172B52;
  font-size: 11px;
  font-weight: 700;
}

.gig-description {
  display: -webkit-box;
  overflow: hidden;
  color: #526783;
  font-size: 12px;
  line-height: 1.7;
  white-space: pre-line;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 4;
}

/* GIG DETAILS */
.gig-details {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
  margin-top: 17px;
  border-top: 1px solid #EEF2F7;
  padding-top: 16px;
}

.detail-label {
  color: #94A3B8;
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.detail-value {
  margin-top: 5px;
  color: #172B52;
  font-size: 12px;
  font-weight: 700;
}

.budget-value {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 5px;
}

.budget-value span {
  color: #94A3B8;
  font-weight: 400;
}

/* ACTION BUTTONS */
.gig-actions {
  display: flex;
  justify-content: flex-end;
  gap: 9px;
  margin-top: 17px;
  border-top: 1px solid #EEF2F7;
  padding-top: 14px;
}

.action-button {
  display: inline-flex;
  min-height: 38px;
  align-items: center;
  justify-content: center;
  gap: 7px;
  border-radius: 8px;
  padding: 0 14px;
  font-size: 11px;
  font-weight: 700;
  transition: background 0.2s ease, border-color 0.2s ease, transform 0.2s ease;
}

.action-button:active {
  transform: translateY(1px);
}

.reject-button {
  border: 1px solid #FECDD3;
  background: white;
  color: #BE123C;
}

.reject-button:hover {
  border-color: #FDA4AF;
  background: #FFF1F2;
}

.approve-button {
  border: 1px solid #2563EB;
  background: #2563EB;
  color: white;
  box-shadow: 0 1px 3px rgba(37, 99, 235, 0.15);
}

.approve-button:hover {
  border-color: #1D4ED8;
  background: #1D4ED8;
}

.action-button svg {
  width: 15px;
  height: 15px;
}

/* EMPTY STATE */
.empty-panel {
  padding: 48px 20px;
  text-align: center;
}

.empty-icon {
  display: flex;
  width: 60px;
  height: 60px;
  align-items: center;
  justify-content: center;
  margin: 0 auto;
  border-radius: 50%;
}

.empty-icon svg {
  width: 29px;
  height: 29px;
}

.empty-success {
  background: #ECFDF5;
  color: #059669;
}

.empty-neutral {
  background: #F1F5F9;
  color: #64748B;
}

.empty-title {
  margin-top: 16px;
  color: #172B52;
  font-size: 16px;
  font-weight: 700;
}

.empty-description {
  margin-top: 7px;
  color: #64748B;
  font-size: 12px;
}

.clear-filters-button {
  margin-top: 14px;
  color: #2563EB;
  font-size: 11px;
  font-weight: 700;
  transition: color 0.2s ease;
}

.clear-filters-button:hover {
  color: #1D4ED8;
}

/* CONFIRMATION MODAL */
.modal-backdrop {
  position: fixed;
  z-index: 1000;
  display: flex;
  align-items: center;
  justify-content: center;
  inset: 0;
  background: rgba(15, 23, 42, 0.55);
  padding: 16px;
  backdrop-filter: blur(3px);
}

.approval-modal {
  width: 100%;
  max-width: 430px;
  overflow: hidden;
  border: 1px solid rgba(226, 232, 240, 0.8);
  border-radius: 14px;
  background: white;
  box-shadow: 0 20px 50px rgba(15, 23, 42, 0.2);
}

.modal-content {
  padding: 24px;
}

.modal-icon {
  display: flex;
  width: 46px;
  height: 46px;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
}

.modal-icon svg {
  width: 23px;
  height: 23px;
}

.modal-icon-approve {
  background: #ECFDF5;
  color: #059669;
}

.modal-icon-reject {
  background: #FFF1F2;
  color: #E11D48;
}

.modal-title {
  margin-top: 17px;
  color: #172B52;
  font-size: 18px;
  font-weight: 700;
}

.modal-description {
  margin-top: 9px;
  color: #64748B;
  font-size: 12px;
  line-height: 1.7;
}

.modal-emphasis {
  color: #334155;
  font-weight: 700;
}

.modal-reference {
  margin-top: 16px;
  border: 1px solid #EEF2F7;
  border-radius: 8px;
  background: #F8FAFC;
  padding: 11px 13px;
}

.modal-reference p {
  color: #64748B;
  font-size: 10px;
}

.modal-reference span {
  display: block;
  margin-top: 4px;
  color: #172B52;
  font-size: 12px;
  font-weight: 700;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 9px;
  margin-top: 22px;
}

.modal-button {
  display: inline-flex;
  min-height: 40px;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  padding: 0 15px;
  font-size: 11px;
  font-weight: 700;
  transition: background 0.2s ease, border-color 0.2s ease;
}

.modal-button:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.cancel-button {
  min-width: 90px;
  border: 1px solid #DCE4EF;
  background: white;
  color: #475569;
}

.cancel-button:hover:not(:disabled) {
  background: #F8FAFC;
}

.confirm-button {
  min-width: 145px;
  color: white;
}

.confirm-approve {
  background: #059669;
}

.confirm-approve:hover:not(:disabled) {
  background: #047857;
}

.confirm-reject {
  background: #E11D48;
}

.confirm-reject:hover:not(:disabled) {
  background: #BE123C;
}

/* FOCUS STATES */
button:focus-visible,
input:focus-visible,
select:focus-visible {
  outline: 2px solid #3B82F6;
  outline-offset: 2px;
}

/* RESPONSIVE */
@media (max-width: 700px) {
  .filter-controls {
    flex-direction: column;
    align-items: stretch;
  }

  .category-select-wrapper {
    width: 100%;
  }

  .gig-card-content {
    padding: 17px;
  }
}

@media (max-width: 640px) {
  .approval-page {
    gap: 16px;
  }

  .summary-grid {
    grid-template-columns: 1fr;
  }

  .submissions-heading {
    align-items: flex-start;
  }

  .refresh-button {
    padding: 0 10px;
  }

  .gig-heading {
    flex-direction: column;
  }

  .gig-reference {
    align-self: flex-start;
  }

  .gig-actions {
    flex-direction: column-reverse;
  }

  .action-button {
    width: 100%;
  }

  .error-message {
    align-items: flex-start;
    flex-direction: column;
  }

  .modal-actions {
    flex-direction: column-reverse;
  }

  .modal-button {
    width: 100%;
  }
}

@media (max-width: 420px) {
  .gig-details {
    grid-template-columns: 1fr;
    gap: 13px;
  }

  .submissions-heading {
    flex-direction: column;
  }

  .refresh-button {
    width: 100%;
  }
}

/* REDUCED MOTION */
@media (prefers-reduced-motion: reduce) {
  .summary-card,
  .gig-card,
  .action-button,
  .filter-input,
  .refresh-button {
    transition: none;
  }

  .summary-card:hover {
    transform: none;
  }

  .loading-card {
    animation: none;
  }
}
</style>