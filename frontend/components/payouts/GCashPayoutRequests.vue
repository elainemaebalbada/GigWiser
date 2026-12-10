<script setup lang="ts">
interface GCashDetails {
  account_name: string
  mobile_number: string
}

interface PayoutRequest {
  id: number
  gig_title: string
  amount: number | string
  confirmed: GCashDetails | null
}

const { api } = useApi()
const requests = ref<PayoutRequest[]>([])
const previous = ref<GCashDetails | null>(null)
const loading = ref(true)
const loadError = ref('')
const forms = ref<Record<number, {
  reuse: boolean
  accountName: string
  mobileNumber: string
  saving: boolean
  error: string
}>>({})

const currency = new Intl.NumberFormat('en-PH', {
  style: 'currency',
  currency: 'PHP'
})

async function loadRequests() {
  loading.value = true
  loadError.value = ''
  try {
    const result = await api<{ requests: PayoutRequest[], previous: GCashDetails | null }>(
      '/api/payouts/requests'
    )
    previous.value = result.previous
    for (const request of result.requests) {
      forms.value[request.id] ??= {
        reuse: false,
        accountName: '',
        mobileNumber: '',
        saving: false,
        error: ''
      }
    }
    requests.value = result.requests
  } catch {
    loadError.value = 'Could not load your payout requests.'
  } finally {
    loading.value = false
  }
}

async function confirm(request: PayoutRequest) {
  const form = forms.value[request.id]
  if (!form || form.saving) return

  const details = form.reuse
    ? previous.value
    : {
        account_name: form.accountName.trim(),
        mobile_number: form.mobileNumber.trim()
      }
  if (!details) return

  form.saving = true
  form.error = ''
  try {
    request.confirmed = await api<GCashDetails>(`/api/payouts/${request.id}/gcash`, {
      method: 'PUT',
      body: details
    })
  } catch (error) {
    const detail = (error as { data?: { detail?: unknown } })?.data?.detail
    form.error = typeof detail === 'string'
      ? detail
      : 'Could not confirm your details. Check the account name and mobile number and try again.'
  } finally {
    form.saving = false
  }
}

onMounted(loadRequests)
</script>

<template>
  <section class="space-y-4 rounded-2xl border border-slate-200 bg-white p-6">
    <div class="flex items-center justify-between gap-4">
      <h2 class="text-lg font-semibold text-slate-900">GCash payout details</h2>
      <button
        type="button"
        class="text-sm font-semibold text-emerald-800"
        :disabled="loading"
        @click="loadRequests"
      >
        Refresh
      </button>
    </div>
    <p v-if="loading" role="status" class="text-sm text-slate-600">Loading payout requests…</p>
    <p v-else-if="loadError" role="alert" class="text-sm text-red-700">{{ loadError }}</p>
    <p v-else-if="!requests.length" class="text-sm text-slate-600">No contracts are ready for payout.</p>
    <article v-for="request in requests" :key="request.id" class="space-y-3 rounded-xl border border-slate-200 p-4">
      <h3 class="font-semibold text-slate-900">{{ request.gig_title }} · Contract #{{ request.id }}</h3>
      <p class="text-sm text-slate-700">{{ currency.format(Number(request.amount)) }}</p>

      <div v-if="request.confirmed" role="status" class="text-sm text-emerald-800">
        Confirmed for this payout: {{ request.confirmed.account_name }} · {{ request.confirmed.mobile_number }}
      </div>

      <form v-else-if="forms[request.id]" class="space-y-3" @submit.prevent="confirm(request)">
        <fieldset :disabled="forms[request.id].saving" class="space-y-3">
          <legend class="text-sm font-medium text-slate-700">Choose the GCash account for this payout.</legend>
          <label v-if="previous" class="flex items-center gap-2 text-sm text-slate-700">
            <input v-model="forms[request.id].reuse" type="checkbox">
            Use previous details ({{ previous.account_name }} · {{ previous.mobile_number }})
          </label>

          <div v-if="!forms[request.id].reuse" class="grid gap-3 sm:grid-cols-2">
            <label class="grid gap-1 text-sm font-medium text-slate-700">
              GCash account name
              <input
                v-model.trim="forms[request.id].accountName"
                class="rounded-lg border border-slate-300 px-3 py-2"
                required
                minlength="2"
                maxlength="150"
              >
            </label>
            <label class="grid gap-1 text-sm font-medium text-slate-700">
              GCash mobile number
              <input
                v-model.trim="forms[request.id].mobileNumber"
                class="rounded-lg border border-slate-300 px-3 py-2"
                type="tel"
                inputmode="numeric"
                placeholder="09XXXXXXXXX"
                pattern="09[0-9]{9}"
                maxlength="11"
                required
              >
            </label>
          </div>
        </fieldset>
        <p class="text-sm text-slate-600">Check the name and number before confirming. The admin will use these details for this payout.</p>
        <p v-if="forms[request.id].error" role="alert" class="text-sm text-red-700">{{ forms[request.id].error }}</p>
        <button
          type="submit"
          class="rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"
          :disabled="forms[request.id].saving"
        >
          {{ forms[request.id].saving ? 'Confirming…' : 'Confirm GCash details' }}
        </button>
      </form>
    </article>
  </section>
</template>