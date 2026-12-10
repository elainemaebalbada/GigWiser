<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import DashboardLayout from '~/components/layout/DashboardLayout.vue'

definePageMeta({
  middleware: ['auth']
})

const { role, currentUser } = useAuth()
const { api } = useApi()

interface Gig {
  id: number
  title: string
  description: string
  category: string
  min_budget: string | number
  max_budget: string | number
  deadline: string
  status: string
  created_at: string
}

interface Bid {
  id: number
  gig_id: number
  gig_title?: string | null
  gig?: Pick<Gig, 'title'> | null
  freelancer_id: number
  proposed_price: string | number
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
  agreed_amount: string | number
  status: string
  created_at: string
}

const isLoading = ref(true)
const errorMessage = ref('')

const myGigs = ref<Gig[]>([])
const myBids = ref<Bid[]>([])
const receivedBids = ref<Bid[]>([])
const myContracts = ref<Contract[]>([])

const firstName = computed(() => {
  const user = currentUser.value
  const name = user?.first_name || user?.full_name || user?.name || ''

  return name.trim().split(/\s+/)[0] || 'there'
})

const dashboardTitle = computed(() => {
  if (role.value === 'client') return 'Client Dashboard'
  if (role.value === 'freelancer') return 'Freelancer Dashboard'
  return 'Admin Dashboard'
})

const dashboardDescription = computed(() => {
  if (role.value === 'client') {
    return 'Manage your gigs, proposals, and freelance collaborations.'
  }

  if (role.value === 'freelancer') {
    return 'Discover opportunities and manage your freelance work.'
  }

  return 'Manage and monitor the GigWiser platform.'
})

const formatCurrency = (amount: number | string) => {
  return new Intl.NumberFormat('en-PH', {
    style: 'currency',
    currency: 'PHP',
    minimumFractionDigits: 2
  }).format(Number(amount) || 0)
}

const formatDate = (date: string) => {
  if (!date) return 'Date unavailable'

  return new Intl.DateTimeFormat('en-PH', {
    year: 'numeric',
    month: 'short',
    day: 'numeric'
  }).format(new Date(date))
}

const formatStatus = (status: string) => {
  return status
    .replaceAll('_', ' ')
    .replace(/\b\w/g, character => character.toUpperCase())
}

const getErrorMessage = (error: any) => {
  const detail = error?.data?.detail || error?.response?._data?.detail

  if (Array.isArray(detail)) {
    return detail.map((item: any) => item.msg || 'Invalid request').join(', ')
  }

  if (typeof detail === 'string') {
    return detail
  }

  return 'Unable to load dashboard information. Please refresh the page.'
}

async function loadClientDashboard() {
  const [gigs, contracts] = await Promise.all([
    api<Gig[]>('/api/gigs/my-gigs'),
    api<Contract[]>('/api/contracts/my-contracts')
  ])

  myGigs.value = gigs
  myContracts.value = contracts

  // Retrieve bids for each gig owned by this client.
  const bidResults = await Promise.all(
    gigs.map(gig =>
      api<Bid[]>(`/api/bids/gig/${gig.id}`)
    )
  )

  receivedBids.value = bidResults
    .flat()
    .filter(bid => bid.status !== 'withdrawn')
}

async function loadFreelancerDashboard() {
  const [bids, contracts] = await Promise.all([
    api<Bid[]>('/api/bids/my-bids'),
    api<Contract[]>('/api/contracts/my-contracts')
  ])

  myBids.value = bids
  myContracts.value = contracts
}

async function loadDashboard() {
  isLoading.value = true
  errorMessage.value = ''

  try {
    if (role.value === 'client') {
      await loadClientDashboard()
    } else if (role.value === 'freelancer') {
      await loadFreelancerDashboard()
    }
  } catch (error: any) {
    console.error('Dashboard loading error:', error)
    errorMessage.value = getErrorMessage(error)
  } finally {
    isLoading.value = false
  }
}

onMounted(() => {
  loadDashboard()
})

const clientSummaryCards = computed(() => [
  {
    label: 'Total Posted Gigs',
    value: myGigs.value.length,
    icon: 'briefcase',
    color: '#2563EB',
    tint: '#EFF6FF'
  },
  {
    label: 'Pending Approvals',
    value: myGigs.value.filter(gig => gig.status === 'pending').length,
    icon: 'clock',
    color: '#D97706',
    tint: '#FFFBEB'
  },
  {
    label: 'Approved Gigs',
    value: myGigs.value.filter(gig => gig.status === 'approved').length,
    icon: 'check',
    color: '#16A34A',
    tint: '#F0FDF4'
  },
  {
    label: 'Received Bids',
    value: receivedBids.value.length,
    icon: 'users',
    color: '#7C3AED',
    tint: '#F5F3FF'
  },
  {
    label: 'Active Contracts',
    value: myContracts.value.filter(contract => contract.status !== 'paid_out').length,
    icon: 'file',
    color: '#0891B2',
    tint: '#ECFEFF'
  },
  {
    label: 'Completed Projects',
    value: myContracts.value.filter(contract => contract.status === 'paid_out').length,
    icon: 'trophy',
    color: '#059669',
    tint: '#ECFDF5'
  }
])

const freelancerSummaryCards = computed(() => [
  {
    label: 'Submitted Bids',
    value: myBids.value.length,
    icon: 'file',
    color: '#2563EB',
    tint: '#EFF5FF'
  },
  {
    label: 'Pending Bids',
    value: myBids.value.filter(bid => bid.status === 'pending').length,
    icon: 'clock',
    color: '#D97706',
    tint: '#FFFBEB'
  },
  {
    label: 'Accepted Bids',
    value: myBids.value.filter(bid => ['selected', 'accepted'].includes(bid.status)).length,
    icon: 'check',
    color: '#16A34A',
    tint: '#F0FDF4'
  },
  {
    label: 'Rejected Bids',
    value: myBids.value.filter(bid => bid.status === 'rejected').length,
    icon: 'file',
    color: '#DC2626',
    tint: '#FEF2F2'
  },
  {
    label: 'Active Contracts',
    value: myContracts.value.filter(contract => contract.status !== 'paid_out').length,
    icon: 'briefcase',
    color: '#0891B2',
    tint: '#ECFAFD'
  },
  {
    label: 'Completed Gigs',
    value: myContracts.value.filter(contract => contract.status === 'paid_out').length,
    icon: 'trophy',
    color: '#7C3AED',
    tint: '#F5F3FF'
  }
])

const summaryCards = computed(() => {
  if (role.value === 'client') return clientSummaryCards.value
  if (role.value === 'freelancer') return freelancerSummaryCards.value

  return [
    {
      label: 'Platform Overview',
      value: 'Admin',
      icon: 'users',
      color: '#2563EB',
      tint: '#EFF5FF'
    }
  ]
})

const recentGigs = computed(() => {
  return [...myGigs.value]
    .sort((a, b) =>
      new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
    )
    .slice(0, 3)
})

const recentBids = computed(() => {
  return [...myBids.value]
    .sort((a, b) =>
      new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
    )
    .slice(0, 3)
})

const recentSections = computed(() => {
  if (role.value === 'client') {
    return {
      title: 'Recent Gigs',
      description: 'Your latest project requests.',
      emptyTitle: 'No gigs posted yet',
      emptyDescription: 'Your posted gigs will appear here once you create your first project.',
      action: 'Post a New Gig',
      link: '/dashboard/gigs/create'
    }
  }

  if (role.value === 'freelancer') {
    return {
      title: 'Recent Bids',
      description: 'Your latest submitted proposals.',
      emptyTitle: 'No bids submitted yet',
      emptyDescription: 'Your submitted bids will appear here when you apply for a gig.',
      action: 'Browse Available Gigs',
      link: '/dashboard/gigs/browse'
    }
  }

  return {
    title: 'Platform Overview',
    description: 'Manage and monitor GigWiser.',
    emptyTitle: 'Welcome to the Admin Dashboard',
    emptyDescription: 'Use the administration tools to manage platform activities.',
    action: 'Refresh Dashboard',
    link: '/dashboard'
  }
})

const quickActions = computed(() => {
  if (role.value === 'client') {
    return [
      {
        title: 'Post a New Gig',
        description: 'Create a project and find skilled freelancers.',
        link: '/dashboard/gigs/create',
        icon: 'plus'
      },
      {
        title: 'Browse Freelancers',
        description: 'Explore profiles and discover available talent.',
        link: '/dashboard/freelancers',
        icon: 'users'
      },
      {
        title: 'Review Proposals',
        description: 'Check the bids submitted for your gigs.',
        link: '/dashboard/bids',
        icon: 'clipboard'
      }
    ]
  }

  if (role.value === 'freelancer') {
    return [
      {
        title: 'My Contracts',
        description: 'View your current and completed projects.',
        link: '/dashboard/contracts',
        icon: 'briefcase'
      },
      {
        title: 'My Profile',
        description: 'Update your personal information and skills.',
        link: '/dashboard/profile',
        icon: 'users'
      },
      {
        title: 'My Portfolio',
        description: 'Manage your portfolio and showcase your work.',
        link: '/dashboard/portfolio',
        icon: 'folder'
      }
    ]
  }

  return [
    {
      title: 'Admin Overview',
      description: 'Return to the administration dashboard.',
      link: '/dashboard',
      icon: 'briefcase'
    }
  ]
})

const welcomePrimaryLink = computed(() => {
  return role.value === 'freelancer'
    ? '/dashboard/gigs/browse'
    : '/dashboard/gigs/create'
})

const welcomePrimaryText = computed(() => {
  return role.value === 'freelancer'
    ? 'Browse Available Gigs'
    : 'Post a New Gig'
})

const welcomeSecondaryLink = computed(() => {
  return role.value === 'client'
    ? '/dashboard/freelancers'
    : '/dashboard/profile'
})

const welcomeSecondaryText = computed(() => {
  return role.value === 'client'
    ? 'Browse Freelancers'
    : 'View My Profile'
})
</script>

<template>
  <DashboardLayout
    :title="dashboardTitle"
    :description="dashboardDescription"
  >
    <div class="dashboard-page space-y-5">

      <!-- WELCOME BANNER -->
      <section class="welcome-banner relative isolate overflow-hidden rounded-xl bg-[#0D2855] shadow-md shadow-blue-950/10">
        <div class="pointer-events-none absolute -right-20 -top-28 z-[2] h-72 w-72 rounded-full bg-blue-500/20"></div>
        <div class="pointer-events-none absolute -bottom-40 right-80 z-[2] h-72 w-72 rounded-full bg-blue-500/20"></div>

        <img
          src="/images/gigwiser-team.png"
          alt="Students collaborating around a laptop"
          class="welcome-image"
        />

        <div class="welcome-image-overlay"></div>

        <div class="welcome-content relative z-30">
          <h2 class="dashboard-heading text-2xl font-bold tracking-tight text-white sm:text-3xl lg:text-4xl">
            Welcome back,
            <span class="text-blue-300">{{ firstName }}!</span>
          </h2>

          <p class="mt-2 max-w-2xl text-sm leading-relaxed text-blue-100 sm:text-base">
            {{ dashboardDescription }}
          </p>

          <div class="mt-5 flex flex-wrap gap-3">
            <NuxtLink
              v-if="role !== 'admin'"
              :to="welcomePrimaryLink"
              class="inline-flex items-center rounded-lg bg-white px-4 py-2 text-xs font-semibold text-[#172B52] transition hover:bg-blue-50"
            >
              {{ welcomePrimaryText }}
            </NuxtLink>

            <NuxtLink
              v-if="role !== 'admin'"
              :to="welcomeSecondaryLink"
              class="inline-flex items-center rounded-lg border border-white/50 px-4 py-2 text-xs font-semibold text-white transition hover:bg-white/10"
            >
              {{ welcomeSecondaryText }}
            </NuxtLink>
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
              Unable to load dashboard data
            </h3>
            <p class="mt-1 text-xs text-red-700">
              {{ errorMessage }}
            </p>
          </div>

          <button
            type="button"
            class="w-fit rounded-lg bg-red-700 px-4 py-2 text-xs font-semibold text-white transition hover:bg-red-800"
            @click="loadDashboard"
          >
            Try Again
          </button>
        </div>
      </section>

      <!-- OVERVIEW -->
      <section class="space-y-3">
        <div>
          <h2 class="dashboard-heading text-xl font-bold text-[#172B52]">
            Overview
          </h2>

          <p class="mt-0.5 text-xs text-slate-500">
            A snapshot of your activity on GigWiser
          </p>
        </div>

        <!-- LOADING STATE -->
        <div
          v-if="isLoading"
          class="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-3"
        >
          <div
            v-for="item in 6"
            :key="item"
            class="min-h-[82px] animate-pulse rounded-xl border border-slate-200 bg-white"
          ></div>
        </div>

        <!-- SUMMARY CARDS -->
        <div
          v-else
          class="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-3"
        >
          <div
            v-for="card in summaryCards"
            :key="card.label"
            class="summary-card group relative flex min-h-[82px] items-center gap-3 overflow-hidden rounded-xl border border-slate-200 border-l-4 bg-white px-4 py-3"
            :style="{
              borderLeftColor: card.color,
              '--card-color': card.color,
              '--card-tint': card.tint
            }"
          >
            <div class="summary-icon relative z-10 flex h-11 w-11 shrink-0 items-center justify-center rounded-full">
              <svg
                v-if="card.icon === 'briefcase'"
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
                stroke-linejoin="round"
                class="h-6 w-6"
                :style="{ color: card.color }"
              >
                <rect x="3" y="7" width="18" height="14" rx="2"/>
                <path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 12h18M10 12v2h4v-2"/>
              </svg>

              <svg
                v-else-if="card.icon === 'clock'"
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
                stroke-linejoin="round"
                class="h-6 w-6"
                :style="{ color: card.color }"
              >
                <circle cx="12" cy="12" r="9"/>
                <path d="M12 7v5l3 2"/>
              </svg>

              <svg
                v-else-if="card.icon === 'check'"
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
                stroke-linejoin="round"
                class="h-6 w-6"
                :style="{ color: card.color }"
              >
                <circle cx="12" cy="12" r="9"/>
                <path d="m8 12 2.5 2.5L16 9"/>
              </svg>

              <svg
                v-else-if="card.icon === 'users'"
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
                stroke-linejoin="round"
                class="h-6 w-6"
                :style="{ color: card.color }"
              >
                <path d="M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
                <circle cx="10" cy="7" r="4"/>
                <path d="M20 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>
              </svg>

              <svg
                v-else-if="card.icon === 'file'"
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
                stroke-linejoin="round"
                class="h-6 w-6"
                :style="{ color: card.color }"
              >
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                <path d="M14 2v6h6M8 13h8M8 17h5"/>
              </svg>

              <svg
                v-else
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
                stroke-linejoin="round"
                class="h-6 w-6"
                :style="{ color: card.color }"
              >
                <path d="M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0z"/>
                <path d="M7 6H4v2a4 4 0 0 0 4 4M17 6h3v2a4 4 0 0 1-4 4"/>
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

      <!-- RECENT ACTIVITY AND QUICK ACTIONS -->
      <div class="grid grid-cols-1 items-start gap-4 lg:grid-cols-2">

        <!-- RECENT CLIENT GIGS -->
        <section
          v-if="role === 'client'"
          class="dashboard-panel flex self-start flex-col overflow-hidden rounded-xl border border-slate-200 bg-white"
        >
          <div class="border-b border-slate-200 px-5 py-4">
            <h2 class="dashboard-heading text-lg font-bold text-[#172B52]">
              {{ recentSections.title }}
            </h2>

            <p class="mt-0.5 text-xs text-slate-500">
              {{ recentSections.description }}
            </p>
          </div>

          <div
            v-if="!isLoading && recentGigs.length"
            class="flex flex-col gap-3 p-4"
          >
            <div
              v-for="gig in recentGigs"
              :key="gig.id"
              class="flex min-h-[100px] items-center rounded-xl border border-slate-200 bg-white px-5 py-4 transition hover:border-blue-200 hover:bg-blue-50/40"
            >
              <div class="w-full min-w-0">
                <div class="flex items-center justify-between gap-3">
                  <h3 class="dashboard-heading min-w-0 truncate text-sm font-bold text-[#172B52]">
                    {{ gig.title }}
                  </h3>

                  <span
                    class="shrink-0 rounded-full px-3 py-1 text-[10px] font-semibold"
                    :class="{
                      'bg-amber-50 text-amber-700': gig.status === 'pending',
                      'bg-emerald-50 text-emerald-700': gig.status === 'approved',
                      'bg-red-50 text-red-700': gig.status === 'rejected',
                      'bg-blue-50 text-blue-700': gig.status === 'in_progress',
                      'bg-slate-100 text-slate-600': gig.status === 'cancelled',
                      'bg-violet-50 text-violet-700': gig.status === 'completed'
                    }"
                  >
                    {{ formatStatus(gig.status) }}
                  </span>
                </div>

                <p class="mt-1 text-xs text-slate-500">
                  <span v-if="gig.category">{{ gig.category }} · </span>
                  {{ formatDate(gig.created_at) }}
                </p>

                <p class="mt-2 text-xs font-semibold text-slate-700">
                  {{ formatCurrency(gig.min_budget) }} –
                  {{ formatCurrency(gig.max_budget) }}
                </p>
              </div>
            </div>
          </div>

          <div
            v-else-if="!isLoading"
            class="flex min-h-[230px] flex-1 flex-col items-center justify-center px-5 py-8 text-center"
          >
            <div class="flex h-16 w-16 items-center justify-center rounded-full bg-blue-50">
              <svg
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 24 24"
                fill="none"
                stroke="#2563EB"
                stroke-width="1.7"
                stroke-linecap="round"
                stroke-linejoin="round"
                class="h-8 w-8"
              >
                <rect x="3" y="4" width="18" height="17" rx="2"/>
                <path d="M16 2v4M8 2v4M3 10h18"/>
              </svg>
            </div>

            <h3 class="dashboard-heading mt-4 text-base font-bold text-[#172B52]">
              {{ recentSections.emptyTitle }}
            </h3>

            <p class="mt-1 max-w-sm text-xs leading-relaxed text-slate-500">
              {{ recentSections.emptyDescription }}
            </p>

            <NuxtLink
              :to="recentSections.link"
              class="mt-5 inline-flex items-center rounded-lg bg-[#172B52] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-blue-800"
            >
              {{ recentSections.action }}
            </NuxtLink>
          </div>
        </section>



        <!-- RECENT FREELANCER BIDS -->
        <section
          v-else-if="role === 'freelancer'"
          class="dashboard-panel flex self-start flex-col overflow-hidden rounded-xl border border-slate-200 bg-white"
        >
          <div class="border-b border-slate-200 px-5 py-4">
            <h2 class="dashboard-heading text-lg font-bold text-[#172B52]">
              {{ recentSections.title }}
            </h2>

            <p class="mt-0.5 text-xs text-slate-500">
              {{ recentSections.description }}
            </p>
          </div>

          <div
            v-if="!isLoading && recentBids.length"
            class="flex flex-col gap-3 p-4"
          >
            <NuxtLink
              v-for="bid in recentBids"
              :key="bid.id"
              to="/dashboard/my-bids"
              class="flex min-h-[100px] items-center rounded-xl border border-slate-200 bg-white px-5 py-4 transition hover:border-blue-200 hover:bg-blue-50/40"
            >
              <div class="w-full min-w-0">
                <div class="flex items-center justify-between gap-3">
                  <h3 class="dashboard-heading min-w-0 truncate text-sm font-bold text-[#172B52]">
                    {{ bid.gig?.title || bid.gig_title || `Gig #${bid.gig_id}` }}
                  </h3>

                  <span
                    class="shrink-0 rounded-full px-3 py-1 text-[10px] font-semibold"
                    :class="{
                      'bg-amber-50 text-amber-700': bid.status === 'pending',
                      'bg-emerald-50 text-emerald-700': ['selected', 'accepted'].includes(bid.status),
                      'bg-red-50 text-red-700': bid.status === 'rejected',
                      'bg-slate-100 text-slate-600': !['pending', 'selected', 'accepted', 'rejected'].includes(bid.status)
                    }"
                  >
                    {{ formatStatus(bid.status) }}
                  </span>
                </div>

                <p class="mt-1 text-xs text-slate-500">
                  Submitted {{ formatDate(bid.created_at) }}
                </p>

                <p class="mt-2 text-xs font-semibold text-slate-700">
                  Proposed price: {{ formatCurrency(bid.proposed_price) }}
                </p>
              </div>
            </NuxtLink>
          </div>

          <div
            v-else-if="!isLoading"
            class="flex min-h-[230px] flex-col items-center justify-center px-5 py-8 text-center"
          >
            <div class="flex h-16 w-16 items-center justify-center rounded-full bg-blue-50">
              <svg
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 24 24"
                fill="none"
                stroke="#2563EB"
                stroke-width="1.7"
                stroke-linecap="round"
                stroke-linejoin="round"
                class="h-8 w-8"
              >
                <path d="m22 2-7 20-4-9-9-4Z"/>
                <path d="M22 2 11 13"/>
              </svg>
            </div>

            <h3 class="dashboard-heading mt-4 text-base font-bold text-[#172B52]">
              {{ recentSections.emptyTitle }}
            </h3>

            <p class="mt-1 max-w-sm text-xs leading-relaxed text-slate-500">
              {{ recentSections.emptyDescription }}
            </p>

            <NuxtLink
              :to="recentSections.link"
              class="mt-5 inline-flex items-center rounded-lg bg-[#172B52] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-blue-800"
            >
              {{ recentSections.action }}
            </NuxtLink>
          </div>
        </section>


        <!-- ADMIN OVERVIEW -->
        <section
          v-else
          class="dashboard-panel overflow-hidden rounded-xl border border-slate-200 bg-white"
        >
          <div class="border-b border-slate-200 px-5 py-4">
            <h2 class="dashboard-heading text-lg font-bold text-[#172B52]">
              {{ recentSections.title }}
            </h2>

            <p class="mt-0.5 text-xs text-slate-500">
              {{ recentSections.description }}
            </p>
          </div>

          <div class="flex min-h-[230px] flex-col items-center justify-center px-5 py-8 text-center">
            <h3 class="dashboard-heading text-base font-bold text-[#172B52]">
              {{ recentSections.emptyTitle }}
            </h3>

            <p class="mt-1 max-w-sm text-xs leading-relaxed text-slate-500">
              {{ recentSections.emptyDescription }}
            </p>
          </div>
        </section>

        <!-- QUICK ACTIONS -->
        <section class="dashboard-panel flex self-start flex-col overflow-hidden rounded-xl border border-slate-200 bg-white">
          <div class="border-b border-slate-200 px-5 py-4">
            <h2 class="dashboard-heading text-lg font-bold text-[#172B52]">
              Quick Actions
            </h2>

            <p class="mt-0.5 text-xs text-slate-500">
              Shortcuts to common tasks
            </p>
          </div>


          <div class="grid grid-cols-1 gap-3 p-4">
            <NuxtLink
              v-for="(action, index) in quickActions"
              :key="action.title"
              :to="action.link"
              class="quick-action-card group flex min-h-[100px] items-center gap-4 rounded-xl border border-slate-200 bg-white p-4 transition-all duration-200 hover:-translate-y-0.5 hover:border-blue-200 hover:bg-blue-50/40 hover:shadow-sm"
            >
              <div
                class="quick-action-icon flex h-12 w-12 shrink-0 items-center justify-center rounded-xl"
                :class="[
                  index === 0
                    ? 'bg-blue-100 text-blue-700'
                    : index === 1
                      ? 'bg-violet-100 text-violet-700'
                      : 'bg-emerald-100 text-emerald-700'
                ]"
              >
                <svg
                  v-if="action.icon === 'plus'"
                  xmlns="http://www.w3.org/2000/svg"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                  stroke-linecap="round"
                  class="h-6 w-6"
                >
                  <path d="M12 5v14M5 12h14"/>
                </svg>

                <svg
                  v-else-if="action.icon === 'clipboard'"
                  xmlns="http://www.w3.org/2000/svg"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.7"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  class="h-6 w-6"
                >
                  <rect x="5" y="4" width="14" height="18" rx="2"/>
                  <path d="M9 4.5h6a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1ZM9 12h6M9 16h6"/>
                </svg>

                <svg
                  v-else-if="action.icon === 'folder'"
                  xmlns="http://www.w3.org/2000/svg"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.7"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  class="h-6 w-6"
                >
                  <path d="M3 7a2 2 0 0 1 2-2h5l2 2h7a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>
                </svg>

                <svg
                  v-else
                  xmlns="http://www.w3.org/2000/svg"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.7"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  class="h-6 w-6"
                >
                  <path d="M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
                  <circle cx="10" cy="7" r="4"/>
                  <path d="M20 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>
                </svg>
              </div>

              <div class="min-w-0 flex-1">
                <h3 class="dashboard-heading text-sm font-bold text-[#172B52] transition group-hover:text-blue-700">
                  {{ action.title }}
                </h3>

                <p class="mt-1 text-xs leading-relaxed text-slate-500">
                  {{ action.description }}
                </p>

                <span class="mt-2 inline-flex items-center gap-1 text-[11px] font-semibold text-blue-700">
                  Open
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    class="h-3.5 w-3.5 transition-transform group-hover:translate-x-1"
                  >
                    <path d="M5 12h14M12 5l7 7-7 7"/>
                  </svg>
                </span>
              </div>
            </NuxtLink>
          </div>
        </section>
      </div>

      <!-- PROFILE REMINDER -->
      <section
        v-if="role === 'client' || role === 'freelancer'"
        class="profile-reminder flex flex-col gap-4 rounded-xl border border-amber-200 px-5 py-4 sm:flex-row sm:items-center sm:justify-between"
      >
        <div class="flex items-center gap-4">
          <div class="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-amber-100">
            <svg
              xmlns="http://www.w3.org/2000/svg"
              viewBox="0 0 24 24"
              fill="none"
              stroke="#B45309"
              stroke-width="1.8"
              stroke-linecap="round"
              stroke-linejoin="round"
              class="h-6 w-6"
            >
              <circle cx="12" cy="12" r="10"/>
              <path d="M12 16v-4M12 8h.01"/>
            </svg>
          </div>

          <div>
            <h3 class="dashboard-heading text-sm font-bold text-[#172B52]">
              Keep your profile updated
            </h3>

            <p class="mt-1 text-xs leading-relaxed text-slate-600">
              Add your information and skills to help other users know more about you.
            </p>
          </div>
        </div>

        <NuxtLink
          to="/dashboard/profile"
          class="inline-flex shrink-0 items-center justify-center rounded-lg bg-amber-500 px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-amber-600"
        >
          Update Profile
        </NuxtLink>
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

/* TYPOGRAPHY */
.dashboard-heading {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-weight: 700;
}

/* WELCOME BANNER */
.welcome-banner {
  position: relative;
  min-height: 180px;
  overflow: hidden;
}

.welcome-content {
  position: relative;
  z-index: 30;
  width: 65%;
  padding: 1.5rem;
}

/* TEAM IMAGE */
.welcome-image {
  position: absolute;
  top: 0;
  right: 0;
  z-index: 10;
  width: 56%;
  height: 100%;
  object-fit: cover;
  object-position: center 38%;

  -webkit-mask-image: linear-gradient(
    to left,
    black 55%,
    rgba(0, 0, 0, 0.85) 70%,
    transparent 100%
  );

  mask-image: linear-gradient(
    to left,
    black 55%,
    rgba(0, 0, 0, 0.85) 70%,
    transparent 100%
  );
}

/* IMAGE BLENDING */
.welcome-image-overlay {
  position: absolute;
  inset: 0;
  z-index: 20;
  pointer-events: none;
  background: linear-gradient(
    90deg,
    #0D2855 0%,
    rgba(13, 40, 85, 0.96) 35%,
    rgba(13, 40, 85, 0.3) 72%,
    rgba(13, 40, 85, 0.05) 100%
  );
}

/* SUMMARY CARDS */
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

.summary-card::after {
  content: '';
  position: absolute;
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

/* SUMMARY ICON BACKGROUNDS */
.summary-icon {
  background: color-mix(in srgb, var(--card-color) 11%, white);
}

/* DASHBOARD PANELS */
.dashboard-panel {
  box-shadow: 0 5px 18px rgba(23, 43, 82, 0.045);
  transition: box-shadow 0.2s ease;
}

.dashboard-panel:hover {
  box-shadow: 0 8px 22px rgba(23, 43, 82, 0.075);
}

/* PROFILE REMINDER */
.profile-reminder {
  background: linear-gradient(105deg, #FFFBEB 0%, #FEF3C7 100%);
  border-color: #FDE68A;
}

/* RESPONSIVE */
@media (max-width: 768px) {
  .welcome-banner {
    min-height: 230px;
  }

  .welcome-content {
    width: 100%;
    padding: 1.5rem;
  }

  .welcome-image {
    width: 80%;
    opacity: 0.35;
    object-position: center;
  }

  .welcome-image-overlay {
    background: linear-gradient(
      90deg,
      #0D2855 0%,
      rgba(13, 40, 85, 0.9) 55%,
      rgba(13, 40, 85, 0.45) 100%
    );
  }
}

.quick-action-icon {
  transition: transform 0.2s ease;
}

.quick-action-card:hover .quick-action-icon {
  transform: scale(1.06);
}

</style>