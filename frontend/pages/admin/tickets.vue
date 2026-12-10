
<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import DashboardLayout from '~/components/layout/DashboardLayout.vue'

definePageMeta({
  middleware: ['auth'],
  roles: ['admin'],
})

const { api } = useApi()

interface Person {
  id: number
  full_name: string
  username: string | null
  email: string
  profile_picture_url: string | null
}

interface TicketItem {
  id: number
  contract_id: number
  created_at: string
  updated_at: string
  last_activity_at: string
  message_count: number
  attachment_count: number
  latest_message: {
    id: number
    sender_id: number
    sender_name: string
    message: string | null
    external_url: string | null
    created_at: string
  } | null
  contract: {
    id: number
    status: string
    agreed_amount: number
  }
  gig: {
    id: number
    title: string
  }
  client: Person
  freelancer: Person
}

interface TicketAttachment {
  id: number
  file_name: string
  mime_type: string
  file_size: number
  created_at: string
  download_url: string | null
}

interface TicketMessage {
  id: number
  thread_id: number
  sender_id: number
  sender_name: string
  sender_role: string
  message: string | null
  external_url: string | null
  created_at: string
  attachments: TicketAttachment[]
}

interface TicketDetails extends TicketItem {
  messages: TicketMessage[]
}

interface TicketResponse {
  items: TicketItem[]
  total: number
  skip: number
  limit: number
  stats: {
    total_threads: number
    total_messages: number
    total_attachments: number
    threads_with_messages: number
  }
}

const tickets = ref<TicketItem[]>([])
const stats = ref<TicketResponse['stats']>({
  total_threads: 0,
  total_messages: 0,
  total_attachments: 0,
  threads_with_messages: 0,
})

const total = ref(0)
const search = ref('')
const currentPage = ref(1)
const pageSize = 10

const loading = ref(true)
const error = ref('')

const selectedTicket = ref<TicketDetails | null>(null)

const messagesWithSenders = computed(() => {
  const ticket = selectedTicket.value
  if (!ticket) return []

  const participants = new Map([
    [ticket.client.id, ticket.client],
    [ticket.freelancer.id, ticket.freelancer],
  ])

  return ticket.messages.map(message => ({
    message,
    sender: participants.get(message.sender_id),
  }))
})
const showDetailsModal = ref(false)
const detailsLoading = ref(false)
const detailsError = ref('')

const failedProfilePictures = ref<number[]>([])

let searchTimeout: ReturnType<typeof setTimeout> | undefined

const totalPages = computed(() =>
  Math.max(1, Math.ceil(total.value / pageSize)),
)

const paginationStart = computed(() =>
  total.value === 0 ? 0 : (currentPage.value - 1) * pageSize + 1,
)

const paginationEnd = computed(() =>
  Math.min(currentPage.value * pageSize, total.value),
)

async function loadTickets() {
  loading.value = true
  error.value = ''

  try {
    const response = await api<TicketResponse>('/api/admin/tickets', {
      query: {
        search: search.value.trim() || undefined,
        skip: (currentPage.value - 1) * pageSize,
        limit: pageSize,
      },
    })

    tickets.value = response.items
    total.value = response.total
    stats.value = response.stats
  } catch (err: any) {
    error.value = err?.data?.detail || 'Unable to load ticket threads.'
  } finally {
    loading.value = false
  }
}

async function openDetails(ticket: TicketItem) {
  showDetailsModal.value = true
  selectedTicket.value = null
  detailsLoading.value = true
  detailsError.value = ''

  try {
    const response = await api<TicketDetails>(
      `/api/admin/tickets/${ticket.id}`,
    )

    selectedTicket.value = response
  } catch (err: any) {
    detailsError.value =
      err?.data?.detail || 'Unable to load this conversation.'
  } finally {
    detailsLoading.value = false
  }
}

function closeDetails() {
  showDetailsModal.value = false
  selectedTicket.value = null
  detailsError.value = ''
}

function previousPage() {
  if (currentPage.value > 1) {
    currentPage.value--
    loadTickets()
  }
}

function nextPage() {
  if (currentPage.value < totalPages.value) {
    currentPage.value++
    loadTickets()
  }
}

function initials(name: string) {
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map(part => part[0])
    .join('')
    .toUpperCase()
}

function hasProfilePicture(person: Person) {
  return Boolean(
    person.profile_picture_url &&
    !failedProfilePictures.value.includes(person.id),
  )
}

function handleProfilePictureError(person: Person) {
  if (!failedProfilePictures.value.includes(person.id)) {
    failedProfilePictures.value.push(person.id)
  }
}

function formatDate(value: string | null) {
  if (!value) return '—'

  return new Date(value).toLocaleDateString('en-PH', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  })
}

function formatDateTime(value: string | null) {
  if (!value) return '—'

  return new Date(value).toLocaleString('en-PH', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  })
}

function formatCurrency(value: number) {
  return new Intl.NumberFormat('en-PH', {
    style: 'currency',
    currency: 'PHP',
  }).format(Number(value))
}

function formatStatus(value: string) {
  return value.replaceAll('_', ' ').replace(/\b\w/g, letter =>
    letter.toUpperCase(),
  )
}

function statusClass(value: string) {
  const classes: Record<string, string> = {
    funded: 'border-blue-200 bg-blue-50 text-blue-700',
    submitted: 'border-orange-200 bg-orange-50 text-orange-700',
    approved: 'border-emerald-200 bg-emerald-50 text-emerald-700',
    ready_for_payout: 'border-purple-200 bg-purple-50 text-purple-700',
    paid_out: 'border-slate-200 bg-slate-100 text-slate-600',
  }

  return classes[value] || 'border-slate-200 bg-slate-50 text-slate-600'
}

function formatFileSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`

  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function downloadAttachment(attachment: TicketAttachment) {
  if (!attachment.download_url) return

  window.open(
    attachment.download_url,
    '_blank',
    'noopener,noreferrer',
  )
}

watch(search, () => {
  if (searchTimeout) clearTimeout(searchTimeout)

  searchTimeout = setTimeout(() => {
    currentPage.value = 1
    loadTickets()
  }, 350)
})

onMounted(loadTickets)
</script>

<template>
  <DashboardLayout
    title="Ticket Monitoring"
    description="Monitor Gig Ticket Threads and review conversations between clients and freelancers."
  >
    <div class="mx-auto max-w-6xl space-y-6">
      <!-- PAGE INTRODUCTION -->
      <section class="page-intro">
        <div class="min-w-0">
          <p class="text-xs font-bold uppercase tracking-wider text-blue-600">
            Contract Communication
          </p>

          <h1 class="mt-2 font-['Plus_Jakarta_Sans'] text-2xl font-extrabold text-[#172B52]">
            Gig Ticket Threads
          </h1>

          <p class="mt-2 max-w-2xl text-sm leading-6 text-slate-500">
            Monitor contract-related conversations between clients and
            freelancers, including shared messages, links, and attachments.
          </p>
        </div>

        <div class="total-card">
          <span class="text-xs font-semibold">
            Total Threads
          </span>

          <strong class="mt-1 block font-['Plus_Jakarta_Sans'] text-3xl font-extrabold">
            {{ stats.total_threads }}
          </strong>

          <span class="mt-1 block text-xs text-[#668B78]">
            All contract conversations
          </span>
        </div>
      </section>

      <!-- STATISTICS -->
      <section class="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <!-- TOTAL THREADS -->
        <div
          class="summary-card relative flex min-h-[82px] items-center gap-3 overflow-hidden rounded-xl border border-slate-200 border-l-4 border-l-blue-600 bg-white px-4 py-3"
          style="--card-color: #2563EB; --card-tint: #EFF6FF;"
        >
          <div class="summary-icon relative z-10 flex h-11 w-11 shrink-0 items-center justify-center rounded-full">
            <svg class="h-5 w-5 text-blue-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8">
              <path stroke-linecap="round" stroke-linejoin="round" d="M7 8h10M7 12h10M7 16h6M5 3h14a2 2 0 012 2v14a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2z" />
            </svg>
          </div>

          <div class="relative z-10 min-w-0">
            <p class="font-['Plus_Jakarta_Sans'] text-xl font-bold tracking-tight text-[#172B52]">
              {{ stats.total_threads }}
            </p>
            <p class="mt-0.5 text-xs font-medium text-slate-600">
              Total Threads
            </p>
          </div>
        </div>

        <!-- TOTAL MESSAGES -->
        <div
          class="summary-card relative flex min-h-[82px] items-center gap-3 overflow-hidden rounded-xl border border-slate-200 border-l-4 border-l-amber-600 bg-white px-4 py-3"
          style="--card-color: #D97706; --card-tint: #FFFBEB;"
        >
          <div class="summary-icon relative z-10 flex h-11 w-11 shrink-0 items-center justify-center rounded-full">
            <svg class="h-5 w-5 text-amber-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8">
              <path stroke-linecap="round" stroke-linejoin="round" d="M8 10h8M8 14h5m-9 6 1.5-4.5A8 8 0 1120 12a8 8 0 01-8 8H4z" />
            </svg>
          </div>

          <div class="relative z-10 min-w-0">
            <p class="font-['Plus_Jakarta_Sans'] text-xl font-bold tracking-tight text-[#172B52]">
              {{ stats.total_messages }}
            </p>
            <p class="mt-0.5 text-xs font-medium text-slate-600">
              Total Messages
            </p>
          </div>
        </div>

        <!-- THREADS WITH MESSAGES -->
        <div
          class="summary-card relative flex min-h-[82px] items-center gap-3 overflow-hidden rounded-xl border border-slate-200 border-l-4 border-l-emerald-600 bg-white px-4 py-3"
          style="--card-color: #16A34A; --card-tint: #F0FDF4;"
        >
          <div class="summary-icon relative z-10 flex h-11 w-11 shrink-0 items-center justify-center rounded-full">
            <svg class="h-5 w-5 text-emerald-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8">
              <path stroke-linecap="round" stroke-linejoin="round" d="M8 10h8M8 14h5m-9 6 1.5-4.5A8 8 0 1120 12a8 8 0 01-8 8H4z" />
              <path stroke-linecap="round" stroke-linejoin="round" d="m9 12 2 2 4-4" />
            </svg>
          </div>

          <div class="relative z-10 min-w-0">
            <p class="font-['Plus_Jakarta_Sans'] text-xl font-bold tracking-tight text-[#172B52]">
              {{ stats.threads_with_messages }}
            </p>
            <p class="mt-0.5 text-xs font-medium text-slate-600">
              Threads With Messages
            </p>
          </div>
        </div>

        <!-- ATTACHMENTS -->
        <div
          class="summary-card relative flex min-h-[82px] items-center gap-3 overflow-hidden rounded-xl border border-slate-200 border-l-4 border-l-purple-600 bg-white px-4 py-3"
          style="--card-color: #7C3AED; --card-tint: #F5F3FF;"
        >
          <div class="summary-icon relative z-10 flex h-11 w-11 shrink-0 items-center justify-center rounded-full">
            <svg class="h-5 w-5 text-purple-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8">
              <path stroke-linecap="round" stroke-linejoin="round" d="m21.44 11.05-9.19 9.19a6 6 0 01-8.49-8.49l9.9-9.9a4 4 0 015.66 5.66l-9.9 9.9a2 2 0 01-2.83-2.83l9.19-9.19" />
            </svg>
          </div>

          <div class="relative z-10 min-w-0">
            <p class="font-['Plus_Jakarta_Sans'] text-xl font-bold tracking-tight text-[#172B52]">
              {{ stats.total_attachments }}
            </p>
            <p class="mt-0.5 text-xs font-medium text-slate-600">
              Attachments
            </p>
          </div>
        </div>
      </section>

      <!-- SEARCH SECTION -->
      <section class="filter-card">
        <div>
          <h2 class="font-['Plus_Jakarta_Sans'] text-base font-bold text-[#172B52]">
            Find Ticket Threads
          </h2>
          <p class="mt-1 text-sm text-slate-400">
            Search by gig, contract, client, or freelancer.
          </p>
        </div>

        <div class="mt-4">
          <label for="ticket-search" class="filter-label">
            Search Tickets
          </label>

          <div class="search-wrapper">
            <svg
              class="search-icon"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <circle cx="11" cy="11" r="7" />
              <path d="m20 20-4-4" />
            </svg>

            <input
              id="ticket-search"
              v-model="search"
              type="search"
              placeholder="Search gig title, contract, client, or freelancer..."
              class="filter-input search-input"
            />
          </div>
        </div>
      </section>

      <!-- ERROR STATE -->
      <section v-if="error" class="state-card">
        <div class="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-red-50 text-red-600">
          <svg class="h-7 w-7" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 9v4m0 4h.01M10.3 3.9 2.5 17.4A2 2 0 0 0 4.2 20h15.6a2 2 0 0 0 1.7-2.6L13.7 3.9a2 2 0 0 0-3.4 0Z" />
          </svg>
        </div>

        <h2 class="mt-4 font-['Plus_Jakarta_Sans'] text-lg font-bold text-[#172B52]">
          Unable to Load Ticket Threads
        </h2>

        <p class="mt-2 text-sm text-red-600">
          {{ error }}
        </p>

        <button type="button" class="primary-button mt-5" @click="loadTickets">
          Try Again
        </button>
      </section>

      <!-- LOADING STATE -->
      <section v-else-if="loading" class="state-card">
        <div class="loading-spinner mx-auto" />
        <p class="mt-4 text-sm font-semibold text-[#172B52]">
          Loading ticket threads...
        </p>
        <p class="mt-1 text-xs text-slate-400">
          Please wait while the conversations are retrieved.
        </p>
      </section>

      <!-- EMPTY STATE -->
      <section v-else-if="tickets.length === 0" class="state-card">
        <div class="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-blue-50 text-blue-600">
          <svg class="h-7 w-7" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
            <path stroke-linecap="round" stroke-linejoin="round" d="M21 11.5a8.5 8.5 0 0 1-12.5 7.5L3 21l1.5-5.5A8.5 8.5 0 1 1 21 11.5Z" />
            <path stroke-linecap="round" d="M8 11h8M8 15h5" />
          </svg>
        </div>

        <h2 class="mt-4 font-['Plus_Jakarta_Sans'] text-lg font-bold text-[#172B52]">
          {{ search ? 'No Matching Ticket Threads' : 'No Ticket Threads Yet' }}
        </h2>

        <p class="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-500">
          {{
            search
              ? 'Try using a different search term.'
              : 'Contract conversations will appear here when ticket threads are created.'
          }}
        </p>

        <button
          v-if="search"
          type="button"
          class="clear-button mt-4"
          @click="search = ''"
        >
          Clear Search
        </button>
      </section>

      <!-- TICKET THREAD LIST -->
      <section v-else class="space-y-4">
        <div class="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
          <div>
            <h2 class="font-['Plus_Jakarta_Sans'] text-lg font-bold text-[#172B52]">
              Ticket Threads
            </h2>
            <p class="mt-1 text-sm text-slate-400">
              Review conversations between clients and freelancers.
            </p>
          </div>

          <span class="text-xs font-medium text-slate-400">
            {{ total }} {{ total === 1 ? 'thread' : 'threads' }} found
          </span>
        </div>

        <article
          v-for="ticket in tickets"
          :key="ticket.id"
          class="ticket-card"
        >
          <!-- TICKET HEADER -->
          <div class="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
            <div class="min-w-0">
              <p class="text-xs font-bold uppercase tracking-wider text-blue-600">
                Gig Ticket · Thread #{{ ticket.id }}
              </p>

              <h3 class="mt-2 break-words font-['Plus_Jakarta_Sans'] text-lg font-bold text-[#172B52]">
                {{ ticket.gig.title }}
              </h3>

              <div class="mt-2 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                <span>Contract #{{ ticket.contract_id }}</span>
                <span class="text-slate-300">·</span>
                <span>Created {{ formatDate(ticket.created_at) }}</span>
              </div>
            </div>

            <span class="status-badge" :class="statusClass(ticket.contract.status)">
              {{ formatStatus(ticket.contract.status) }}
            </span>
          </div>

          <!-- PARTICIPANTS AND CONTRACT DETAILS -->
          <div class="ticket-details">
            <!-- CLIENT -->
            <div class="participant-detail">
              <p class="detail-label">Client</p>

              <div class="flex min-w-0 items-center gap-3">
                <img
                  v-if="hasProfilePicture(ticket.client)"
                  :src="ticket.client.profile_picture_url!"
                  :alt="ticket.client.full_name"
                  class="participant-avatar object-cover"
                  @error="handleProfilePictureError(ticket.client)"
                />

                <div
                  v-else
                  class="participant-avatar participant-avatar-client"
                >
                  {{ initials(ticket.client.full_name) }}
                </div>

                <div class="min-w-0">
                  <p class="detail-value truncate">
                    {{ ticket.client.full_name }}
                  </p>
                  <p class="mt-1 truncate text-xs text-slate-500">
                    {{ ticket.client.username ? `@${ticket.client.username}` : ticket.client.email }}
                  </p>
                </div>
              </div>
            </div>

            <!-- FREELANCER -->
            <div class="participant-detail">
              <p class="detail-label">Freelancer</p>

              <div class="flex min-w-0 items-center gap-3">
                <img
                  v-if="hasProfilePicture(ticket.freelancer)"
                  :src="ticket.freelancer.profile_picture_url!"
                  :alt="ticket.freelancer.full_name"
                  class="participant-avatar object-cover"
                  @error="handleProfilePictureError(ticket.freelancer)"
                />

                <div
                  v-else
                  class="participant-avatar participant-avatar-freelancer"
                >
                  {{ initials(ticket.freelancer.full_name) }}
                </div>

                <div class="min-w-0">
                  <p class="detail-value truncate">
                    {{ ticket.freelancer.full_name }}
                  </p>
                  <p class="mt-1 truncate text-xs text-slate-500">
                    {{ ticket.freelancer.username ? `@${ticket.freelancer.username}` : ticket.freelancer.email }}
                  </p>
                </div>
              </div>
            </div>

            <!-- AGREED AMOUNT -->
            <div>
              <p class="detail-label">Agreed Amount</p>
              <p class="detail-value">
                {{ formatCurrency(ticket.contract.agreed_amount) }}
              </p>
            </div>

            <!-- CONTRACT REFERENCE -->
            <div>
              <p class="detail-label">Contract Reference</p>
              <p class="detail-value">
                #{{ ticket.contract_id }}
              </p>
            </div>
          </div>

          <!-- LATEST MESSAGE -->
          <div class="latest-message">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div class="flex min-w-0 items-center gap-2">
                <span class="message-indicator" />
                <p class="truncate text-xs font-bold text-[#172B52]">
                  {{ ticket.latest_message?.sender_name || 'No messages yet' }}
                </p>
              </div>

              <p
                v-if="ticket.latest_message"
                class="shrink-0 text-xs text-slate-400"
              >
                {{ formatDateTime(ticket.latest_message.created_at) }}
              </p>
            </div>

            <p class="mt-2 line-clamp-2 break-words text-sm leading-6 text-slate-500">
              {{
                ticket.latest_message?.message
                || (ticket.latest_message?.external_url
                  ? 'Shared an external link'
                  : 'No messages in this thread yet.')
              }}
            </p>

            <p
              v-if="ticket.latest_message?.external_url"
              class="mt-2 flex items-center gap-1.5 text-xs font-medium text-blue-600"
            >
              <svg class="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M10 13a5 5 0 0 0 7.07 0l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71M14 11a5 5 0 0 0-7.07 0l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71" />
              </svg>
              External link shared
            </p>
          </div>

          <!-- CARD FOOTER -->
          <div class="ticket-footer">
            <div class="flex flex-wrap items-center gap-4">
              <div class="flex items-center gap-1.5">
                <svg class="h-4 w-4 text-slate-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M21 11.5a8.5 8.5 0 0 1-12.5 7.5L3 21l1.5-5.5A8.5 8.5 0 1 1 21 11.5Z" />
                </svg>
                <span class="text-xs text-slate-500">
                  {{ ticket.message_count }}
                  {{ ticket.message_count === 1 ? 'Message' : 'Messages' }}
                </span>
              </div>

              <div class="flex items-center gap-1.5">
                <svg class="h-4 w-4 text-slate-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
                  <path stroke-linecap="round" stroke-linejoin="round" d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l9.9-9.9a4 4 0 0 1 5.66 5.66l-9.9 9.9a2 2 0 0 1-2.83-2.83l9.2-9.19" />
                </svg>
                <span class="text-xs text-slate-500">
                  {{ ticket.attachment_count }}
                  {{ ticket.attachment_count === 1 ? 'File' : 'Files' }}
                </span>
              </div>

              <div class="hidden items-center gap-1.5 sm:flex">
                <svg class="h-4 w-4 text-slate-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
                  <circle cx="12" cy="12" r="9" />
                  <path stroke-linecap="round" stroke-linejoin="round" d="M12 7v5l3 2" />
                </svg>
                <span class="text-xs text-slate-500">
                  Last activity {{ formatDate(ticket.last_activity_at) }}
                </span>
              </div>
            </div>

            <button
              type="button"
              class="primary-button"
              @click="openDetails(ticket)"
            >
              View Conversation
            </button>
          </div>
        </article>
      </section>

      <!-- PAGINATION -->
      <div
        v-if="!loading && !error && total > 0"
        class="flex flex-col items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white px-5 py-4 sm:flex-row"
      >
        <p class="text-sm text-slate-500">
          Showing
          <span class="font-semibold text-[#172B52]">
            {{ paginationStart }}–{{ paginationEnd }}
          </span>
          of
          <span class="font-semibold text-[#172B52]">
            {{ total }}
          </span>
          threads
        </p>

        <div class="flex items-center gap-2">
          <button
            type="button"
            class="pagination-button"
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
            class="pagination-button"
            :disabled="currentPage >= totalPages"
            @click="nextPage"
          >
            Next
          </button>
        </div>
      </div>
    </div>

    <!-- CONVERSATION DETAILS MODAL -->
    <Teleport to="body">
      <div
        v-if="showDetailsModal"
        class="fixed inset-0 z-[100] flex items-center justify-center overflow-y-auto bg-[#0D1B35]/60 p-4 backdrop-blur-sm"
        @click.self="closeDetails"
      >
        <div class="my-auto flex max-h-[90vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl border border-slate-100 bg-white shadow-2xl">
          <!-- MODAL HEADER -->
          <div class="flex items-start justify-between bg-[#172B52] px-6 py-6 text-white">
            <div class="min-w-0">
              <p class="text-xs font-semibold uppercase tracking-widest text-blue-200">
                Gig Ticket Thread
              </p>

              <h3 class="mt-2 font-['Plus_Jakarta_Sans'] text-xl font-bold">
                {{
                  selectedTicket
                    ? `Thread #${selectedTicket.id}`
                    : 'Conversation Details'
                }}
              </h3>

              <p class="mt-1 break-words text-sm text-blue-100">
                {{
                  selectedTicket
                    ? `${selectedTicket.gig.title} · Contract #${selectedTicket.contract_id}`
                    : 'Loading conversation...'
                }}
              </p>
            </div>

            <button
              type="button"
              class="ml-3 shrink-0 rounded-lg p-2 text-white/70 transition hover:bg-white/10 hover:text-white"
              aria-label="Close conversation details"
              @click="closeDetails"
            >
              <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="m18 6-12 12M6 6l12 12" />
              </svg>
            </button>
          </div>

          <!-- MODAL CONTENT -->
          <div class="min-h-0 flex-1 overflow-y-auto p-6">
            <!-- DETAILS LOADING -->
            <div v-if="detailsLoading" class="space-y-4">
              <div class="h-20 animate-pulse rounded-xl bg-slate-100" />
              <div class="h-32 animate-pulse rounded-xl bg-slate-100" />
              <div class="h-32 animate-pulse rounded-xl bg-slate-100" />
            </div>

            <!-- DETAILS ERROR -->
            <div
              v-else-if="detailsError"
              class="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700"
            >
              {{ detailsError }}
            </div>

            <template v-else-if="selectedTicket">
              <!-- CONTRACT DETAILS -->
              <section class="mb-6 space-y-4">
                <div class="flex flex-col justify-between gap-3 rounded-xl bg-[#F5F8FD] p-4 sm:flex-row sm:items-center">
                  <div>
                    <p class="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Contract Status
                    </p>

                    <span
                      class="mt-2 inline-flex rounded-full border px-3 py-1 text-xs font-semibold"
                      :class="statusClass(selectedTicket.contract.status)"
                    >
                      {{ formatStatus(selectedTicket.contract.status) }}
                    </span>
                  </div>

                  <div class="sm:text-right">
                    <p class="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Agreed Amount
                    </p>
                    <p class="mt-1 font-['Plus_Jakarta_Sans'] text-xl font-bold text-[#172B52]">
                      {{ formatCurrency(selectedTicket.contract.agreed_amount) }}
                    </p>
                  </div>
                </div>

                <!-- PARTICIPANTS -->
                <div class="grid gap-3 sm:grid-cols-2">
                  <div class="rounded-xl border border-slate-200 p-4">
                    <div class="flex items-center gap-3">
                      <img
                        v-if="hasProfilePicture(selectedTicket.client)"
                        :src="selectedTicket.client.profile_picture_url!"
                        :alt="selectedTicket.client.full_name"
                        class="h-12 w-12 shrink-0 rounded-full object-cover"
                        @error="handleProfilePictureError(selectedTicket.client)"
                      />

                      <div
                        v-else
                        class="participant-avatar participant-avatar-client h-12 w-12"
                      >
                        {{ initials(selectedTicket.client.full_name) }}
                      </div>

                      <div class="min-w-0">
                        <p class="text-xs font-semibold uppercase tracking-wider text-slate-400">
                          Client
                        </p>
                        <p class="mt-1 truncate text-sm font-bold text-[#172B52]">
                          {{ selectedTicket.client.full_name }}
                        </p>
                      </div>
                    </div>

                    <p class="mt-3 break-all text-xs text-slate-500">
                      {{ selectedTicket.client.email }}
                    </p>
                    <p class="mt-1 text-xs text-slate-400">
                      User #{{ selectedTicket.client.id }}
                    </p>
                  </div>

                  <div class="rounded-xl border border-slate-200 p-4">
                    <div class="flex items-center gap-3">
                      <img
                        v-if="hasProfilePicture(selectedTicket.freelancer)"
                        :src="selectedTicket.freelancer.profile_picture_url!"
                        :alt="selectedTicket.freelancer.full_name"
                        class="h-12 w-12 shrink-0 rounded-full object-cover"
                        @error="handleProfilePictureError(selectedTicket.freelancer)"
                      />

                      <div
                        v-else
                        class="participant-avatar participant-avatar-freelancer h-12 w-12"
                      >
                        {{ initials(selectedTicket.freelancer.full_name) }}
                      </div>

                      <div class="min-w-0">
                        <p class="text-xs font-semibold uppercase tracking-wider text-slate-400">
                          Freelancer
                        </p>
                        <p class="mt-1 truncate text-sm font-bold text-[#172B52]">
                          {{ selectedTicket.freelancer.full_name }}
                        </p>
                      </div>
                    </div>

                    <p class="mt-3 break-all text-xs text-slate-500">
                      {{ selectedTicket.freelancer.email }}
                    </p>
                    <p class="mt-1 text-xs text-slate-400">
                      User #{{ selectedTicket.freelancer.id }}
                    </p>
                  </div>
                </div>

                <!-- THREAD INFORMATION -->
                <div class="flex flex-wrap gap-x-5 gap-y-2 text-xs text-slate-400">
                  <span>
                    Thread created:
                    {{ formatDateTime(selectedTicket.created_at) }}
                  </span>
                  <span>
                    Messages: {{ selectedTicket.messages.length }}
                  </span>
                </div>
              </section>

              <!-- CONVERSATION HISTORY -->
              <section>
                <div class="mb-4 flex items-center justify-between gap-3">
                  <h4 class="font-['Plus_Jakarta_Sans'] font-bold text-[#172B52]">
                    Conversation History
                  </h4>

                  <span class="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-500">
                    Read-only
                  </span>
                </div>

                <!-- NO MESSAGES -->
                <div
                  v-if="selectedTicket.messages.length === 0"
                  class="rounded-xl border border-dashed border-slate-200 px-5 py-12 text-center"
                >
                  <p class="text-sm font-semibold text-slate-600">
                    No messages yet
                  </p>
                  <p class="mt-1 text-xs text-slate-400">
                    Messages will appear here when participants communicate.
                  </p>
                </div>

                <!-- MESSAGE LIST -->
                <div v-else class="space-y-4">
                  <article
                    v-for="{ message, sender } in messagesWithSenders"
                    :key="message.id"
                    class="rounded-xl border border-slate-200 p-4"
                  >
                    <!-- MESSAGE SENDER -->
                    <div class="flex flex-wrap items-start justify-between gap-3">
                      <div class="flex min-w-0 items-center gap-3">
                        <img
                          v-if="sender && hasProfilePicture(sender)"
                          :src="sender.profile_picture_url!"
                          alt=""
                          class="h-10 w-10 shrink-0 rounded-full object-cover"
                          @error="handleProfilePictureError(sender)"
                        />

                        <div
                          v-else
                          class="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-[#DCE7F8] text-sm font-bold text-[#172B52]"
                        >
                          {{ initials(message.sender_name) }}
                        </div>

                        <div class="min-w-0">
                          <p class="text-sm font-bold text-[#172B52]">
                            {{ message.sender_name }}
                          </p>
                          <p class="text-xs capitalize text-slate-400">
                            {{ message.sender_role }} · User #{{ message.sender_id }}
                          </p>
                        </div>
                      </div>

                      <p class="text-xs text-slate-400">
                        {{ formatDateTime(message.created_at) }}
                      </p>
                    </div>

                    <!-- MESSAGE TEXT -->
                    <p
                      v-if="message.message"
                      class="mt-4 whitespace-pre-wrap break-words text-sm leading-7 text-slate-600"
                    >
                      {{ message.message }}
                    </p>

                    <!-- EXTERNAL LINK -->
                    <div
                      v-if="message.external_url"
                      class="mt-3 rounded-lg bg-[#F5F8FD] p-3"
                    >
                      <p class="mb-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                        Shared Link
                      </p>

                      <a
                        :href="message.external_url"
                        target="_blank"
                        rel="noopener noreferrer"
                        class="break-all text-sm font-medium text-blue-700 hover:underline"
                      >
                        {{ message.external_url }}
                      </a>
                    </div>

                    <!-- ATTACHMENTS -->
                    <div
                      v-if="message.attachments.length"
                      class="mt-4 space-y-2"
                    >
                      <p class="text-xs font-semibold uppercase tracking-wider text-slate-400">
                        Attachments ({{ message.attachments.length }})
                      </p>

                      <div
                        v-for="attachment in message.attachments"
                        :key="attachment.id"
                        class="flex flex-col justify-between gap-3 rounded-lg bg-[#F5F8FD] p-3 sm:flex-row sm:items-center"
                      >
                        <div class="flex min-w-0 items-center gap-3">
                          <div class="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-white text-[#344B75]">
                            <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
                              <path d="M21.44 11.05 12.25 20.24a6 6 0 0 1-8.49-8.49l9.9-9.9a4 4 0 0 1 5.66 5.66l-9.9 9.9a2 2 0 0 1-2.83-2.83l9.2-9.19" />
                            </svg>
                          </div>

                          <div class="min-w-0">
                            <p class="truncate text-sm font-semibold text-[#172B52]">
                              {{ attachment.file_name }}
                            </p>
                            <p class="text-xs text-slate-400">
                              {{ formatFileSize(attachment.file_size) }}
                              · {{ attachment.mime_type }}
                            </p>
                          </div>
                        </div>

                        <button
                          v-if="attachment.download_url"
                          type="button"
                          class="shrink-0 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-[#172B52] transition hover:bg-slate-100"
                          @click="downloadAttachment(attachment)"
                        >
                          Download
                        </button>

                        <span v-else class="text-xs text-slate-400">
                          Download unavailable
                        </span>
                      </div>
                    </div>
                  </article>
                </div>
              </section>
            </template>
          </div>

          <!-- MODAL FOOTER -->
          <div class="flex items-center justify-between border-t border-slate-100 bg-slate-50 px-6 py-4">
            <p class="text-xs text-slate-400">
              Administrator view · Read-only
            </p>

            <button
              type="button"
              class="rounded-lg border border-slate-200 bg-white px-5 py-2.5 text-sm font-semibold text-slate-600 transition hover:bg-slate-100"
              @click="closeDetails"
            >
              Close
            </button>
          </div>
        </div>
      </div>
    </Teleport>
  </DashboardLayout>
</template>

<style scoped>
/* PAGE INTRODUCTION */
.page-intro {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 20px;
  border: 1px solid #bfdbfe;
  border-radius: 14px;
  background: linear-gradient(110deg, #ffffff 0%, #eff5ff 65%, #e5efff 100%);
  padding: 22px 24px;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.035);
}

.total-card {
  min-width: 150px;
  border: 1px solid #d4e3da;
  border-radius: 12px;
  background: #e8f1ec;
  padding: 16px 20px;
  color: #315b4a;
}

/* SUMMARY CARDS */
.summary-card {
  position: relative;
  isolation: isolate;
  min-height: 115px;
  overflow: hidden;
  border: 1px solid;
  border-radius: 14px;
  padding: 18px;
  background: linear-gradient(115deg, #ffffff 0%, var(--card-tint) 100%);
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.summary-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 20px rgba(23, 43, 82, 0.09);
}

.summary-card::before {
  content: '';
  position: absolute;
  z-index: -1;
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
  z-index: -1;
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

.summary-icon {
  background: color-mix(in srgb, var(--card-color) 11%, white);
}

/* SEARCH */
.filter-card {
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  background: #ffffff;
  padding: 22px;
}

.filter-label {
  display: block;
  margin-bottom: 7px;
  color: #64748b;
  font-size: 11px;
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

/* TICKET CARDS */
.ticket-card {
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  background: #ffffff;
  padding: 22px;
  transition: border-color 0.2s, box-shadow 0.2s;
}

.ticket-card:hover {
  border-color: #bfdbfe;
  box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
}

.ticket-details {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
  margin: 20px 0;
  border-radius: 10px;
  background: #f8fafc;
  padding: 17px;
}

.detail-label {
  display: block;
  margin-bottom: 8px;
  color: #64748b;
  font-size: 11px;
  font-weight: 600;
}

.detail-value {
  color: #172b52;
  font-size: 13px;
  font-weight: 700;
  overflow-wrap: anywhere;
}

/* PARTICIPANT AVATARS */
.participant-avatar {
  display: flex;
  width: 38px;
  height: 38px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  font-size: 12px;
  font-weight: 800;
}

.participant-avatar-client {
  background: #dbeafe;
  color: #1d4ed8;
}

.participant-avatar-freelancer {
  background: #e8e1f5;
  color: #6d4ca1;
}

/* STATUS BADGES */
.status-badge {
  display: inline-flex;
  width: fit-content;
  flex-shrink: 0;
  align-items: center;
  border: 1px solid;
  border-radius: 20px;
  padding: 6px 10px;
  font-size: 11px;
  font-weight: 700;
}

/* LATEST MESSAGE */
.latest-message {
  border: 1px solid #e8edf4;
  border-radius: 10px;
  background: #ffffff;
  padding: 15px;
}

.message-indicator {
  width: 7px;
  height: 7px;
  flex-shrink: 0;
  border-radius: 50%;
  background: #3b82f6;
}

/* TICKET FOOTER */
.ticket-footer {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 14px;
  margin-top: 18px;
  border-top: 1px solid #f1f5f9;
  padding-top: 16px;
}

.primary-button {
  display: inline-flex;
  width: fit-content;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border-radius: 8px;
  background: #2563eb;
  padding: 10px 15px;
  color: #ffffff;
  font-size: 12px;
  font-weight: 600;
  transition: background 0.2s ease;
}

.primary-button:hover {
  background: #1d4ed8;
}

.clear-button {
  color: #2563eb;
  font-size: 12px;
  font-weight: 600;
}

.clear-button:hover {
  color: #1d4ed8;
}

/* LOADING AND EMPTY STATES */
.state-card {
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  background: #ffffff;
  padding: 55px 20px;
  text-align: center;
}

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

/* PAGINATION */
.pagination-button {
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  background: #ffffff;
  padding: 8px 13px;
  color: #475569;
  font-size: 12px;
  font-weight: 600;
  transition: background 0.2s ease;
}

.pagination-button:hover:not(:disabled) {
  background: #f8fafc;
}

.pagination-button:disabled {
  cursor: not-allowed;
  opacity: 0.4;
}

/* RESPONSIVE */
@media (min-width: 640px) {
  .page-intro {
    flex-direction: row;
    align-items: center;
  }

  .ticket-footer {
    flex-direction: row;
    align-items: center;
  }
}

@media (max-width: 640px) {
  .ticket-details {
    grid-template-columns: 1fr;
  }

  .ticket-card {
    padding: 17px;
  }

  .filter-card {
    padding: 18px;
  }

  .page-intro {
    padding: 18px;
  }
}
</style>