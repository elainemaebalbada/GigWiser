<script setup lang="ts">
import { ref } from 'vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle
} from '@/components/ui/card'

const config = useRuntimeConfig()

const email = ref('')
const loading = ref(false)
const errorMessage = ref('')
const successMessage = ref('')
const submitted = ref(false)

async function requestPasswordReset() {
  errorMessage.value = ''
  successMessage.value = ''

  if (!email.value.trim()) {
    errorMessage.value = 'Please enter your email address.'
    return
  }

  loading.value = true

  try {
    const response = await $fetch<{ message: string }>(
      `${config.public.apiBase}/api/auth/forgot-password`,
      {
        method: 'POST',
        body: {
          email: email.value.trim()
        }
      }
    )

    successMessage.value =
      response.message ||
      'If an account exists for this email, a password reset link will be sent.'

    submitted.value = true

  } catch (error: any) {
    const detail = error?.data?.detail

    errorMessage.value = Array.isArray(detail)
      ? detail.map((item: any) => item.msg).join(' ')
      : detail || 'Unable to process your request. Please try again.'

  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="forgot-page">
    <section class="forgot-wrapper">

      <NuxtLink to="/" class="brand">
        <img
          src="/images/gigwiser-logo.png"
          alt="GigWiser Logo"
          class="brand-logo"
        />
      </NuxtLink>

      <Card class="forgot-card">
        <CardHeader class="forgot-header">
          <div class="forgot-icon">
            <span>?</span>
          </div>

          <CardTitle class="forgot-title">
            Forgot Your Password?
          </CardTitle>

          <p class="forgot-subtitle">
            Enter the email address associated with your GigWiser
            account. We'll send you instructions to reset your password.
          </p>
        </CardHeader>

        <CardContent class="forgot-content">

          <div
            v-if="submitted"
            class="message success-message"
            role="status"
          >
            {{ successMessage }}
          </div>

          <form
            v-else
            @submit.prevent="requestPasswordReset"
          >
            <div class="field">
              <Label for="email">
                Email Address
              </Label>

              <Input
                id="email"
                v-model="email"
                type="email"
                placeholder="Enter your email address"
                autocomplete="email"
                required
                class="form-input"
              />
            </div>

            <div
              v-if="errorMessage"
              class="message error-message"
              role="alert"
            >
              {{ errorMessage }}
            </div>

            <Button
              type="submit"
              class="submit-button"
              :disabled="loading"
            >
              {{ loading ? 'Sending...' : 'Send Reset Link' }}
            </Button>
          </form>

          <NuxtLink
            v-if="submitted"
            to="/login"
            class="return-button"
          >
            Return to Sign In
          </NuxtLink>

        </CardContent>
      </Card>

      <p class="back-link">
        Remembered your password?
        <NuxtLink to="/login">
          Sign In
        </NuxtLink>
      </p>

    </section>
  </main>
</template>

<style scoped>
.forgot-page {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  padding: 35px 20px;
  box-sizing: border-box;
  background:
    radial-gradient(
      ellipse at 15% 15%,
      rgba(59, 130, 246, 0.10),
      transparent 40%
    ),
    #f8fafc;
  font-family: 'Inter', sans-serif;
}

.forgot-wrapper {
  width: 100%;
  max-width: 420px;
}

.brand {
  display: flex;
  justify-content: center;
  margin-bottom: 30px;
}

.brand-logo {
  width: 155px;
  height: 50px;
  object-fit: contain;
}

.forgot-card {
  padding: 25px 20px;
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  background: #ffffff;
  box-shadow: 0 12px 35px rgba(15, 23, 42, 0.06);
}

.forgot-header {
  padding: 0;
  text-align: center;
}

.forgot-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 55px;
  height: 55px;
  margin: 0 auto 18px;
  border-radius: 50%;
  background: #eff6ff;
  color: #2563eb;
  font-size: 27px;
  font-weight: 700;
}

.forgot-title {
  color: #172033;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 24px;
  font-weight: 800;
}

.forgot-subtitle {
  margin-top: 9px;
  color: #68758a;
  font-size: 12px;
  line-height: 1.7;
}

.forgot-content {
  padding: 25px 0 0;
}

.field {
  margin-bottom: 18px;
}

.field label {
  display: block;
  margin-bottom: 7px;
  color: #273449;
  font-size: 11px;
  font-weight: 700;
}

.form-input {
  width: 100%;
  height: 43px;
  box-sizing: border-box;
  padding: 0 13px;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  background: #ffffff;
  color: #243047;
  font-family: 'Inter', sans-serif;
  font-size: 11px;
}

.form-input:focus {
  border-color: #2563eb;
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
}

.message {
  margin: 12px 0;
  padding: 11px 12px;
  border-radius: 7px;
  font-size: 11px;
  line-height: 1.6;
}

.error-message {
  background: #fff1f1;
  color: #b42323;
}

.success-message {
  background: #ecfdf3;
  color: #167344;
}

.submit-button {
  width: 100%;
  height: 45px;
  margin-top: 8px;
  border-radius: 8px;
  background: #2563eb;
  color: #ffffff;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  font-weight: 700;
}

.submit-button:hover:not(:disabled) {
  background: #1d4ed8;
}

.submit-button:disabled {
  cursor: not-allowed;
  opacity: 0.65;
}

.return-button {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 43px;
  margin-top: 15px;
  border-radius: 8px;
  background: #2563eb;
  color: #ffffff;
  font-size: 12px;
  font-weight: 700;
  text-decoration: none;
}

.back-link {
  margin-top: 22px;
  color: #68758a;
  text-align: center;
  font-size: 11px;
}

.back-link a {
  color: #2563eb;
  font-weight: 700;
  text-decoration: none;
}

.back-link a:hover {
  text-decoration: underline;
}

@media (max-width: 480px) {
  .forgot-card {
    padding: 22px 17px;
  }

  .forgot-title {
    font-size: 22px;
  }
}
</style>