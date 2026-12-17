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


const route = useRoute()
const { api } = useApi()
const { isClient } = useAuth()


const contract = ref<Contract | null>(null)
const payment = ref<Payment | null>(null)
const loading = ref(true)
const errorMessage = ref('')
const actionError = ref('')
const successMessage = ref('')
const submitting = ref(false)
const deliverableUrl = ref('')


const contractId = computed(() => Number(route.params.id))


const canSubmitDeliverable = computed(() => {
  return (
    !isClient.value &&
    (
      contract.value?.status === 'funded' ||
      contract.value?.status === 'submitted'
    )
  )
})


const isResubmission = computed(() => {
  return contract.value?.status === 'submitted'
})


async function fetchContract() {
  loading.value = true
  errorMessage.value = ''


  try {
    if (!Number.isInteger(contractId.value) || contractId.value <= 0) {
      throw new Error('Invalid contract ID.')
    }


    const [contractData, paymentData] = await Promise.all([
      api<Contract[]>('/api/contracts/my-contracts'),
      api<Payment[]>('/api/payments/my-payments')
    ])


    contract.value =
      contractData.find(item => item.id === contractId.value) ?? null


    payment.value = contract.value
      ? paymentData.find(item => item.contract_id === contract.value!.id) ?? null
      : null


    if (contract.value?.deliverable_url) {
      deliverableUrl.value = contract.value.deliverable_url
    }
  } catch (error: unknown) {
    const apiError = error as {
      data?: { detail?: string }
      message?: string
    }


    errorMessage.value =
      apiError.data?.detail ||
      apiError.message ||
      'Unable to load this contract.'
  } finally {
    loading.value = false
  }
}


onMounted(fetchContract)


function getErrorMessage(error: unknown) {
  const apiError = error as {
    data?: { detail?: string }
    message?: string
  }


  return apiError.data?.detail ||
    apiError.message ||
    'The request could not be completed. Please try again.'
}


async function submitDeliverable() {
  if (!contract.value || !canSubmitDeliverable.value) return


  actionError.value = ''
  successMessage.value = ''


  const url = deliverableUrl.value.trim()


  if (!url) {
    actionError.value = 'Please enter your deliverable link.'
    return
  }


  if (!url.startsWith('https://')) {
    actionError.value = 'The deliverable link must use HTTPS.'
    return
  }


  const wasResubmission = contract.value.status === 'submitted'


  submitting.value = true


  try {
    const updatedContract = await api<Contract>(
      `/api/contracts/${contract.value.id}/submit`,
      {
        method: 'POST',
        body: {
          deliverable_url: url
        }
      }
    )


    contract.value = {
      ...contract.value,
      status: updatedContract.status,
      deliverable_url: updatedContract.deliverable_url,
      submitted_at: updatedContract.submitted_at,
      approved_at: updatedContract.approved_at,
      ready_for_payout_at: updatedContract.ready_for_payout_at,
      paid_out_at: updatedContract.paid_out_at,
      updated_at: updatedContract.updated_at
    }


    deliverableUrl.value = updatedContract.deliverable_url ?? url


    successMessage.value = wasResubmission
      ? 'Your revised deliverable has been submitted successfully. The client can now review the updated link.'
      : 'Your deliverable has been submitted successfully. The client can now review your work.'
  } catch (error: unknown) {
    actionError.value = getErrorMessage(error)
  } finally {
    submitting.value = false
  }
}


async function approveDeliverable() {
  if (!contract.value || contract.value.status !== 'submitted') return


  const confirmed = window.confirm(
    'Are you sure you want to approve this deliverable? This will mark the contract as approved and send it to the administrator review stage.'
  )


  if (!confirmed) return


  actionError.value = ''
  successMessage.value = ''
  submitting.value = true


  try {
    const updatedContract = await api<Contract>(
      `/api/contracts/${contract.value.id}/approve`,
      {
        method: 'PATCH'
      }
    )


    contract.value = {
      ...contract.value,
      status: updatedContract.status,
      deliverable_url: updatedContract.deliverable_url,
      submitted_at: updatedContract.submitted_at,
      approved_at: updatedContract.approved_at,
      ready_for_payout_at: updatedContract.ready_for_payout_at,
      paid_out_at: updatedContract.paid_out_at,
      updated_at: updatedContract.updated_at
    }


    successMessage.value =
      'Deliverable approved. The contract is now awaiting administrator review.'
  } catch (error: unknown) {
    actionError.value = getErrorMessage(error)
  } finally {
    submitting.value = false
  }
}


function goBack() {
  navigateTo('/dashboard/contracts')
}


function formatCurrency(amount: number | string) {
  return `₱${new Intl.NumberFormat('en-PH', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(Number(amount))}`
}


function formatDate(date: string | null) {
  if (!date) return 'Not available'


  return new Date(date).toLocaleDateString('en-PH', {
    year: 'numeric',
    month: 'long',
    day: 'numeric'
  })
}


function formatDateTime(date: string | null | undefined) {
  if (!date) return 'Not available'


  return new Date(date).toLocaleString('en-PH', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit'
  })
}


function formatStatus(status: string) {
  return status
    .replace(/_/g, ' ')
    .replace(/\b\w/g, character => character.toUpperCase())
}


const otherParty = computed(() => {
  if (!contract.value) return null


  return isClient.value
    ? contract.value.freelancer
    : contract.value.client
})


const otherPartyLabel = computed(() => {
  return isClient.value ? 'Freelancer' : 'Client'
})


function getInitials(name: string | null | undefined) {
  if (!name?.trim()) return '?'


  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map(part => part.charAt(0).toUpperCase())
    .join('')
}


const progressSteps = [
  { status: 'funded', label: 'Funded' },
  { status: 'submitted', label: 'Submitted' },
  { status: 'approved', label: 'Approved' },
  { status: 'ready_for_payout', label: 'Ready for Payout' },
  { status: 'paid_out', label: 'Paid Out' }
] as const


const currentProgressIndex = computed(() => {
  if (!contract.value) return -1


  return progressSteps.findIndex(
    step => step.status === contract.value!.status
  )
})


function isStepComplete(index: number) {
  return index < currentProgressIndex.value
    || (contract.value?.status === 'paid_out' && index === currentProgressIndex.value)
}

function getStepClass(index: number) {
  if (isStepComplete(index)) return 'step-complete'
  if (index === currentProgressIndex.value) return 'step-current'
  return 'step-pending'
}


function getContractStatusClass(status: string) {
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


function getPaymentStatusClass(status: string) {
  if (status === 'paid') return 'status-green'
  if (status === 'expired') return 'status-red'
  return 'status-amber'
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
</script>


<template>
  <DashboardLayout title="Contract Details">
    <div class="mx-auto max-w-6xl space-y-6">


      <!-- Navigation links -->
      <div class="flex flex-wrap items-center justify-between gap-4">
        <button type="button" class="back-button" @click="goBack">
          <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="m15 18-6-6 6-6" />
          </svg>
          Back to Contracts
        </button>


        <NuxtLink
          :to="`/dashboard/tickets/${contractId}`"
          class="thread-link"
        >
          Open Gig Ticket Thread
          <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="m9 18 6-6-6-6" />
          </svg>
        </NuxtLink>
      </div>


      <section v-if="loading" class="content-card py-16 text-center">
        <div class="loading-spinner mx-auto"></div>
        <p class="mt-4 text-sm font-semibold text-[#172B52]">
          Loading contract details...
        </p>
      </section>


      <section v-else-if="errorMessage" class="content-card py-12 text-center">
        <h2 class="text-lg font-bold text-[#172B52]">Unable to Load Contract</h2>
        <p class="mt-2 text-sm text-red-600">{{ errorMessage }}</p>
        <button type="button" class="primary-button mt-5" @click="fetchContract">
          Try Again
        </button>
      </section>


      <section v-else-if="!contract" class="content-card py-16 text-center">
        <div class="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-slate-100">
          <svg class="h-7 w-7 text-slate-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
            <circle cx="12" cy="12" r="9" />
            <path stroke-linecap="round" d="M12 8v5m0 3h.01" />
          </svg>
        </div>


        <h2 class="mt-4 text-lg font-bold text-[#172B52]">Contract Not Found</h2>
        <p class="mt-2 text-sm text-slate-500">
          This contract does not exist or does not belong to your account.
        </p>
        <button type="button" class="primary-button mt-5" @click="goBack">
          Back to Contracts
        </button>
      </section>


      <template v-else>
        <!-- Contract header -->
        <section class="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <p class="text-xs font-bold uppercase tracking-wider text-blue-600">
              Contract #{{ contract.id }}
            </p>


            <h1 class="mt-2 text-2xl font-extrabold text-[#172B52] sm:text-3xl">
              Contract Details
            </h1>


            <p class="mt-2 text-sm font-semibold text-slate-600">
              {{ contract.gig?.title || `Gig #${contract.gig_id}` }}
            </p>


            <p class="mt-1 text-xs text-slate-500">
              {{ contract.gig?.category || 'Uncategorized' }}
              <span class="mx-1">·</span>
              Created {{ formatDate(contract.created_at) }}
            </p>
          </div>


          <span class="status-badge" :class="getContractStatusClass(contract.status)">
            {{ formatStatus(contract.status) }}
          </span>
        </section>


        <!-- Contract Progress -->
        <section class="content-card">
          <h2 class="content-heading">Contract Progress</h2>
          <p class="content-description">
            Track the contract through submission, client approval, and payout processing.
          </p>


          <div class="progress-track">
            <div class="progress-line"></div>
            <div
              class="progress-line-fill"
              :style="{
                width: currentProgressIndex < 0
                  ? '0%'
                  : `${currentProgressIndex * 20}%`
              }"
            ></div>


            <div class="progress-grid">
              <div
                v-for="(step, index) in progressSteps"
                :key="step.status"
                class="progress-item"
              >
                <div class="progress-circle" :class="getStepClass(index)">
                  <svg
                    v-if="isStepComplete(index)"
                    class="h-4 w-4"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2.5"
                  >
                    <path stroke-linecap="round" stroke-linejoin="round" d="m5 12 4 4L19 6" />
                  </svg>
                  <span v-else>{{ index + 1 }}</span>
                </div>


                <p
                  class="progress-label"
                  :class="{
                  'progress-label-complete': isStepComplete(index),
                  'progress-label-current': index === currentProgressIndex && !isStepComplete(index)
                  }"
                >
                  {{ step.label }}
                </p>
              </div>
            </div>
          </div>


          <p class="progress-note">
            <span class="progress-note-dot"></span>
            Current stage:
            <strong>{{ formatStatus(contract.status) }}</strong>
          </p>
        </section>


        <div v-if="actionError" class="message-panel message-error" role="alert">
          {{ actionError }}
        </div>


        <div v-if="successMessage" class="message-panel message-success" role="status">
          {{ successMessage }}
        </div>


        <div class="grid grid-cols-1 items-start gap-5 lg:grid-cols-3">
          <div class="space-y-5 lg:col-span-2">


            <!-- Contract Summary -->
            <section class="contract-document">
              <div class="contract-document-header">
                <div class="document-header-details document-header-details-first">
                  <div>
                    <p class="document-eyebrow">CONTRACT DOCUMENT</p>
                    <h2 class="document-title">Contract Summary</h2>
                    <p class="document-subtitle">
                      Agreement details recorded by GigWiser
                    </p>
                  </div>


                  <div class="document-number">
                    <p>CONTRACT NUMBER</p>
                    <strong>#{{ contract.id }}</strong>
                  </div>
                </div>


                <div class="document-header-footer">
                  <span>GigWiser Contract Record</span>
                  <span>Created {{ formatDate(contract.created_at) }}</span>
                </div>
              </div>


              <div class="contract-document-body">


                <!-- 01 Gig Information -->
                <section class="document-section">
                  <div class="document-section-heading">
                    <span class="document-section-number">01</span>
                    <div>
                      <h3>Gig Information</h3>
                      <p>Details of the service associated with this contract.</p>
                    </div>
                  </div>


                  <div class="document-section-content">
                    <div class="gig-document-title-row">
                      <div>
                        <p class="detail-label">Gig Title</p>
                        <p class="gig-document-title">
                          {{ contract.gig?.title || `Gig #${contract.gig_id}` }}
                        </p>
                      </div>


                      <span
                        v-if="contract.gig?.status"
                        class="status-badge"
                        :class="getContractStatusClass(contract.gig.status)"
                      >
                        {{ formatStatus(contract.gig.status) }}
                      </span>
                    </div>


                    <div class="document-detail-grid">
                      <div>
                        <p class="detail-label">Gig ID</p>
                        <p class="detail-value">#{{ contract.gig_id }}</p>
                      </div>


                      <div>
                        <p class="detail-label">Category</p>
                        <p class="detail-value">
                          {{ contract.gig?.category || 'Not available' }}
                        </p>
                      </div>


                      <div>
                        <p class="detail-label">Deadline</p>
                        <p class="detail-value">
                          {{ formatDate(contract.gig?.deadline ?? null) }}
                        </p>
                      </div>
                    </div>
                  </div>
                </section>


                <!-- 02 Accepted Bid -->
                <section class="document-section">
                  <div class="document-section-heading">
                    <span class="document-section-number">02</span>
                    <div>
                      <h3>Accepted Bid</h3>
                      <p>Pricing and proposal information submitted by the freelancer.</p>
                    </div>
                  </div>


                  <div class="document-section-content">
                    <div class="bid-document-top">
                      <div>
                        <p class="detail-label">Proposed Price</p>
                        <p class="bid-document-price">
                          {{ formatCurrency(contract.bid?.proposed_price ?? contract.agreed_amount) }}
                        </p>
                      </div>


                      <span
                        v-if="contract.bid?.status"
                        class="status-badge"
                        :class="getBidStatusClass(contract.bid.status)"
                      >
                        {{ formatStatus(contract.bid.status) }}
                      </span>
                    </div>


                    <div class="document-proposal">
                      <p class="detail-label">Proposal</p>
                      <p class="proposal-text">
                        {{ contract.bid?.proposal || 'No proposal information available.' }}
                      </p>
                    </div>


                    <div class="document-detail-grid single-detail">
                      <div>
                        <p class="detail-label">Bid ID</p>
                        <p class="detail-value">#{{ contract.bid_id }}</p>
                      </div>


                      <div>
                        <p class="detail-label">Bid Submitted</p>
                        <p class="detail-value">
                          {{ formatDateTime(contract.bid?.created_at) }}
                        </p>
                      </div>
                    </div>
                  </div>
                </section>


                <!-- 03 Contract Participants -->
                <section class="document-section">
                  <div class="document-section-heading">
                    <span class="document-section-number">03</span>
                    <div>
                      <h3>Contract Participants</h3>
                      <p>Accounts involved in this agreement.</p>
                    </div>
                  </div>


                  <div class="document-section-content">
                    <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">


                      <div class="participant-document-card">
                        <p class="participant-role">CLIENT</p>


                        <div class="mt-3 flex min-w-0 items-center gap-3">
                          <img
                            v-if="contract.client?.profile_picture_url"
                            :src="contract.client.profile_picture_url"
                            :alt="contract.client.full_name"
                            class="h-12 w-12 shrink-0 rounded-full border border-slate-200 object-cover"
                          />


                          <div
                            v-else
                            class="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-blue-100 text-sm font-bold text-blue-700"
                          >
                            {{ getInitials(contract.client?.full_name) }}
                          </div>


                          <div class="min-w-0">
                            <p class="truncate text-sm font-bold text-[#172B52]">
                              {{ contract.client?.full_name || `User #${contract.client_id}` }}
                            </p>


                            <p
                              v-if="contract.client?.username"
                              class="mt-1 truncate text-xs text-slate-500"
                            >
                              @{{ contract.client.username }}
                            </p>
                            <p v-else class="mt-1 text-xs text-slate-400">
                              Client account
                            </p>
                          </div>
                        </div>
                      </div>


                      <div class="participant-document-card">
                        <p class="participant-role">FREELANCER</p>


                        <div class="mt-3 flex min-w-0 items-center gap-3">
                          <img
                            v-if="contract.freelancer?.profile_picture_url"
                            :src="contract.freelancer.profile_picture_url"
                            :alt="contract.freelancer.full_name"
                            class="h-12 w-12 shrink-0 rounded-full border border-slate-200 object-cover"
                          />


                          <div
                            v-else
                            class="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-blue-100 text-sm font-bold text-blue-700"
                          >
                            {{ getInitials(contract.freelancer?.full_name) }}
                          </div>


                          <div class="min-w-0">
                            <p class="truncate text-sm font-bold text-[#172B52]">
                              {{ contract.freelancer?.full_name || `User #${contract.freelancer_id}` }}
                            </p>


                            <p
                              v-if="contract.freelancer?.username"
                              class="mt-1 truncate text-xs text-slate-500"
                            >
                              @{{ contract.freelancer.username }}
                            </p>
                            <p v-else class="mt-1 text-xs text-slate-400">
                              Freelancer account
                            </p>
                          </div>
                        </div>
                      </div>


                    </div>
                  </div>
                </section>


                <!-- 04 Agreement Details -->
                <section class="document-section">
                  <div class="document-section-heading">
                    <span class="document-section-number">04</span>
                    <div>
                      <h3>Agreement Details</h3>
                      <p>Recorded contract identifiers, amount, and dates.</p>
                    </div>
                  </div>


                  <div class="document-section-content">


                    <!-- Updated to match the Payment Record peso card -->
                    <div class="contract-value-card">
                      <div class="contract-value-decoration" aria-hidden="true">₱</div>


                      <div class="contract-value-content">
                        <p class="contract-value-label">Total Agreed Amount</p>


                        <p class="contract-value-amount">
                          {{ formatCurrency(contract.agreed_amount) }}
                        </p>


                        <p class="contract-value-caption">
                          Total amount agreed upon for this contract
                        </p>
                      </div>
                    </div>


                    <div class="document-detail-grid agreement-detail-grid">
                      <div>
                        <p class="detail-label">Contract ID</p>
                        <p class="detail-value">#{{ contract.id }}</p>
                      </div>


                      <div>
                        <p class="detail-label">Gig ID</p>
                        <p class="detail-value">#{{ contract.gig_id }}</p>
                      </div>


                      <div>
                        <p class="detail-label">Bid ID</p>
                        <p class="detail-value">#{{ contract.bid_id }}</p>
                      </div>


                      <div>
                        <p class="detail-label">Created</p>
                        <p class="detail-value">
                          {{ formatDate(contract.created_at) }}
                        </p>
                      </div>


                      <div class="last-updated-detail">
                        <p class="detail-label">Last Updated</p>
                        <p class="detail-value">
                          {{ formatDateTime(contract.updated_at) }}
                        </p>
                      </div>
                    </div>
                  </div>
                </section>
              </div>


              <div class="contract-document-footer">
                <p>
                  This document contains the agreement information recorded in GigWiser.
                </p>
              </div>
            </section>


            <!-- Deliverable Submission -->
            <section class="content-card">
              <h2 class="content-heading">Deliverable Submission</h2>
              <p class="content-description">
                Submit your completed project using a Google Drive link or another publicly accessible HTTPS link.
              </p>


              <div v-if="contract.deliverable_url" class="deliverable-box">
                <div class="flex flex-wrap items-center justify-between gap-2">
                  <p class="text-xs font-bold text-[#172B52]">
                    {{ isResubmission ? 'Current Submitted Deliverable' : 'Submitted Deliverable' }}
                  </p>
                  <span class="deliverable-status">
                    Link Available
                  </span>
                </div>


                <p class="mt-3 break-all text-xs leading-5 text-slate-500">
                  {{ contract.deliverable_url }}
                </p>


                <a
                  :href="contract.deliverable_url"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="secondary-button mt-4"
                >
                  Open Deliverable
                  <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M14 4h6v6m-11 4L20 4M18 13v6a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h6" />
                  </svg>
                </a>
              </div>


              <div v-else class="empty-deliverable">
                No deliverable has been submitted yet.
              </div>


              <form
                v-if="canSubmitDeliverable"
                class="mt-5 space-y-3 border-t border-slate-100 pt-5"
                @submit.prevent="submitDeliverable"
              >
                <div
                  v-if="isResubmission"
                  class="notice-panel notice-blue"
                >
                  Need to make corrections? Discuss the client's feedback in the
                  <NuxtLink
                    :to="`/dashboard/tickets/${contract.id}`"
                    class="font-bold underline underline-offset-2"
                  >
                    Gig Ticket Thread
                  </NuxtLink>.
                  Once your revisions are complete, submit the updated link below.
                </div>


                <label for="deliverable-url" class="form-label">
                  {{ isResubmission ? 'Submit Updated Deliverable Link' : 'Submit Your Deliverable Link' }}
                </label>


                <input
                  id="deliverable-url"
                  v-model="deliverableUrl"
                  type="url"
                  required
                  maxlength="2000"
                  placeholder="https://drive.google.com/..."
                  class="form-input"
                />


                <p class="text-xs leading-5 text-slate-500">
                  {{ isResubmission
                    ? 'Enter the updated HTTPS link. It will replace your previous deliverable link for the client to review.'
                    : 'Enter a publicly accessible HTTPS link to your completed work. Make sure the client has permission to view it.' }}
                </p>


                <button type="submit" class="primary-button" :disabled="submitting">
                  {{
                    submitting
                      ? (isResubmission ? 'Resubmitting...' : 'Submitting...')
                      : (isResubmission ? 'Resubmit Deliverable' : 'Submit Deliverable')
                  }}
                </button>
              </form>


              <div
                v-else-if="!isClient"
                class="notice-panel notice-neutral mt-5"
              >
                {{
                  contract.status === 'approved'
                    ? 'The client has approved your deliverable. The contract is now awaiting administrator review.'
                    : contract.status === 'ready_for_payout'
                      ? 'Your contract has been marked Ready for Payout by the administrator.'
                      : contract.status === 'paid_out'
                        ? 'This contract has been completed and the payout has been recorded.'
                        : 'Deliverable submission is currently unavailable.'
                }}
              </div>


              <div
                v-if="isClient && contract.status === 'submitted'"
                class="mt-5 space-y-3 border-t border-slate-100 pt-5"
              >
                <div class="notice-panel notice-amber">
                  The freelancer has submitted the deliverable. Review the link before approving the work.


                  If corrections are needed, send your feedback through the
                  <NuxtLink
                    :to="`/dashboard/tickets/${contract.id}`"
                    class="font-bold underline underline-offset-2"
                  >
                    Gig Ticket Thread
                  </NuxtLink>.
                  The freelancer can submit an updated link for your review.
                </div>


                <button
                  type="button"
                  class="primary-button"
                  :disabled="submitting"
                  @click="approveDeliverable"
                >
                  {{ submitting ? 'Processing...' : 'Approve Deliverable' }}
                </button>
              </div>


              <div
                v-else-if="isClient"
                class="notice-panel notice-neutral mt-5"
              >
                {{
                  contract.status === 'funded'
                    ? 'The freelancer has not submitted a deliverable yet. You will be able to review and approve the work after submission.'
                    : contract.status === 'approved'
                      ? 'You have approved the deliverable. The contract is now awaiting administrator review.'
                      : contract.status === 'ready_for_payout'
                        ? 'The administrator has marked the funds Ready for Payout.'
                        : contract.status === 'paid_out'
                          ? 'This contract has been completed and the payout has been recorded.'
                          : 'Client approval is currently unavailable.'
                }}
              </div>
            </section>


            <!-- Contract Timeline -->
            <section class="content-card">
              <h2 class="content-heading">Contract Timeline</h2>
              <p class="content-description">
                Follow the important events recorded throughout this contract.
              </p>


              <div class="timeline">
                <div class="timeline-entry timeline-entry-complete">
                  <div class="timeline-marker">
                    <span class="timeline-dot">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
                        <path stroke-linecap="round" stroke-linejoin="round" d="m5 12 4 4L19 6" />
                      </svg>
                    </span>
                  </div>


                  <div class="timeline-content">
                    <div class="timeline-heading-row">
                      <p class="timeline-title">Contract Funded</p>
                      <span class="timeline-state timeline-state-complete">Recorded</span>
                    </div>
                    <p class="timeline-description">
                      The contract was created and its funded stage was recorded.
                    </p>
                    <p class="timeline-date">{{ formatDateTime(contract.created_at) }}</p>
                  </div>
                </div>


                <div
                  class="timeline-entry"
                  :class="contract.submitted_at ? 'timeline-entry-complete' : 'timeline-entry-pending'"
                >
                  <div class="timeline-marker">
                    <span class="timeline-dot">
                      <svg
                        v-if="contract.submitted_at"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="2.5"
                      >
                        <path stroke-linecap="round" stroke-linejoin="round" d="m5 12 4 4L19 6" />
                      </svg>
                      <span v-else>2</span>
                    </span>
                  </div>


                  <div class="timeline-content">
                    <div class="timeline-heading-row">
                      <p class="timeline-title">Deliverable Submitted / Last Resubmitted</p>
                      <span
                        class="timeline-state"
                        :class="contract.submitted_at ? 'timeline-state-complete' : 'timeline-state-pending'"
                      >
                        {{ contract.submitted_at ? 'Recorded' : 'Pending' }}
                      </span>
                    </div>
                    <p class="timeline-description">
                      The freelancer submits the completed work for client review.
                    </p>
                    <p class="timeline-date">
                      {{ contract.submitted_at ? formatDateTime(contract.submitted_at) : 'Not yet recorded' }}
                    </p>
                  </div>
                </div>


                <div
                  class="timeline-entry"
                  :class="contract.approved_at ? 'timeline-entry-complete' : 'timeline-entry-pending'"
                >
                  <div class="timeline-marker">
                    <span class="timeline-dot">
                      <svg
                        v-if="contract.approved_at"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="2.5"
                      >
                        <path stroke-linecap="round" stroke-linejoin="round" d="m5 12 4 4L19 6" />
                      </svg>
                      <span v-else>3</span>
                    </span>
                  </div>


                  <div class="timeline-content">
                    <div class="timeline-heading-row">
                      <p class="timeline-title">Client Approved</p>
                      <span
                        class="timeline-state"
                        :class="contract.approved_at ? 'timeline-state-complete' : 'timeline-state-pending'"
                      >
                        {{ contract.approved_at ? 'Recorded' : 'Pending' }}
                      </span>
                    </div>
                    <p class="timeline-description">
                      The client approves the submitted deliverable.
                    </p>
                    <p class="timeline-date">
                      {{ contract.approved_at ? formatDateTime(contract.approved_at) : 'Not yet recorded' }}
                    </p>
                  </div>
                </div>


                <div
                  class="timeline-entry"
                  :class="contract.ready_for_payout_at ? 'timeline-entry-complete' : 'timeline-entry-pending'"
                >
                  <div class="timeline-marker">
                    <span class="timeline-dot">
                      <svg
                        v-if="contract.ready_for_payout_at"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="2.5"
                      >
                        <path stroke-linecap="round" stroke-linejoin="round" d="m5 12 4 4L19 6" />
                      </svg>
                      <span v-else>4</span>
                    </span>
                  </div>


                  <div class="timeline-content">
                    <div class="timeline-heading-row">
                      <p class="timeline-title">Marked Ready for Payout</p>
                      <span
                        class="timeline-state"
                        :class="contract.ready_for_payout_at ? 'timeline-state-complete' : 'timeline-state-pending'"
                      >
                        {{ contract.ready_for_payout_at ? 'Recorded' : 'Pending' }}
                      </span>
                    </div>
                    <p class="timeline-description">
                      The administrator marks the contract as ready for payout after review.
                    </p>
                    <p class="timeline-date">
                      {{ contract.ready_for_payout_at ? formatDateTime(contract.ready_for_payout_at) : 'Not yet recorded' }}
                    </p>
                  </div>
                </div>


                <div
                  class="timeline-entry timeline-entry-last"
                  :class="contract.paid_out_at ? 'timeline-entry-complete' : 'timeline-entry-pending'"
                >
                  <div class="timeline-marker">
                    <span class="timeline-dot">
                      <svg
                        v-if="contract.paid_out_at"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="2"
                      >
                        <path stroke-linecap="round" stroke-linejoin="round" d="m5 12 4 4L19 6" />
                      </svg>
                      <span v-else>5</span>
                    </span>
                  </div>


                  <div class="timeline-content">
                    <div class="timeline-heading-row">
                      <p class="timeline-title">Payout Recorded</p>
                      <span
                        class="timeline-state"
                        :class="contract.paid_out_at ? 'timeline-state-complete' : 'timeline-state-pending'"
                      >
                        {{ contract.paid_out_at ? 'Recorded' : 'Pending' }}
                      </span>
                    </div>
                    <p class="timeline-description">
                      The freelancer's payout is recorded and the contract is completed.
                    </p>
                    <p class="timeline-date">
                      {{ contract.paid_out_at ? formatDateTime(contract.paid_out_at) : 'Not yet recorded' }}
                    </p>
                  </div>
                </div>
              </div>
            </section>
          </div>


          <!-- Sidebar -->
          <aside class="space-y-5">


            <!-- Payment Record -->
            <section class="content-card">
              <h2 class="content-heading">Payment Record</h2>


              <div class="contract-value-card mt-5">
                <div class="contract-value-decoration" aria-hidden="true">₱</div>


                <div class="contract-value-content">
                  <p class="contract-value-label">Agreed Amount</p>


                  <p class="contract-value-amount">
                    {{ formatCurrency(payment?.amount ?? contract.agreed_amount) }}
                  </p>


                  <p class="contract-value-caption">
                    Total agreed amount for this contract
                  </p>
                </div>
              </div>


              <div class="mt-5">
                <p class="detail-label">Payment Status</p>
                <span
                  v-if="payment"
                  class="status-badge mt-2"
                  :class="getPaymentStatusClass(payment.status)"
                >
                  {{ formatStatus(payment.status) }}
                </span>
                <p v-else class="detail-value">No linked payment record</p>
              </div>


              <div v-if="payment" class="mt-5 space-y-4 border-t border-slate-100 pt-4">
                <div>
                  <p class="detail-label">Payment ID</p>
                  <p class="detail-value">#{{ payment.id }}</p>
                </div>


                <div>
                  <p class="detail-label">Provider</p>
                  <p class="detail-value">{{ payment.provider }}</p>
                </div>


                <div>
                  <p class="detail-label">Payment Reference</p>
                  <p class="detail-value break-all">
                    {{ payment.payment_reference || 'Not provided' }}
                  </p>
                </div>


                <div>
                  <p class="detail-label">Payment Date</p>
                  <p class="detail-value">
                    {{ formatDateTime(payment.paid_at || payment.created_at) }}
                  </p>
                </div>
              </div>


              <p v-else class="mt-4 text-xs leading-5 text-slate-500">
                No payment record linked to this contract was returned by the payment endpoint.
              </p>
            </section>


            <!-- Other Contract Participant -->
            <section class="content-card">
              <h2 class="content-heading">Contract Participant</h2>
              <p class="content-description">
                The other account involved in this contract.
              </p>


              <div class="participant-highlight mt-5">
                <p class="detail-label">{{ otherPartyLabel }}</p>


                <div v-if="otherParty" class="mt-3 flex min-w-0 items-center gap-3">
                  <img
                    v-if="otherParty.profile_picture_url"
                    :src="otherParty.profile_picture_url"
                    :alt="otherParty.full_name"
                    class="h-12 w-12 shrink-0 rounded-full border border-slate-200 object-cover"
                  />


                  <div
                    v-else
                    class="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-blue-100 text-sm font-bold text-blue-700"
                  >
                    {{ getInitials(otherParty.full_name) }}
                  </div>


                  <div class="min-w-0">
                    <p class="truncate text-sm font-bold text-[#172B52]">
                      {{ otherParty.full_name }}
                    </p>


                    <p
                      v-if="otherParty.username"
                      class="mt-1 truncate text-xs text-slate-500"
                    >
                      @{{ otherParty.username }}
                    </p>
                  </div>
                </div>


                <p v-else class="mt-2 text-sm font-semibold text-[#172B52]">
                  Participant information unavailable
                </p>
              </div>
            </section>


            <!-- Payout Process -->
            <section class="payout-process-panel">
              <div class="payout-process-heading">
                <div class="payout-process-icon">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M12 8v4l3 2m6-2a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z" />
                  </svg>
                </div>
                <div>
                  <h2>Payout Process</h2>
                  <p>How the freelancer receives the payout.</p>
                </div>
              </div>


              <ul class="payout-process-list">
                <li>
                  <strong>Client approval</strong>
                  <p>
                    The client reviews and approves the submitted deliverable before the contract moves forward.
                  </p>
                </li>


                <li>
                  <strong>Administrator review</strong>
                  <p>
                    After approval, the contract awaits administrator review before payout preparation.
                  </p>
                </li>


                <li>
                  <strong>Payout recording</strong>
                  <p>
                    The administrator processes and records the freelancer's manual payout.
                  </p>
                </li>


                <li>
                  <strong>Completion</strong>
                  <p>
                    Once the payout is recorded, the contract status changes to Paid Out.
                  </p>
                </li>
              </ul>
            </section>
          </aside>
        </div>
      </template>
    </div>
  </DashboardLayout>
</template>


<style scoped>
.content-card {
  min-width: 0;
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  background: #ffffff;
  padding: 24px;
  box-shadow: 0 2px 6px rgba(15, 23, 42, 0.035);
}


.content-heading {
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 16px;
  font-weight: 700;
  letter-spacing: -0.2px;
}


.content-description {
  margin-top: 6px;
  color: #64748b;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  line-height: 1.65;
}


.back-button {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  color: #64748b;
  font-family: 'Inter', sans-serif;
  font-size: 13px;
  font-weight: 600;
  transition: color 0.2s ease;
}


.back-button:hover {
  color: #2563eb;
}


.thread-link {
  display: inline-flex;
  align-items: center;
  justify-content: flex-end;
  gap: 7px;
  color: #2563eb;
  font-family: 'Inter', sans-serif;
  font-size: 13px;
  font-weight: 600;
  transition: color 0.2s ease;
}


.thread-link:hover {
  color: #1d4ed8;
}


/* Primary button - unchanged */
.primary-button {
  display: inline-flex;
  min-height: 40px;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border: 1px solid #2563eb;
  border-radius: 8px;
  background: #2563eb;
  padding: 10px 16px;
  color: #ffffff;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  font-weight: 600;
  transition: background 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
}


.primary-button:hover:not(:disabled) {
  border-color: #1d4ed8;
  background: #1d4ed8;
  box-shadow: 0 3px 8px rgba(37, 99, 235, 0.16);
}


.primary-button:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}


.secondary-button {
  display: inline-flex;
  min-height: 39px;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border: 1px solid #bfdbfe;
  border-radius: 8px;
  background: #ffffff;
  padding: 9px 14px;
  color: #2563eb;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  font-weight: 700;
  transition: background 0.2s ease, border-color 0.2s ease;
}


.secondary-button:hover {
  border-color: #93c5fd;
  background: #eff6ff;
}


/* Status badges */
.status-badge {
  display: inline-flex;
  width: fit-content;
  align-items: center;
  border: 1px solid;
  border-radius: 8px;
  padding: 7px 11px;
  font-family: 'Inter', sans-serif;
  font-size: 11px;
  font-weight: 700;
}


.status-blue {
  border-color: #bfdbfe;
  background: #eff6ff;
  color: #2563eb;
}


.status-amber {
  border-color: #fde68a;
  background: #fffbeb;
  color: #a16207;
}


.status-purple {
  border-color: #ddd6fe;
  background: #f5f3ff;
  color: #6d28d9;
}


.status-green {
  border-color: #bbf7d0;
  background: #f0fdf4;
  color: #15803d;
}


.status-red {
  border-color: #fecaca;
  background: #fef2f2;
  color: #dc2626;
}


.status-neutral {
  border-color: #e2e8f0;
  background: #f8fafc;
  color: #475569;
}


/* Contract progress tracker */
.progress-track {
  position: relative;
  margin-top: 30px;
}


.progress-grid {
  position: relative;
  z-index: 2;
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 8px;
}


.progress-line,
.progress-line-fill {
  position: absolute;
  z-index: 1;
  top: 18px;
  left: 10%;
  height: 3px;
  border-radius: 999px;
}


.progress-line {
  right: 10%;
  background: #e2e8f0;
}


.progress-line-fill {
  background: #16a34a;
  transition: width 0.3s ease;
}


.progress-item {
  display: flex;
  min-width: 0;
  flex-direction: column;
  align-items: center;
  text-align: center;
}


.progress-circle {
  display: flex;
  width: 38px;
  height: 38px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border: 1px solid #cbd5e1;
  border-radius: 50%;
  background: #ffffff;
  color: #94a3b8;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  font-weight: 700;
  box-shadow: 0 0 0 4px #ffffff;
}


.step-complete {
  border-color: #16a34a;
  background: #16a34a;
  color: #ffffff;
}


.step-current {
  border: 2px solid #16a34a;
  background: #f0fdf4;
  color: #15803d;
  box-shadow: 0 0 0 4px #ffffff, 0 0 0 7px #dcfce7;
}


.step-pending {
  border-color: #cbd5e1;
  background: #ffffff;
  color: #94a3b8;
}


.progress-label {
  max-width: 105px;
  margin-top: 12px;
  color: #94a3b8;
  font-family: 'Inter', sans-serif;
  font-size: 10px;
  font-weight: 600;
  line-height: 1.5;
}


.progress-label-complete {
  color: #15803d;
}


.progress-label-current {
  color: #15803d;
  font-weight: 700;
}


.progress-note {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-top: 22px;
  border-top: 1px solid #f1f5f9;
  padding-top: 15px;
  color: #64748b;
  font-family: 'Inter', sans-serif;
  font-size: 11px;
}


.progress-note strong {
  color: #15803d;
  font-weight: 700;
}


.progress-note-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #16a34a;
}


/* Contract document */
.contract-document {
  min-width: 0;
  overflow: hidden;
  border: 1px solid #dbe2ec;
  border-radius: 14px;
  background: #ffffff;
  box-shadow: 0 2px 7px rgba(15, 23, 42, 0.045);
}


.contract-document-header {
  background: #172b52;
  padding: 24px 26px 18px;
  color: #ffffff;
}


.document-header-details {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
  margin-top: 8px;
}


.document-header-details-first {
  margin-top: 0;
}


.document-eyebrow {
  color: #93c5fd;
  font-family: 'Inter', sans-serif;
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 1.4px;
}


.document-title {
  margin-top: 5px;
  color: #ffffff;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 22px;
  font-weight: 800;
  letter-spacing: -0.5px;
}


.document-subtitle {
  margin-top: 5px;
  color: #cbd5e1;
  font-family: 'Inter', sans-serif;
  font-size: 11px;
}


.document-number {
  flex-shrink: 0;
  text-align: right;
}


.document-number p {
  color: #cbd5e1;
  font-family: 'Inter', sans-serif;
  font-size: 8px;
  font-weight: 600;
  letter-spacing: 1px;
}


.document-number strong {
  display: block;
  margin-top: 5px;
  color: #ffffff;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 22px;
  font-weight: 800;
}


.document-header-footer {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 8px;
  margin-top: 23px;
  border-top: 1px solid rgba(255, 255, 255, 0.16);
  padding-top: 12px;
  color: #cbd5e1;
  font-family: 'Inter', sans-serif;
  font-size: 9px;
}


.contract-document-body {
  display: flex;
  flex-direction: column;
  gap: 15px;
  background: #ffffff;
  padding: 22px;
}


.document-section {
  min-width: 0;
  overflow: hidden;
  border: 1px solid #e2e8f0;
  border-radius: 11px;
  background: #ffffff;
}


.document-section-heading {
  display: flex;
  align-items: center;
  gap: 12px;
  border-bottom: 1px solid #e2e8f0;
  background: #f8fafc;
  padding: 14px 16px;
}


.document-section-number {
  display: flex;
  width: 32px;
  height: 32px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border: 1px solid #bfdbfe;
  border-radius: 8px;
  background: #eff6ff;
  color: #2563eb;
  font-family: 'Inter', sans-serif;
  font-size: 10px;
  font-weight: 800;
}


.document-section-heading h3 {
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 13px;
  font-weight: 700;
}


.document-section-heading p {
  margin-top: 3px;
  color: #64748b;
  font-family: 'Inter', sans-serif;
  font-size: 10px;
  line-height: 1.5;
}


.document-section-content {
  padding: 17px;
}


.gig-document-title-row,
.bid-document-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}


.gig-document-title {
  margin-top: 5px;
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 16px;
  font-weight: 800;
  overflow-wrap: anywhere;
}


.document-detail-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 17px 20px;
  margin-top: 18px;
  border-top: 1px solid #edf0f5;
  padding-top: 16px;
}


.single-detail {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}


.detail-label {
  color: #64748b;
  font-family: 'Inter', sans-serif;
  font-size: 11px;
  font-weight: 500;
}


.detail-value {
  margin-top: 5px;
  overflow-wrap: anywhere;
  color: #172b52;
  font-family: 'Inter', sans-serif;
  font-size: 13px;
  font-weight: 700;
  line-height: 1.5;
}


.bid-document-price {
  margin-top: 5px;
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 21px;
  font-weight: 800;
}


.document-proposal {
  margin-top: 17px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  background: #f8fafc;
  padding: 13px;
}


.proposal-text {
  margin-top: 7px;
  white-space: pre-line;
  overflow-wrap: anywhere;
  color: #475569;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  line-height: 1.7;
}


.participant-document-card {
  min-width: 0;
  border: 1px solid #e2e8f0;
  border-radius: 9px;
  background: #ffffff;
  padding: 14px;
}


.participant-role {
  color: #64748b;
  font-family: 'Inter', sans-serif;
  font-size: 9px;
  font-weight: 800;
  letter-spacing: 1px;
}


/* Agreement Details spacing */
.agreement-detail-grid {
  margin-top: 17px;
}


.last-updated-detail {
  grid-column: 1 / -1;
}


.contract-document-footer {
  display: flex;
  align-items: center;
  border-top: 1px solid #e2e8f0;
  background: #f8fafc;
  padding: 14px 22px;
}


.contract-document-footer p {
  color: #64748b;
  font-family: 'Inter', sans-serif;
  font-size: 10px;
  line-height: 1.5;
}


/* Shared peso amount card - used in Agreement Details and Payment Record */
.contract-value-card {
  position: relative;
  overflow: hidden;
  isolation: isolate;
  min-width: 0;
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
  user-select: none;
  transform: rotate(-12deg);
}


.contract-value-content {
  position: relative;
  z-index: 1;
}


.contract-value-label {
  color: #1d4ed8;
  font-family: 'Inter', sans-serif;
  font-size: 11px;
  font-weight: 700;
}


.contract-value-amount {
  margin-top: 12px;
  overflow-wrap: anywhere;
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 25px;
  font-weight: 800;
  letter-spacing: -0.5px;
}


.contract-value-caption {
  margin-top: 5px;
  color: #64748b;
  font-family: 'Inter', sans-serif;
  font-size: 10px;
  line-height: 1.5;
}


/* Deliverable section */
.deliverable-box {
  margin-top: 20px;
  border: 1px solid #dbeafe;
  border-radius: 11px;
  background: #f8fbff;
  padding: 17px;
}


.deliverable-status {
  border: 1px solid #bfdbfe;
  border-radius: 6px;
  background: #eff6ff;
  padding: 4px 8px;
  color: #2563eb;
  font-family: 'Inter', sans-serif;
  font-size: 10px;
  font-weight: 700;
}


.empty-deliverable {
  margin-top: 20px;
  border: 1px dashed #cbd5e1;
  border-radius: 11px;
  background: #f8fafc;
  padding: 18px;
  color: #64748b;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
}


.form-label {
  display: block;
  color: #172b52;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  font-weight: 600;
}


.form-input {
  box-sizing: border-box;
  width: 100%;
  min-height: 44px;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  background: #ffffff;
  padding: 0 12px;
  color: #172b52;
  font-family: 'Inter', sans-serif;
  font-size: 13px;
  outline: none;
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}


.form-input::placeholder {
  color: #94a3b8;
}


.form-input:focus {
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}


/* Information and feedback notices */
.notice-panel {
  border: 1px solid;
  border-radius: 9px;
  padding: 13px 15px;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  line-height: 1.7;
}


.notice-blue {
  border-color: #bfdbfe;
  background: #eff6ff;
  color: #1e40af;
}


.notice-amber {
  border-color: #fde68a;
  background: #fffbeb;
  color: #92400e;
}


.notice-neutral {
  border-color: #e2e8f0;
  background: #f8fafc;
  color: #64748b;
}


.message-panel {
  border: 1px solid;
  border-radius: 10px;
  padding: 12px 15px;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  line-height: 1.6;
}


.message-error {
  border-color: #fecaca;
  background: #fef2f2;
  color: #b91c1c;
}


.message-success {
  border-color: #bbf7d0;
  background: #f0fdf4;
  color: #166534;
}


/* Contract timeline */
.timeline {
  margin-top: 25px;
}


.timeline-entry {
  position: relative;
  display: grid;
  grid-template-columns: 25px minmax(0, 1fr);
  column-gap: 14px;
  min-height: 112px;
}


.timeline-entry:not(.timeline-entry-last)::after {
  position: absolute;
  top: 31px;
  bottom: 0;
  left: 12px;
  width: 2px;
  background: #e2e8f0;
  content: '';
}


.timeline-entry-complete:not(.timeline-entry-last)::after {
  background: #bfdbfe;
}


.timeline-marker {
  position: relative;
  z-index: 1;
  display: flex;
  justify-content: center;
}


.timeline-dot {
  display: flex;
  width: 25px;
  height: 25px;
  align-items: center;
  justify-content: center;
  border: 2px solid #cbd5e1;
  border-radius: 50%;
  background: #ffffff;
  color: #94a3b8;
  font-family: 'Inter', sans-serif;
  font-size: 10px;
  font-weight: 700;
}


.timeline-dot svg {
  width: 13px;
  height: 13px;
}


.timeline-entry-complete .timeline-dot {
  border-color: #2563eb;
  background: #2563eb;
  color: #ffffff;
}


.timeline-entry-pending .timeline-dot {
  border-color: #cbd5e1;
  background: #f8fafc;
  color: #94a3b8;
}


.timeline-content {
  min-width: 0;
  padding: 1px 0 25px;
}


.timeline-heading-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}


.timeline-title {
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 13px;
  font-weight: 700;
  line-height: 1.5;
}


.timeline-entry-pending .timeline-title {
  color: #64748b;
}


.timeline-description {
  margin-top: 5px;
  color: #64748b;
  font-family: 'Inter', sans-serif;
  font-size: 11px;
  line-height: 1.6;
}


.timeline-date {
  margin-top: 8px;
  color: #2563eb;
  font-family: 'Inter', sans-serif;
  font-size: 11px;
  font-weight: 600;
}


.timeline-entry-pending .timeline-date {
  color: #94a3b8;
  font-weight: 500;
}


.timeline-state {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  border: 1px solid;
  border-radius: 6px;
  padding: 4px 7px;
  font-family: 'Inter', sans-serif;
  font-size: 9px;
  font-weight: 700;
}


.timeline-state-complete {
  border-color: #bfdbfe;
  background: #eff6ff;
  color: #2563eb;
}


.timeline-state-pending {
  border-color: #e2e8f0;
  background: #f8fafc;
  color: #94a3b8;
}


/* Participant sidebar */
.participant-highlight {
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  background: #f8fafc;
  padding: 15px;
}


/* Payout Process */
.payout-process-panel {
  border: 1px solid #bfdbfe;
  border-radius: 14px;
  background: #eff6ff;
  padding: 21px;
}


.payout-process-heading {
  display: flex;
  align-items: center;
  gap: 11px;
}


.payout-process-icon {
  display: flex;
  width: 37px;
  height: 37px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border: 1px solid #bfdbfe;
  border-radius: 9px;
  background: #ffffff;
  color: #2563eb;
}


.payout-process-icon svg {
  width: 19px;
  height: 19px;
}


.payout-process-heading h2 {
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 15px;
  font-weight: 700;
}


.payout-process-heading p {
  margin-top: 3px;
  color: #64748b;
  font-family: 'Inter', sans-serif;
  font-size: 10px;
  line-height: 1.5;
}


.payout-process-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
  margin-top: 21px;
  padding-left: 19px;
  list-style: disc;
}


.payout-process-list li {
  padding-left: 3px;
  color: #2563eb;
}


.payout-process-list li::marker {
  color: #2563eb;
  font-size: 13px;
}


.payout-process-list strong {
  display: block;
  color: #172b52;
  font-family: 'Inter', sans-serif;
  font-size: 11px;
  font-weight: 700;
}


.payout-process-list p {
  margin-top: 4px;
  color: #475569;
  font-family: 'Inter', sans-serif;
  font-size: 11px;
  line-height: 1.65;
}


/* Loading state */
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


/* Responsive layout */
@media (max-width: 640px) {
  .content-card {
    padding: 19px;
  }


  .progress-track {
    margin-top: 24px;
  }


  .progress-grid {
    gap: 3px;
  }


  .progress-line,
  .progress-line-fill {
    top: 15px;
  }


  .progress-circle {
    width: 31px;
    height: 31px;
    font-size: 10px;
  }


  .progress-label {
    max-width: 65px;
    margin-top: 10px;
    font-size: 9px;
    overflow-wrap: anywhere;
  }


  .contract-document-header {
    padding: 20px 18px 16px;
  }


  .document-header-details {
    align-items: flex-start;
    gap: 10px;
  }


  .document-title {
    font-size: 19px;
  }


  .document-number strong {
    font-size: 19px;
  }


  .contract-document-body {
    gap: 12px;
    padding: 14px;
  }


  .document-section-heading {
    padding: 12px;
  }


  .document-section-content {
    padding: 14px;
  }


  .document-detail-grid {
    gap: 15px 12px;
  }


  .contract-document-footer {
    padding: 12px 16px;
  }


  .timeline-entry {
    grid-template-columns: 23px minmax(0, 1fr);
    column-gap: 11px;
    min-height: 120px;
  }


  .timeline-entry:not(.timeline-entry-last)::after {
    left: 11px;
  }


  .timeline-dot {
    width: 23px;
    height: 23px;
  }


  .thread-link {
    margin-left: auto;
  }


  .payout-process-panel {
    padding: 18px;
  }


  .contract-value-card {
    padding: 20px;
  }


  .contract-value-decoration {
    right: 12px;
  }


  .contract-value-amount {
    font-size: 23px;
  }
}


@media (max-width: 380px) {
  .content-card {
    padding: 16px;
  }


  .progress-label {
    font-size: 8px;
  }


  .timeline-heading-row {
    align-items: flex-start;
  }


  .document-header-details {
    flex-direction: column;
  }


  .document-number {
    text-align: left;
  }


  .document-header-footer {
    flex-direction: column;
    gap: 5px;
  }


  .document-detail-grid {
    grid-template-columns: 1fr;
  }


  .last-updated-detail {
    grid-column: auto;
  }
}
</style>