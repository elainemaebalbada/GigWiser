
<script setup lang="ts">
import { onMounted, ref } from 'vue'
import DashboardLayout from '~/components/layout/DashboardLayout.vue'

definePageMeta({
  middleware: 'auth',
  roles: ['freelancer']
})

interface PortfolioItem {
  id: number
  user_id: number
  title: string
  description: string | null
  file_url: string
  created_at: string
  updated_at?: string
}

const { api } = useApi()

const items = ref<PortfolioItem[]>([])
const loading = ref(true)
const saving = ref(false)

const errorMessage = ref('')
const successMessage = ref('')

const title = ref('')
const description = ref('')
const selectedFile = ref<File | null>(null)
const fileInput = ref<HTMLInputElement | null>(null)

const editingId = ref<number | null>(null)
const editingTitle = ref('')
const editingDescription = ref('')
const replacementFile = ref<File | null>(null)

function isImage(url: string) {
  return /\.(jpe?g|png|webp)(\?|$)/i.test(url)
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat('en-PH', {
    year: 'numeric',
    month: 'short',
    day: 'numeric'
  }).format(new Date(value))
}

function clearMessages() {
  errorMessage.value = ''
  successMessage.value = ''
}

function errorText(error: any, fallback: string) {
  return error?.data?.detail ||
    error?.data?.message ||
    error?.message ||
    fallback
}

async function loadItems() {
  loading.value = true
  errorMessage.value = ''

  try {
    items.value = await api<PortfolioItem[]>(
      '/api/profiles/me/portfolio'
    )
  } catch (error) {
    errorMessage.value = errorText(
      error,
      'Unable to load your portfolio.'
    )
  } finally {
    loading.value = false
  }
}

function handleFile(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0] || null

  clearMessages()

  if (!file) {
    selectedFile.value = null
    return
  }

  const allowedTypes = [
    'image/jpeg',
    'image/png',
    'image/webp',
    'application/pdf'
  ]

  if (!allowedTypes.includes(file.type)) {
    errorMessage.value =
      'Only JPEG, PNG, WebP, and PDF files are allowed.'

    input.value = ''
    selectedFile.value = null
    return
  }

  if (file.size > 10 * 1024 * 1024) {
    errorMessage.value =
      'The selected file exceeds the 10 MB limit.'

    input.value = ''
    selectedFile.value = null
    return
  }

  selectedFile.value = file
}

async function addItem() {
  if (!title.value.trim() || !selectedFile.value) {
    errorMessage.value =
      'Add a title and choose a file before uploading.'
    return
  }

  clearMessages()
  saving.value = true

  try {
    const body = new FormData()

    body.append('title', title.value.trim())
    body.append('description', description.value.trim())
    body.append('file', selectedFile.value)

    await api('/api/profiles/me/portfolio', {
      method: 'POST',
      body
    })

    title.value = ''
    description.value = ''
    selectedFile.value = null

    if (fileInput.value) {
      fileInput.value.value = ''
    }

    await loadItems()

    successMessage.value =
      'Portfolio item uploaded successfully.'
  } catch (error) {
    errorMessage.value = errorText(
      error,
      'Unable to upload this portfolio item.'
    )
  } finally {
    saving.value = false
  }
}

function editItem(item: PortfolioItem) {
  replacementFile.value = null
  editingId.value = item.id
  editingTitle.value = item.title
  editingDescription.value = item.description || ''
}

function cancelEdit() {
  replacementFile.value = null
  editingId.value = null
  editingTitle.value = ''
  editingDescription.value = ''
}

async function saveEdit(id: number) {
  if (!editingTitle.value.trim()) {
    errorMessage.value = 'Portfolio title is required.'
    return
  }

  clearMessages()
  saving.value = true

  try {
    const path = `/api/profiles/me/portfolio/${id}`
    const title = editingTitle.value.trim()
    const description = editingDescription.value.trim()

    if (replacementFile.value) {
      const body = new FormData()
      body.append('title', title)
      body.append('description', description)
      body.append('file', replacementFile.value)
      await api(`${path}/file`, { method: 'PUT', body })
    } else {
      await api(path, {
        method: 'PUT',
        body: { title, description: description || null }
      })
    }

    cancelEdit()
    await loadItems()

    successMessage.value = 'Portfolio item updated.'
  } catch (error) {
    errorMessage.value = errorText(
      error,
      'Unable to update this item.'
    )
  } finally {
    saving.value = false
  }
}

async function removeItem(item: PortfolioItem) {
  if (!window.confirm(
    `Delete "${item.title}" from your portfolio?`
  )) {
    return
  }

  clearMessages()

  try {
    await api(`/api/profiles/me/portfolio/${item.id}`, {
      method: 'DELETE'
    })

    items.value = items.value.filter(
      entry => entry.id !== item.id
    )

    successMessage.value = 'Portfolio item deleted.'
  } catch (error) {
    errorMessage.value = errorText(
      error,
      'Unable to delete this item.'
    )
  }
}

onMounted(loadItems)
</script>

<template>
  <DashboardLayout
    title="My Portfolio"
    description="Showcase your work, projects, and professional experience."
  >
    <div class="mx-auto max-w-5xl space-y-6">

      <!-- INTRODUCTION -->
      <section>
        <h2 class="dashboard-heading text-xl font-bold text-[#172B52]">
          Showcase Your Work
        </h2>
        <p class="mt-1 text-sm text-slate-500">
          Upload and organize examples of your work to help clients understand your skills and experience.
        </p>
      </section>

      <!-- ERROR MESSAGE -->
      <div
        v-if="errorMessage"
        role="alert"
        class="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700"
      >
        {{ errorMessage }}
      </div>

      <!-- SUCCESS MESSAGE -->
      <div
        v-if="successMessage"
        role="status"
        class="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-700"
      >
        {{ successMessage }}
      </div>

      <!-- 01 ADD PORTFOLIO ITEM -->
      <section class="form-section">
        <div class="section-heading">
          <div class="section-number">01</div>
          <div>
            <h3>Add Portfolio Item</h3>
            <p>Upload a project image or document to showcase your work.</p>
          </div>
        </div>

        <form
          class="mt-6 space-y-5"
          @submit.prevent="addItem"
        >
          <!-- PROJECT TITLE -->
          <div>
            <label for="projectTitle" class="form-label">
              Project Title <span class="required">*</span>
            </label>

            <input
              id="projectTitle"
              v-model="title"
              type="text"
              maxlength="150"
              required
              placeholder="e.g. E-commerce Website"
              class="form-input"
            >

            <p class="field-hint">
              Give your project a clear and descriptive title.
            </p>
          </div>

          <!-- PROJECT FILE -->
          <div>
            <label for="projectFile" class="form-label">
              Project File <span class="required">*</span>
            </label>

            <input
              id="projectFile"
              ref="fileInput"
              type="file"
              accept="image/jpeg,image/png,image/webp,application/pdf"
              required
              class="form-input file-input"
              @change="handleFile"
            >

            <p class="field-hint">
              Accepted formats: JPEG, PNG, WebP, and PDF. Maximum file size: 10 MB.
            </p>

            <div
              v-if="selectedFile"
              class="mt-3 flex items-center gap-3 rounded-lg border border-blue-100 bg-blue-50 p-3"
            >
              <div class="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-white text-xs font-bold text-blue-700">
                {{ selectedFile.type === 'application/pdf' ? 'PDF' : 'IMG' }}
              </div>

              <div class="min-w-0 flex-1">
                <p class="truncate text-xs font-semibold text-blue-900">
                  {{ selectedFile.name }}
                </p>
                <p class="mt-0.5 text-xs text-blue-700">
                  {{ (selectedFile.size / (1024 * 1024)).toFixed(2) }} MB
                </p>
              </div>
            </div>
          </div>

          <!-- DESCRIPTION -->
          <div>
            <div class="flex items-center justify-between gap-2">
              <label for="projectDescription" class="form-label mb-0">
                Project Description
                <span class="font-normal text-slate-400">(Optional)</span>
              </label>

              <span class="text-xs text-slate-400">
                {{ description.length }} / 2,000
              </span>
            </div>

            <textarea
              id="projectDescription"
              v-model="description"
              maxlength="2000"
              rows="4"
              placeholder="Describe your role, tools used, or project outcome..."
              class="form-input mt-2 resize-y"
            />

            <p class="field-hint">
              Briefly explain what the project is about and the work you contributed.
            </p>
          </div>

          <!-- FORM ACTIONS -->
          <div class="form-actions">
            <button
              type="submit"
              :disabled="saving"
              class="primary-button"
            >
              {{ saving ? 'Uploading...' : 'Upload Portfolio Item' }}
            </button>
          </div>
        </form>
      </section>

      <!-- 02 PORTFOLIO COLLECTION -->
      <section class="form-section">
        <div class="section-heading">
          <div class="section-number">02</div>
          <div>
            <h3>Your Portfolio</h3>
            <p>View and manage the projects you have uploaded.</p>
          </div>
        </div>

        <div class="mt-6">
          <!-- PORTFOLIO COUNT AND REFRESH -->
          <div class="mb-5 flex flex-wrap items-center justify-between gap-3">
            <div>
              <p class="text-sm font-semibold text-[#172B52]">
                Your Work
              </p>
              <p class="mt-1 text-xs text-slate-500">
                {{ items.length }}
                {{ items.length === 1 ? 'item' : 'items' }}
                in your portfolio
              </p>
            </div>

            <button
              type="button"
              :disabled="loading"
              class="text-sm font-semibold text-blue-700 transition hover:text-blue-900 disabled:opacity-50"
              @click="loadItems"
            >
              {{ loading ? 'Refreshing...' : 'Refresh' }}
            </button>
          </div>

          <!-- LOADING -->
          <div
            v-if="loading"
            class="rounded-xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500"
          >
            Loading your portfolio...
          </div>

          <!-- EMPTY STATE -->
          <div
            v-else-if="items.length === 0"
            class="rounded-xl border border-dashed border-slate-300 bg-slate-50 px-6 py-14 text-center"
          >
            <div class="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-blue-50 text-2xl text-blue-700">
              ✦
            </div>

            <h3 class="mt-4 font-semibold text-[#172B52]">
              Your Portfolio Is Empty
            </h3>

            <p class="mx-auto mt-1 max-w-md text-sm leading-relaxed text-slate-500">
              You haven't uploaded any projects yet. Add your first portfolio item to show clients what you can do.
            </p>
          </div>

          <!-- PORTFOLIO GRID -->
          <div
            v-else
            class="grid gap-5 sm:grid-cols-2 xl:grid-cols-3"
          >
            <article
              v-for="item in items"
              :key="item.id"
              class="portfolio-card"
            >
              <!-- FILE PREVIEW -->
              <a
                :href="item.file_url"
                target="_blank"
                rel="noopener noreferrer"
                class="portfolio-preview"
                :aria-label="`Open ${item.title}`"
              >
                <img
                  v-if="isImage(item.file_url)"
                  :src="item.file_url"
                  :alt="item.title"
                  class="h-full w-full object-cover transition duration-300 hover:scale-105"
                >

                <div
                  v-else
                  class="text-center"
                >
                  <div class="text-4xl font-bold text-red-500">
                    PDF
                  </div>
                  <p class="mt-2 text-xs text-slate-500">
                    Open document
                  </p>
                </div>
              </a>

              <div class="flex flex-1 flex-col gap-4 p-5">
                <!-- EDIT MODE -->
                <template v-if="editingId === item.id">
                  <div>
                    <label
                      :for="`edit-title-${item.id}`"
                      class="form-label"
                    >
                      Project Title
                    </label>

                    <input
                      :id="`edit-title-${item.id}`"
                      v-model="editingTitle"
                      maxlength="150"
                      class="form-input"
                    >
                  </div>

                  <div>
                    <label
                      :for="`edit-description-${item.id}`"
                      class="form-label"
                    >
                      Description
                    </label>

                    <textarea
                      :id="`edit-description-${item.id}`"
                      v-model="editingDescription"
                      maxlength="2000"
                      rows="4"
                      class="form-input resize-y"
                    />
                  </div>

                  <div>
                    <label :for="`edit-file-${item.id}`" class="form-label">
                      Replace portfolio file (optional)
                    </label>
                    <input
                      :id="`edit-file-${item.id}`"
                      :key="item.id"
                      type="file"
                      accept="image/jpeg,image/png,image/webp,application/pdf"
                      class="form-input"
                      :disabled="saving"
                      @change="replacementFile = ($event.target as HTMLInputElement).files?.[0] ?? null"
                    >
                    <p class="mt-1 text-xs text-slate-500">
                      JPEG, PNG, WebP, or PDF, up to 10 MB.
                    </p>
                  </div>

                  <div class="flex flex-wrap gap-2 border-t border-slate-100 pt-3">
                    <button
                      type="button"
                      :disabled="saving"
                      class="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-blue-700 disabled:opacity-50"
                      @click="saveEdit(item.id)"
                    >
                      {{ saving ? 'Saving...' : 'Save Changes' }}
                    </button>

                    <button
                      type="button"
                      class="rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-600 transition hover:bg-slate-50"
                      @click="cancelEdit"
                    >
                      Cancel
                    </button>
                  </div>
                </template>

                <!-- DISPLAY MODE -->
                <template v-else>
                  <div class="flex-1">
                    <h3 class="text-sm font-bold text-[#172B52]">
                      {{ item.title }}
                    </h3>

                    <p class="mt-2 min-h-10 whitespace-pre-line text-xs leading-relaxed text-slate-500">
                      {{ item.description || 'No description provided.' }}
                    </p>
                  </div>

                  <div class="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3">
                    <span class="text-xs text-slate-400">
                      Added {{ formatDate(item.created_at) }}
                    </span>

                    <div class="flex gap-3">
                      <button
                        type="button"
                        class="text-xs font-semibold text-blue-700 transition hover:text-blue-900 hover:underline"
                        @click="editItem(item)"
                      >
                        Edit
                      </button>

                      <button
                        type="button"
                        class="text-xs font-semibold text-red-600 transition hover:text-red-800 hover:underline"
                        @click="removeItem(item)"
                      >
                        Delete
                      </button>
                    </div>
                  </div>
                </template>
              </div>
            </article>
          </div>
        </div>
      </section>
    </div>
  </DashboardLayout>
</template>

<style scoped>
.form-section {
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  background: #ffffff;
  padding: 26px;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.035);
}

.section-heading {
  display: flex;
  align-items: center;
  gap: 14px;
}

.section-number {
  display: flex;
  width: 40px;
  height: 40px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border-radius: 11px;
  background: #eff5ff;
  color: #2563eb;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 13px;
  font-weight: 700;
}

.section-heading h3 {
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 16px;
  font-weight: 700;
}

.section-heading p {
  margin-top: 3px;
  color: #64748b;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  font-weight: 400;
  line-height: 1.5;
}

.form-label {
  display: block;
  margin-bottom: 8px;
  color: #334155;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 13px;
  font-weight: 600;
}

.required {
  color: #dc2626;
  font-weight: 700;
}

.form-input {
  width: 100%;
  min-height: 44px;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  background: #ffffff;
  padding: 10px 12px;
  color: #172b52;
  font-family: 'Inter', sans-serif;
  font-size: 13px;
  font-weight: 400;
  outline: none;
  transition: border-color 0.2s, box-shadow 0.2s;
}

.form-input::placeholder {
  color: #94a3b8;
  font-family: 'Inter', sans-serif;
  font-weight: 400;
}

.form-input:focus {
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.12);
}

.file-input {
  padding: 7px 10px;
  color: #64748b;
}

.file-input::file-selector-button {
  margin-right: 12px;
  border: 0;
  border-radius: 6px;
  background: #eff5ff;
  padding: 7px 12px;
  color: #2563eb;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: background-color 0.2s;
}

.file-input::file-selector-button:hover {
  background: #dbeafe;
}

.field-hint {
  margin-top: 6px;
  color: #64748b;
  font-family: 'Inter', sans-serif;
  font-size: 11px;
  font-weight: 400;
  line-height: 1.5;
}

.form-actions {
  display: flex;
  justify-content: flex-end;
  border-top: 1px solid #e2e8f0;
  padding-top: 20px;
}

.primary-button {
  border-radius: 8px;
  background: #2563eb;
  padding: 11px 20px;
  color: #ffffff;
  font-size: 13px;
  font-weight: 600;
  transition: background-color 0.2s;
}

.primary-button:hover {
  background: #1d4ed8;
}

.primary-button:disabled {
  cursor: not-allowed;
  opacity: 0.5;
}

.portfolio-card {
  display: flex;
  min-width: 0;
  flex-direction: column;
  overflow: hidden;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  background: #ffffff;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.035);
  transition: border-color 0.2s, box-shadow 0.2s;
}

.portfolio-card:hover {
  border-color: #bfdbfe;
  box-shadow: 0 4px 12px rgba(15, 23, 42, 0.06);
}

.portfolio-preview {
  display: flex;
  height: 190px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  background: #f1f5f9;
}

@media (max-width: 640px) {
  .form-section {
    padding: 19px;
  }

  .section-heading {
    align-items: flex-start;
  }

  .form-actions {
    flex-direction: column;
  }

  .primary-button {
    width: 100%;
  }
}
</style>