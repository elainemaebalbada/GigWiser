<script setup lang="ts">
  import DashboardLayout from '~/components/layout/DashboardLayout.vue'


  definePageMeta({
    middleware: 'auth',
    roles: ['client', 'freelancer']
  })


  interface ContractParticipant {
    id: number
    full_name: string
    username: string | null
    profile_picture_url: string | null
  }


  interface ContractGig {
    id: number
    title: string
    category: string
    deadline: string
    status: string
  }


  interface ContractBid {
    id: number
    proposed_price: number | string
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
    agreed_amount: number | string
    status: 'funded' | 'submitted' | 'approved' | 'ready_for_payout' | 'paid_out'
    deliverable_url: string | null
    submitted_at: string | null
    approved_at: string | null
    ready_for_payout_at: string | null
    paid_out_at: string | null
    created_at: string
    updated_at: string
    gig: ContractGig | null
    bid: ContractBid | null
    client: ContractParticipant | null
    freelancer: ContractParticipant | null
  }


  const { api } = useApi()
  const { role } = useAuth()


  const contracts = ref<Contract[]>([])
  const loading = ref(true)
  const errorMessage = ref('')
  const search = ref('')
  const statusFilter = ref('all')


  const isClient = computed(() => role.value === 'client')


  const filteredContracts = computed(() => {
    const term = search.value.trim().toLowerCase()


    return contracts.value.filter(contract => {
      const otherParticipant = getOtherParticipant(contract)


      const searchableValues = [
        contract.id,
        contract.gig?.title,
        contract.gig?.category,
        contract.bid?.proposal,
        contract.client?.full_name,
        contract.client?.username,
        contract.freelancer?.full_name,
        contract.freelancer?.username,
        contract.status
      ]


      const matchesSearch =
        !term ||
        searchableValues.some(value =>
          String(value ?? '').toLowerCase().includes(term)
        )


      const matchesStatus =
        statusFilter.value === 'all' ||
        contract.status === statusFilter.value


      return matchesSearch && matchesStatus
    })
  })


  async function fetchContracts() {
    loading.value = true
    errorMessage.value = ''


    try {
      contracts.value = await api<Contract[]>('/api/contracts/my-contracts')
    } catch (error: unknown) {
      errorMessage.value = getErrorMessage(error)
    } finally {
      loading.value = false
    }
  }


  function getErrorMessage(error: unknown) {
    const apiError = error as {
      data?: { detail?: string }
      message?: string
    }


    return apiError.data?.detail ||
      apiError.message ||
      'Unable to load your Gig Tickets.'
  }


  function getOtherParticipant(contract: Contract): ContractParticipant | null {
    return isClient.value
      ? contract.freelancer
      : contract.client
  }


  function getOtherParticipantRole() {
    return isClient.value ? 'Freelancer' : 'Client'
  }


  function getParticipantInitials(name?: string | null) {
    if (!name) return 'U'


    return name
      .trim()
      .split(/\s+/)
      .slice(0, 2)
      .map(part => part.charAt(0).toUpperCase())
      .join('')
  }


  function formatCurrency(amount: number | string) {
    return `₱${new Intl.NumberFormat('en-PH', {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    }).format(Number(amount))}`
  }


  function formatDate(date: string) {
    return new Date(date).toLocaleDateString('en-PH', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    })
  }


  function formatStatus(status: string) {
    return status.replace(/_/g, ' ').replace(/\b\w/g, letter => letter.toUpperCase())
  }


  function getStatusClass(status: string) {
    switch (status) {
      case 'funded':
        return 'status-blue'
      case 'submitted':
        return 'status-amber'
      case 'approved':
      case 'ready_for_payout':
        return 'status-purple'
      case 'paid_out':
        return 'status-green'
      default:
        return 'status-neutral'
    }
  }


  onMounted(fetchContracts)
  </script>


  <template>
    <DashboardLayout
      title="Gig Tickets"
      description="Contract-specific discussions between clients and freelancers."
    >
      <div class="mx-auto max-w-6xl space-y-6">
        <section class="page-intro">
          <div>
            <p class="text-xs font-bold uppercase tracking-wider text-blue-600">
              Contract Communication
            </p>
            <h1 class="mt-2 text-2xl font-extrabold text-[#172B52]">
              Gig Ticket Threads
            </h1>
            <p class="mt-2 max-w-2xl text-sm leading-6 text-slate-500">
              Open a ticket to discuss the work, share links, and exchange files
              with the other participant in your contract.
            </p>
          </div>


          <div class="total-card">
            <span class="text-xs font-semibold">Your Contracts</span>
            <strong class="mt-1 block text-3xl font-extrabold">
              {{ contracts.length }}
            </strong>
          </div>
        </section>


        <section class="filter-card">
          <div class="grid grid-cols-1 gap-4 md:grid-cols-3">
            <div class="md:col-span-2">
              <label for="ticket-search" class="filter-label">
                Search Tickets
              </label>


              <div class="search-wrapper">
                <svg
                  class="search-icon"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  aria-hidden="true"
                >
                  <circle cx="11" cy="11" r="7" />
                  <path d="m20 20-4-4" />
                </svg>


                <input
                  id="ticket-search"
                  v-model="search"
                  type="search"
                  placeholder="Search gig title, category, or participant..."
                  class="filter-input search-input"
                />
              </div>
            </div>


            <div>
              <label for="ticket-status" class="filter-label">
                Contract Status
              </label>


              <div class="select-wrapper">
                <select
                  id="ticket-status"
                  v-model="statusFilter"
                  class="filter-input"
                >
                  <option value="all">All Statuses</option>
                  <option value="funded">Funded</option>
                  <option value="submitted">Submitted</option>
                  <option value="approved">Approved</option>
                  <option value="ready_for_payout">Ready for Payout</option>
                  <option value="paid_out">Paid Out</option>
                </select>


                <svg
                  class="select-arrow"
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
          </div>
        </section>


        <section v-if="loading" class="state-card">
          <div class="loading-spinner mx-auto"></div>
          <p class="mt-4 text-sm font-semibold text-[#172B52]">
            Loading your Gig Tickets...
          </p>
        </section>


        <section v-else-if="errorMessage" class="state-card">
          <h2 class="text-lg font-bold text-[#172B52]">
            Unable to Load Tickets
          </h2>
          <p class="mt-2 text-sm text-red-600">{{ errorMessage }}</p>
          <button
            class="primary-button mt-5"
            type="button"
            @click="fetchContracts"
          >
            Try Again
          </button>
        </section>


        <section v-else-if="filteredContracts.length" class="space-y-4">
          <article
            v-for="contract in filteredContracts"
            :key="contract.id"
            class="ticket-card"
          >
            <div class="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
              <div class="min-w-0">
                <p class="text-xs font-bold uppercase tracking-wider text-blue-600">
                  Gig Ticket
                </p>


                <h2 class="mt-2 text-lg font-bold text-[#172B52]">
                  {{ contract.gig?.title || 'Untitled Gig' }}
                </h2>


                <div class="mt-2 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                  <span v-if="contract.gig?.category" class="category-tag">
                    {{ contract.gig.category }}
                  </span>
                  <span>Created {{ formatDate(contract.created_at) }}</span>
                </div>
              </div>


              <span class="status-badge" :class="getStatusClass(contract.status)">
                {{ formatStatus(contract.status) }}
              </span>
            </div>


            <div class="ticket-details">
              <div class="participant-detail">
                <p class="detail-label">{{ getOtherParticipantRole() }}</p>


                <div class="flex min-w-0 items-center gap-3">
                  <img
                    v-if="getOtherParticipant(contract)?.profile_picture_url"
                    :src="getOtherParticipant(contract)!.profile_picture_url!"
                    :alt="getOtherParticipant(contract)?.full_name || 'Participant'"
                    class="participant-avatar"
                  />
                  <div
                    v-else
                    class="participant-avatar participant-avatar-fallback"
                  >
                    {{ getParticipantInitials(getOtherParticipant(contract)?.full_name) }}
                  </div>


                  <div class="min-w-0">
                    <p class="detail-value truncate">
                      {{ getOtherParticipant(contract)?.full_name || 'Unknown Participant' }}
                    </p>
                    <p
                      v-if="getOtherParticipant(contract)?.username"
                      class="mt-1 truncate text-xs text-slate-500"
                    >
                      @{{ getOtherParticipant(contract)?.username }}
                    </p>
                  </div>
                </div>
              </div>


              <div>
                <p class="detail-label">Agreed Amount</p>
                <p class="detail-value">
                  {{ formatCurrency(contract.agreed_amount) }}
                </p>
              </div>


              <div>
                <p class="detail-label">Bid Proposal</p>
                <p class="detail-value">
                  {{ contract.bid?.proposal || 'No proposal available' }}
                </p>
              </div>


              <div>
                <p class="detail-label">Contract Reference</p>
                <p class="detail-value">#{{ contract.id }}</p>
              </div>
            </div>


            <div class="flex flex-col justify-between gap-3 border-t border-slate-100 pt-4 sm:flex-row sm:items-center">
              <p class="text-xs text-slate-500">
                {{ contract.status === 'paid_out'
                  ? 'This contract is completed. The thread is available for viewing.'
                  : 'Open the thread to discuss this contract.' }}
              </p>


              <NuxtLink
                :to="`/dashboard/tickets/${contract.id}`"
                class="primary-button"
              >
                Open Gig Ticket
              </NuxtLink>
            </div>
          </article>
        </section>


        <section v-else class="state-card">
          <div class="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-blue-50 text-blue-600">
            <svg
              class="h-7 w-7"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="1.7"
            >
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                d="M21 11.5a8.5 8.5 0 0 1-12.5 7.5L3 21l1.5-5.5A8.5 8.5 0 1 1 21 11.5Z"
              />
              <path stroke-linecap="round" d="M8 11h8M8 15h5" />
            </svg>
          </div>


          <h2 class="mt-4 text-lg font-bold text-[#172B52]">
            {{ contracts.length ? 'No Matching Tickets' : 'No Gig Tickets Yet' }}
          </h2>
          <p class="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-500">
            {{ contracts.length
              ? 'Try changing your search or status filter.'
              : 'A Gig Ticket Thread becomes available after a successful payment creates a funded contract.' }}
          </p>


          <button
            v-if="contracts.length"
            type="button"
            class="clear-button mt-4"
            @click="search = ''; statusFilter = 'all'"
          >
            Clear Filters
          </button>
        </section>
      </div>
    </DashboardLayout>
  </template>


  <style scoped>
  .page-intro {
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 20px;
    border: 1px solid #bfdbfe;
    border-radius: 14px;
    background: linear-gradient(110deg, #ffffff 0%, #eff5ff 65%, #e5efff 100%);
    padding: 22px 24px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.035);
  }


  .total-card {
    min-width: 130px;
    border: 1px solid #d4e3da;
    border-radius: 12px;
    background: #e8f1ec;
    padding: 16px 20px;
    color: #315b4a;
  }


  .filter-card,
  .state-card,
  .ticket-card {
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    background: #fff;
    padding: 22px;
  }


  .filter-label,
  .detail-label {
    display: block;
    margin-bottom: 7px;
    color: #64748b;
    font-size: 11px;
    font-weight: 600;
  }


  .filter-input {
    box-sizing: border-box;
    display: block;
    width: 100%;
    min-width: 0;
    height: 44px;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    background: #ffffff;
    padding: 0 12px;
    color: #172b52;
    font-family: 'Inter', sans-serif;
    font-size: 13px;
    outline: none;
    transition: border-color 0.2s, box-shadow 0.2s;
  }


  .filter-input:focus {
    border-color: #3b82f6;
    box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
  }


  .search-wrapper {
    position: relative;
    width: 100%;
    min-width: 0;
  }


  .search-input {
    padding-left: 40px;
  }


  .search-icon {
    position: absolute;
    top: 50%;
    left: 13px;
    width: 17px;
    height: 17px;
    color: #64748b;
    transform: translateY(-50%);
    pointer-events: none;
  }


  .select-wrapper {
    position: relative;
    width: 100%;
    min-width: 0;
  }


  select.filter-input {
    appearance: none;
    cursor: pointer;
    padding-right: 42px;
  }


  .select-arrow {
    position: absolute;
    top: 50%;
    right: 16px;
    width: 17px;
    height: 17px;
    color: #64748b;
    transform: translateY(-50%);
    pointer-events: none;
  }


  .ticket-card {
    transition: border-color 0.2s, box-shadow 0.2s;
  }


  .ticket-card:hover {
    border-color: #93c5fd;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
  }


  .ticket-details {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 18px;
    margin: 22px 0;
    border-radius: 10px;
    background: #f8fafc;
    padding: 17px;
  }


  .detail-value {
    color: #172b52;
    font-size: 13px;
    font-weight: 700;
    overflow-wrap: anywhere;
  }


  .category-tag {
    display: inline-flex;
    align-items: center;
    border-radius: 20px;
    background: #eff6ff;
    padding: 4px 9px;
    color: #2563eb;
    font-size: 10px;
    font-weight: 700;
  }


  .participant-avatar {
    width: 38px;
    height: 38px;
    flex-shrink: 0;
    border-radius: 50%;
    object-fit: cover;
  }


  .participant-avatar-fallback {
    display: flex;
    align-items: center;
    justify-content: center;
    background: #dbeafe;
    color: #1d4ed8;
    font-size: 12px;
    font-weight: 800;
  }


  .status-badge {
    display: inline-flex;
    width: fit-content;
    border: 1px solid;
    border-radius: 8px;
    padding: 6px 10px;
    font-size: 11px;
    font-weight: 700;
  }


  .status-blue {
    border-color: #bfdbfe;
    background: #eff6ff;
    color: #2563eb;
  }


  .status-amber {
    border-color: #fde68a;
    background: #fffbeb;
    color: #a16207;
  }


  .status-purple {
    border-color: #ddd6fe;
    background: #f5f3ff;
    color: #6d28d9;
  }


  .status-green {
    border-color: #bbf7d0;
    background: #f0fdf4;
    color: #15803d;
  }


  .status-neutral {
    border-color: #e2e8f0;
    background: #f8fafc;
    color: #475569;
  }


  .primary-button {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    border-radius: 8px;
    background: #2563eb;
    padding: 10px 15px;
    color: white;
    font-size: 12px;
    font-weight: 600;
  }


  .primary-button:hover {
    background: #1d4ed8;
  }


  .clear-button {
    color: #2563eb;
    font-size: 12px;
    font-weight: 600;
  }


  .clear-button:hover {
    color: #1d4ed8;
  }


  .state-card {
    padding: 55px 20px;
    text-align: center;
  }


  .loading-spinner {
    width: 32px;
    height: 32px;
    border: 3px solid #dbeafe;
    border-top-color: #2563eb;
    border-radius: 50%;
    animation: spin 0.8s linear infinite;
  }


  @keyframes spin {
    to {
      transform: rotate(360deg);
    }
  }


  @media (min-width: 640px) {
    .page-intro {
      flex-direction: row;
      align-items: center;
    }
  }


  @media (max-width: 640px) {
    .ticket-details {
      grid-template-columns: 1fr;
    }
  }
</style>