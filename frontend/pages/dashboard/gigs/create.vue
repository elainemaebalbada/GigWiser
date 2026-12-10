<script setup lang="ts">
import DashboardLayout from '~/components/layout/DashboardLayout.vue'


definePageMeta({
  middleware: ['auth'],
  roles: ['client']
})


const { api } = useApi()


const categories = [
  'Web Development',
  'Mobile App Development',
  'UI/UX Design',
  'Graphic Design',
  'Video Editing',
  'Writing & Content',
  'Digital Marketing',
  'Data Entry',
  'Tutoring',
  'Other'
]


const form = reactive({
  title: '',
  category: '',
  customCategory: '',
  description: '',
  minBudget: '',
  maxBudget: '',
  deadline: ''
})


const errors = reactive<Record<string, string>>({})
const submitting = ref(false)
const showSuccess = ref(false)
const submitError = ref('')
const createdGigId = ref<number | string | null>(null)


const getManilaDate = () => {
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


const getTomorrowManila = () => {
  const [year, month, day] = getManilaDate().split('-').map(Number)
  const tomorrow = new Date(Date.UTC(year, month - 1, day + 1))


  return [
    tomorrow.getUTCFullYear(),
    String(tomorrow.getUTCMonth() + 1).padStart(2, '0'),
    String(tomorrow.getUTCDate()).padStart(2, '0')
  ].join('-')
}


const tomorrow = getTomorrowManila()
const maxBudgetValue = 99999999.99


const validateForm = () => {
  Object.keys(errors).forEach(key => delete errors[key])


  const title = form.title.trim()
  const description = form.description.trim()
  const category = form.category === 'Other'
    ? form.customCategory.trim()
    : form.category.trim()


  if (!title) {
    errors.title = 'Please enter a gig title.'
  } else if (title.length < 5 || title.length > 150) {
    errors.title = 'The title must be between 5 and 150 characters.'
  }


  if (!category) {
    errors.category = 'Please select a category.'
  } else if (category.length < 2 || category.length > 100) {
    if (form.category === 'Other') {
      errors.customCategory = 'Category must be between 2 and 100 characters.'
    } else {
      errors.category = 'Category must be between 2 and 100 characters.'
    }
  }


  if (!description) {
    errors.description = 'Please provide a project description.'
  } else if (description.length < 20 || description.length > 10000) {
    errors.description = 'The description must be between 20 and 10,000 characters.'
  }


  const minBudget = Number(form.minBudget)
  const maxBudget = Number(form.maxBudget)


  if (
    !form.minBudget ||
    !Number.isFinite(minBudget) ||
    minBudget <= 0 ||
    minBudget > maxBudgetValue ||
    !/^\d+(\.\d{1,2})?$/.test(form.minBudget)
  ) {
    errors.minBudget = 'Enter a valid amount greater than 0, with up to 2 decimal places.'
  }


  if (
    !form.maxBudget ||
    !Number.isFinite(maxBudget) ||
    maxBudget <= 0 ||
    maxBudget > maxBudgetValue ||
    !/^\d+(\.\d{1,2})?$/.test(form.maxBudget)
  ) {
    errors.maxBudget = 'Enter a valid amount greater than 0, with up to 2 decimal places.'
  }


  if (
    form.minBudget &&
    form.maxBudget &&
    Number.isFinite(minBudget) &&
    Number.isFinite(maxBudget) &&
    maxBudget < minBudget
  ) {
    errors.maxBudget = 'Maximum budget must be greater than or equal to minimum budget.'
  }


  if (!form.deadline) {
    errors.deadline = 'Please select an application deadline.'
  } else if (form.deadline <= getManilaDate()) {
    errors.deadline = 'The deadline must be a future date in Philippine time.'
  }


  return Object.keys(errors).length === 0
}


const getErrorMessage = (error: unknown): string => {
  const response = error as {
    data?: {
      detail?: string | Array<{ msg?: string }>
      message?: string
    }
    message?: string
  }


  const detail = response?.data?.detail


  if (typeof detail === 'string') {
    return detail
  }


  if (Array.isArray(detail)) {
    return detail.map(item => item.msg).filter(Boolean).join(' ')
  }


  return response?.data?.message ||
    response?.message ||
    'Something went wrong while submitting your gig. Please try again.'
}


const submitGig = async () => {
  showSuccess.value = false
  submitError.value = ''
  createdGigId.value = null


  if (!validateForm()) {
    return
  }


  submitting.value = true


  const category = form.category === 'Other'
    ? form.customCategory.trim()
    : form.category.trim()


  try {
    const response = await api<{ id: number | string }>('/api/gigs/', {
      method: 'POST',
      body: {
        title: form.title.trim(),
        description: form.description.trim(),
        category,
        min_budget: Number(form.minBudget),
        max_budget: Number(form.maxBudget),
        deadline: form.deadline
      }
    })


    createdGigId.value = response.id
    showSuccess.value = true


    Object.keys(errors).forEach(key => delete errors[key])


    window.scrollTo({
      top: 0,
      behavior: 'smooth'
    })
  } catch (error) {
    submitError.value = getErrorMessage(error)


    window.scrollTo({
      top: 0,
      behavior: 'smooth'
    })
  } finally {
    submitting.value = false
  }
}


const resetForm = () => {
  form.title = ''
  form.category = ''
  form.customCategory = ''
  form.description = ''
  form.minBudget = ''
  form.maxBudget = ''
  form.deadline = ''


  Object.keys(errors).forEach(key => delete errors[key])


  showSuccess.value = false
  submitError.value = ''
  createdGigId.value = null
}
</script>


<template>
  <DashboardLayout title="Post a New Gig">
    <div class="mx-auto max-w-5xl space-y-6">


      <!-- INTRODUCTION -->
      <section>
        <div>
          <h2 class="dashboard-heading text-xl font-bold text-[#172B52]">
            Tell Us About Your Project
          </h2>
          <p class="mt-1 text-sm text-slate-500">
            Provide the project details to find the right student freelancer.
          </p>
        </div>
      </section>


      <!-- SUCCESS MESSAGE -->
      <div
        v-if="showSuccess"
        class="rounded-xl border border-emerald-200 bg-emerald-50 p-5"
      >
        <div class="flex items-start gap-3">
          <svg xmlns="http://www.w3.org/2000/svg" class="mt-0.5 h-6 w-6 shrink-0 text-emerald-600" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="m5 12 4 4L19 6"/>
          </svg>


          <div>
            <h3 class="font-semibold text-emerald-800">
              Your gig has been submitted!
            </h3>
            <p class="mt-1 text-sm text-emerald-700">
              Your gig is now pending admin approval. Freelancers will be able to view and submit proposals after it has been approved.
            </p>
            <p v-if="createdGigId" class="mt-2 text-xs font-medium text-emerald-800">
              Gig ID: {{ createdGigId }}
            </p>


            <div class="mt-4 flex flex-wrap gap-3">
              <button
                type="button"
                class="rounded-lg bg-emerald-700 px-4 py-2 text-sm font-semibold text-white transition hover:bg-emerald-800"
                @click="navigateTo('/dashboard/gigs')"
              >
                View My Gig Requests
              </button>


              <button
                type="button"
                class="text-sm font-semibold text-emerald-800 underline"
                @click="resetForm"
              >
                Post Another Gig
              </button>
            </div>
          </div>
        </div>
      </div>


      <!-- SUBMISSION ERROR -->
      <div
        v-if="submitError"
        class="rounded-xl border border-red-200 bg-red-50 p-4"
        role="alert"
      >
        <div class="flex items-start gap-3">
          <svg xmlns="http://www.w3.org/2000/svg" class="mt-0.5 h-5 w-5 shrink-0 text-red-600" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="12" cy="12" r="10"/>
            <path d="M12 8v4M12 16h.01"/>
          </svg>
          <div>
            <h3 class="text-sm font-semibold text-red-800">
              Unable to submit your gig
            </h3>
            <p class="mt-1 text-sm text-red-700">
              {{ submitError }}
            </p>
          </div>
        </div>
      </div>


      <form
        class="space-y-6"
        @submit.prevent="submitGig"
      >


        <!-- BASIC INFORMATION -->
        <section class="form-section">
          <div class="section-heading">
            <div class="section-number">01</div>
            <div>
              <h3>Basic Information</h3>
              <p>Start with the essential details of your project.</p>
            </div>
          </div>


          <div class="mt-6 space-y-5">


            <div>
              <label for="title" class="form-label">
                Gig Title <span class="required">*</span>
              </label>
              <input
                id="title"
                v-model="form.title"
                type="text"
                maxlength="150"
                placeholder="e.g. Create a responsive website for a small business"
                class="form-input"
                :aria-invalid="!!errors.title"
              />
              <p class="mt-1 text-right text-xs text-slate-400">
                {{ form.title.length }} / 150
              </p>
              <p v-if="errors.title" class="form-error">{{ errors.title }}</p>
              <p class="field-hint">Use a clear title that describes the project. Minimum 5 characters.</p>
            </div>


            <!-- CATEGORY -->
            <div>
              <label for="category" class="form-label">
                Category <span class="required">*</span>
              </label>


              <select
                id="category"
                v-model="form.category"
                class="form-input"
                :aria-invalid="!!errors.category"
                @change="form.customCategory = ''; delete errors.category; delete errors.customCategory"
              >
                <option value="" disabled>Select a category</option>
                <option
                  v-for="category in categories"
                  :key="category"
                  :value="category"
                >
                  {{ category }}
                </option>
              </select>


              <p v-if="errors.category" class="form-error">
                {{ errors.category }}
              </p>


              <!-- CUSTOM CATEGORY -->
              <div v-if="form.category === 'Other'" class="mt-4">
                <label for="customCategory" class="form-label">
                  Specify Your Category <span class="required">*</span>
                </label>


                <input
                  id="customCategory"
                  v-model="form.customCategory"
                  type="text"
                  maxlength="100"
                  placeholder="e.g. Event Photography"
                  class="form-input"
                  :aria-invalid="!!errors.customCategory"
                />


                <p v-if="errors.customCategory" class="form-error">
                  {{ errors.customCategory }}
                </p>


                <p class="field-hint">
                  Enter the actual category name. This value will be submitted with your gig.
                </p>
              </div>
            </div>


            <!-- DESCRIPTION -->
            <div>
              <div class="flex items-center justify-between gap-2">
                <label for="description" class="form-label">
                  Project Description <span class="required">*</span>
                </label>
                <span class="text-xs text-slate-400">
                  {{ form.description.length }} / 10,000
                </span>
              </div>
              <textarea
                id="description"
                v-model="form.description"
                rows="7"
                maxlength="10000"
                placeholder="Describe your project, its goals, and what you expect the freelancer to accomplish..."
                class="form-input resize-y"
                :aria-invalid="!!errors.description"
              ></textarea>
              <p v-if="errors.description" class="form-error">{{ errors.description }}</p>
              <p class="field-hint">
                Include enough details so freelancers can understand the work involved. Minimum 20 characters.
              </p>
            </div>


          </div>
        </section>


        <!-- BUDGET AND DEADLINE -->
        <section class="form-section">
          <div class="section-heading">
            <div class="section-number">02</div>
            <div>
              <h3>Budget & Timeline</h3>
              <p>Set your project budget and application deadline.</p>
            </div>
          </div>


          <div class="mt-6 space-y-5">


            <!-- PROJECT BUDGET -->
            <div>
              <label class="form-label">
                Project Budget (₱) <span class="required">*</span>
              </label>


              <p class="field-hint mb-3">
                Set the minimum and maximum amount you are willing to pay for the entire project.
              </p>


              <div class="grid grid-cols-1 gap-5 sm:grid-cols-2">
                <div>
                  <label for="minBudget" class="form-label">
                    Minimum Budget <span class="required">*</span>
                  </label>
                  <input
                    id="minBudget"
                    v-model="form.minBudget"
                    type="number"
                    min="0.01"
                    max="99999999.99"
                    step="0.01"
                    placeholder="e.g. 3000"
                    class="form-input"
                    :aria-invalid="!!errors.minBudget"
                  />
                  <p v-if="errors.minBudget" class="form-error">{{ errors.minBudget }}</p>
                </div>


                <div>
                  <label for="maxBudget" class="form-label">
                    Maximum Budget <span class="required">*</span>
                  </label>
                  <input
                    id="maxBudget"
                    v-model="form.maxBudget"
                    type="number"
                    min="0.01"
                    max="99999999.99"
                    step="0.01"
                    placeholder="e.g. 5000"
                    class="form-input"
                    :aria-invalid="!!errors.maxBudget"
                  />
                  <p v-if="errors.maxBudget" class="form-error">{{ errors.maxBudget }}</p>
                </div>
              </div>
            </div>


            <!-- DEADLINE -->
            <div>
              <label for="deadline" class="form-label">
                Application Deadline <span class="required">*</span>
              </label>
              <input
                id="deadline"
                v-model="form.deadline"
                type="date"
                :min="tomorrow"
                class="form-input"
                :aria-invalid="!!errors.deadline"
              />
              <p v-if="errors.deadline" class="form-error">{{ errors.deadline }}</p>
              <p class="field-hint">
                Select the last date freelancers can submit proposals. The deadline must be after today's date in Philippine time.
              </p>
            </div>


          </div>
        </section>


        <!-- APPROVAL INFORMATION -->
        <section class="rounded-xl border border-amber-200 bg-amber-50 p-5">
          <div class="flex items-start gap-3">
            <svg xmlns="http://www.w3.org/2000/svg" class="mt-0.5 h-5 w-5 shrink-0 text-amber-600" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
              <circle cx="12" cy="12" r="10"/>
              <path d="M12 16v-4M12 8h.01"/>
            </svg>
            <div>
              <h3 class="text-sm font-semibold text-amber-900">
                Admin Approval Required
              </h3>


              <ul class="mt-2 space-y-2 text-sm leading-relaxed text-amber-800 list-disc pl-5">
                <li>
                  Your gig will be submitted with a pending status for administrator review.
                </li>
                <li>
                  Freelancers can only view your gig and submit proposals after it has been approved.
                </li>
                <li>
                  You will fund the agreed contract amount after selecting a freelancer.
                </li>
              </ul>
            </div>
          </div>
        </section>


        <!-- FORM ACTIONS -->
        <div class="flex flex-col-reverse justify-end gap-3 border-t border-slate-200 pt-5 sm:flex-row">
          <button
            type="button"
            class="rounded-lg border border-slate-300 bg-white px-6 py-3 text-sm font-semibold text-slate-600 transition hover:bg-slate-50"
            :disabled="submitting"
            @click="resetForm"
          >
            Clear Form
          </button>


          <button
            type="submit"
            :disabled="submitting"
            class="rounded-lg bg-blue-600 px-7 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {{ submitting ? 'Submitting...' : 'Submit for Approval' }}
          </button>
        </div>


      </form>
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


/* Category dropdown arrow */
select.form-input {
  appearance: none;
  -webkit-appearance: none;
  padding-right: 42px;
  cursor: pointer;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%2364748b' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 16px center;
  background-size: 14px;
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


.form-input[aria-invalid="true"] {
  border-color: #dc2626;
}


.form-error {
  margin-top: 6px;
  color: #dc2626;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  font-weight: 400;
}


.field-hint {
  margin-top: 6px;
  color: #64748b;
  font-family: 'Inter', sans-serif;
  font-size: 11px;
  font-weight: 400;
  line-height: 1.5;
}


@media (max-width: 640px) {
  .form-section {
    padding: 19px;
  }


  .section-heading {
    align-items: flex-start;
  }
}
</style>