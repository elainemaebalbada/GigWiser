
<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import DashboardLayout from '~/components/layout/DashboardLayout.vue'

definePageMeta({
  middleware: 'auth',
  roles: ['client', 'freelancer']
})

interface LocationOption {
  code: string
  name: string
}

interface ProvinceOption extends LocationOption {
  region: string
}

interface Account {
  id: number
  full_name: string
  username: string
  email: string
  role: string
}

interface Profile {
  id?: number
  user_id?: number
  bio: string | null
  location: string | null
  profile_picture_url: string | null
  profile_picture_path?: string | null
  skills: string[]
  province_code: string | null
  province_name: string | null
  city_code: string | null
  city_name: string | null
  barangay_code: string | null
  barangay_name: string | null
}

const { api } = useApi()

const account = ref<Account | null>(null)

const profile = reactive<Profile>({
  bio: '',
  location: '',
  profile_picture_url: null,
  skills: [],
  province_code: null,
  province_name: null,
  city_code: null,
  city_name: null,
  barangay_code: null,
  barangay_name: null
})

const regions = ref<LocationOption[]>([])
const provinces = ref<ProvinceOption[]>([])
const cities = ref<LocationOption[]>([])
const barangays = ref<LocationOption[]>([])

const selectedRegion = ref('')

const filteredProvinces = computed(() => {
  if (!selectedRegion.value) return []

  return provinces.value.filter(
    province => province.region === selectedRegion.value
  )
})

const loading = ref(true)
const savingAccount = ref(false)
const savingProfile = ref(false)
const uploadingPicture = ref(false)
const deletingPicture = ref(false)
const loadingRegions = ref(false)
const loadingCities = ref(false)
const loadingBarangays = ref(false)

const errorMessage = ref('')
const successMessage = ref('')

const fullName = ref('')
const username = ref('')
const skillsInput = ref('')

const pictureInput = ref<HTMLInputElement | null>(null)
const selectedPicture = ref<File | null>(null)
const picturePreview = ref<string | null>(null)

const displayedPicture = computed(
  () => picturePreview.value || profile.profile_picture_url
)

const combinedLocation = computed(() => {
  return [
    profile.barangay_name,
    profile.city_name,
    profile.province_name
  ]
    .filter(Boolean)
    .join(', ')
})

function clearMessages() {
  errorMessage.value = ''
  successMessage.value = ''
}

function addSkill() {
  const skill = skillsInput.value.trim()

  if (!skill) return

  if (
    profile.skills.some(
      existing => existing.toLowerCase() === skill.toLowerCase()
    )
  ) {
    errorMessage.value = 'This skill has already been added.'
    return
  }

  if (profile.skills.length >= 30) {
    errorMessage.value = 'You can add a maximum of 30 skills.'
    return
  }

  clearMessages()
  profile.skills.push(skill)
  skillsInput.value = ''
}

function removeSkill(index: number) {
  profile.skills.splice(index, 1)
}

function showError(error: any, fallback: string) {
  errorMessage.value =
    error?.data?.detail ||
    error?.data?.message ||
    error?.message ||
    fallback
}

function normalizeLocationResponse(data: any): any[] {
  const records = Array.isArray(data)
    ? data
    : Array.isArray(data?.data)
      ? data.data
      : []

  return records.filter((item: any) => item?.code && item?.name)
}

function normalizeLocationOptions(data: any): LocationOption[] {
  return normalizeLocationResponse(data).map((item: any) => ({
    code: String(item.code),
    name: String(item.name)
  }))
}

async function loadRegions() {
  loadingRegions.value = true

  try {
    const response = await api<any>('/api/locations/regions')
    regions.value = normalizeLocationOptions(response)
  } finally {
    loadingRegions.value = false
  }
}

async function loadProvinces() {
  const response = await api<any>('/api/locations/provinces')

  provinces.value = normalizeLocationResponse(response).map(
    (item: any) => ({
      code: String(item.code),
      name: String(item.name),
      region: String(item.region || '')
    })
  )
}

async function loadCities(provinceCode: string) {
  cities.value = []
  barangays.value = []

  if (!provinceCode) return

  loadingCities.value = true

  try {
    const response = await api<any>(
      `/api/locations/provinces/${encodeURIComponent(provinceCode)}/cities-municipalities`
    )

    cities.value = normalizeLocationOptions(response)
  } finally {
    loadingCities.value = false
  }
}

async function loadBarangays(cityCode: string) {
  barangays.value = []

  if (!cityCode) return

  loadingBarangays.value = true

  try {
    const response = await api<any>(
      `/api/locations/cities-municipalities/${encodeURIComponent(cityCode)}/barangays`
    )

    barangays.value = normalizeLocationOptions(response)
  } finally {
    loadingBarangays.value = false
  }
}

function handleRegionChange(event: Event) {
  const region = (event.target as HTMLSelectElement).value

  selectedRegion.value = region

  profile.province_code = null
  profile.province_name = null
  profile.city_code = null
  profile.city_name = null
  profile.barangay_code = null
  profile.barangay_name = null

  cities.value = []
  barangays.value = []

  clearMessages()
}

async function handleProvinceChange(event: Event) {
  const code = (event.target as HTMLSelectElement).value
  const selected = provinces.value.find(item => item.code === code)

  profile.province_code = selected?.code || null
  profile.province_name = selected?.name || null

  profile.city_code = null
  profile.city_name = null
  profile.barangay_code = null
  profile.barangay_name = null

  cities.value = []
  barangays.value = []

  clearMessages()

  if (code) {
    try {
      await loadCities(code)
    } catch (error) {
      showError(error, 'Unable to load cities and municipalities.')
    }
  }
}

async function handleCityChange(event: Event) {
  const code = (event.target as HTMLSelectElement).value
  const selected = cities.value.find(item => item.code === code)

  profile.city_code = selected?.code || null
  profile.city_name = selected?.name || null

  profile.barangay_code = null
  profile.barangay_name = null
  barangays.value = []

  clearMessages()

  if (code) {
    try {
      await loadBarangays(code)
    } catch (error) {
      showError(error, 'Unable to load barangays.')
    }
  }
}

function handleBarangayChange(event: Event) {
  const code = (event.target as HTMLSelectElement).value
  const selected = barangays.value.find(item => item.code === code)

  profile.barangay_code = selected?.code || null
  profile.barangay_name = selected?.name || null

  clearMessages()
}

async function loadAccount() {
  const response = await api<Account>('/api/auth/me')

  account.value = response
  fullName.value = response.full_name
  username.value = response.username
}

async function loadProfile() {
  try {
    const response = await api<Profile>('/api/profiles/me')

    Object.assign(profile, {
      ...response,
      skills: response.skills || [],
      bio: response.bio || '',
      location: response.location || '',
      province_code: response.province_code || null,
      province_name: response.province_name || null,
      city_code: response.city_code || null,
      city_name: response.city_name || null,
      barangay_code: response.barangay_code || null,
      barangay_name: response.barangay_name || null
    })

    skillsInput.value = ''

    if (profile.province_code) {
      const savedProvince = provinces.value.find(
        item => item.code === profile.province_code
      )

      if (savedProvince) {
        selectedRegion.value = savedProvince.region
      }

      await loadCities(profile.province_code)
    }

    if (profile.city_code) {
      await loadBarangays(profile.city_code)
    }
  } catch (error: any) {
    if (error?.statusCode !== 404 && error?.status !== 404) {
      throw error
    }
  }
}

async function initializePage() {
  loading.value = true
  clearMessages()

  try {
    await Promise.all([
      loadAccount(),
      loadRegions(),
      loadProvinces()
    ])

    await loadProfile()
  } catch (error) {
    showError(error, 'Unable to load your profile.')
  } finally {
    loading.value = false
  }
}

async function saveAccount() {
  clearMessages()
  savingAccount.value = true

  try {
    const response = await api<Account>('/api/auth/me', {
      method: 'PUT',
      body: {
        full_name: fullName.value.trim(),
        username: username.value.trim()
      }
    })

    account.value = response
    fullName.value = response.full_name
    username.value = response.username

    successMessage.value = 'Account information updated successfully.'
  } catch (error) {
    showError(error, 'Unable to update account information.')
  } finally {
    savingAccount.value = false
  }
}

async function saveProfile() {
  clearMessages()
  savingProfile.value = true

  try {
    const skills = profile.skills
    const location = combinedLocation.value || null

    const payload = {
      bio: profile.bio?.trim() || null,
      location,
      skills,
      province_code: profile.province_code,
      province_name: profile.province_name,
      city_code: profile.city_code,
      city_name: profile.city_name,
      barangay_code: profile.barangay_code,
      barangay_name: profile.barangay_name
    }

    const response = await api<Profile>('/api/profiles/me', {
      method: 'PUT',
      body: payload
    })

    Object.assign(profile, response)
    profile.skills = response.skills || []
    skillsInput.value = ''

    successMessage.value = 'Profile information saved successfully.'
  } catch (error) {
    showError(error, 'Unable to save profile information.')
  } finally {
    savingProfile.value = false
  }
}

function openPicturePicker() {
  pictureInput.value?.click()
}

function handlePictureSelection(event: Event) {
  const target = event.target as HTMLInputElement
  const file = target.files?.[0]

  if (!file) return

  clearMessages()

  const allowedTypes = [
    'image/jpeg',
    'image/png',
    'image/webp'
  ]

  if (!allowedTypes.includes(file.type)) {
    errorMessage.value = 'Only JPEG, PNG, and WebP images are allowed.'
    target.value = ''
    return
  }

  if (file.size > 5 * 1024 * 1024) {
    errorMessage.value = 'Profile picture must not exceed 5 MB.'
    target.value = ''
    return
  }

  selectedPicture.value = file

  if (picturePreview.value) {
    URL.revokeObjectURL(picturePreview.value)
  }

  picturePreview.value = URL.createObjectURL(file)
}

async function uploadPicture() {
  if (!selectedPicture.value) return

  clearMessages()
  uploadingPicture.value = true

  try {
    const formData = new FormData()
    formData.append('file', selectedPicture.value)

    const response = await api<Profile>(
      '/api/profiles/me/picture',
      {
        method: 'PUT',
        body: formData
      }
    )

    profile.profile_picture_url = response.profile_picture_url
    profile.profile_picture_path = response.profile_picture_path

    selectedPicture.value = null

    if (picturePreview.value) {
      URL.revokeObjectURL(picturePreview.value)
      picturePreview.value = null
    }

    if (pictureInput.value) {
      pictureInput.value.value = ''
    }

    successMessage.value = 'Profile picture updated successfully.'
  } catch (error) {
    showError(error, 'Unable to upload profile picture.')
  } finally {
    uploadingPicture.value = false
  }
}

function cancelPictureSelection() {
  selectedPicture.value = null

  if (picturePreview.value) {
    URL.revokeObjectURL(picturePreview.value)
    picturePreview.value = null
  }

  if (pictureInput.value) {
    pictureInput.value.value = ''
  }
}

async function removePicture() {
  if (!profile.profile_picture_url) return

  const confirmed = window.confirm(
    'Are you sure you want to remove your profile picture?'
  )

  if (!confirmed) return

  clearMessages()
  deletingPicture.value = true

  try {
    await api('/api/profiles/me/picture', {
      method: 'DELETE'
    })

    profile.profile_picture_url = null
    profile.profile_picture_path = null

    successMessage.value = 'Profile picture removed successfully.'
  } catch (error) {
    showError(error, 'Unable to remove profile picture.')
  } finally {
    deletingPicture.value = false
  }
}

onMounted(initializePage)
</script>

<template>
  <DashboardLayout>
    <div class="mx-auto max-w-5xl space-y-6">
      <!-- INTRODUCTION -->
      <section>
        <h2 class="dashboard-heading text-xl font-bold text-[#172B52]">
          Manage Your Profile
        </h2>
        <p class="mt-1 text-sm text-slate-500">
          Keep your account information and personal details up to date.
        </p>
      </section>

      <!-- ERROR MESSAGE -->
      <div
        v-if="errorMessage"
        class="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700"
        role="alert"
      >
        {{ errorMessage }}
      </div>

      <!-- SUCCESS MESSAGE -->
      <div
        v-if="successMessage"
        class="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-700"
        role="status"
      >
        {{ successMessage }}
      </div>

      <!-- LOADING -->
      <div
        v-if="loading"
        class="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500"
      >
        Loading your profile...
      </div>

      <template v-else>
        <!-- 01 PROFILE PICTURE -->
        <section class="form-section">
          <div class="section-heading">
            <div class="section-number">01</div>
            <div>
              <h3>Profile Picture</h3>
              <p>Choose a picture that represents you on GigWiser.</p>
            </div>
          </div>

          <div class="mt-6 flex flex-col gap-5 sm:flex-row sm:items-center">
            <div class="flex h-24 w-24 shrink-0 items-center justify-center overflow-hidden rounded-full border border-slate-200 bg-slate-50">
              <img
                v-if="displayedPicture"
                :src="displayedPicture"
                alt="Profile picture"
                class="h-full w-full object-cover"
              >
              <span
                v-else
                class="text-3xl font-semibold text-slate-400"
              >
                {{ fullName.charAt(0).toUpperCase() || '?' }}
              </span>
            </div>

            <div class="min-w-0 flex-1">
              <p class="text-sm font-semibold text-[#172B52]">
                Upload your profile photo
              </p>
              <p class="field-hint mt-1">
                JPEG, PNG, or WebP. Maximum file size is 5 MB.
              </p>

              <input
                ref="pictureInput"
                type="file"
                accept="image/jpeg,image/png,image/webp"
                class="hidden"
                @change="handlePictureSelection"
              >

              <div class="mt-4 flex flex-wrap gap-2">
                <button
                  type="button"
                  class="rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-700"
                  @click="openPicturePicker"
                >
                  Choose Image
                </button>

                <button
                  v-if="selectedPicture"
                  type="button"
                  class="rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-600 transition hover:bg-slate-50"
                  :disabled="uploadingPicture"
                  @click="cancelPictureSelection"
                >
                  Cancel
                </button>

                <button
                  v-if="selectedPicture"
                  type="button"
                  class="rounded-lg bg-emerald-700 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-emerald-800 disabled:opacity-50"
                  :disabled="uploadingPicture"
                  @click="uploadPicture"
                >
                  {{ uploadingPicture ? 'Uploading...' : 'Upload Picture' }}
                </button>

                <button
                  v-if="profile.profile_picture_url && !selectedPicture"
                  type="button"
                  class="rounded-lg border border-red-200 bg-white px-4 py-2.5 text-sm font-semibold text-red-600 transition hover:bg-red-50 disabled:opacity-50"
                  :disabled="deletingPicture"
                  @click="removePicture"
                >
                  {{ deletingPicture ? 'Removing...' : 'Remove Picture' }}
                </button>
              </div>

              <p
                v-if="selectedPicture"
                class="mt-2 text-xs text-slate-500"
              >
                Selected: {{ selectedPicture.name }}
              </p>
            </div>
          </div>
        </section>

        <!-- 02 ACCOUNT INFORMATION -->
        <section class="form-section">
          <div class="section-heading">
            <div class="section-number">02</div>
            <div>
              <h3>Account Information</h3>
              <p>Update the basic information associated with your account.</p>
            </div>
          </div>

          <form
            class="mt-6 space-y-5"
            @submit.prevent="saveAccount"
          >
            <div class="grid grid-cols-1 gap-5 sm:grid-cols-2">
              <div>
                <label for="fullName" class="form-label">
                  Full Name
                </label>
                <input
                  id="fullName"
                  v-model="fullName"
                  type="text"
                  required
                  minlength="2"
                  maxlength="150"
                  class="form-input"
                >
              </div>

              <div>
                <label for="username" class="form-label">
                  Username
                </label>
                <input
                  id="username"
                  v-model="username"
                  type="text"
                  required
                  minlength="3"
                  maxlength="30"
                  pattern="[A-Za-z][A-Za-z0-9_]{2,29}"
                  class="form-input"
                >
                <p class="field-hint">
                  Must begin with a letter and contain only letters, numbers, or underscores.
                </p>
              </div>
            </div>

            <div>
              <label for="email" class="form-label">
                Email Address
              </label>
              <input
                id="email"
                :value="account?.email"
                type="email"
                disabled
                class="form-input cursor-not-allowed border-slate-200 bg-slate-50 text-slate-500"
              >
              <p class="field-hint">
                Your email address cannot be changed here.
              </p>
            </div>

            <div class="form-actions">
              <button
                type="submit"
                :disabled="savingAccount"
                class="primary-button"
              >
                {{ savingAccount ? 'Saving...' : 'Save Account Information' }}
              </button>
            </div>
          </form>
        </section>

        <!-- 03 PERSONAL PROFILE -->
        <section class="form-section">
          <div class="section-heading">
            <div class="section-number">03</div>
            <div>
              <h3>Personal Profile</h3>
              <p>Tell others about yourself, your location, and your skills.</p>
            </div>
          </div>

          <form
            class="mt-6 space-y-6"
            @submit.prevent="saveProfile"
          >
            <!-- ABOUT ME -->
            <div>
              <div class="flex items-center justify-between gap-2">
                <label for="bio" class="form-label mb-0">
                  About Me
                </label>
                <span class="text-xs text-slate-400">
                  {{ profile.bio?.length || 0 }} / 2000
                </span>
              </div>

              <textarea
                id="bio"
                v-model="profile.bio"
                rows="5"
                maxlength="2000"
                placeholder="Write a short introduction about yourself..."
                class="form-input mt-2 resize-y"
              />

              <p class="field-hint">
                Share a brief introduction about your background, experience, and interests.
              </p>
            </div>

            <!-- LOCATION -->
            <div>
              <div class="mb-4">
                <h4 class="text-sm font-semibold text-[#172B52]">
                  Location
                </h4>
                <p class="field-hint mt-1">
                  Select your region, province, city or municipality, and barangay.
                </p>
              </div>

              <div class="space-y-5">
                <!-- REGION -->
                <div>
                  <label for="region" class="form-label">
                    Region
                  </label>
                  <select
                    id="region"
                    :value="selectedRegion"
                    :disabled="loadingRegions"
                    class="form-input location-select disabled:cursor-not-allowed disabled:bg-slate-50"
                    @change="handleRegionChange"
                  >
                    <option value="">
                      {{ loadingRegions ? 'Loading regions...' : 'Select Region' }}
                    </option>
                    <option
                      v-for="region in regions"
                      :key="region.code"
                      :value="region.name"
                    >
                      {{ region.name }}
                    </option>
                  </select>
                </div>

                <!-- PROVINCE -->
                <div>
                  <label for="province" class="form-label">
                    Province
                  </label>
                  <select
                    id="province"
                    :value="profile.province_code || ''"
                    :disabled="!selectedRegion"
                    class="form-input location-select disabled:cursor-not-allowed disabled:bg-slate-50"
                    @change="handleProvinceChange"
                  >
                    <option value="">
                      {{ selectedRegion ? 'Select Province' : 'Select Region First' }}
                    </option>
                    <option
                      v-for="province in filteredProvinces"
                      :key="province.code"
                      :value="province.code"
                    >
                      {{ province.name }}
                    </option>
                  </select>
                </div>

                <!-- CITY / MUNICIPALITY -->
                <div>
                  <label for="city" class="form-label">
                    City / Municipality
                  </label>
                  <select
                    id="city"
                    :value="profile.city_code || ''"
                    :disabled="!profile.province_code || loadingCities"
                    class="form-input location-select disabled:cursor-not-allowed disabled:bg-slate-50"
                    @change="handleCityChange"
                  >
                    <option value="">
                      {{ loadingCities ? 'Loading...' : profile.province_code ? 'Select City / Municipality' : 'Select Province First' }}
                    </option>
                    <option
                      v-for="city in cities"
                      :key="city.code"
                      :value="city.code"
                    >
                      {{ city.name }}
                    </option>
                  </select>
                </div>

                <!-- BARANGAY -->
                <div>
                  <label for="barangay" class="form-label">
                    Barangay
                  </label>
                  <select
                    id="barangay"
                    :value="profile.barangay_code || ''"
                    :disabled="!profile.city_code || loadingBarangays"
                    class="form-input location-select disabled:cursor-not-allowed disabled:bg-slate-50"
                    @change="handleBarangayChange"
                  >
                    <option value="">
                      {{ loadingBarangays ? 'Loading...' : profile.city_code ? 'Select Barangay (Optional)' : 'Select City / Municipality First' }}
                    </option>
                    <option
                      v-for="barangay in barangays"
                      :key="barangay.code"
                      :value="barangay.code"
                    >
                      {{ barangay.name }}
                    </option>
                  </select>
                </div>
              </div>

              <div
                v-if="combinedLocation"
                class="mt-4 rounded-lg border border-blue-100 bg-blue-50 px-4 py-3"
              >
                <p class="text-xs font-semibold text-blue-700">
                  Selected Location
                </p>
                <p class="mt-1 text-sm text-blue-900">
                  {{ combinedLocation }}
                </p>
              </div>
            </div>

            <!-- SKILLS -->
            <div>
              <label for="skillsInput" class="form-label">
                Skills
              </label>

              <div class="flex flex-col gap-2 sm:flex-row">
                <input
                  id="skillsInput"
                  v-model="skillsInput"
                  type="text"
                  maxlength="100"
                  placeholder="Enter a skill (e.g. Graphic Design)"
                  class="form-input"
                  @keydown.enter.prevent="addSkill"
                >

                <button
                  type="button"
                  :disabled="!skillsInput.trim() || profile.skills.length >= 30"
                  class="shrink-0 rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
                  @click="addSkill"
                >
                  + Add
                </button>
              </div>

              <p class="field-hint">
                Add your skills individually. You can add up to 30 skills.
              </p>

              <div
                v-if="profile.skills.length"
                class="mt-4 flex flex-wrap gap-2"
              >
                <span
                  v-for="(skill, index) in profile.skills"
                  :key="`${skill}-${index}`"
                  class="inline-flex items-center gap-2 rounded-full border border-blue-100 bg-blue-50 px-3 py-1.5 text-xs font-medium text-blue-700"
                >
                  {{ skill }}

                  <button
                    type="button"
                    class="font-bold text-blue-500 transition hover:text-red-600"
                    :aria-label="`Remove ${skill}`"
                    @click="removeSkill(index)"
                  >
                    ×
                  </button>
                </span>
              </div>

              <p
                v-else
                class="mt-3 text-xs text-slate-400"
              >
                No skills added yet.
              </p>
            </div>

            <div class="form-actions">
              <button
                type="submit"
                :disabled="savingProfile"
                class="primary-button"
              >
                {{ savingProfile ? 'Saving...' : 'Save Profile' }}
              </button>
            </div>
          </form>
        </section>

        <!-- 04 MY PORTFOLIO -->
        <section
          v-if="account?.role === 'freelancer'"
          class="form-section"
        >
          <div class="section-heading">
            <div class="section-number">04</div>
            <div>
              <h3>My Portfolio</h3>
              <p>Showcase examples of your work and experience.</p>
            </div>
          </div>

          <div class="mt-6 flex flex-col gap-4 rounded-lg border border-slate-200 bg-slate-50 p-4 sm:flex-row sm:items-center sm:justify-between">
            <p class="max-w-2xl text-sm leading-relaxed text-slate-600">
              Visit your dedicated portfolio page to add, update, or manage your portfolio items.
            </p>

            <NuxtLink
              to="/dashboard/portfolio"
              class="inline-flex shrink-0 items-center justify-center rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-700"
            >
              Go to My Portfolio
            </NuxtLink>
          </div>
        </section>
      </template>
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

.form-input:disabled {
  cursor: not-allowed;
}

.location-select {
  appearance: none;
  -webkit-appearance: none;
  padding-right: 42px;
  cursor: pointer;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%2364748b' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 16px center;
  background-size: 14px;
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
  padding: 10px 20px;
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