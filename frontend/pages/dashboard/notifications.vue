<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import DashboardLayout from '~/components/layout/DashboardLayout.vue'
import type { NotificationItem } from '~/composables/useNotifications'

definePageMeta({
  middleware: 'auth',
  roles: ['client', 'freelancer', 'admin']
})

const router = useRouter()
const { api } = useApi()

const {
  unreadCount,
  refreshUnreadCount,
  markAsRead,
  markAllAsRead,
  getNotificationRoute
} = useNotifications()

const notifications = ref<NotificationItem[]>([])
const currentPage = ref(1)
const pageSize = 10
const hasNextPage = ref(false)
const isLoading = ref(true)
const isMarkingAll = ref(false)
const errorMessage = ref('')

const unreadOnPage = computed(
  () => notifications.value.filter(item => !item.is_read).length
)

const summaryCards = computed(() => [
  {
    label: 'Unread Notifications',
    value: unreadCount.value,
    icon: 'bell',
    color: '#2563EB',
    tint: '#EFF6FF'
  },
  {
    label: 'Unread on This Page',
    value: unreadOnPage.value,
    icon: 'clock',
    color: '#D97706',
    tint: '#FFFBEB'
  },
  {
    label: 'Notifications Displayed',
    value: notifications.value.length,
    icon: 'file',
    color: '#7C3AED',
    tint: '#F5F3FF'
  }
])

async function loadNotifications() {
  isLoading.value = true
  errorMessage.value = ''

  try {
    const result = await api<NotificationItem[]>(
      '/api/notifications/',
      {
        query: {
          skip: (currentPage.value - 1) * pageSize,
          limit: pageSize + 1
        }
      }
    )

    hasNextPage.value = result.length > pageSize
    notifications.value = result.slice(0, pageSize)
  } catch (error) {
    console.error('Failed to load notifications:', error)
    errorMessage.value = 'We could not load your notifications. Please try again.'
  } finally {
    isLoading.value = false
  }
}

async function changePage(page: number) {
  if (page < 1) return
  if (page > currentPage.value && !hasNextPage.value) return

  currentPage.value = page
  await loadNotifications()
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

async function handleMarkAsRead(notification: NotificationItem) {
  if (notification.is_read) return

  try {
    await markAsRead(notification.id)

    notifications.value = notifications.value.map(item =>
      item.id === notification.id
        ? {
            ...item,
            is_read: true,
            read_at: new Date().toISOString()
          }
        : item
    )
  } catch (error) {
    console.error('Failed to mark notification as read:', error)
    errorMessage.value = 'Unable to update this notification. Please try again.'
  }
}

async function handleMarkAllAsRead() {
  if (unreadCount.value === 0 || isMarkingAll.value) return

  isMarkingAll.value = true
  errorMessage.value = ''

  try {
    await markAllAsRead()

    const readAt = new Date().toISOString()

    notifications.value = notifications.value.map(item => ({
      ...item,
      is_read: true,
      read_at: item.read_at ?? readAt
    }))
  } catch (error) {
    console.error('Failed to mark all notifications as read:', error)
    errorMessage.value = 'Unable to mark notifications as read. Please try again.'
  } finally {
    isMarkingAll.value = false
  }
}

async function openNotification(notification: NotificationItem) {
  try {
    await handleMarkAsRead(notification)
    await router.push(getNotificationRoute(notification))
  } catch (error) {
    console.error('Failed to open notification:', error)
  }
}

function formatDate(dateString: string): string {
  const date = new Date(dateString)

  return date.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit'
  })
}

function category(type: string): string {
  if (type.includes('bid')) return 'Bid'
  if (type.includes('gig')) return 'Gig'
  if (type.includes('contract') || type.includes('deliverable')) return 'Contract'
  if (type.includes('payment') || type.includes('payout')) return 'Payment'
  if (type.includes('message')) return 'Message'
  if (type.includes('user')) return 'Account'

  return 'Update'
}

onMounted(async () => {
  await Promise.all([
    loadNotifications(),
    refreshUnreadCount().catch(error => {
      console.error('Failed to refresh unread count:', error)
    })
  ])
})
</script>

<template>
  <DashboardLayout
    title="Notifications"
    description="Stay updated on your GigWiser activity."
  >
    <div class="dashboard-page space-y-5">

      <!-- PAGE BANNER -->
      <section class="notification-banner relative isolate overflow-hidden rounded-xl bg-[#0D2855] shadow-md shadow-blue-950/10">
        <div class="pointer-events-none absolute -right-16 -top-24 z-[2] h-64 w-64 rounded-full bg-blue-500/20"></div>
        <div class="pointer-events-none absolute -bottom-36 right-56 z-[2] h-64 w-64 rounded-full bg-blue-500/15"></div>

        <div class="relative z-10 flex flex-col justify-between gap-5 p-6 sm:flex-row sm:items-center sm:px-8 sm:py-7">
          <div>
            <p class="mb-2 text-[11px] font-semibold uppercase tracking-[0.16em] text-blue-200">
              Activity Center
            </p>

            <h2 class="dashboard-heading text-2xl font-bold tracking-tight text-white sm:text-3xl">
              Your Notifications
            </h2>

            <p class="mt-2 max-w-xl text-sm leading-relaxed text-blue-100">
              Stay on top of updates about your gigs, bids, contracts, and payments.
            </p>
          </div>

          <div class="flex h-16 w-16 shrink-0 items-center justify-center self-start rounded-2xl border border-white/15 bg-white/10 text-blue-100 sm:self-center">
            <svg
              class="h-8 w-8"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="1.6"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" />
              <path d="M10 21h4" />
            </svg>
          </div>
        </div>
      </section>

      <!-- OVERVIEW -->
      <section class="space-y-3">
        <div class="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
          <div>
            <h2 class="dashboard-heading text-xl font-bold text-[#172B52]">
              Overview
            </h2>

            <p class="mt-0.5 text-xs text-slate-500">
              A snapshot of your notification activity
            </p>
          </div>

          <button
            type="button"
            :disabled="unreadCount === 0 || isMarkingAll"
            class="inline-flex items-center justify-center gap-2 self-start rounded-lg bg-[#172B52] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-40 sm:self-auto"
            @click="handleMarkAllAsRead"
          >
            <svg
              class="h-4 w-4"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="m5 12 4 4L19 6" />
            </svg>

            {{ isMarkingAll ? 'Updating...' : 'Mark all as read' }}
          </button>
        </div>

        <div
          v-if="isLoading"
          class="grid grid-cols-1 gap-3 sm:grid-cols-3"
        >
          <div
            v-for="item in 3"
            :key="item"
            class="min-h-[82px] animate-pulse rounded-xl border border-slate-200 bg-white"
          ></div>
        </div>

        <div
          v-else
          class="grid grid-cols-1 gap-3 sm:grid-cols-3"
        >
          <div
            v-for="card in summaryCards"
            :key="card.label"
            class="summary-card group relative flex min-h-[88px] items-center gap-3 overflow-hidden rounded-xl border border-slate-200 border-l-4 bg-white px-4 py-3"
            :style="{
              borderLeftColor: card.color,
              '--card-color': card.color,
              '--card-tint': card.tint
            }"
          >
            <div class="summary-icon relative z-10 flex h-11 w-11 shrink-0 items-center justify-center rounded-full">
              <svg
                v-if="card.icon === 'bell'"
                class="h-6 w-6"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
                stroke-linejoin="round"
                :style="{ color: card.color }"
              >
                <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" />
                <path d="M10 21h4" />
              </svg>

              <svg
                v-else-if="card.icon === 'clock'"
                class="h-6 w-6"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
                stroke-linejoin="round"
                :style="{ color: card.color }"
              >
                <circle cx="12" cy="12" r="9" />
                <path d="M12 7v5l3 2" />
              </svg>

              <svg
                v-else
                class="h-6 w-6"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
                stroke-linejoin="round"
                :style="{ color: card.color }"
              >
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                <path d="M14 2v6h6M8 13h8M8 17h5" />
              </svg>
            </div>

            <div class="relative z-10 min-w-0">
              <p class="dashboard-heading text-xl font-bold tracking-tight text-[#172B52]">
                {{ card.value }}
              </p>

              <p class="mt-0.5 text-xs font-medium text-slate-600">
                {{ card.label }}
              </p>
            </div>
          </div>
        </div>
      </section>

      <!-- ERROR MESSAGE -->
      <section
        v-if="errorMessage"
        class="rounded-xl border border-red-200 bg-red-50 px-5 py-4"
      >
        <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h3 class="text-sm font-bold text-red-800">
              Unable to load notifications
            </h3>

            <p class="mt-1 text-xs text-red-700">
              {{ errorMessage }}
            </p>
          </div>

          <button
            type="button"
            class="w-fit rounded-lg bg-red-700 px-4 py-2 text-xs font-semibold text-white transition hover:bg-red-800"
            @click="loadNotifications"
          >
            Try Again
          </button>
        </div>
      </section>

      <!-- NOTIFICATION PANEL -->
      <section class="dashboard-panel overflow-hidden rounded-xl border border-slate-200 bg-white">
        <div class="flex flex-col justify-between gap-3 border-b border-slate-200 px-5 py-4 sm:flex-row sm:items-center sm:px-6">
          <div>
            <h2 class="dashboard-heading text-lg font-bold text-[#172B52]">
              Recent Activity
            </h2>

            <p class="mt-0.5 text-xs text-slate-500">
              Your notifications, newest first
            </p>
          </div>

          <div class="flex items-center gap-2 self-start rounded-lg bg-blue-50 px-3 py-2 text-[11px] font-semibold text-blue-700 sm:self-auto">
            <span class="h-1.5 w-1.5 rounded-full bg-blue-600"></span>
            Page {{ currentPage }}
          </div>
        </div>

        <!-- LOADING -->
        <div
          v-if="isLoading"
          class="space-y-4 p-5 sm:p-6"
        >
          <div
            v-for="item in 4"
            :key="item"
            class="flex animate-pulse gap-4 rounded-xl border border-slate-100 p-4"
          >
            <div class="h-11 w-11 shrink-0 rounded-xl bg-slate-100"></div>

            <div class="flex-1 space-y-2 py-1">
              <div class="h-3 w-1/3 rounded bg-slate-100"></div>
              <div class="h-3 w-4/5 rounded bg-slate-100"></div>
              <div class="h-3 w-1/4 rounded bg-slate-100"></div>
            </div>
          </div>
        </div>

        <!-- EMPTY STATE -->
        <div
          v-else-if="notifications.length === 0"
          class="flex min-h-[300px] flex-col items-center justify-center px-5 py-12 text-center"
        >
          <div class="flex h-16 w-16 items-center justify-center rounded-2xl bg-blue-50 text-blue-600">
            <svg
              class="h-8 w-8"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="1.6"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" />
              <path d="M10 21h4" />
            </svg>
          </div>

          <h3 class="dashboard-heading mt-4 text-base font-bold text-[#172B52]">
            You're all caught up
          </h3>

          <p class="mt-1 max-w-sm text-xs leading-relaxed text-slate-500">
            When there's an update about your account or activity, it will appear here.
          </p>
        </div>

        <!-- NOTIFICATION ITEMS -->
        <div
          v-else
          class="divide-y divide-slate-100"
        >
          <article
            v-for="notification in notifications"
            :key="notification.id"
            class="notification-item group flex gap-4 px-5 py-5 transition duration-200 sm:px-6"
            :class="notification.is_read
              ? 'bg-white hover:bg-blue-50/30'
              : 'bg-blue-50/45 hover:bg-blue-50/75'"
          >
            <!-- CATEGORY ICON -->
            <div
              class="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl"
              :class="notification.is_read
                ? 'bg-slate-100 text-slate-500'
                : 'bg-blue-100 text-blue-700'"
            >
              <svg
                v-if="notification.notification_type.includes('message')"
                class="h-5 w-5"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.7"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <path d="M21 11.5a8.5 8.5 0 0 1-12.5 7.5L3 21l1.5-5.5A8.5 8.5 0 1 1 21 11.5Z" />
              </svg>

              <svg
                v-else-if="notification.notification_type.includes('payment') || notification.notification_type.includes('payout')"
                class="h-5 w-5"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.7"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <rect x="3" y="5" width="18" height="14" rx="2" />
                <path d="M3 10h18M16 15h2" />
              </svg>

              <svg
                v-else-if="notification.notification_type.includes('bid')"
                class="h-5 w-5"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.7"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <rect x="5" y="4" width="14" height="17" rx="2" />
                <path d="M9 4V2h6v2M9 10h6M9 14h6" />
              </svg>

              <svg
                v-else-if="notification.notification_type.includes('contract') || notification.notification_type.includes('deliverable')"
                class="h-5 w-5"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.7"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <rect x="3" y="7" width="18" height="14" rx="2" />
                <path d="M8 7V4h8v3M3 12h18" />
              </svg>

              <svg
                v-else-if="notification.notification_type.includes('user')"
                class="h-5 w-5"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.7"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <circle cx="12" cy="8" r="4" />
                <path d="M5 21a7 7 0 0 1 14 0" />
              </svg>

              <svg
                v-else
                class="h-5 w-5"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.7"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <path d="M12 3v18M17 7H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" />
              </svg>
            </div>

            <!-- CONTENT -->
            <div class="min-w-0 flex-1">
              <div class="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
                <div class="min-w-0">
                  <div class="flex flex-wrap items-center gap-2">
                    <h3 class="dashboard-heading text-sm font-bold text-[#172B52]">
                      {{ notification.title }}
                    </h3>

                    <span
                      v-if="!notification.is_read"
                      class="rounded-full bg-blue-100 px-2.5 py-1 text-[9px] font-bold uppercase tracking-wide text-blue-700"
                    >
                      New
                    </span>
                  </div>

                  <p class="mt-1.5 max-w-2xl text-xs leading-relaxed text-slate-600">
                    {{ notification.message }}
                  </p>

                  <div class="mt-3 flex flex-wrap items-center gap-2">
                    <span class="rounded-full bg-slate-100 px-3 py-1 text-[10px] font-semibold text-slate-600">
                      {{ category(notification.notification_type) }}
                    </span>

                    <span class="text-[10px] text-slate-400">
                      {{ formatDate(notification.created_at) }}
                    </span>
                  </div>
                </div>

                <div class="flex shrink-0 items-center gap-2 self-start">
                  <button
                    v-if="!notification.is_read"
                    type="button"
                    class="rounded-lg px-2.5 py-2 text-[11px] font-semibold text-slate-500 transition hover:bg-white hover:text-blue-700"
                    @click="handleMarkAsRead(notification)"
                  >
                    Mark as read
                  </button>

                  <button
                    type="button"
                    class="inline-flex items-center gap-1.5 rounded-lg bg-[#2563eb] px-3 py-2 text-[11px] font-semibold text-white transition hover:bg-blue-800"
                    @click="openNotification(notification)"
                  >
                    View details
                  </button>
                </div>
              </div>
            </div>
          </article>
        </div>

        <!-- PAGINATION -->
        <div
          v-if="!isLoading && (currentPage > 1 || hasNextPage)"
          class="flex items-center justify-between border-t border-slate-200 bg-slate-50/70 px-5 py-4 sm:px-6"
        >
          <button
            type="button"
            :disabled="currentPage === 1"
            class="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-600 transition hover:border-blue-200 hover:bg-blue-50 hover:text-blue-700 disabled:cursor-not-allowed disabled:opacity-40"
            @click="changePage(currentPage - 1)"
          >
            <svg
              class="h-3.5 w-3.5"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="m15 18-6-6 6-6" />
            </svg>
            Previous
          </button>

          <span class="text-xs font-medium text-slate-500">
            Page {{ currentPage }}
          </span>

          <button
            type="button"
            :disabled="!hasNextPage"
            class="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-600 transition hover:border-blue-200 hover:bg-blue-50 hover:text-blue-700 disabled:cursor-not-allowed disabled:opacity-40"
            @click="changePage(currentPage + 1)"
          >
            Next
            <svg
              class="h-3.5 w-3.5"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="m9 18 6-6-6-6" />
            </svg>
          </button>
        </div>
      </section>
    </div>
  </DashboardLayout>
</template>

<style scoped>
.dashboard-page {
  min-height: 100%;
  background:
    radial-gradient(circle at 94% 3%, rgba(37, 99, 235, 0.055), transparent 22rem),
    radial-gradient(circle at 2% 42%, rgba(59, 130, 246, 0.035), transparent 18rem),
    #EEF4FC;
}

.dashboard-heading {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-weight: 700;
}

.notification-banner {
  position: relative;
  min-height: 150px;
}

.summary-card {
  background: linear-gradient(
    115deg,
    #FFFFFF 0%,
    var(--card-tint) 100%
  );
  transition:
    transform 0.2s ease,
    box-shadow 0.2s ease;
}

.summary-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 20px rgba(23, 43, 82, 0.09);
}

.summary-card::before {
  content: '';
  position: absolute;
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

.summary-icon {
  background: color-mix(in srgb, var(--card-color) 11%, white);
}

.dashboard-panel {
  box-shadow: 0 5px 18px rgba(23, 43, 82, 0.045);
  transition: box-shadow 0.2s ease;
}

.dashboard-panel:hover {
  box-shadow: 0 8px 22px rgba(23, 43, 82, 0.075);
}

.notification-item {
  transition:
    background-color 0.2s ease,
    padding-left 0.2s ease;
}

@media (max-width: 640px) {
  .notification-item {
    flex-wrap: wrap;
  }
}
</style>