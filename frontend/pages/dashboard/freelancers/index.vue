<script setup lang="ts">
import DashboardLayout from '~/components/layout/DashboardLayout.vue'


definePageMeta({
  middleware: ['auth'],
  roles: ['client']
})


interface Freelancer {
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


const { api } = useApi()


const freelancers = ref<Freelancer[]>([])
const searchQuery = ref('')
const selectedSkill = ref('')
const locationQuery = ref('')


const loading = ref(true)
const errorMessage = ref('')
const currentPage = ref(0)
const pageSize = 20


let searchTimeout: ReturnType<typeof setTimeout> | undefined


async function fetchFreelancers() {
  loading.value = true
  errorMessage.value = ''


  try {
    const params: Record<string, string | number> = {
      skip: currentPage.value * pageSize,
      limit: pageSize
    }


    if (searchQuery.value.trim()) {
      params.search = searchQuery.value.trim()
    }


    if (selectedSkill.value.trim()) {
      params.skill = selectedSkill.value.trim()
    }


    if (locationQuery.value.trim()) {
      params.location = locationQuery.value.trim()
    }


    const results = await api<Freelancer[]>(
      '/api/profiles/freelancers',
      { params }
    )


    freelancers.value = results
  } catch (error: any) {
    console.error('Failed to load freelancers:', error)


    errorMessage.value =
      error?.data?.detail ||
      error?.message ||
      'Unable to load freelancer profiles. Please try again.'
  } finally {
    loading.value = false
  }
}


function scheduleSearch() {
  if (searchTimeout) {
    clearTimeout(searchTimeout)
  }


  searchTimeout = setTimeout(() => {
    currentPage.value = 0
    fetchFreelancers()
  }, 400)
}


function applyFilters() {
  if (searchTimeout) {
    clearTimeout(searchTimeout)
  }


  currentPage.value = 0
  fetchFreelancers()
}


function clearFilters() {
  if (searchTimeout) {
    clearTimeout(searchTimeout)
  }


  searchQuery.value = ''
  selectedSkill.value = ''
  locationQuery.value = ''
  currentPage.value = 0


  fetchFreelancers()
}


function nextPage() {
  if (freelancers.value.length < pageSize) return


  currentPage.value++
  fetchFreelancers()
}


function previousPage() {
  if (currentPage.value === 0) return


  currentPage.value--
  fetchFreelancers()
}


function getInitials(name: string) {
  return name
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map(part => part.charAt(0).toUpperCase())
    .join('')
}


function getLocation(freelancer: Freelancer) {
  const parts = [
    freelancer.city_name,
    freelancer.province_name
  ].filter(Boolean)


  if (parts.length) {
    return parts.join(', ')
  }


  return freelancer.location || 'Location not provided'
}


function viewProfile(userId: number) {
  navigateTo(`/dashboard/freelancers/${userId}`)
}


onMounted(() => {
  fetchFreelancers()
})


onBeforeUnmount(() => {
  if (searchTimeout) {
    clearTimeout(searchTimeout)
  }
})
</script>


<template>
  <DashboardLayout title="Browse Freelancers">
    <div class="space-y-6">


      <!-- PAGE INTRODUCTION -->
      <section>
        <h2 class="page-heading text-xl font-bold text-[#172B52]">
          Find the Right Freelancer
        </h2>


        <p class="mt-1 text-sm text-slate-500">
          Discover student freelancers and explore their skills and profiles.
        </p>
      </section>


      <!-- SEARCH AND FILTERS -->
      <section class="form-section">
        <div>
          <h3 class="section-title text-base font-bold text-[#172B52]">
            Find Freelancers
          </h3>


          <p class="mt-1 text-xs text-slate-500">
            Search by name, username, skill, or location.
          </p>
        </div>


        <!-- SEARCH, SKILLS, AND LOCATION -->
        <div class="freelancer-filter-row">


          <!-- SEARCH -->
          <div class="freelancer-filter">
            <label for="freelancer-search">
              Search
            </label>


            <div class="freelancer-search">
              <svg
                class="freelancer-search-icon"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <circle cx="11" cy="11" r="7" />
                <path d="m16 16 4 4" />
              </svg>


              <input
                id="freelancer-search"
                v-model="searchQuery"
                type="text"
                placeholder="Search by name or username..."
                class="freelancer-search-input"
                @input="scheduleSearch"
              />
            </div>
          </div>


          <!-- SKILLS SEARCH -->
          <div class="freelancer-filter">
            <label for="freelancer-skill">
              Skills
            </label>


            <input
              id="freelancer-skill"
              v-model="selectedSkill"
              type="text"
              placeholder="Search by skill..."
              class="freelancer-search-input"
              @input="scheduleSearch"
            />
          </div>


          <!-- LOCATION SEARCH -->
          <div class="freelancer-filter">
            <label for="freelancer-location">
              Location
            </label>


            <input
              id="freelancer-location"
              v-model="locationQuery"
              type="text"
              placeholder="Search by city or province..."
              class="freelancer-search-input"
              @input="scheduleSearch"
            />
          </div>
        </div>


        <!-- FILTER ACTIONS -->
        <div class="freelancer-actions">
          <button
            type="button"
            class="apply-button"
            @click="applyFilters"
            :disabled="loading"
          >
            Apply Filters
          </button>


          <button
            type="button"
            class="clear-button"
            @click="clearFilters"
          >
            Clear Filters
          </button>
        </div>
      </section>


      <!-- LOADING -->
      <div
        v-if="loading"
        class="flex flex-col items-center justify-center py-16 text-center"
      >
        <div class="loading-spinner"></div>


        <p class="mt-4 text-sm font-medium text-slate-600">
          Loading freelancer profiles...
        </p>
      </div>


      <!-- ERROR -->
      <div
        v-else-if="errorMessage"
        class="rounded-xl border border-red-200 bg-red-50 px-5 py-8 text-center"
      >
        <h4 class="text-sm font-bold text-red-700">
          Unable to Load Freelancers
        </h4>


        <p class="mt-2 text-xs text-red-600">
          {{ errorMessage }}
        </p>


        <button
          type="button"
          class="mt-4 rounded-lg bg-red-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-red-700"
          @click="fetchFreelancers"
        >
          Try Again
        </button>
      </div>


      <!-- FREELANCER CARDS -->
      <div
        v-else-if="freelancers.length > 0"
        class="grid grid-cols-1 gap-4 xl:grid-cols-2"
      >
        <article
          v-for="freelancer in freelancers"
          :key="freelancer.user_id"
          class="freelancer-card"
        >


          <!-- PROFILE INFORMATION -->
          <div class="flex items-start gap-3">
            <div class="flex h-12 w-12 shrink-0 items-center justify-center overflow-hidden rounded-xl bg-blue-100 text-base font-bold text-blue-700">
              <img
                v-if="freelancer.profile_picture_url"
                :src="freelancer.profile_picture_url"
                :alt="`${freelancer.full_name}'s profile picture`"
                class="h-full w-full object-cover"
              />


              <span v-else>
                {{ getInitials(freelancer.full_name) || '?' }}
              </span>
            </div>


            <div class="min-w-0 flex-1">
              <h4 class="break-words font-bold text-sm text-[#172B52]">
                {{ freelancer.full_name }}
              </h4>


              <p
                v-if="freelancer.username"
                class="mt-1 text-xs text-slate-500"
              >
                @{{ freelancer.username }}
              </p>


              <div class="mt-2 flex items-center gap-1.5 text-xs text-slate-500">
                <svg
                  class="h-3.5 w-3.5 shrink-0"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z" />
                  <circle cx="12" cy="10" r="2.5" />
                </svg>


                <span class="break-words">
                  {{ getLocation(freelancer) }}
                </span>
              </div>
            </div>
          </div>


          <!-- BIO -->
          <div class="mt-4 border-y border-slate-100 py-3">
            <p class="mb-1 text-xs font-semibold text-slate-500">
              About
            </p>


            <p
              v-if="freelancer.bio"
              class="text-xs leading-relaxed text-slate-600"
            >
              {{ freelancer.bio }}
            </p>


            <p
              v-else
              class="text-xs italic text-slate-400"
            >
              This freelancer hasn't added a bio yet.
            </p>
          </div>


          <!-- SKILLS -->
          <div class="mt-3">
            <p class="mb-2 text-xs font-semibold text-slate-500">
              Skills
            </p>


            <div
              v-if="freelancer.skills.length"
              class="flex flex-wrap gap-2"
            >
              <span
                v-for="skill in freelancer.skills"
                :key="skill"
                class="rounded-md bg-blue-50 px-2.5 py-1 text-xs font-medium text-blue-700"
              >
                {{ skill }}
              </span>
            </div>


            <p
              v-else
              class="text-xs italic text-slate-400"
            >
              No skills listed yet.
            </p>
          </div>


          <!-- PROFILE ACTION -->
          <div class="mt-auto flex justify-end border-t border-slate-100 pt-4">
            <button
              type="button"
              class="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-blue-700"
              @click="viewProfile(freelancer.user_id)"
            >
              View Profile
            </button>
          </div>
        </article>
      </div>


      <!-- EMPTY STATE -->
      <div
        v-else
        class="flex flex-col items-center justify-center px-5 py-12 text-center"
      >
        <div class="flex h-12 w-12 items-center justify-center rounded-xl bg-blue-50 text-blue-600">
          <svg
            class="h-6 w-6"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="1.7"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <circle cx="11" cy="11" r="7" />
            <path d="m16 16 4 4" />
          </svg>
        </div>


        <h4 class="mt-3 text-sm font-bold text-[#172B52]">
          No freelancers found
        </h4>


        <p class="mt-1 max-w-sm text-xs leading-relaxed text-slate-500">
          No profiles match your current search or filters. Try different keywords.
        </p>


        <button
          type="button"
          class="mt-4 text-xs font-semibold text-blue-600 transition hover:text-blue-800"
          @click="clearFilters"
        >
          Clear Filters
        </button>
      </div>


      <!-- PAGINATION -->
      <div
        v-if="!loading && !errorMessage && (currentPage > 0 || freelancers.length === pageSize)"
        class="flex items-center justify-between border-t border-slate-100 pt-4"
      >
        <button
          type="button"
          class="pagination-button"
          :disabled="currentPage === 0 || loading"
          @click="previousPage"
        >
          Previous
        </button>


        <span class="text-xs text-slate-500">
          Page {{ currentPage + 1 }}
        </span>


        <button
          type="button"
          class="pagination-button"
          :disabled="freelancers.length < pageSize || loading"
          @click="nextPage"
        >
          Next
        </button>
      </div>


      <p class="text-xs leading-relaxed text-slate-400">
        Freelancer information is retrieved from registered GigWiser profiles.
        Profile details depend on the information each freelancer has provided.
      </p>
    </div>
  </DashboardLayout>
</template>


<style scoped>
.page-heading,
.section-title {
  font-family: 'Plus Jakarta Sans', sans-serif;
}


.form-section {
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  background: #ffffff;
  padding: 24px;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.035);
}


/* SEARCH AND FILTER ROW */
.freelancer-filter-row {
  display: grid;
  grid-template-columns: 1.5fr 1fr 1fr;
  gap: 16px;
  margin-top: 20px;
}


.freelancer-filter {
  min-width: 0;
}


.freelancer-filter label {
  display: block;
  margin-bottom: 7px;
  color: #334155;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 13px;
  font-weight: 600;
}


/* SEARCH INPUTS */
.freelancer-search {
  position: relative;
  width: 100%;
}


.freelancer-search-icon {
  position: absolute;
  top: 50%;
  left: 13px;
  width: 18px;
  height: 18px;
  color: #94a3b8;
  transform: translateY(-50%);
  pointer-events: none;
}


.freelancer-search-input {
  box-sizing: border-box;
  display: block;
  width: 100%;
  height: 44px;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  background-color: #ffffff;
  color: #172b52;
  font-family: 'Inter', sans-serif;
  font-size: 13px;
  outline: none;
  padding: 0 12px;
  transition: border-color 0.2s, box-shadow 0.2s;
}


/* Space for the search icon in the first input */
.freelancer-search .freelancer-search-input {
  padding-left: 40px;
}


.freelancer-search-input::placeholder {
  color: #94a3b8;
}


.freelancer-search-input:focus {
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.12);
}


/* FILTER ACTIONS */
.freelancer-actions {
  display: flex;
  justify-content: flex-end;
  align-items: center;
  gap: 16px;
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px solid #f1f5f9;
}


.apply-button {
  border-radius: 8px;
  background: #2563eb;
  padding: 9px 16px;
  color: white;
  font-size: 12px;
  font-weight: 600;
  transition: background 0.2s;
}


.apply-button:hover:not(:disabled) {
  background: #1d4ed8;
}


.apply-button:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}


.clear-button {
  color: #2563eb;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 12px;
  font-weight: 600;
}


.clear-button:hover {
  color: #1d4ed8;
}


/* FREELANCER CARDS - MATCH BROWSE GIGS */
.freelancer-card {
  display: flex;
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


.freelancer-card:hover {
  transform: translateY(-2px);
  border-color: #bfdbfe;
  box-shadow: 0 9px 24px rgba(23, 43, 82, 0.08);
}


/* LOADING */
.loading-spinner {
  width: 30px;
  height: 30px;
  border: 3px solid #dbeafe;
  border-top-color: #2563eb;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}


/* PAGINATION */
.pagination-button {
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  padding: 8px 14px;
  color: #334155;
  font-size: 12px;
  font-weight: 600;
  transition: background 0.2s;
}


.pagination-button:hover:not(:disabled) {
  background: #eff6ff;
}


.pagination-button:disabled {
  cursor: not-allowed;
  opacity: 0.4;
}


@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}


/* RESPONSIVE LAYOUT */
@media (max-width: 800px) {
  .freelancer-filter-row {
    grid-template-columns: 1fr 1fr;
  }


  .freelancer-filter:first-child {
    grid-column: 1 / -1;
  }
}


@media (max-width: 640px) {
  .form-section {
    padding: 19px;
  }


  .freelancer-filter-row {
    grid-template-columns: 1fr;
    gap: 15px;
  }


  .freelancer-filter:first-child {
    grid-column: auto;
  }
}
</style>