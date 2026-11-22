<script setup lang="ts">
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Card,
  CardContent,
  CardFooter,
  CardHeader,
  CardTitle
} from '@/components/ui/card'

import { reactive, ref } from 'vue'

const config = useRuntimeConfig()
const token = useCookie<string | null>('gigwiser_token')

const form = reactive({
  email: '',
  password: '',
})

const loading = ref(false)
const errorMessage = ref('')
const successMessage = ref('')
const currentUser = ref<any>(null)
const isLoggedIn = ref(false)
const showPassword = ref(false)

async function login() {
  errorMessage.value = ''
  successMessage.value = ''

  if (!form.email.trim()) {
    errorMessage.value = 'Please enter your email address.'
    return
  }

  if (!form.password) {
    errorMessage.value = 'Please enter your password.'
    return
  }

  loading.value = true

  try {
    const response = await $fetch<any>(
      `${config.public.apiBase}/api/auth/login`,
      {
        method: 'POST',
        body: {
          email: form.email.trim(),
          password: form.password,
        },
      },
    )

    token.value = response.access_token

    const user = await $fetch<any>(
      `${config.public.apiBase}/api/auth/me`,
      {
        headers: {
          Authorization: `Bearer ${token.value}`,
        },
      },
    )

    currentUser.value = user
    isLoggedIn.value = true
    successMessage.value = 'You have successfully logged in.'

  } catch (error: any) {
    token.value = null
    currentUser.value = null
    isLoggedIn.value = false

    const detail = error?.data?.detail

    errorMessage.value = Array.isArray(detail)
      ? detail.map((item: any) => item.msg).join(' ')
      : detail || 'Invalid email or password. Please try again.'

  } finally {
    loading.value = false
  }
}

function logout() {
  token.value = null
  currentUser.value = null
  isLoggedIn.value = false

  form.email = ''
  form.password = ''

  showPassword.value = false
  errorMessage.value = ''
  successMessage.value = ''
}
</script>

<template>
  <main class="auth-page">

    <!-- LEFT COVER PANEL -->
    <section class="cover-panel">
      <div class="cover-glow glow-one"></div>
      <div class="cover-glow glow-two"></div>

      <div class="cover-content">
        <p class="eyebrow">YOUR SKILLS HAVE A PLACE HERE</p>

        <h1>
          Start small.<br />
          Build skills.<br />
          <span>Make an impact.</span>
        </h1>

        <p class="cover-description">
          Join a student-powered marketplace where talent meets
          meaningful opportunities.
        </p>
      </div>

      <div class="cover-decoration">
        <div class="decoration-circle circle-one"></div>
        <div class="decoration-circle circle-two"></div>
        <div class="decoration-circle circle-three"></div>
      </div>

      <p class="cover-footer">
        Discover opportunities. Share your skills. Grow with GigWiser.
      </p>
    </section>

    <!-- RIGHT LOGIN PANEL -->
    <section class="form-panel">

      <!-- CENTERED LOGO -->
      <div class="form-top">
        <NuxtLink to="/" class="brand">
          <img
            src="/images/gigwiser-logo.png"
            alt="GigWiser Logo"
            class="brand-logo"
          />
        </NuxtLink>
      </div>

      <div class="form-container">

        <Card class="form-card">

          <!-- FORM HEADER -->
          <CardHeader class="form-header">
            <CardTitle class="form-title">
              {{ isLoggedIn ? 'Welcome!' : 'Welcome back' }}
            </CardTitle>

            <p class="form-subtitle">
              {{
                isLoggedIn
                  ? 'You are now signed in to your GigWiser account.'
                  : 'Sign in to continue to your account.'
              }}
            </p>
          </CardHeader>

          <CardContent class="form-content">

            <!-- LOGGED-IN VIEW -->
            <div v-if="isLoggedIn" class="logged-in-content">

              <div class="success-icon">
                <span>✓</span>
              </div>

              <div class="account-details">
                <p class="account-label">SIGNED IN AS</p>

                <p class="account-name">
                  {{ currentUser?.full_name || currentUser?.name || 'User' }}
                </p>

                <p class="account-email">
                  {{ currentUser?.email }}
                </p>
              </div>

              <div class="message success-message">
                {{ successMessage }}
              </div>

              <Button
                type="button"
                class="submit-button"
                @click="logout"
              >
                Log Out
              </Button>

            </div>

            <!-- LOGIN FORM -->
            <form v-else @submit.prevent="login">

              <div class="form-divider">
                <span>ACCOUNT LOGIN</span>
              </div>

              <!-- EMAIL -->
              <div class="field">
                <Label for="email">Email Address</Label>

                <Input
                  id="email"
                  v-model="form.email"
                  type="email"
                  placeholder="Enter your email address"
                  autocomplete="email"
                  required
                  class="form-input"
                />
              </div>

              <!-- PASSWORD -->
              <div class="field">
                <Label for="password">Password</Label>

                <div class="password-wrapper">
                  <Input
                    id="password"
                    v-model="form.password"
                    :type="showPassword ? 'text' : 'password'"
                    placeholder="Enter your password"
                    autocomplete="current-password"
                    required
                    class="form-input password-input"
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

              <!-- ERROR MESSAGE -->
              <div
                v-if="errorMessage"
                class="message error-message"
                role="alert"
              >
                {{ errorMessage }}
              </div>

              <!-- SUCCESS MESSAGE -->
              <div
                v-if="successMessage"
                class="message success-message"
                role="status"
              >
                {{ successMessage }}
              </div>

              <!-- SUBMIT BUTTON -->
              <Button
                type="submit"
                class="submit-button"
                :disabled="loading"
              >
                {{ loading ? 'Signing in...' : 'Sign In' }}
              </Button>

            </form>
          </CardContent>

          <!-- FOOTER -->
          <CardFooter v-if="!isLoggedIn" class="form-footer-section">
            <p class="form-footer">
              Don't have an account?
              <NuxtLink to="/register">Create an account</NuxtLink>
            </p>

            <p class="legal-text">
              By continuing, you agree to GigWiser's Terms of Service and
              Privacy Policy.
            </p>
          </CardFooter>

        </Card>
      </div>
    </section>
  </main>
</template>

<style scoped>
:global(html) {
  width: 100%;
  min-height: 100%;
  overflow-x: hidden;
}

:global(body) {
  width: 100%;
  min-height: 100%;
  margin: 0;
  padding: 0 !important;
}

/* MAIN LAYOUT */

.auth-page {
  display: flex;
  width: 100%;
  min-height: 100vh;
  background: #ffffff;
  font-family: 'Inter', sans-serif;
}

/* LEFT COVER PANEL */

.cover-panel {
  position: fixed;
  inset: 0 auto 0 0;
  z-index: 10;
  display: flex;
  flex-direction: column;
  justify-content: center;
  width: 45%;
  height: 100vh;
  min-height: 600px;
  padding: 70px 5%;
  box-sizing: border-box;
  overflow: hidden;

  background:
    radial-gradient(
      ellipse at 15% 15%,
      rgba(59, 130, 246, 0.25),
      transparent 42%
    ),
    radial-gradient(
      ellipse at 85% 85%,
      rgba(37, 99, 235, 0.22),
      transparent 45%
    ),
    linear-gradient(
      135deg,
      #101d3b 0%,
      #172b52 50%,
      #1e3a6d 100%
    );

  color: #ffffff;
}

/* BACKGROUND GLOWS */

.cover-glow {
  position: absolute;
  border-radius: 50%;
  filter: blur(70px);
  pointer-events: none;
}

.glow-one {
  top: 8%;
  right: -100px;
  width: 280px;
  height: 280px;
  background: rgba(59, 130, 246, 0.20);
}

.glow-two {
  bottom: 5%;
  left: -100px;
  width: 300px;
  height: 300px;
  background: rgba(37, 99, 235, 0.20);
}

/* COVER TEXT */

.cover-content {
  position: relative;
  z-index: 2;
  max-width: 540px;
  margin: auto 0;
}

.eyebrow {
  margin-bottom: 24px;
  color: #93c5fd;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 2px;
}

.cover-content h1 {
  margin: 0;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: clamp(38px, 4.1vw, 58px);
  line-height: 1.14;
  letter-spacing: -2.5px;
  font-weight: 800;
}

.cover-content h1 span {
  background: linear-gradient(90deg, #93c5fd, #bfdbfe);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.cover-description {
  max-width: 410px;
  margin-top: 26px;
  color: #d4def0;
  font-size: 14px;
  line-height: 1.8;
}

/* DECORATIVE CIRCLES */

.cover-decoration {
  position: absolute;
  top: 50%;
  left: 78%;
  width: 650px;
  height: 650px;
  transform: translateY(-50%);
  pointer-events: none;
}

.decoration-circle {
  position: absolute;
  border: 1px solid rgba(191, 219, 254, 0.13);
  border-radius: 50%;
}

.circle-one {
  inset: 0;
}

.circle-two {
  inset: 75px;
}

.circle-three {
  inset: 150px;
}

.cover-footer {
  position: relative;
  z-index: 2;
  margin: 0;
  color: #b7c6df;
  font-size: 11px;
  line-height: 1.7;
}

/* RIGHT FORM PANEL */

.form-panel {
  display: flex;
  flex-direction: column;
  width: 55%;
  min-height: 100vh;
  margin-left: 45%;
  padding: 28px 7% 40px;
  box-sizing: border-box;
  background: #ffffff;
}

/* LOGO */

.form-top {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  margin-bottom: 30px;
}

.brand {
  display: flex;
  align-items: center;
  justify-content: center;
  width: fit-content;
  text-decoration: none;
}

.brand-logo {
  display: block;
  width: 150px;
  height: 48px;
  object-fit: contain;
}

/* FORM CONTAINER */

.form-container {
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  width: 100%;
}

.form-card {
  width: 100%;
  max-width: 470px;
  padding: 0;
  border: none;
  border-radius: 0;
  background: transparent;
  box-shadow: none;
}

/* HEADER */

.form-header {
  padding: 0;
  text-align: center;
}

.form-title {
  color: #172033;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 27px;
  font-weight: 800;
  letter-spacing: -0.8px;
  text-align: center;
}

.form-subtitle {
  margin-top: 8px;
  color: #68758a;
  font-size: 12px;
  line-height: 1.6;
  text-align: center;
}

.form-content {
  padding: 0;
}

/* DIVIDER */

.form-divider {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 25px 0 22px;
  color: #68758a;
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.7px;
  text-align: center;
}

.form-divider::before,
.form-divider::after {
  content: '';
  flex: 1;
  height: 1px;
  background: #dce2eb;
}

/* INPUT FIELDS */

.field {
  margin-bottom: 17px;
}

.field label {
  display: block;
  margin-bottom: 7px;
  color: #273449;
  font-size: 11px;
  font-weight: 700;
}

.form-input {
  box-sizing: border-box;
  width: 100%;
  height: 43px;
  padding: 0 14px;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  background: #ffffff;
  color: #243047;
  font-family: 'Inter', sans-serif;
  font-size: 11px;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.form-input::placeholder {
  color: #8793a5;
}

.form-input:hover {
  border-color: #94a3b8;
}

/* PASSWORD */

.password-wrapper {
  position: relative;
}

.password-input {
  padding-right: 65px;
}

.show-password {
  position: absolute;
  top: 50%;
  right: 7px;
  height: 30px;
  transform: translateY(-50%);
  padding: 0 8px;
  color: #2563eb;
  font-family: 'Inter', sans-serif;
  font-size: 10px;
  font-weight: 700;
}

/* MESSAGES */

.message {
  margin: 12px 0;
  padding: 10px 12px;
  border-radius: 7px;
  font-size: 11px;
  line-height: 1.5;
}

.error-message {
  background: #fff1f1;
  color: #b42323;
}

.success-message {
  background: #ecfdf3;
  color: #167344;
}

/* BUTTON */

.submit-button {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 45px;
  margin-top: 20px;
  border-radius: 8px;
  background: #2563eb;
  box-shadow: 0 5px 12px rgba(37, 99, 235, 0.18);
  color: #ffffff;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
}

.submit-button:hover:not(:disabled) {
  background: #1d4ed8;
}

.submit-button:disabled {
  cursor: not-allowed;
  opacity: 0.65;
}

/* FOOTER */

.form-footer-section {
  display: block;
  padding: 0;
}

.form-footer {
  margin: 22px 0 0;
  color: #68758a;
  text-align: center;
  font-size: 10px;
}

.form-footer a {
  color: #2563eb;
  font-weight: 700;
  text-decoration: none;
}

.form-footer a:hover {
  text-decoration: underline;
}

.legal-text {
  margin: 15px 0 0;
  color: #788397;
  text-align: center;
  font-size: 9px;
  line-height: 1.6;
}

/* LOGGED-IN VIEW */

.logged-in-content {
  width: 100%;
  text-align: center;
}

.success-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 58px;
  height: 58px;
  margin: 0 auto 22px;
  border-radius: 50%;
  background: #dcfce7;
  color: #15803d;
  font-size: 26px;
  font-weight: 600;
}

.account-details {
  margin-bottom: 22px;
}

.account-label {
  margin-bottom: 8px;
  color: #94a3b8;
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 1.5px;
}

.account-name {
  color: #172b52;
  font-size: 17px;
  font-weight: 700;
}

.account-email {
  margin-top: 5px;
  color: #64748b;
  font-size: 11px;
}

/* INPUT FOCUS */

.form-input:focus,
.form-input:focus-visible {
  outline: none;
  border-color: #2563eb !important;
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.13) !important;
}

/* TABLET */

@media (max-width: 1000px) and (min-width: 681px) {
  .cover-panel {
    width: 40%;
    padding: 55px 4%;
  }

  .form-panel {
    width: 60%;
    margin-left: 40%;
    padding-right: 5%;
    padding-left: 5%;
  }

  .cover-content h1 {
    font-size: 40px;
  }
}

/* MOBILE */

@media (max-width: 680px) {
  .auth-page {
    flex-direction: column;
  }

  .cover-panel {
    position: relative;
    inset: auto;
    width: 100%;
    height: auto;
    min-height: auto;
    padding: 45px 28px;
  }

  .cover-content {
    margin: 0;
  }

  .cover-content h1 {
    font-size: 38px;
  }

  .cover-description {
    margin-top: 17px;
  }

  .cover-footer {
    margin-top: 35px;
  }

  .cover-decoration {
    left: 65%;
  }

  .form-panel {
    width: 100%;
    min-height: auto;
    margin-left: 0;
    padding: 24px 22px 38px;
  }

  .form-top {
    margin-bottom: 30px;
  }

  .form-container {
    display: block;
  }

  .form-card {
    max-width: 490px;
    margin: 0 auto;
  }

  .form-title {
    font-size: 25px;
  }
}
</style>
