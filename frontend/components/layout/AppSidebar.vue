
<script setup lang="ts">
import { computed, ref, watch } from 'vue'

const route = useRoute()
const { role, logout } = useAuth()

const isMobileMenuOpen = ref(false)

const clientLinks = [
  { label: 'Dashboard', to: '/dashboard', icon: 'grid' },
  { label: 'Post a Gig', to: '/dashboard/gigs/create', icon: 'plus' },
  { label: 'My Gig Requests', to: '/dashboard/gigs', icon: 'file' },
  { label: 'Browse Freelancers', to: '/dashboard/freelancers', icon: 'users' },
  { label: 'Bids & Proposals', to: '/dashboard/bids', icon: 'clipboard' },
  { label: 'Contracts', to: '/dashboard/contracts', icon: 'briefcase' },
  { label: 'Payments & Escrow', to: '/dashboard/payments', icon: 'wallet' },
  { label: 'Gig Tickets', to: '/dashboard/tickets', icon: 'message' },
  { label: 'Notifications', to: '/dashboard/notifications', icon: 'bell' },
  { label: 'My Profile', to: '/dashboard/profile', icon: 'user' }
]

const freelancerLinks = [
  { label: 'Dashboard', to: '/dashboard', icon: 'grid' },
  { label: 'Browse Gigs', to: '/dashboard/gigs/browse', icon: 'search' },
  { label: 'My Bids', to: '/dashboard/my-bids', icon: 'clipboard' },
  { label: 'My Contracts', to: '/dashboard/contracts', icon: 'briefcase' },
  { label: 'Gig Ticket Thread', to: '/dashboard/tickets', icon: 'message' },
  { label: 'My Portfolio', to: '/dashboard/portfolio', icon: 'star' },
  { label: 'Payouts', to: '/dashboard/earnings', icon: 'wallet' },
  { label: 'Notifications', to: '/dashboard/notifications', icon: 'bell' },
  { label: 'Profile', to: '/dashboard/profile', icon: 'user' }
]

const adminLinks = [
  { label: 'Dashboard', to: '/admin', icon: 'grid' },
  { label: 'User Management', to: '/admin/users', icon: 'users' },
  { label: 'Gig Approvals', to: '/admin/gig-approvals', icon: 'clipboard' },
  { label: 'All Gig Requests', to: '/admin/gigs', icon: 'file' },
  { label: 'Contract Management', to: '/admin/contracts', icon: 'briefcase' },
  { label: 'Escrow Management', to: '/admin/escrow', icon: 'wallet' },
  { label: 'Payout Management', to: '/admin/payouts', icon: 'wallet' },
  { label: 'Ticket Monitoring', to: '/admin/tickets', icon: 'message' },
  { label: 'Notifications', to: '/dashboard/notifications', icon: 'bell' }
]

const navigationLinks = computed(() => {
  if (role.value === 'client') return clientLinks
  if (role.value === 'freelancer') return freelancerLinks
  if (role.value === 'admin') return adminLinks

  return []
})

function closeMobileMenu() {
  isMobileMenuOpen.value = false
}

watch(() => route.fullPath, closeMobileMenu)

function isActive(path: string) {
  if (route.path === path) {
    return true
  }

  const parentPaths = [
    '/dashboard/contracts',
    '/dashboard/tickets',
    '/dashboard/freelancers'
  ]

  return (
    parentPaths.includes(path) &&
    route.path.startsWith(`${path}/`)
  )
}

async function handleLogout() {
  closeMobileMenu()
  logout()
  await navigateTo('/login')
}
</script>

<template>
  <!-- Mobile Menu Button -->
  <button
    type="button"
    class="fixed left-4 top-4 z-[60] flex h-11 w-11 items-center justify-center rounded-lg bg-[#172B52] text-white shadow-lg md:hidden"
    :aria-label="isMobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'"
    :aria-expanded="isMobileMenuOpen"
    @click="isMobileMenuOpen = !isMobileMenuOpen"
  >
    <svg
      v-if="!isMobileMenuOpen"
      class="h-6 w-6"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      stroke-width="2"
      stroke-linecap="round"
    >
      <path d="M4 6h16M4 12h16M4 18h16"/>
    </svg>

    <svg
      v-else
      class="h-6 w-6"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      stroke-width="2"
      stroke-linecap="round"
    >
      <path d="m18 6-12 12M6 6l12 12"/>
    </svg>
  </button>

  <!-- Mobile Overlay -->
  <Transition name="sidebar-overlay">
    <div
      v-if="isMobileMenuOpen"
      class="fixed inset-0 z-40 bg-black/50 md:hidden"
      @click="closeMobileMenu"
    />
  </Transition>

  <!-- Sidebar -->
  <aside
    class="fixed inset-y-0 left-0 z-50 flex h-screen w-72 flex-col overflow-hidden font-['Inter'] transition-transform duration-300 ease-in-out"
    :class="isMobileMenuOpen ? 'translate-x-0' : '-translate-x-full md:translate-x-0'"
    style="
      background:
        radial-gradient(ellipse at 15% 15%, rgba(59, 130, 246, 0.25), transparent 42%),
        radial-gradient(ellipse at 85% 85%, rgba(37, 99, 235, 0.22), transparent 45%),
        linear-gradient(135deg, #101d3b 0%, #172b52 50%, #1e3a6d 100%);
    "
  >
    <!-- Brand Header -->
    <div class="shrink-0 border-b border-white/20 px-4 py-6">
      <div class="flex items-center justify-center">
        <img
          src="/images/gigwiser-light.png"
          alt="GigWiser Logo"
          class="h-7 w-auto object-contain"
        />
      </div>
    </div>

    <!-- Navigation -->
    <nav class="min-h-0 flex-1 overflow-y-auto px-4 py-4">
      <p class="mb-4 px-2 text-xs font-semibold tracking-widest text-slate-400">
        Overview
      </p>

      <div class="space-y-1">
        <NuxtLink
          v-for="item in navigationLinks"
          :key="item.to"
          :to="item.to"
          class="flex items-center gap-3 rounded-lg px-3 py-3 text-sm transition-all duration-200 ease-out"
          :class="isActive(item.to)
            ? 'bg-[#344B75] font-semibold text-white'
            : 'text-white hover:-translate-y-1 hover:bg-[#2A416F]'"
          @click="closeMobileMenu"
        >
          <svg
            class="h-5 w-5 shrink-0"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="1.8"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <template v-if="item.icon === 'grid'">
              <rect x="3" y="3" width="7" height="7" rx="1"/>
              <rect x="14" y="3" width="7" height="7" rx="1"/>
              <rect x="3" y="14" width="7" height="7" rx="1"/>
              <rect x="14" y="14" width="7" height="7" rx="1"/>
            </template>

            <template v-else-if="item.icon === 'search'">
              <circle cx="11" cy="11" r="7"/>
              <path d="m20 20-4-4"/>
            </template>

            <template v-else-if="item.icon === 'plus'">
              <path d="M12 5v14M5 12h14"/>
            </template>

            <template v-else-if="item.icon === 'file'">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
              <path d="M14 2v6h6M8 13h8M8 17h8"/>
            </template>

            <template v-else-if="item.icon === 'users'">
              <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>
              <circle cx="9" cy="7" r="4"/>
              <path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>
            </template>

            <template v-else-if="item.icon === 'clipboard'">
              <rect x="5" y="4" width="14" height="18" rx="2"/>
              <path d="M9 4V2h6v2M9 11h6M9 15h6"/>
            </template>

            <template v-else-if="item.icon === 'briefcase'">
              <rect x="3" y="7" width="18" height="14" rx="2"/>
              <path d="M8 7V4h8v3M3 12h18"/>
            </template>

            <template v-else-if="item.icon === 'wallet'">
              <rect x="3" y="5" width="18" height="15" rx="2"/>
              <path d="M3 9h18M16 15h2"/>
            </template>

            <template v-else-if="item.icon === 'message'">
              <path d="M21 11.5a8.5 8.5 0 0 1-12.5 7.5L3 21l1.5-5.5A8.5 8.5 0 1 1 21 11.5Z"/>
              <path d="M8 11h8M8 15h5"/>
            </template>

            <template v-else-if="item.icon === 'star'">
              <path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2-5.6-3-5.6 3 1.1-6.2L3 9.6l6.2-.9L12 3Z"/>
            </template>

            <template v-else-if="item.icon === 'user'">
              <circle cx="12" cy="8" r="4"/>
              <path d="M4 21a8 8 0 0 1 16 0"/>
            </template>

            <template v-else-if="item.icon === 'bell'">
              <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/>
              <path d="M10 21h4"/>
            </template>
          </svg>

          <span>{{ item.label }}</span>
        </NuxtLink>

        <p
          v-if="navigationLinks.length === 0"
          class="px-3 py-4 text-sm text-slate-400"
        >
          No menu items found.
        </p>
      </div>
    </nav>

    <!-- Bottom Section -->
    <div class="shrink-0 border-t border-white/20 p-4">
      <button
        type="button"
        class="flex w-full items-center gap-3 rounded-lg px-3 py-3 text-sm font-medium text-white transition-all duration-200 ease-out hover:-translate-y-1 hover:bg-[#2A416F]"
        @click="handleLogout"
      >
        <svg
          class="h-5 w-5 shrink-0"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="1.8"
        >
          <path d="M10 17l5-5-5-5M15 12H3"/>
          <path d="M12 3h7a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-7"/>
        </svg>

        <span>Log Out</span>
      </button>
    </div>
  </aside>
</template>

<style scoped>
.sidebar-overlay-enter-active,
.sidebar-overlay-leave-active {
  transition: opacity 0.3s ease;
}

.sidebar-overlay-enter-from,
.sidebar-overlay-leave-to {
  opacity: 0;
}
</style>
