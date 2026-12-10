
<script setup lang="ts">
import { onMounted, ref } from 'vue'

definePageMeta({
  middleware: ['auth'],
  roles: ['client']
})

const { api } = useApi()
const route = useRoute()

const rawPaymentId = route.query.payment_id

const paymentId = typeof rawPaymentId === 'string'
  ? Number(rawPaymentId)
  : null

const isValidPaymentId = paymentId !== null &&
  Number.isSafeInteger(paymentId) &&
  paymentId > 0

const isChecking = ref(true)
const paymentStatus = ref<'pending' | 'paid' | 'expired' | 'not_found' | null>(null)
const contractId = ref<number | null>(null)
const hasError = ref(false)

async function checkPayment() {
  if (!isValidPaymentId || paymentId === null) {
    isChecking.value = false
    return
  }

  isChecking.value = true
  hasError.value = false

  try {
    const result = await api<{
      payment_status: 'pending' | 'paid' | 'expired'
      contract_id: number | null
    }>(`/api/payments/${paymentId}/reconcile`, {
      method: 'POST'
    })

    paymentStatus.value = result.payment_status
    contractId.value = result.contract_id
  } catch {
    hasError.value = true
  } finally {
    isChecking.value = false
  }
}

onMounted(() => {
  void checkPayment()
})
</script>

<template>
  <div class="flex min-h-screen items-center justify-center bg-slate-50 px-4 py-12">
    <div class="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-8 text-center shadow-sm">

      <div class="mx-auto mb-5 flex h-16 w-16 items-center justify-center rounded-full bg-blue-50">
        <svg
          viewBox="0 0 24 24"
          class="h-8 w-8 text-blue-600"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <path d="M12 8v4l3 2" />
          <circle cx="12" cy="12" r="10" />
        </svg>
      </div>

      <template v-if="isChecking">
        <h1 class="text-2xl font-bold text-slate-800">
          Checking Your Payment
        </h1>

        <p class="mt-3 text-sm leading-6 text-slate-500">
          Please wait while GigWiser verifies your payment status.
        </p>
      </template>

      <template v-else-if="hasError">
        <h1 class="text-2xl font-bold text-slate-800">
          Unable to Check Payment
        </h1>

        <p class="mt-3 text-sm leading-6 text-slate-500">
          We couldn't retrieve your payment record. Please try again.
        </p>

        <button
          type="button"
          @click="checkPayment"
          class="mt-5 rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700"
        >
          Check Again
        </button>
      </template>

      <template v-else-if="paymentStatus === 'paid'">
        <h1 class="text-2xl font-bold text-green-700">
          Payment Confirmed
        </h1>

        <p class="mt-3 text-sm leading-6 text-slate-500">
          Your payment has been successfully verified by GigWiser.
          Your contract is now available.
        </p>
      </template>

      <template v-else-if="paymentStatus === 'pending'">
        <h1 class="text-2xl font-bold text-slate-800">
          Payment Verification in Progress
        </h1>

        <p class="mt-3 text-sm leading-6 text-slate-500">
          Your checkout has returned, but GigWiser has not yet confirmed your payment.
          Use Check Again to ask GigWiser to retrieve the latest checkout status from Xendit.
        </p>

        <button
          type="button"
          @click="checkPayment"
          class="mt-5 rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700"
        >
          Check Again
        </button>
      </template>

      <template v-else-if="paymentStatus === 'expired'">
        <h1 class="text-2xl font-bold text-slate-800">
          Payment Expired
        </h1>

        <p class="mt-3 text-sm leading-6 text-slate-500">
          This payment session has expired. Please return to your payment records
          to check your available options.
        </p>
      </template>

      <template v-else>
        <h1 class="text-2xl font-bold text-slate-800">
          Payment Record Not Found
        </h1>

        <p class="mt-3 text-sm leading-6 text-slate-500">
          We couldn't find the payment associated with this checkout.
          Please check your payment records.
        </p>
      </template>

      <div class="mt-7 flex flex-col justify-center gap-3 sm:flex-row">
        <NuxtLink
          v-if="paymentStatus === 'paid' && contractId !== null"
          :to="`/dashboard/contracts/${contractId}`"
          class="rounded-lg bg-[#172B52] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#223b6a]"
        >
          View Contract
        </NuxtLink>

        <NuxtLink
          to="/dashboard/payments"
          class="rounded-lg border border-slate-200 px-5 py-2.5 text-sm font-semibold text-slate-600 hover:bg-slate-50"
        >
          View My Payments
        </NuxtLink>
      </div>

    </div>
  </div>
</template>