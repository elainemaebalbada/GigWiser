<script setup lang="ts">
import { ref, computed } from 'vue'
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
const route = useRoute()

const resetToken = computed(() => {
  return typeof route.query.token === 'string'
    ? route.query.token
    : ''
})

const form = ref({
  newPassword: '',
  confirmPassword: ''
})

const loading = ref(false)
const showPassword = ref(false)
const showConfirmPassword = ref(false)
const errorMessage = ref('')
const successMessage = ref('')
const resetSuccessful = ref(false)

async function resetPassword() {
  errorMessage.value = ''
  successMessage.value = ''

  if (!resetToken.value) {
    errorMessage.value =
      'The password reset link is missing or invalid.'
    return
  }

  if (form.value.newPassword.length < 8) {
    errorMessage.value =
      'Your password must contain at least 8 characters.'
    return
  }

  if (form.value.newPassword.length > 128) {
    errorMessage.value =
      'Your password must not exceed 128 characters.'
    return
  }

  if (!/[a-z]/.test(form.value.newPassword)) {
    errorMessage.value =
      'Your password must contain at least one lowercase letter.'
    return
  }

  if (!/[A-Z]/.test(form.value.newPassword)) {
    errorMessage.value =
      'Your password must contain at least one uppercase letter.'
    return
  }

  if (!/\d/.test(form.value.newPassword)) {
    errorMessage.value =
      'Your password must contain at least one number.'
    return
  }

  if (!/[^A-Za-z\d]/.test(form.value.newPassword)) {
    errorMessage.value =
      'Your password must contain at least one special character.'
    return
  }

  if (
    form.value.newPassword !== form.value.confirmPassword
  ) {
    errorMessage.value = 'Your passwords do not match.'
    return
  }

  loading.value = true

  try {
    const response = await $fetch<{ message: string }>(
      `${config.public.apiBase}/api/auth/reset-password`,
      {
        method: 'POST',
        body: {
          token: resetToken.value,
          new_password: form.value.newPassword
        }
      }
    )

    successMessage.value =
      response.message || 'Your password has been reset successfully.'

    resetSuccessful.value = true

    form.value.newPassword = ''
    form.value.confirmPassword = ''

  } catch (error: any) {
    const detail = error?.data?.detail

    errorMessage.value = Array.isArray(detail)
      ? detail.map((item: any) => item.msg).join(' ')
      : detail || 'Unable to reset your password. Please try again.'

  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="reset-page">
    <section class="reset-card-wrapper">
      <NuxtLink to="/" class="brand">
        <img
          src="/images/gigwiser-logo.png"
          alt="GigWiser Logo"
          class="brand-logo"
        />
      </NuxtLink>

      <Card class="reset-card">
        <CardHeader class="reset-header">
          <div class="reset-icon">
            <span>↻</span>
          </div>

          <CardTitle class="reset-title">
            {{ resetSuccessful ? 'Password Updated' : 'Reset Your Password' }}
          </CardTitle>

          <p class="reset-subtitle">
            {{
              resetSuccessful
                ? 'Your GigWiser password has been changed successfully.'
                : 'Create a new password for your GigWiser account.'
            }}
          </p>
        </CardHeader>

        <CardContent class="reset-content">
          <div
            v-if="!resetToken && !resetSuccessful"
            class="message error-message"
            role="alert"
          >
            Your reset link is missing its token. Please request a new
            password reset link.
          </div>

          <div
            v-else-if="resetSuccessful"
            class="success-content"
          >
            <div class="message success-message" role="status">
              {{ successMessage }}
            </div>

            <Button
              class="submit-button"
              @click="navigateTo('/login')"
            >
              Return to Sign In
            </Button>
          </div>

          <form
            v-else
            @submit.prevent="resetPassword"
          >
            <div class="field">
              <Label for="new-password">
                New Password
              </Label>

              <div class="password-wrapper">
                <Input
                  id="new-password"
                  v-model="form.newPassword"
                  :type="showPassword ? 'text' : 'password'"
                  placeholder="Enter your new password"
                  autocomplete="new-password"
                  maxlength="128"
                  required
                  class="form-input"
                />

                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  class="show-password"
                  @click="showPassword = !showPassword"
                >
                  {{ showPassword ? 'Hide' : 'Show' }}
                </Button>
              </div>
            </div>

            <div class="field">
              <Label for="confirm-password">
                Confirm New Password
              </Label>

              <div class="password-wrapper">
                <Input
                  id="confirm-password"
                  v-model="form.confirmPassword"
                  :type="showConfirmPassword ? 'text' : 'password'"
                  placeholder="Confirm your new password"
                  autocomplete="new-password"
                  maxlength="128"
                  required
                  class="form-input"
                />

                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  class="show-password"
                  @click="showConfirmPassword = !showConfirmPassword"
                >
                  {{ showConfirmPassword ? 'Hide' : 'Show' }}
                </Button>
              </div>
            </div>

            <div class="password-requirements">
              <p>Your password must contain:</p>
              <ul>
                <li>At least 8 characters</li>
                <li>One lowercase letter</li>
                <li>One uppercase letter</li>
                <li>One number</li>
                <li>One special character</li>
              </ul>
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
              {{ loading ? 'Resetting Password...' : 'Reset Password' }}
            </Button>
          </form>
        </CardContent>
      </Card>

      <p class="back-link">
        Remembered your password?
        <NuxtLink to="/login">Sign In</NuxtLink>
      </p>
    </section>
  </main>
</template>

<style scoped>
.reset-page {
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

.reset-card-wrapper {
  width: 100%;
  max-width: 420px;
}

.brand {
  display: flex;
  justify-content: center;
  margin-bottom: 30px;
}

.brand-logo {
  display: block;
  width: 155px;
  height: 50px;
  object-fit: contain;
}

.reset-card {
  padding: 25px 20px;
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  background: #ffffff;
  box-shadow: 0 12px 35px rgba(15, 23, 42, 0.06);
}

.reset-header {
  padding: 0;
  text-align: center;
}

.reset-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 55px;
  height: 55px;
  margin: 0 auto 18px;
  border-radius: 50%;
  background: #eff6ff;
  color: #2563eb;
  font-size: 28px;
  font-weight: 700;
}

.reset-title {
  color: #172033;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 25px;
  font-weight: 800;
}

.reset-subtitle {
  margin-top: 9px;
  color: #68758a;
  font-size: 12px;
  line-height: 1.7;
}

.reset-content {
  padding: 25px 0 0;
}

.field {
  margin-bottom: 19px;
}

.field label {
  display: block;
  margin-bottom: 7px;
  color: #273449;
  font-size: 11px;
  font-weight: 700;
}

.password-wrapper {
  position: relative;
}

.form-input {
  width: 100%;
  height: 43px;
  box-sizing: border-box;
  padding: 0 65px 0 13px;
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

.show-password {
  position: absolute;
  top: 50%;
  right: 6px;
  height: 30px;
  transform: translateY(-50%);
  padding: 0 8px;
  color: #2563eb;
  font-size: 10px;
  font-weight: 700;
}

.password-requirements {
  margin: 5px 0 18px;
  padding: 13px 15px;
  border-radius: 8px;
  background: #f8fafc;
  color: #64748b;
  font-size: 10px;
  line-height: 1.8;
}

.password-requirements p {
  margin-bottom: 5px;
  color: #334155;
  font-weight: 700;
}

.password-requirements ul {
  padding-left: 18px;
  list-style: disc;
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
  .reset-card {
    padding: 22px 17px;
  }

  .reset-title {
    font-size: 22px;
  }
}
</style>