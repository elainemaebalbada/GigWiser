
<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import type { NotificationItem } from '~/composables/useNotifications'

const router = useRouter()

const {
  notifications,
  unreadCount,
  refreshAll,
  markAsRead,
  markAllAsRead,
  getNotificationRoute
} = useNotifications()

const isOpen = ref(false)
const isRefreshing = ref(false)
const isMarkingAll = ref(false)

let pollingInterval: ReturnType<typeof setInterval> | undefined

async function loadNotifications() {
  if (isRefreshing.value) return

  isRefreshing.value = true

  try {
    await refreshAll()
  } catch (error) {
    console.error('Failed to refresh notifications:', error)
  } finally {
    isRefreshing.value = false
  }
}

function toggleDropdown() {
  isOpen.value = !isOpen.value

  if (isOpen.value) {
    loadNotifications()
  }
}

async function openNotification(notification: NotificationItem) {
  try {
    if (!notification.is_read) {
      await markAsRead(notification.id)
    }
  } catch (error) {
    console.error('Failed to mark notification as read:', error)
  }

  isOpen.value = false
  await router.push(getNotificationRoute(notification))
}

async function handleMarkAllAsRead() {
  if (isMarkingAll.value || unreadCount.value === 0) return

  isMarkingAll.value = true

  try {
    await markAllAsRead()
  } catch (error) {
    console.error('Failed to mark all notifications as read:', error)
  } finally {
    isMarkingAll.value = false
  }
}

function closeOnEscape(event: KeyboardEvent) {
  if (event.key === 'Escape') isOpen.value = false
}

function formatDate(dateString: string): string {
  const date = new Date(dateString)
  const now = new Date()
  const minutes = Math.floor((now.getTime() - date.getTime()) / 60000)

  if (minutes < 1) return 'Just now'
  if (minutes < 60) return `${minutes}m ago`

  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours}h ago`

  const days = Math.floor(hours / 24)
  if (days < 7) return `${days}d ago`

  return date.toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric'
  })
}

function notificationCategory(type: string): string {
  if (type.includes('bid')) return 'Bids'
  if (type.includes('gig')) return 'Gigs'
  if (type.includes('contract') || type.includes('deliverable')) return 'Contracts'
  if (type.includes('payment') || type.includes('payout')) return 'Payments'
  if (type.includes('message')) return 'Messages'
  if (type.includes('user')) return 'Account'

  return 'Update'
}

onMounted(() => {
  loadNotifications()
  pollingInterval = setInterval(loadNotifications, 30000)
  window.addEventListener('keydown', closeOnEscape)
})

onBeforeUnmount(() => {
  if (pollingInterval) clearInterval(pollingInterval)
  window.removeEventListener('keydown', closeOnEscape)
})
</script>

<template>
  <div class="relative z-50">
    <!-- NOTIFICATION TRIGGER -->
    <button
      type="button"
      class="relative flex h-11 w-11 items-center justify-center rounded-xl text-[#34517D] transition duration-200 hover:bg-white hover:text-[#2563EB]"
      :class="{ 'bg-white shadow-sm ring-1 ring-[#E1E8F2]': isOpen }"
      aria-label="Open notifications"
      :aria-expanded="isOpen"
      @click="toggleDropdown"
    >
      <svg
        class="h-[21px] w-[21px]"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="1.7"
        stroke-linecap="round"
        stroke-linejoin="round"
      >
        <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" />
        <path d="M10 21h4" />
      </svg>

      <span
        v-if="unreadCount > 0"
        class="absolute right-1 top-1 flex h-[17px] min-w-[17px] items-center justify-center rounded-full border-2 border-[#EEF4FC] bg-[#E34F62] px-1 text-[9px] font-bold leading-none text-white"
      >
        {{ unreadCount > 99 ? '99+' : unreadCount }}
      </span>
    </button>

    <Transition
      enter-active-class="transition duration-150 ease-out"
      enter-from-class="translate-y-2 opacity-0"
      enter-to-class="translate-y-0 opacity-100"
      leave-active-class="transition duration-100 ease-in"
      leave-from-class="translate-y-0 opacity-100"
      leave-to-class="translate-y-2 opacity-0"
    >
      <section
        v-if="isOpen"
        class="absolute right-0 top-[3.35rem] w-[min(400px,calc(100vw-2rem))] overflow-hidden rounded-2xl border border-[#E1E8F2] bg-white shadow-[0_18px_55px_rgba(23,43,82,0.16)]"
      >
        <!-- PANEL HEADER -->
        <div class="flex items-center justify-between gap-3 border-b border-[#EDF1F6] px-5 py-4">
          <div>
            <div class="flex items-center gap-2">
              <h2 class="text-[15px] font-bold tracking-tight text-[#172B52]">
                Notifications
              </h2>

              <span
                v-if="unreadCount > 0"
                class="rounded-md bg-[#E6EFFD] px-2 py-0.5 text-[9px] font-bold text-[#4775B9]"
              >
                {{ unreadCount > 99 ? '99+' : unreadCount }} new
              </span>
            </div>

            <p class="mt-1 text-xs text-[#8290A5]">
              Stay updated on your activity
            </p>
          </div>

          <button
            v-if="unreadCount > 0"
            type="button"
            class="shrink-0 rounded-lg px-2.5 py-2 text-[10px] font-semibold text-[#4775B9] transition hover:bg-[#F0F5FC] hover:text-[#234E8B] disabled:cursor-not-allowed disabled:opacity-50"
            :disabled="isMarkingAll"
            @click="handleMarkAllAsRead"
          >
            {{ isMarkingAll ? 'Updating...' : 'Mark all as read' }}
          </button>
        </div>

        <!-- NOTIFICATION LIST -->
        <div class="max-h-[410px] overflow-y-auto">
          <!-- LOADING -->
          <div
            v-if="isRefreshing && notifications.length === 0"
            class="px-5 py-12 text-center"
          >
            <div class="mx-auto h-6 w-6 animate-spin rounded-full border-[2.5px] border-[#DCE8F8] border-t-[#4775B9]" />
            <p class="mt-3 text-xs text-[#8290A5]">
              Loading updates...
            </p>
          </div>

          <!-- EMPTY STATE -->
          <div
            v-else-if="notifications.length === 0"
            class="px-6 py-12 text-center"
          >
            <div class="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-[#F2F6FC] text-[#6B88B7]">
              <svg
                class="h-6 w-6"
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

            <p class="mt-4 text-sm font-semibold text-[#263B5E]">
              You're all caught up
            </p>
            <p class="mt-1 text-xs text-[#8A97AA]">
              We'll let you know when something happens.
            </p>
          </div>

          <!-- ITEMS -->
          <button
            v-for="notification in notifications"
            :key="notification.id"
            type="button"
            class="group flex w-full gap-3.5 border-b border-[#F0F3F7] px-5 py-4 text-left transition duration-150 last:border-b-0"
            :class="notification.is_read
              ? 'bg-white hover:bg-[#FAFBFD]'
              : 'bg-[#F5F8FE] hover:bg-[#EDF3FC]'"
            @click="openNotification(notification)"
          >
            <span
              class="mt-0.5 flex h-10 w-10 shrink-0 items-center justify-center rounded-xl transition-colors duration-200"
              :class="notification.is_read
                ? 'bg-[#F0F3F7] text-[#718096] group-hover:bg-[#E9EEF5]'
                : 'bg-[#E5EEFC] text-[#376DB7]'"
            >
              <svg
                v-if="notification.notification_type.includes('message')"
                class="h-[18px] w-[18px]"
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
                class="h-[18px] w-[18px]"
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
                class="h-[18px] w-[18px]"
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
                class="h-[18px] w-[18px]"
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
                v-else
                class="h-[18px] w-[18px]"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.7"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <path d="M12 3v18M17 7H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" />
              </svg>
            </span>

            <span class="min-w-0 flex-1">
              <span class="flex items-start justify-between gap-2">
                <span class="line-clamp-2 text-[13px] font-semibold leading-5 text-[#243957]">
                  {{ notification.title }}
                </span>

                <span class="shrink-0 pt-0.5 text-[10px] text-[#97A2B2]">
                  {{ formatDate(notification.created_at) }}
                </span>
              </span>

              <span class="mt-1.5 line-clamp-2 text-xs leading-[1.6] text-[#748197]">
                {{ notification.message }}
              </span>

              <span class="mt-2.5 flex items-center gap-2">
                <span class="rounded-md bg-[#EDF2F9] px-2 py-1 text-[9px] font-bold uppercase tracking-wide text-[#71829D]">
                  {{ notificationCategory(notification.notification_type) }}
                </span>

                <span
                  v-if="!notification.is_read"
                  class="inline-flex items-center gap-1.5 text-[9px] font-semibold text-[#4775B9]"
                >
                  <span class="h-1.5 w-1.5 rounded-full bg-[#477BC5]" />
                  Unread
                </span>
              </span>
            </span>
          </button>
        </div>

        <!-- FOOTER -->
        <div class="border-t border-[#EDF1F6] bg-white p-3">
          <button
            type="button"
            class="flex w-full items-center justify-center gap-2 rounded-xl bg-[#F2F6FC] px-4 py-3 text-xs font-semibold text-[#345D98] transition duration-200 hover:bg-[#E8F0FC] hover:text-[#214B87]"
            @click="isOpen = false; router.push('/dashboard/notifications')"
          >
            View all notifications

            <svg
              class="h-3.5 w-3.5 transition-transform duration-200 group-hover:translate-x-0.5"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="M5 12h14M13 6l6 6-6 6" />
            </svg>
          </button>
        </div>
      </section>
    </Transition>
  </div>
</template>
