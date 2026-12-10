
<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import DashboardLayout from '~/components/layout/DashboardLayout.vue'

definePageMeta({
  middleware: ['auth'],
  roles: ['admin'],
})

interface UserProfile {
  bio: string | null
  location: string | null
  profile_picture_url: string | null
  skills: string[]
  province_name: string | null
  city_name: string | null
  barangay_name: string | null
  created_at: string | null
  updated_at: string | null
}

interface AdminUser {
  id: number
  full_name: string
  username: string | null
  email: string
  role: string
  terms_accepted_at: string | null
  terms_version: string | null
  profile: UserProfile
}

interface UserStats {
  total: number
  clients: number
  freelancers: number
  admins: number
}

interface UsersResponse {
  items: AdminUser[]
  total: number
  skip: number
  limit: number
  stats: UserStats
}

const { api } = useApi()

const users = ref<AdminUser[]>([])
const stats = ref<UserStats>({
  total: 0,
  clients: 0,
  freelancers: 0,
  admins: 0,
})

const searchInput = ref('')
const selectedRole = ref('all')
const currentPage = ref(1)
const pageSize = 10
const totalUsers = ref(0)

const loading = ref(false)
const errorMessage = ref('')
const successMessage = ref('')

const selectedUser = ref<AdminUser | null>(null)
const detailLoading = ref(false)
const detailError = ref('')

const totalPages = computed(() =>
  Math.max(1, Math.ceil(totalUsers.value / pageSize)),
)

const firstItem = computed(() =>
  totalUsers.value === 0 ? 0 : (currentPage.value - 1) * pageSize + 1,
)

const lastItem = computed(() =>
  Math.min(currentPage.value * pageSize, totalUsers.value),
)

function getErrorMessage(error: any): string {
  return (
    error?.data?.detail ||
    error?.response?._data?.detail ||
    error?.message ||
    'Something went wrong. Please try again.'
  )
}

async function loadUsers() {
  loading.value = true
  errorMessage.value = ''
  successMessage.value = ''

  try {
    const response = await api<UsersResponse>('/api/admin/users', {
      query: {
        search: searchInput.value.trim() || undefined,
        role: selectedRole.value,
        skip: (currentPage.value - 1) * pageSize,
        limit: pageSize,
      },
    })

    users.value = response.items
    totalUsers.value = response.total
    stats.value = response.stats
  } catch (error: any) {
    errorMessage.value = getErrorMessage(error)
    users.value = []
    totalUsers.value = 0
  } finally {
    loading.value = false
  }
}

async function applyFilters() {
  currentPage.value = 1
  await loadUsers()
}

async function clearFilters() {
  searchInput.value = ''
  selectedRole.value = 'all'
  currentPage.value = 1
  await loadUsers()
}

async function changePage(page: number) {
  if (page < 1 || page > totalPages.value || page === currentPage.value) {
    return
  }

  currentPage.value = page
  await loadUsers()
}

async function viewUser(user: AdminUser) {
  selectedUser.value = null
  detailError.value = ''
  detailLoading.value = true

  try {
    selectedUser.value = await api<AdminUser>(
      `/api/admin/users/${user.id}`,
    )
  } catch (error: any) {
    detailError.value = getErrorMessage(error)
  } finally {
    detailLoading.value = false
  }
}

function closeDetails() {
  selectedUser.value = null
  detailError.value = ''
}

function getInitials(name: string): string {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map(part => part.charAt(0).toUpperCase())
    .join('')
}

function getRoleLabel(role: string): string {
  if (role === 'client') return 'Client'
  if (role === 'freelancer') return 'Freelancer'
  if (role === 'admin') return 'Admin'
  return role
}

function getLocation(profile: UserProfile): string {
  const parts = [
    profile.barangay_name,
    profile.city_name,
    profile.province_name,
  ].filter(Boolean)

  return parts.length ? parts.join(', ') : profile.location || 'Not provided'
}

function formatDate(value: string | null): string {
  if (!value) return 'Not available'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return 'Not available'

  return date.toLocaleDateString('en-PH', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  })
}

onMounted(loadUsers)
</script>

<template>
  <DashboardLayout
    title="User Management"
    description="View and manage registered GigWiser accounts."
  >
    <div class="users-page">
    <!-- PAGE INTRODUCTION -->
    <section>
      <h2 class="page-heading text-xl font-bold text-[#172B52]">
        Manage Platform Users
      </h2>

      <p class="mt-1 text-sm text-slate-500">
        Review registered clients, freelancers, and administrator accounts across GigWiser.
      </p>
    </section>

      <!-- USER SUMMARY CARDS -->
      <section class="stats-grid" aria-label="User statistics">
        <article class="stat-card total-card">
          <div class="stat-icon total-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
              <circle cx="10" cy="7" r="4" />
              <path d="M20 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" />
            </svg>
          </div>
          <div class="stat-content">
            <p class="stat-value">{{ stats.total }}</p>
            <p class="stat-label">Total Users</p>
          </div>
        </article>

        <article class="stat-card client-card">
          <div class="stat-icon client-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
              <circle cx="12" cy="7" r="4" />
            </svg>
          </div>
          <div class="stat-content">
            <p class="stat-value">{{ stats.clients }}</p>
            <p class="stat-label">Clients</p>
          </div>
        </article>

        <article class="stat-card freelancer-card">
          <div class="stat-icon freelancer-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <rect x="3" y="7" width="18" height="14" rx="2" />
              <path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16M3 12h18" />
            </svg>
          </div>
          <div class="stat-content">
            <p class="stat-value">{{ stats.freelancers }}</p>
            <p class="stat-label">Freelancers</p>
          </div>
        </article>

        <article class="stat-card admin-card">
          <div class="stat-icon admin-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11z" />
              <path d="m9 12 2 2 4-4" />
            </svg>
          </div>
          <div class="stat-content">
            <p class="stat-value">{{ stats.admins }}</p>
            <p class="stat-label">Admins</p>
          </div>
        </article>
      </section>

      <!-- REGISTERED ACCOUNTS -->
      <section class="users-panel">
        <div class="panel-heading">
          <div>
            <span class="section-eyebrow">USER DIRECTORY</span>
            <h2>Registered Accounts</h2>
            <p>Search and review user account information.</p>
          </div>

          <button
            type="button"
            class="refresh-button"
            :disabled="loading"
            @click="loadUsers"
          >
            <span :class="{ spinning: loading }">↻</span>
            Refresh
          </button>
        </div>

        <!-- SEARCH AND FILTER -->
        <form class="filter-bar" @submit.prevent="applyFilters">
          <div class="search-field">
            <svg
              class="search-icon"
              xmlns="http://www.w3.org/2000/svg"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <circle cx="11" cy="11" r="8" />
              <path d="m21 21-4.35-4.35" />
            </svg>

            <input
              v-model="searchInput"
              type="search"
              placeholder="Search name, username, or email..."
              aria-label="Search users"
            />
          </div>

          <select
            v-model="selectedRole"
            class="role-select"
            aria-label="Filter by role"
          >
            <option value="all">All Roles</option>
            <option value="client">Clients</option>
            <option value="freelancer">Freelancers</option>
            <option value="admin">Admins</option>
          </select>

          <button type="submit" class="search-button" :disabled="loading">
            Search
          </button>

          <button
            type="button"
            class="clear-button"
            :disabled="loading"
            @click="clearFilters"
          >
            Clear
          </button>
        </form>

        <div v-if="errorMessage" class="alert alert-error" role="alert">
          {{ errorMessage }}
        </div>

        <div v-if="successMessage" class="alert alert-success" role="status">
          {{ successMessage }}
        </div>

        <!-- USER TABLE -->
        <div class="table-wrapper">
          <table class="users-table">
            <thead>
              <tr>
                <th>User</th>
                <th>Email Address</th>
                <th>Role</th>
                <th>Location</th>
                <th class="action-heading">Action</th>
              </tr>
            </thead>

            <tbody>
              <tr v-if="loading">
                <td colspan="5" class="table-message">
                  <span class="loading-spinner"></span>
                  Loading user accounts...
                </td>
              </tr>

              <tr v-else-if="users.length === 0">
                <td colspan="5" class="table-message empty-message">
                  <div class="empty-icon">⌕</div>
                  <strong>No users found</strong>
                  <span>Try changing your search or role filter.</span>
                </td>
              </tr>

              <tr v-for="user in users" v-else :key="user.id">
                <td>
                  <div class="user-cell">
                    <img
                      v-if="user.profile.profile_picture_url"
                      :src="user.profile.profile_picture_url"
                      :alt="`${user.full_name}'s profile`"
                      class="user-avatar"
                    />
                    <div v-else class="user-avatar avatar-fallback">
                      {{ getInitials(user.full_name) }}
                    </div>

                    <div class="user-identity">
                      <strong>{{ user.full_name }}</strong>
                      <span>
                        {{ user.username ? `@${user.username}` : 'No username' }}
                      </span>
                    </div>
                  </div>
                </td>

                <td class="email-cell">{{ user.email }}</td>

                <td>
                  <span class="role-badge" :class="`role-${user.role}`">
                    {{ getRoleLabel(user.role) }}
                  </span>
                </td>

                <td class="location-cell">
                  {{ getLocation(user.profile) }}
                </td>

                <td class="action-cell">
                  <button
                    type="button"
                    class="view-button"
                    @click="viewUser(user)"
                  >
                    View Details
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- TABLE FOOTER -->
        <div class="table-footer">
          <p>
            Showing <strong>{{ firstItem }}–{{ lastItem }}</strong>
            of <strong>{{ totalUsers }}</strong> users
          </p>

          <div class="pagination">
            <button
              type="button"
              class="page-button arrow-button"
              aria-label="Previous page"
              :disabled="currentPage <= 1 || loading"
              @click="changePage(currentPage - 1)"
            >
              &lt;
            </button>

            <span class="page-indicator">
              Page <strong>{{ currentPage }}</strong> of {{ totalPages }}
            </span>

            <button
              type="button"
              class="page-button arrow-button"
              aria-label="Next page"
              :disabled="currentPage >= totalPages || loading"
              @click="changePage(currentPage + 1)"
            >
              &gt;
            </button>
          </div>
        </div>
      </section>
    </div>

    <!-- USER DETAILS MODAL -->
    <Teleport to="body">
      <div
        v-if="selectedUser || detailLoading || detailError"
        class="modal-backdrop"
        @click.self="closeDetails"
      >
        <section
          class="user-modal"
          role="dialog"
          aria-modal="true"
          aria-labelledby="user-modal-title"
        >
          <div class="modal-header">
            <div>
              <span class="modal-eyebrow">ACCOUNT INFORMATION</span>
              <h2 id="user-modal-title">User Details</h2>
            </div>

            <button
              type="button"
              class="modal-close"
              aria-label="Close details"
              @click="closeDetails"
            >
              ×
            </button>
          </div>

          <div v-if="detailLoading" class="modal-state">
            <span class="loading-spinner"></span>
            Loading user details...
          </div>

          <div v-else-if="detailError" class="alert alert-error modal-alert">
            {{ detailError }}
          </div>

          <template v-else-if="selectedUser">
            <div class="modal-user-heading">
              <img
                v-if="selectedUser.profile.profile_picture_url"
                :src="selectedUser.profile.profile_picture_url"
                :alt="`${selectedUser.full_name}'s profile`"
                class="modal-avatar"
              />
              <div v-else class="modal-avatar avatar-fallback">
                {{ getInitials(selectedUser.full_name) }}
              </div>

              <div class="modal-user-name">
                <h3>{{ selectedUser.full_name }}</h3>
                <p>
                  {{
                    selectedUser.username
                      ? `@${selectedUser.username}`
                      : 'No username'
                  }}
                </p>
                <span
                  class="role-badge"
                  :class="`role-${selectedUser.role}`"
                >
                  {{ getRoleLabel(selectedUser.role) }}
                </span>
              </div>
            </div>

            <div class="detail-section">
              <h3>Account Information</h3>

              <div class="detail-grid">
                <div class="detail-item">
                  <span>Email Address</span>
                  <strong>{{ selectedUser.email }}</strong>
                </div>

                <div class="detail-item">
                  <span>User ID</span>
                  <strong>#{{ selectedUser.id }}</strong>
                </div>

                <div class="detail-item">
                  <span>Account Role</span>
                  <strong>{{ getRoleLabel(selectedUser.role) }}</strong>
                </div>

                <div class="detail-item">
                  <span>Terms Accepted</span>
                  <strong>
                    {{ formatDate(selectedUser.terms_accepted_at) }}
                  </strong>
                </div>

                <div class="detail-item">
                  <span>Terms Version</span>
                  <strong>
                    {{ selectedUser.terms_version || 'Not available' }}
                  </strong>
                </div>
              </div>
            </div>

            <div class="detail-section">
              <h3>Profile Information</h3>

              <div class="detail-item full-width">
                <span>Bio</span>
                <p class="detail-description">
                  {{ selectedUser.profile.bio || 'No bio provided.' }}
                </p>
              </div>

              <div class="detail-item full-width">
                <span>Location</span>
                <strong>{{ getLocation(selectedUser.profile) }}</strong>
              </div>

              <div class="detail-item full-width">
                <span>Skills</span>
                <div
                  v-if="selectedUser.profile.skills.length"
                  class="skills-list"
                >
                  <span
                    v-for="skill in selectedUser.profile.skills"
                    :key="skill"
                    class="skill-tag"
                  >
                    {{ skill }}
                  </span>
                </div>
                <p v-else class="detail-description">No skills listed.</p>
              </div>

              <div class="detail-grid profile-dates">
                <div class="detail-item">
                  <span>Profile Created</span>
                  <strong>
                    {{ formatDate(selectedUser.profile.created_at) }}
                  </strong>
                </div>

                <div class="detail-item">
                  <span>Last Profile Update</span>
                  <strong>
                    {{ formatDate(selectedUser.profile.updated_at) }}
                  </strong>
                </div>
              </div>
            </div>
          </template>

          <div class="modal-footer">
            <button
              type="button"
              class="close-button"
              @click="closeDetails"
            >
              Close
            </button>
          </div>
        </section>
      </div>
    </Teleport>
  </DashboardLayout>
</template>

<style scoped>
.users-page {
  display: flex;
  flex-direction: column;
  gap: 20px;
  color: #172b52;
}

/* PAGE INTRODUCTION */
.page-intro {
  position: relative;
  display: flex;
  min-height: 120px;
  align-items: center;
  justify-content: space-between;
  overflow: hidden;
  padding: 22px 26px;
  border: 1px solid #dce8f8;
  border-radius: 14px;
  background: linear-gradient(115deg, #edf4ff 0%, #e4efff 55%, #d8e8ff 100%);
}

.intro-content {
  position: relative;
  z-index: 1;
}

.intro-eyebrow,
.section-eyebrow {
  display: inline-block;
  margin-bottom: 7px;
  color: #4775b8;
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 1.3px;
}

.page-intro h1 {
  margin: 0;
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: clamp(22px, 2.5vw, 28px);
  font-weight: 800;
  letter-spacing: -0.7px;
}

.page-intro p {
  max-width: 570px;
  margin: 6px 0 0;
  color: #647894;
  font-size: 12px;
  line-height: 1.6;
}

.intro-decoration {
  position: absolute;
  top: -85px;
  right: 45px;
  width: 250px;
  height: 250px;
  pointer-events: none;
}

.intro-decoration span {
  position: absolute;
  display: block;
  border: 1px solid rgba(58, 111, 187, 0.17);
  border-radius: 50%;
}

.intro-decoration span:nth-child(1) {
  inset: 0;
}

.intro-decoration span:nth-child(2) {
  inset: 30px;
}

.intro-decoration span:nth-child(3) {
  inset: 60px;
}

/* SUMMARY CARDS */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}

.stat-card {
  --card-color: #2563eb;
  --card-tint: #eff6ff;

  position: relative;
  display: flex;
  min-width: 0;
  min-height: 82px;
  align-items: center;
  gap: 13px;
  overflow: hidden;
  isolation: isolate;
  padding: 12px 15px;
  border: 1px solid #e2e8f0;
  border-left: 4px solid var(--card-color);
  border-radius: 12px;
  background: linear-gradient(135deg, #fff 0%, var(--card-tint) 100%);
  box-shadow: 0 3px 10px rgba(23, 43, 82, 0.04);
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.stat-card::before,
.stat-card::after {
  position: absolute;
  z-index: -1;
  border: 1px solid color-mix(in srgb, var(--card-color) 12%, transparent);
  border-radius: 50%;
  content: '';
  pointer-events: none;
}

.stat-card::before {
  top: -60px;
  right: -35px;
  width: 135px;
  height: 135px;
}

.stat-card::after {
  top: -34px;
  right: -9px;
  width: 90px;
  height: 90px;
}

.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 18px rgba(23, 43, 82, 0.08);
}

.total-card {
  --card-color: #2563eb;
  --card-tint: #eff6ff;
}

.client-card {
  --card-color: #d97706;
  --card-tint: #fffbeb;
}

.freelancer-card {
  --card-color: #7c3aed;
  --card-tint: #f5f3ff;
}

.admin-card {
  --card-color: #0891b2;
  --card-tint: #ecfeff;
}

.stat-icon {
  display: grid;
  width: 44px;
  height: 44px;
  flex: 0 0 44px;
  place-items: center;
  border-radius: 50%;
  background: color-mix(in srgb, var(--card-color) 11%, white);
  color: var(--card-color);
}

.stat-icon svg {
  width: 21px;
  height: 21px;
}

.stat-content {
  position: relative;
  z-index: 1;
  min-width: 0;
}

.stat-label {
  margin: 0;
  color: #64748b;
  font-size: 11px;
  font-weight: 700;
}

.stat-value {
  margin: 3px 0 1px;
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 20px;
  font-weight: 800;
  line-height: 1.2;
}

.stat-caption {
  color: #8491a5;
  font-size: 10px;
}

/* REGISTERED ACCOUNTS PANEL */
.users-panel {
  overflow: hidden;
  border: 1px solid #e0e7f0;
  border-radius: 14px;
  background: #fff;
  box-shadow: 0 4px 16px rgba(23, 43, 82, 0.04);
}

.panel-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 21px 23px 18px;
}

.panel-heading h2 {
  margin: 0;
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 18px;
  font-weight: 800;
}

.panel-heading p {
  margin: 5px 0 0;
  color: #7b8798;
  font-size: 12px;
}

/* REFRESH AND CLEAR BUTTONS */
.refresh-button,
.clear-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  border: 1px solid #dce4ef;
  border-radius: 8px;
  background: #fff;
  color: #405574;
  font-size: 11px;
  font-weight: 700;
  cursor: pointer;
  transition: background 0.2s, border-color 0.2s;
}

.refresh-button {
  min-height: 36px;
  padding: 0 12px;
}

.refresh-button:hover,
.clear-button:hover {
  border-color: #b5c5db;
  background: #f4f7fc;
}

.refresh-button span {
  font-size: 18px;
  line-height: 1;
}

.spinning {
  animation: spin 0.8s linear infinite;
}

/* SEARCH AND FILTER */
.filter-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 9px;
  padding: 0 23px 19px;
}

.search-field {
  display: flex;
  min-width: 220px;
  min-height: 39px;
  flex: 1;
  align-items: center;
  gap: 9px;
  padding: 0 12px;
  border: 1px solid #dce4ef;
  border-radius: 8px;
  background: #fff;
  transition: border-color 0.2s, box-shadow 0.2s;
}

.search-icon {
  width: 16px;
  height: 16px;
  flex: 0 0 16px;
  color: #8291a7;
}

.search-field input {
  width: 100%;
  border: 0;
  outline: 0;
  background: transparent;
  color: #172b52;
  font: inherit;
  font-size: 11px;
}

.search-field input::placeholder {
  color: #9aa6b7;
}

.role-select {
  min-width: 140px;
  min-height: 39px;
  padding: 0 34px 0 12px;
  border: 1px solid #dce4ef;
  border-radius: 8px;
  outline: 0;
  appearance: none;
  -webkit-appearance: none;
  background-color: #fff;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='14' viewBox='0 0 24 24' fill='none' stroke='%23405574' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 12px center;
  background-size: 14px;
  color: #405574;
  font: inherit;
  font-size: 11px;
  cursor: pointer;
}

.role-select:focus,
.search-field:focus-within {
  border-color: #2563eb;
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.1);
}

/* BUTTONS */
.search-button,
.close-button {
  border: 1px solid #2563eb;
  border-radius: 8px;
  background: #2563eb;
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  cursor: pointer;
  transition: background 0.2s, border-color 0.2s;
}

.search-button {
  min-height: 39px;
  padding: 0 18px;
}

.search-button:hover,
.close-button:hover {
  border-color: #1d4ed8;
  background: #1d4ed8;
}

.clear-button {
  min-height: 39px;
  padding: 0 14px;
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.5;
}

/* ALERTS */
.alert {
  margin: 0 23px 16px;
  padding: 11px 13px;
  border-radius: 8px;
  font-size: 12px;
}

.alert-error {
  border: 1px solid #fecaca;
  background: #fff1f2;
  color: #b42332;
}

.alert-success {
  border: 1px solid #b9e7ce;
  background: #effaf3;
  color: #247348;
}

/* USER TABLE */
.table-wrapper {
  width: 100%;
  overflow-x: auto;
}

.users-table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
}

.users-table thead {
  background: #f3f6fb;
}

.users-table th {
  padding: 13px 16px;
  color: #64758d;
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.5px;
  text-transform: uppercase;
  white-space: nowrap;
}

.users-table th:first-child,
.users-table td:first-child {
  padding-left: 23px;
}

.users-table th:last-child,
.users-table td:last-child {
  padding-right: 23px;
}

.users-table td {
  padding: 14px 16px;
  border-top: 1px solid #edf0f5;
  color: #405574;
  font-size: 11px;
  vertical-align: middle;
}

.users-table tbody tr {
  transition: background 0.15s;
}

.users-table tbody tr:hover {
  background: #f8faff;
}

.user-cell {
  display: flex;
  min-width: 180px;
  align-items: center;
  gap: 10px;
}

.user-avatar,
.modal-avatar {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  overflow: hidden;
  border-radius: 50%;
  object-fit: cover;
}

.user-avatar {
  width: 38px;
  height: 38px;
}

.avatar-fallback {
  background: #e5efff;
  color: #24528d;
  font-size: 11px;
  font-weight: 800;
}

.user-identity {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 3px;
}

.user-identity strong {
  overflow: hidden;
  color: #243b60;
  font-size: 11px;
  font-weight: 700;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-identity span {
  color: #8995a7;
  font-size: 10px;
}

.email-cell {
  min-width: 180px;
  overflow-wrap: anywhere;
}

.location-cell {
  min-width: 140px;
  max-width: 210px;
  color: #75839a !important;
  line-height: 1.5;
}

/* ROLE BADGES */
.role-badge {
  display: inline-flex;
  align-items: center;
  padding: 5px 9px;
  border-radius: 20px;
  font-size: 10px;
  font-weight: 800;
  white-space: nowrap;
}

.role-client {
  background: #e1f5eb;
  color: #18734d;
}

.role-freelancer {
  background: #eee8fc;
  color: #6845a7;
}

.role-admin {
  background: #fff0e2;
  color: #a65b20;
}

/* VIEW DETAILS BUTTON */
.view-button {
  display: inline-flex;
  min-height: 32px;
  align-items: center;
  justify-content: center;
  padding: 0 12px;
  border: 1px solid #2563eb;
  border-radius: 7px;
  background: #2563eb;
  color: #fff;
  font-size: 10px;
  font-weight: 700;
  white-space: nowrap;
  cursor: pointer;
  transition: background 0.2s, border-color 0.2s, box-shadow 0.2s;
}

.view-button:hover {
  border-color: #1d4ed8;
  background: #1d4ed8;
  box-shadow: 0 3px 9px rgba(37, 99, 235, 0.18);
}

.view-button:focus-visible,
.refresh-button:focus-visible,
.search-button:focus-visible,
.clear-button:focus-visible,
.page-button:focus-visible,
.close-button:focus-visible {
  outline: 3px solid rgba(37, 99, 235, 0.2);
  outline-offset: 2px;
}

/* TABLE STATES */
.table-message {
  height: 165px;
  color: #8491a5 !important;
  text-align: center;
}

.empty-message {
  display: table-cell;
  padding: 25px !important;
}

.empty-message strong,
.empty-message span {
  display: block;
}

.empty-message strong {
  margin: 7px 0 4px;
  color: #405574;
  font-size: 12px;
}

.empty-message span {
  font-size: 11px;
}

.empty-icon {
  color: #9aa9bd;
  font-size: 26px;
}

.loading-spinner {
  display: inline-block;
  width: 16px;
  height: 16px;
  margin-right: 8px;
  border: 2px solid #dce5f1;
  border-top-color: #2563eb;
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
  vertical-align: middle;
}

/* TABLE FOOTER AND PAGINATION */
.table-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 15px;
  padding: 15px 23px;
  border-top: 1px solid #edf0f5;
}

.table-footer p {
  margin: 0;
  color: #8995a7;
  font-size: 10px;
}

.table-footer strong {
  color: #405574;
}

.pagination {
  display: flex;
  align-items: center;
  gap: 10px;
}

.page-button {
  display: grid;
  width: 33px;
  min-height: 33px;
  place-items: center;
  padding: 0;
  border: 1px solid #dce4ef;
  border-radius: 8px;
  background: #fff;
  color: #405574;
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
  transition: background 0.2s, border-color 0.2s, color 0.2s;
}

.page-button:not(:disabled):hover {
  border-color: #2563eb;
  background: #eff5ff;
  color: #2563eb;
}

.page-button:disabled {
  border-color: #e8edf3;
  background: #f7f9fc;
  color: #b1bdcc;
  opacity: 1;
  cursor: not-allowed;
}

.page-indicator {
  color: #687991;
  font-size: 10px;
  white-space: nowrap;
}

/* USER DETAILS MODAL */
.modal-backdrop {
  position: fixed;
  z-index: 1000;
  inset: 0;
  display: grid;
  overflow-y: auto;
  place-items: center;
  padding: 24px;
  background: rgba(11, 25, 48, 0.58);
  backdrop-filter: blur(3px);
}

.user-modal {
  width: min(100%, 650px);
  max-height: min(88vh, 850px);
  overflow-y: auto;
  border: 1px solid #e2e8f0;
  border-radius: 16px;
  background: #fff;
  box-shadow: 0 20px 60px rgba(5, 20, 44, 0.22);
}

.modal-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  padding: 21px 23px 17px;
  border-bottom: 1px solid #edf0f5;
}

.modal-eyebrow {
  display: inline-block;
  margin-bottom: 6px;
  color: #8295b1;
  font-size: 9px;
  font-weight: 800;
  letter-spacing: 1.5px;
}

.modal-header h2 {
  margin: 0;
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 19px;
  font-weight: 800;
}

/* NEUTRAL GRAY MODAL X BUTTON */
.modal-close {
  display: grid;
  width: 34px;
  height: 34px;
  place-items: center;
  padding: 0;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  background: #f1f4f8;
  color: #64748b;
  font-size: 22px;
  line-height: 1;
  cursor: pointer;
  transition: background 0.2s, border-color 0.2s, color 0.2s;
}

.modal-close:hover {
  border-color: #cbd5e1;
  background: #e6ecf4;
  color: #334155;
}

.modal-close:focus-visible {
  outline: 3px solid rgba(100, 116, 139, 0.2);
  outline-offset: 2px;
}

.modal-user-heading {
  display: flex;
  align-items: center;
  gap: 15px;
  padding: 21px 23px;
  background: #f5f8fd;
}

.modal-avatar {
  width: 60px;
  height: 60px;
  font-size: 16px;
}

.modal-user-name h3 {
  margin: 0;
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 16px;
  font-weight: 800;
}

.modal-user-name p {
  margin: 4px 0 7px;
  color: #8995a7;
  font-size: 11px;
}

.detail-section {
  display: flex;
  flex-direction: column;
  gap: 15px;
  padding: 21px 23px;
  border-bottom: 1px solid #edf0f5;
}

.detail-section h3 {
  margin: 0;
  color: #243b60;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 13px;
  font-weight: 800;
}

.detail-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 17px;
}

.detail-item {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 6px;
}

.detail-item > span {
  color: #8995a7;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.3px;
  text-transform: uppercase;
}

.detail-item > strong {
  overflow-wrap: anywhere;
  color: #405574;
  font-size: 11px;
  font-weight: 600;
  line-height: 1.5;
}

.full-width {
  width: 100%;
}

.detail-description {
  margin: 0;
  color: #65758d;
  font-size: 11px;
  line-height: 1.7;
  overflow-wrap: anywhere;
}

.skills-list {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}

.skill-tag {
  padding: 5px 9px;
  border: 1px solid #dce7f5;
  border-radius: 7px;
  background: #f1f6fc;
  color: #34577f;
  font-size: 10px;
  font-weight: 700;
}

.profile-dates {
  padding-top: 3px;
}

.modal-state {
  padding: 40px 20px;
  color: #718096;
  font-size: 12px;
  text-align: center;
}

.modal-alert {
  margin: 18px 23px;
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  padding: 16px 23px;
}

.close-button {
  min-height: 36px;
  padding: 0 19px;
}

/* ANIMATIONS */
@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

/* RESPONSIVE LAYOUT */
@media (max-width: 1000px) {
  .stats-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 700px) {
  .users-page {
    gap: 17px;
  }

  .page-intro {
    min-height: 110px;
    padding: 20px;
  }

  .intro-decoration {
    right: -120px;
  }

  .stats-grid {
    gap: 10px;
  }

  .stat-card {
    padding: 11px;
  }

  .panel-heading {
    align-items: flex-start;
    padding: 19px 17px;
  }

  .filter-bar {
    padding: 0 17px 17px;
  }

  .search-field {
    flex-basis: 100%;
  }

  .role-select {
    flex: 1;
  }

  .table-footer {
    align-items: flex-start;
    flex-direction: column;
    padding: 15px 17px;
  }

  .pagination {
    width: 100%;
    justify-content: flex-end;
  }

  .modal-backdrop {
    padding: 12px;
  }

  .modal-header,
  .modal-user-heading,
  .detail-section {
    padding-right: 18px;
    padding-left: 18px;
  }

  .modal-footer {
    padding-right: 18px;
    padding-left: 18px;
  }
}

@media (max-width: 420px) {
  .stats-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
  }

  .stat-card {
    gap: 9px;
    padding: 10px;
  }

  .stat-icon {
    width: 36px;
    height: 36px;
    flex-basis: 36px;
  }

  .stat-icon svg {
    width: 18px;
    height: 18px;
  }

  .stat-caption {
    font-size: 9px;
  }

  .panel-heading {
    gap: 10px;
  }

  .refresh-button {
    min-height: 34px;
    padding: 0 9px;
    font-size: 10px;
  }

  .detail-grid {
    grid-template-columns: 1fr;
  }
}

@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    scroll-behavior: auto !important;
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}
</style>
