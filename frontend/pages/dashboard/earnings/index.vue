<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import GCashPayoutRequests from '~/components/payouts/GCashPayoutRequests.vue'
import DashboardLayout from '~/components/layout/DashboardLayout.vue'


definePageMeta({
  middleware: 'auth',
  roles: ['freelancer']
})


interface Payout {
  id: number
  contract_id: number
  amount: number | string
  payout_method: string | null
  payout_reference: string | null
  status: 'pending' | 'paid' | 'failed'
  paid_at: string | null
  created_at: string
}


const { api } = useApi()


const payouts = ref<Payout[]>([])
const loading = ref(true)
const errorMessage = ref('')


const search = ref('')
const statusFilter = ref<'all' | Payout['status']>('all')


const currency = (value: number | string) => {
  return new Intl.NumberFormat('en-PH', {
    style: 'currency',
    currency: 'PHP',
    minimumFractionDigits: 2
  }).format(Number(value) || 0)
}


const date = (value: string | null) => {
  return value
    ? new Intl.DateTimeFormat('en-PH', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      }).format(new Date(value))
    : 'Not yet paid'
}


const paidTotal = computed(() =>
  payouts.value
    .filter(payout => payout.status === 'paid')
    .reduce((sum, payout) => sum + Number(payout.amount || 0), 0)
)


const pendingTotal = computed(() =>
  payouts.value
    .filter(payout => payout.status === 'pending')
    .reduce((sum, payout) => sum + Number(payout.amount || 0), 0)
)


const filteredPayouts = computed(() => {
  return payouts.value.filter(payout => {
    const term = search.value.trim().toLowerCase()


    const matchesSearch =
      !term ||
      String(payout.id).includes(term) ||
      String(payout.contract_id).includes(term) ||
      (payout.payout_reference || '').toLowerCase().includes(term) ||
      (payout.payout_method || '').toLowerCase().includes(term)


    const matchesStatus =
      statusFilter.value === 'all' ||
      payout.status === statusFilter.value


    return matchesSearch && matchesStatus
  })
})


async function loadPayouts() {
  loading.value = true
  errorMessage.value = ''


  try {
    payouts.value = await api<Payout[]>(
      '/api/payouts/my-payouts'
    )
  } catch (error: any) {
    errorMessage.value =
      error?.data?.detail ||
      error?.message ||
      'Unable to load payout history. Please try again.'
  } finally {
    loading.value = false
  }
}


function statusClass(status: Payout['status']) {
  if (status === 'paid') {
    return 'bg-emerald-50 text-emerald-700'
  }


  if (status === 'pending') {
    return 'bg-amber-50 text-amber-700'
  }


  return 'bg-red-50 text-red-700'
}


onMounted(loadPayouts)
</script>


<template>
  <DashboardLayout
    title="Payouts"
    description="Review payouts recorded by the GigWiser administrator."
  >
    <div class="mx-auto max-w-6xl space-y-7">
     
      <GCashPayoutRequests />

      <!-- PAYOUT SUMMARY -->
      <section class="grid gap-4 sm:grid-cols-2">


        <!-- TOTAL PAID OUT -->
        <div
          class="relative isolate min-h-[145px] overflow-hidden rounded-2xl border border-[#D5E7DD] bg-gradient-to-br from-[#E8F5EF] via-[#DCEFE5] to-[#CFE7DA] p-6 shadow-sm"
        >
          <!-- Decorative background rings -->
          <div
            class="pointer-events-none absolute -right-10 -top-20 -z-10 h-64 w-64 rounded-full border border-[#8BBCA2]/30"
          ></div>


          <div
            class="pointer-events-none absolute -right-2 -top-12 -z-10 h-48 w-48 rounded-full border border-[#8BBCA2]/25"
          ></div>


          <div
            class="pointer-events-none absolute -bottom-28 right-16 -z-10 h-52 w-52 rounded-full border border-[#8BBCA2]/20"
          ></div>


          <div class="relative">
            <p class="text-sm font-medium text-[#527A68]">
              Total paid out
            </p>


            <p class="mt-3 text-3xl font-bold tracking-tight text-[#244B3B]">
              {{ currency(paidTotal) }}
            </p>


            <p class="mt-2 text-xs font-medium text-[#668B78]">
              Successfully recorded payouts
            </p>
          </div>
        </div>


        <!-- PENDING PAYOUT RECORDS -->
        <div
          class="relative isolate min-h-[145px] overflow-hidden rounded-2xl border border-[#F0DFC1] bg-gradient-to-br from-[#FFF5E5] via-[#FCEED9] to-[#F6E5C8] p-6 shadow-sm"
        >
          <!-- Decorative background rings -->
          <div
            class="pointer-events-none absolute -right-10 -top-20 -z-10 h-64 w-64 rounded-full border border-[#D5AD70]/30"
          ></div>


          <div
            class="pointer-events-none absolute -right-2 -top-12 -z-10 h-48 w-48 rounded-full border border-[#D5AD70]/25"
          ></div>


          <div
            class="pointer-events-none absolute -bottom-28 right-16 -z-10 h-52 w-52 rounded-full border border-[#D5AD70]/20"
          ></div>


          <div class="relative">
            <p class="text-sm font-medium text-[#8A5A20]">
              Pending payout records
            </p>


            <p class="mt-3 text-3xl font-bold tracking-tight text-[#754719]">
              {{ currency(pendingTotal) }}
            </p>


            <p class="mt-2 text-xs font-medium text-[#A47743]">
              Awaiting administrator processing
            </p>
          </div>
        </div>


      </section>




      <!-- PAYOUT HISTORY -->
      <section
        class="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm"
      >


        <!-- SECTION HEADER -->
        <div
          class="flex flex-col gap-4 border-b border-[#263B5A] bg-[#172B52] p-5 sm:flex-row sm:items-center sm:justify-between"
        >
          <div>
            <h2 class="font-bold text-white">
              Payout history
            </h2>


            <p class="mt-1 text-sm text-slate-300">
              {{ payouts.length }}
              payout {{ payouts.length === 1 ? 'record' : 'records' }}
            </p>
          </div>


          <button
            class="self-start rounded-lg border border-white/30 bg-white/10 px-3 py-2 text-sm font-semibold text-white transition-colors hover:bg-white/20"
            @click="loadPayouts"
          >
            Refresh
          </button>
        </div>


        <!-- SEARCH AND FILTER -->
        <div
          class="grid gap-3 border-b border-slate-100 p-5 sm:grid-cols-[1fr_190px]"
        >


          <!-- SEARCH INPUT -->
          <div class="relative">
            <svg
              class="pointer-events-none absolute left-3 top-1/2 h-[17px] w-[17px] -translate-y-1/2 text-slate-400"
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
              v-model="search"
              type="text"
              class="w-full rounded-lg border border-slate-300 bg-white py-2 pl-10 pr-3 text-sm text-slate-700 outline-none transition-colors placeholder:text-slate-400 focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
              placeholder="Search payout, contract, reference…"
            >
          </div>


          <!-- STATUS FILTER -->
          <div class="relative">
            <select
              v-model="statusFilter"
              class="w-full appearance-none rounded-lg border border-slate-300 bg-white py-2 pl-3 pr-10 text-sm text-slate-700 outline-none transition-colors focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
            >
              <option value="all">All Statuses</option>
              <option value="paid">Paid</option>
              <option value="pending">Pending</option>
              <option value="failed">Failed</option>
            </select>


            <svg
              class="pointer-events-none absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
              xmlns="http://www.w3.org/2000/svg"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <path d="m6 9 6 6 6-6" />
            </svg>
          </div>


        </div>


        <!-- ERROR -->
        <div
          v-if="errorMessage"
          role="alert"
          class="m-5 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
        >
          {{ errorMessage }}
        </div>


        <!-- LOADING -->
        <div
          v-if="loading"
          class="p-12 text-center text-sm text-slate-500"
        >
          Loading payout history…
        </div>


        <!-- EMPTY STATE -->
        <div
          v-else-if="!filteredPayouts.length"
          class="p-12 text-center"
        >
          <h3 class="font-semibold text-slate-900">
            No payout records found
          </h3>


          <p class="mt-1 text-sm text-slate-500">
            Payouts will appear here after they are recorded by the administrator.
          </p>
        </div>


        <!-- PAYOUT TABLE -->
        <div v-else class="overflow-x-auto">
          <table class="w-full min-w-[760px] text-left text-sm">


            <thead
              class="bg-slate-50 text-xs uppercase tracking-wide text-slate-500"
            >
              <tr>
                <th class="px-5 py-3 font-semibold">Payout</th>
                <th class="px-5 py-3 font-semibold">Contract</th>
                <th class="px-5 py-3 font-semibold">Amount</th>
                <th class="px-5 py-3 font-semibold">Method</th>
                <th class="px-5 py-3 font-semibold">Reference</th>
                <th class="px-5 py-3 font-semibold">Status</th>
                <th class="px-5 py-3 font-semibold">Paid date</th>
              </tr>
            </thead>


            <tbody class="divide-y divide-slate-100">
              <tr
                v-for="payout in filteredPayouts"
                :key="payout.id"
                class="transition-colors hover:bg-slate-50/70"
              >
                <td class="px-5 py-4 font-semibold text-slate-800">
                  #{{ payout.id }}
                </td>


                <td class="px-5 py-4 text-slate-600">
                  #{{ payout.contract_id }}
                </td>


                <td class="px-5 py-4 font-semibold text-slate-900">
                  {{ currency(payout.amount) }}
                </td>


                <td class="px-5 py-4 text-slate-600">
                  {{ payout.payout_method || '—' }}
                </td>


                <td class="px-5 py-4 text-slate-600">
                  {{ payout.payout_reference || '—' }}
                </td>


                <td class="px-5 py-4">
                  <span
                    class="rounded-full px-2.5 py-1 text-xs font-semibold capitalize"
                    :class="statusClass(payout.status)"
                  >
                    {{ payout.status.replace('_', ' ') }}
                  </span>
                </td>


                <td class="px-5 py-4 text-slate-600">
                  {{ date(payout.paid_at) }}
                </td>
              </tr>
            </tbody>


          </table>
        </div>


      </section>


      <!-- INFORMATION NOTE -->
      <p class="text-xs leading-relaxed text-slate-500">
        GigWiser records payout details after administrator processing.
        Client prepayments are held through the platform workflow; this page
        does not initiate bank transfers or withdrawals.
      </p>


    </div>
  </DashboardLayout>
</template>