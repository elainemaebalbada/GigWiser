
<script setup lang="ts">
import DashboardLayout from '~/components/layout/DashboardLayout.vue'

definePageMeta({
  middleware: 'auth',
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
  deadline: string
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
  created_at: string
  gig: ContractGig | null
  bid: ContractBid | null
  client: ContractParticipant | null
  freelancer: ContractParticipant | null
}

interface ContractThread {
  id: number
  contract_id: number
  created_at: string
  updated_at: string
}

interface Attachment {
  id: number
  message_id: number
  file_name: string
  mime_type: string
  file_size: number
  created_at: string
}

interface ThreadMessage {
  id: number
  thread_id: number
  sender_id: number
  message: string | null
  external_url: string | null
  created_at: string
  attachments: Attachment[]
}

const route = useRoute()
const { api } = useApi()
const { currentUser, role } = useAuth()

const contract = ref<Contract | null>(null)
const thread = ref<ContractThread | null>(null)
const messages = ref<ThreadMessage[]>([])

const loading = ref(true)
const sending = ref(false)
const errorMessage = ref('')
const actionError = ref('')
const successMessage = ref('')

const messageText = ref('')
const externalUrl = ref('')
const selectedFiles = ref<File[]>([])
const fileInput = ref<HTMLInputElement | null>(null)

const editingMessageId = ref<number | null>(null)
const editingText = ref('')
const editingUrl = ref('')
const editing = ref(false)

const contractId = computed(() => Number(route.params.id))
const currentUserId = computed(() => currentUser.value?.id)
const isClient = computed(() => role.value === 'client')
const isCompleted = computed(() => contract.value?.status === 'paid_out')

const otherParticipant = computed<ContractParticipant | null>(() => {
  if (!contract.value) return null

  return Number(currentUserId.value) === contract.value.client_id
    ? contract.value.freelancer
    : contract.value.client
})

const allowedTypes = [
  'image/jpeg',
  'image/png',
  'image/webp',
  'application/pdf'
]

const maxFileSize = 10 * 1024 * 1024
const maxTotalSize = 20 * 1024 * 1024
const maxFiles = 5

const selectedFilesSize = computed(() =>
  selectedFiles.value.reduce((total, file) => total + file.size, 0)
)

async function fetchThread() {
  loading.value = true
  errorMessage.value = ''
  actionError.value = ''

  try {
    if (!Number.isInteger(contractId.value) || contractId.value <= 0) {
      throw new Error('Invalid contract ID.')
    }

    const contractData = await api<Contract[]>('/api/contracts/my-contracts')

    contract.value = contractData.find(
      item => item.id === contractId.value
    ) ?? null

    if (!contract.value) {
      throw new Error(
        'This contract does not exist or does not belong to your account.'
      )
    }

    const [threadData, messageData] = await Promise.all([
      api<ContractThread>(`/api/contract-threads/${contractId.value}`),
      api<ThreadMessage[]>(`/api/contract-threads/${contractId.value}/messages`)
    ])

    thread.value = threadData
    messages.value = messageData
  } catch (error: unknown) {
    errorMessage.value = getErrorMessage(error)
  } finally {
    loading.value = false
  }
}

function getErrorMessage(error: unknown) {
  const apiError = error as {
    data?: { detail?: string }
    message?: string
  }

  return apiError.data?.detail ||
    apiError.message ||
    'The request could not be completed. Please try again.'
}

function formatDateTime(date: string) {
  return new Date(date).toLocaleString('en-PH', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit'
  })
}

function formatFileSize(size: number) {
  if (size < 1024 * 1024) {
    return `${(size / 1024).toFixed(1)} KB`
  }

  return `${(size / (1024 * 1024)).toFixed(2)} MB`
}

function formatCurrency(amount: number | string) {
  return new Intl.NumberFormat('en-PH', {
    style: 'currency',
    currency: 'PHP'
  }).format(Number(amount))
}

function isOwnMessage(message: ThreadMessage) {
  return Number(message.sender_id) === Number(currentUserId.value)
}

function getSenderInfo(message: ThreadMessage): ContractParticipant | null {
  if (!contract.value) return null

  if (Number(message.sender_id) === contract.value.client_id) {
    return contract.value.client
  }

  if (Number(message.sender_id) === contract.value.freelancer_id) {
    return contract.value.freelancer
  }

  return null
}

function getSenderLabel(message: ThreadMessage) {
  if (isOwnMessage(message)) return 'You'

  return getSenderInfo(message)?.full_name ?? `User #${message.sender_id}`
}

function getInitials(name: string) {
  const parts = name.trim().split(/\s+/).filter(Boolean)

  if (!parts.length) return 'U'

  return parts
    .slice(0, 2)
    .map(part => part.charAt(0).toUpperCase())
    .join('')
}

function validateExternalUrl(value: string) {
  if (!value.trim()) return true

  try {
    const url = new URL(value.trim())
    return url.protocol === 'https:' && Boolean(url.hostname)
  } catch {
    return false
  }
}

function handleFileSelection(event: Event) {
  actionError.value = ''

  const target = event.target as HTMLInputElement
  const incomingFiles = Array.from(target.files ?? [])

  if (!incomingFiles.length) return

  const combined = [...selectedFiles.value, ...incomingFiles]

  if (combined.length > maxFiles) {
    actionError.value = 'You can attach a maximum of five files to one message.'
    target.value = ''
    return
  }

  if (combined.some(file => !allowedTypes.includes(file.type))) {
    actionError.value = 'Only JPEG, PNG, WebP, and PDF files are allowed.'
    target.value = ''
    return
  }

  if (combined.some(file => file.size <= 0 || file.size > maxFileSize)) {
    actionError.value = 'Each attachment must be greater than 0 bytes and no larger than 10 MB.'
    target.value = ''
    return
  }

  const totalSize = combined.reduce((total, file) => total + file.size, 0)

  if (totalSize > maxTotalSize) {
    actionError.value = 'The total size of attachments cannot exceed 20 MB.'
    target.value = ''
    return
  }

  selectedFiles.value = combined
  target.value = ''
}

function removeSelectedFile(index: number) {
  selectedFiles.value.splice(index, 1)
}

function clearComposer() {
  messageText.value = ''
  externalUrl.value = ''
  selectedFiles.value = []

  if (fileInput.value) {
    fileInput.value.value = ''
  }
}

async function sendMessage() {
  if (isCompleted.value) return

  actionError.value = ''
  successMessage.value = ''

  const text = messageText.value.trim()
  const url = externalUrl.value.trim()

  if (!text && !url && selectedFiles.value.length === 0) {
    actionError.value = 'Enter a message, add an HTTPS link, or attach a file.'
    return
  }

  if (text.length > 5000) {
    actionError.value = 'Messages cannot exceed 5,000 characters.'
    return
  }

  if (url && !validateExternalUrl(url)) {
    actionError.value = 'The external link must be a valid HTTPS URL.'
    return
  }

  if (url.length > 2000) {
    actionError.value = 'The external link cannot exceed 2,000 characters.'
    return
  }

  const formData = new FormData()

  if (text) formData.append('message', text)
  if (url) formData.append('external_url', url)

  for (const file of selectedFiles.value) {
    formData.append('files', file)
  }

  sending.value = true

  try {
    const savedMessage = await api<ThreadMessage>(
      `/api/contract-threads/${contractId.value}/messages`,
      {
        method: 'POST',
        body: formData
      }
    )

    messages.value.push(savedMessage)
    clearComposer()
    successMessage.value = 'Your message was sent.'
  } catch (error: unknown) {
    actionError.value = getErrorMessage(error)
  } finally {
    sending.value = false
  }
}

function startEditing(message: ThreadMessage) {
  editingMessageId.value = message.id
  editingText.value = message.message ?? ''
  editingUrl.value = message.external_url ?? ''
  actionError.value = ''
  successMessage.value = ''
}

function cancelEditing() {
  editingMessageId.value = null
  editingText.value = ''
  editingUrl.value = ''
}

async function saveEdit(message: ThreadMessage) {
  if (isCompleted.value || editingMessageId.value !== message.id) return

  actionError.value = ''
  successMessage.value = ''

  const text = editingText.value.trim()
  const url = editingUrl.value.trim()

  if (text.length > 5000) {
    actionError.value = 'Messages cannot exceed 5,000 characters.'
    return
  }

  if (url && !validateExternalUrl(url)) {
    actionError.value = 'The external link must be a valid HTTPS URL.'
    return
  }

  if (url.length > 2000) {
    actionError.value = 'The external link cannot exceed 2,000 characters.'
    return
  }

  if (!text && !url && message.attachments.length === 0) {
    actionError.value = 'A message must contain text, an external URL, or an attachment.'
    return
  }

  editing.value = true

  try {
    const updatedMessage = await api<ThreadMessage>(
      `/api/contract-threads/${contractId.value}/messages/${message.id}`,
      {
        method: 'PATCH',
        body: {
          message: text || null,
          external_url: url || null
        }
      }
    )

    const index = messages.value.findIndex(item => item.id === message.id)

    if (index !== -1) {
      messages.value[index] = updatedMessage
    }

    cancelEditing()
    successMessage.value = 'Your message was updated.'
  } catch (error: unknown) {
    actionError.value = getErrorMessage(error)
  } finally {
    editing.value = false
  }
}

async function deleteMessage(message: ThreadMessage) {
  if (isCompleted.value) return

  const confirmed = window.confirm(
    'Are you sure you want to delete this message and its attachments?'
  )

  if (!confirmed) return

  actionError.value = ''
  successMessage.value = ''

  try {
    await api(
      `/api/contract-threads/${contractId.value}/messages/${message.id}`,
      { method: 'DELETE' }
    )

    messages.value = messages.value.filter(item => item.id !== message.id)
    successMessage.value = 'Your message was deleted.'
  } catch (error: unknown) {
    actionError.value = getErrorMessage(error)
  }
}

async function downloadAttachment(attachment: Attachment) {
  actionError.value = ''

  const downloadWindow = window.open('', '_blank')

  try {
    const result = await api<{ download_url: string; expires_in: number }>(
      `/api/contract-threads/${contractId.value}/attachments/${attachment.id}/download`
    )

    if (downloadWindow) {
      downloadWindow.location.href = result.download_url
    } else {
      window.location.href = result.download_url
    }
  } catch (error: unknown) {
    downloadWindow?.close()
    actionError.value = getErrorMessage(error)
  }
}

function goBack() {
  navigateTo('/dashboard/tickets')
}

onMounted(fetchThread)
</script>

<template>
  <DashboardLayout
    title="Gig Ticket Thread"
    description="Discuss your contract and exchange project-related files."
  >
    <div class="mx-auto max-w-5xl space-y-5">
      <button type="button" class="back-button" @click="goBack">
        <span aria-hidden="true">&lt;</span>
        Back to Gig Tickets
      </button>

      <section v-if="loading" class="state-card">
        <div class="loading-spinner mx-auto"></div>
        <p class="mt-4 text-sm font-semibold text-[#172B52]">
          Loading Gig Ticket Thread...
        </p>
      </section>

      <section v-else-if="errorMessage" class="state-card">
        <h2 class="text-lg font-bold text-[#172B52]">Unable to Open Thread</h2>
        <p class="mt-2 text-sm text-red-600">{{ errorMessage }}</p>
        <button type="button" class="primary-button mt-5" @click="fetchThread">
          Try Again
        </button>
      </section>

      <template v-else-if="contract && thread">
        <section class="contract-banner">
          <div class="min-w-0">
            <p class="text-xs font-bold uppercase tracking-wider text-blue-600">
              Gig Ticket #{{ contract.id }}
            </p>

            <h1 class="mt-2 text-xl font-extrabold text-[#172B52]">
              {{ contract.gig?.title || `Contract #${contract.id} Discussion` }}
            </h1>

            <p class="mt-2 text-xs text-slate-600">
              {{ contract.client?.full_name || 'Client' }}
              <span class="mx-1">·</span>
              {{ contract.freelancer?.full_name || 'Freelancer' }}
            </p>

            <p class="mt-1 text-xs text-slate-400">
              Bid #{{ contract.bid_id }}
              <span class="mx-1">·</span>
              Contract #{{ contract.id }}
            </p>

            <p class="mt-2 text-sm font-bold text-[#172B52]">
              {{ formatCurrency(contract.agreed_amount) }}
            </p>
          </div>

          <span
            class="status-badge"
            :class="{
              'status-green': contract.status === 'paid_out',
              'status-purple': contract.status === 'ready_for_payout',
              'status-blue': !['paid_out', 'ready_for_payout'].includes(contract.status)
            }"
          >
            {{ contract.status.replace(/_/g, ' ').replace(/\b\w/g, letter => letter.toUpperCase()) }}
          </span>
        </section>

        <div v-if="isCompleted" class="notice-panel">
          This contract has been paid out. The thread is read-only, so you can
          view previous messages and download attachments, but cannot send,
          edit, or delete messages.
        </div>

        <div
          v-if="actionError"
          class="message-panel message-error"
          role="alert"
        >
          {{ actionError }}
        </div>

        <div
          v-if="successMessage"
          class="message-panel message-success"
          role="status"
        >
          {{ successMessage }}
        </div>

        <section class="thread-card">
          <div class="thread-heading">
            <div>
              <h2 class="text-base font-bold text-[#172B52]">Conversation</h2>
              <p class="mt-1 text-xs text-slate-500">
                Messages are visible to the client and freelancer assigned to this contract.
              </p>
            </div>

            <button
              type="button"
              class="refresh-button"
              @click="fetchThread"
            >
              Refresh
            </button>
          </div>

          <div v-if="otherParticipant" class="participant-card">
            <img
              v-if="otherParticipant.profile_picture_url"
              :src="otherParticipant.profile_picture_url"
              :alt="otherParticipant.full_name"
              class="participant-avatar"
            />

            <div
              v-else
              class="participant-avatar participant-avatar-fallback"
            >
              {{ getInitials(otherParticipant.full_name) }}
            </div>

            <div class="min-w-0">
              <p class="text-sm font-bold text-[#172B52]">
                {{ otherParticipant.full_name }}
              </p>

              <p class="text-xs text-slate-500">
                {{
                  otherParticipant.username
                    ? `@${otherParticipant.username}`
                    : 'Contract participant'
                }}
              </p>
            </div>

            <span class="participant-role">
              {{ isClient ? 'Freelancer' : 'Client' }}
            </span>
          </div>

          <div v-if="messages.length" class="message-list">
            <article
              v-for="message in messages"
              :key="message.id"
              class="message-row"
              :class="{ 'message-row-own': isOwnMessage(message) }"
            >
              <div class="message-avatar">
                <img
                  v-if="getSenderInfo(message)?.profile_picture_url"
                  :src="getSenderInfo(message)!.profile_picture_url!"
                  :alt="getSenderLabel(message)"
                  class="message-avatar-image"
                />

                <div
                  v-else
                  class="message-avatar-fallback"
                >
                  {{ getInitials(getSenderInfo(message)?.full_name || 'User') }}
                </div>
              </div>

              <div
                class="message-bubble"
                :class="isOwnMessage(message) ? 'message-own' : 'message-other'"
              >
                <div class="message-meta">
                  <span class="font-bold">
                    {{ getSenderLabel(message) }}
                  </span>
                  <span>{{ formatDateTime(message.created_at) }}</span>
                </div>

                <template v-if="editingMessageId === message.id">
                  <div class="mt-4 space-y-3">
                    <div>
                      <label class="form-label" :for="`edit-message-${message.id}`">
                        Message
                      </label>
                      <textarea
                        :id="`edit-message-${message.id}`"
                        v-model="editingText"
                        maxlength="5000"
                        rows="4"
                        class="form-input"
                        placeholder="Edit your message..."
                      />
                    </div>

                    <div>
                      <label class="form-label" :for="`edit-url-${message.id}`">
                        External HTTPS Link
                      </label>
                      <input
                        :id="`edit-url-${message.id}`"
                        v-model="editingUrl"
                        type="url"
                        maxlength="2000"
                        class="form-input"
                        placeholder="https://example.com"
                      />
                    </div>

                    <div class="flex flex-wrap gap-2">
                      <button
                        type="button"
                        class="primary-button"
                        :disabled="editing"
                        @click="saveEdit(message)"
                      >
                        {{ editing ? 'Saving...' : 'Save Changes' }}
                      </button>

                      <button
                        type="button"
                        class="secondary-button"
                        :disabled="editing"
                        @click="cancelEditing"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                </template>

                <template v-else>
                  <p v-if="message.message" class="message-text">
                    {{ message.message }}
                  </p>

                  <a
                    v-if="message.external_url"
                    :href="message.external_url"
                    target="_blank"
                    rel="noopener noreferrer"
                    class="external-link"
                  >
                    {{ message.external_url }}
                    <span aria-hidden="true">↗</span>
                  </a>

                  <div
                    v-if="message.attachments?.length"
                    class="attachment-list"
                  >
                    <p class="attachment-heading">
                      Attachments ({{ message.attachments.length }})
                    </p>

                    <button
                      v-for="attachment in message.attachments"
                      :key="attachment.id"
                      type="button"
                      class="attachment-item"
                      @click="downloadAttachment(attachment)"
                    >
                      <span class="attachment-icon">
                        {{ attachment.mime_type === 'application/pdf' ? 'PDF' : 'IMG' }}
                      </span>

                      <span class="min-w-0 flex-1 text-left">
                        <span class="block break-all text-xs font-semibold">
                          {{ attachment.file_name }}
                        </span>

                        <span class="mt-1 block text-[10px] opacity-70">
                          {{ formatFileSize(attachment.file_size) }}
                        </span>
                      </span>

                      <span aria-hidden="true">↓</span>
                    </button>
                  </div>

                  <div
                    v-if="isOwnMessage(message) && !isCompleted"
                    class="message-actions"
                  >
                    <button type="button" @click="startEditing(message)">
                      Edit
                    </button>

                    <button type="button" @click="deleteMessage(message)">
                      Delete
                    </button>
                  </div>
                </template>
              </div>
            </article>
          </div>

          <div v-else class="empty-messages">
            <div class="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-blue-50 text-blue-600">
              <svg
                class="h-6 w-6"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.7"
              >
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  d="M21 11.5a8.5 8.5 0 0 1-12.5 7.5L3 21l1.5-5.5A8.5 8.5 0 1 1 21 11.5Z"
                />
                <path stroke-linecap="round" d="M8 11h8M8 15h5" />
              </svg>
            </div>

            <h3 class="mt-3 text-sm font-bold text-[#172B52]">
              No Messages Yet
            </h3>

            <p class="mt-1 text-xs text-slate-500">
              Start the discussion by sending the first message.
            </p>
          </div>
        </section>

        <section v-if="!isCompleted" class="composer-card">
          <h2 class="text-base font-bold text-[#172B52]">Send a Message</h2>

          <p class="mt-1 text-xs text-slate-500">
            You can send a message, an HTTPS link, attachments, or combine them.
          </p>

          <form class="mt-5 space-y-4" @submit.prevent="sendMessage">
            <div>
              <label for="message-text" class="form-label">Message</label>

              <textarea
                id="message-text"
                v-model="messageText"
                maxlength="5000"
                rows="4"
                class="form-input"
                placeholder="Write your message here..."
              />

              <p class="mt-1 text-right text-[10px] text-slate-400">
                {{ messageText.length }}/5000
              </p>
            </div>

            <div>
              <label for="external-url" class="form-label">
                External HTTPS Link (Optional)
              </label>

              <input
                id="external-url"
                v-model="externalUrl"
                type="url"
                maxlength="2000"
                class="form-input"
                placeholder="https://example.com"
              />
            </div>

            <div>
              <label class="form-label">Attachments (Optional)</label>

              <input
                ref="fileInput"
                type="file"
                multiple
                accept=".jpg,.jpeg,.png,.webp,.pdf,image/jpeg,image/png,image/webp,application/pdf"
                class="file-input"
                @change="handleFileSelection"
              />

              <p class="mt-2 text-[11px] leading-5 text-slate-500">
                JPEG, PNG, WebP, or PDF. Maximum 5 files, 10 MB each, and 20 MB combined.
              </p>

              <div v-if="selectedFiles.length" class="mt-3 space-y-2">
                <div
                  v-for="(file, index) in selectedFiles"
                  :key="`${file.name}-${index}`"
                  class="selected-file"
                >
                  <span class="min-w-0 flex-1 break-all text-xs font-semibold text-[#172B52]">
                    {{ file.name }}

                    <span class="ml-1 font-normal text-slate-400">
                      ({{ formatFileSize(file.size) }})
                    </span>
                  </span>

                  <button
                    type="button"
                    class="remove-file"
                    @click="removeSelectedFile(index)"
                  >
                    Remove
                  </button>
                </div>

                <p class="text-right text-[10px] text-slate-500">
                  Total: {{ formatFileSize(selectedFilesSize) }} / 20 MB
                </p>
              </div>
            </div>

            <div class="flex flex-col justify-between gap-3 border-t border-slate-100 pt-4 sm:flex-row sm:items-center">
              <p class="text-[11px] text-slate-400">
                Messages and attachments are saved to this contract's thread.
              </p>

              <button
                type="submit"
                class="primary-button"
                :disabled="sending"
              >
                {{ sending ? 'Sending...' : 'Send Message' }}
              </button>
            </div>
          </form>
        </section>
      </template>
    </div>
  </DashboardLayout>
</template>

<style scoped>
.back-button {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  color: #64748b;
  font-size: 13px;
  font-weight: 600;
}

.back-button:hover {
  color: #2563eb;
}

.contract-banner,
.thread-card,
.composer-card,
.state-card {
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  background: white;
  padding: 22px;
}

.contract-banner {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 15px;
  background: linear-gradient(110deg, #ffffff 0%, #eff5ff 65%, #e5efff 100%);
  border: 1px solid #bfdbfe;
  border-radius: 14px;
  padding: 22px 24px;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.035);
}

.status-badge {
  display: inline-flex;
  width: fit-content;
  flex-shrink: 0;
  border: 1px solid #bfdbfe;
  border-radius: 8px;
  background: #eff6ff;
  padding: 7px 11px;
  color: #2563eb;
  font-size: 11px;
  font-weight: 700;
  text-transform: capitalize;
}

.status-green {
  border-color: #bbf7d0;
  background: #f0fdf4;
  color: #15803d;
}

.status-purple {
  border-color: #ddd6fe;
  background: #f5f3ff;
  color: #6d28d9;
}

.notice-panel {
  border: 1px solid #fde68a;
  border-radius: 10px;
  background: #fffbeb;
  padding: 13px 15px;
  color: #92400e;
  font-size: 12px;
  line-height: 1.6;
}

.thread-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  border-bottom: 1px solid #e2e8f0;
  padding-bottom: 17px;
}

.refresh-button {
  border: 1px solid #bfdbfe;
  border-radius: 7px;
  padding: 8px 12px;
  color: #2563eb;
  font-size: 11px;
  font-weight: 700;
}

.refresh-button:hover {
  background: #eff6ff;
}

.participant-card {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 17px;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  background: #f8fafc;
  padding: 12px;
}

.participant-avatar {
  width: 42px;
  height: 42px;
  flex-shrink: 0;
  border-radius: 50%;
  object-fit: cover;
}

.participant-avatar-fallback,
.message-avatar-fallback {
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: #dbeafe;
  color: #1d4ed8;
  font-size: 12px;
  font-weight: 800;
}

.participant-role {
  margin-left: auto;
  flex-shrink: 0;
  border-radius: 20px;
  background: #eff6ff;
  padding: 5px 9px;
  color: #2563eb;
  font-size: 10px;
  font-weight: 700;
}

.message-list {
  display: flex;
  flex-direction: column;
  gap: 18px;
  padding: 22px 0 5px;
}

.message-row {
  display: flex;
  align-items: flex-end;
  justify-content: flex-start;
  gap: 10px;
}

.message-row-own {
  flex-direction: row-reverse;
  justify-content: flex-start;
}

.message-avatar {
  flex-shrink: 0;
}

.message-avatar-image,
.message-avatar-fallback {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  object-fit: cover;
}

.message-avatar-fallback {
  font-size: 10px;
}

.message-bubble {
  width: min(100%, 650px);
  min-width: 0;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 14px 16px;
}

.message-other {
  background: #f8fafc;
}

.message-own {
  border-color: #bfdbfe;
  background: #eff6ff;
}

.message-meta {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 8px;
  color: #64748b;
  font-size: 10px;
}

.message-text {
  margin-top: 13px;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
  color: #172b52;
  font-size: 13px;
  line-height: 1.7;
}

.external-link {
  display: flex;
  align-items: flex-start;
  gap: 7px;
  margin-top: 12px;
  overflow-wrap: anywhere;
  color: #2563eb;
  font-size: 12px;
  text-decoration: underline;
}

.attachment-list {
  margin-top: 14px;
  border-top: 1px solid #dbeafe;
  padding-top: 12px;
}

.attachment-heading {
  margin-bottom: 8px;
  color: #64748b;
  font-size: 10px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: .04em;
}

.attachment-item {
  display: flex;
  width: 100%;
  align-items: center;
  gap: 10px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  background: white;
  padding: 10px;
  color: #172b52;
  text-align: left;
}

.attachment-item + .attachment-item {
  margin-top: 7px;
}

.attachment-item:hover {
  border-color: #93c5fd;
  background: #f8fbff;
}

.attachment-icon {
  display: flex;
  width: 36px;
  height: 36px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border-radius: 7px;
  background: #eff6ff;
  color: #2563eb;
  font-size: 9px;
  font-weight: 800;
}

.message-actions {
  display: flex;
  justify-content: flex-end;
  gap: 14px;
  margin-top: 12px;
  border-top: 1px solid #dbeafe;
  padding-top: 10px;
}

.message-actions button {
  color: #2563eb;
  font-size: 10px;
  font-weight: 700;
}

.message-actions button:last-child {
  color: #dc2626;
}

.empty-messages {
  padding: 48px 15px;
  text-align: center;
}

.form-label {
  display: block;
  margin-bottom: 7px;
  color: #172b52;
  font-size: 12px;
  font-weight: 600;
}

.form-input {
  box-sizing: border-box;
  width: 100%;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  background: white;
  padding: 11px 12px;
  color: #172b52;
  font-size: 12px;
  outline: none;
}

.form-input:focus {
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, .1);
}

.file-input {
  display: block;
  width: 100%;
  border: 1px dashed #cbd5e1;
  border-radius: 8px;
  background: #f8fafc;
  padding: 12px;
  color: #475569;
  font-size: 11px;
}

.selected-file {
  display: flex;
  align-items: center;
  gap: 12px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 9px 11px;
}

.remove-file {
  flex-shrink: 0;
  color: #dc2626;
  font-size: 10px;
  font-weight: 700;
}

.primary-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border-radius: 8px;
  background: #2563eb;
  padding: 10px 15px;
  color: white;
  font-size: 12px;
  font-weight: 600;
}

.primary-button:hover:not(:disabled) {
  background: #1d4ed8;
}

.primary-button:disabled {
  cursor: not-allowed;
  opacity: .6;
}

.secondary-button {
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  padding: 10px 15px;
  color: #475569;
  font-size: 12px;
  font-weight: 600;
}

.message-panel {
  border: 1px solid;
  border-radius: 9px;
  padding: 12px 15px;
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

.state-card {
  padding: 55px 20px;
  text-align: center;
}

.loading-spinner {
  width: 32px;
  height: 32px;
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

@media (min-width: 640px) {
  .contract-banner {
    flex-direction: row;
    align-items: center;
  }
}

@media (max-width: 480px) {
  .contract-banner,
  .thread-card,
  .composer-card {
    padding: 16px;
  }

  .participant-card {
    flex-wrap: wrap;
  }

  .participant-role {
    margin-left: 54px;
  }

  .message-bubble {
    padding: 11px 12px;
  }
}
</style>