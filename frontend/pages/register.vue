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

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from '@/components/ui/select'

import {
  onMounted,
  onUnmounted,
  reactive,
  ref,
  computed
} from 'vue'

declare global {
  interface Window {
    google?: {
      accounts: {
        id: {
          initialize: (options: {
            client_id: string
            callback: (response: { credential: string }) => void
          }) => void
          renderButton: (
            parent: HTMLElement,
            options: Record<string, unknown>
          ) => void
        }
      }
    }

    turnstile?: {
      render: (
        container: HTMLElement,
        options: {
          sitekey: string
          theme: 'light'
          callback: (token: string) => void
          'expired-callback'?: () => void
          'error-callback'?: () => void
        }
      ) => string
      reset: (widgetId?: string) => void
      remove: (widgetId: string) => void
    }
  }
}

const config = useRuntimeConfig()

const form = reactive({
  full_name: '',
  username: '',
  email: '',
  password: '',
  role: ''
})

const confirmPassword = ref('')
const termsAccepted = ref(false)
const showPassword = ref(false)
const showConfirmPassword = ref(false)
const loading = ref(false)
const googleLoading = ref(false)
const successMessage = ref('')
const errorMessage = ref('')

const googleButton = ref<HTMLElement | null>(null)
const googleCredential = ref('')

// CLOUDFLARE TURNSTILE

const captchaContainer = ref<HTMLElement | null>(null)
const captchaToken = ref('')
const captchaWidgetId = ref<string | null>(null)

function initializeTurnstile() {
  if (
    !window.turnstile ||
    !captchaContainer.value ||
    captchaWidgetId.value
  ) {
    return
  }

  captchaWidgetId.value = window.turnstile.render(
    captchaContainer.value,
    {
      sitekey: config.public.turnstileSiteKey,
      theme: 'light',

      callback: (token) => {
        captchaToken.value = token
        errorMessage.value = ''
      },

      'expired-callback': () => {
        captchaToken.value = ''
        errorMessage.value =
          'CAPTCHA verification expired. Please verify again.'
      },

      'error-callback': () => {
        captchaToken.value = ''
        errorMessage.value =
          'CAPTCHA verification failed. Please try again.'
      }
    }
  )
}

function loadTurnstileScript() {
  if (window.turnstile) {
    initializeTurnstile()
    return
  }

  const existingScript = document.querySelector(
    'script[src*="challenges.cloudflare.com/turnstile"]'
  ) as HTMLScriptElement | null

  if (existingScript) {
    existingScript.addEventListener(
      'load',
      initializeTurnstile,
      { once: true }
    )
    return
  }

  const script = document.createElement('script')

  script.src =
    'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit'

  script.async = true
  script.defer = true
  script.onload = initializeTurnstile

  script.onerror = () => {
    errorMessage.value =
      'Unable to load CAPTCHA verification. Please refresh the page.'
  }

  document.head.appendChild(script)
}

function resetCaptcha() {
  captchaToken.value = ''

  if (window.turnstile && captchaWidgetId.value) {
    window.turnstile.reset(captchaWidgetId.value)
  }
}

// USERNAME AND PASSWORD VALIDATION

const usernamePattern = /^[A-Za-z][A-Za-z0-9_]{2,29}$/

const usernameValid = computed(() =>
  usernamePattern.test(form.username)
)

const passwordChecks = computed(() => ({
  length: form.password.length >= 8 && form.password.length <= 128,
  lowercase: /[a-z]/.test(form.password),
  uppercase: /[A-Z]/.test(form.password),
  number: /\d/.test(form.password),
  special: /[^A-Za-z\d]/.test(form.password)
}))

const passwordRequirements = [
  { key: 'length', label: '8–128 characters' },
  { key: 'lowercase', label: 'At least one lowercase letter' },
  { key: 'uppercase', label: 'At least one uppercase letter' },
  { key: 'number', label: 'At least one number' },
  { key: 'special', label: 'At least one special character' }
] as const

const passwordValid = computed(() =>
  Object.values(passwordChecks.value).every(Boolean)
)

const unmetPasswordRequirements = computed(() =>
  passwordRequirements.filter(
    requirement => !passwordChecks.value[requirement.key]
  )
)

const passwordsMatch = computed(() =>
  form.password === confirmPassword.value &&
  confirmPassword.value.length > 0
)

// REGULAR REGISTRATION

async function register() {
  errorMessage.value = ''
  successMessage.value = ''

  if (!usernameValid.value) {
    errorMessage.value = 'Please enter a valid username.'
    return
  }

  if (!passwordValid.value) {
    errorMessage.value = 'Please meet all password requirements.'
    return
  }

  if (!passwordsMatch.value) {
    errorMessage.value = 'Your passwords do not match.'
    return
  }

  if (!form.role) {
    errorMessage.value = 'Please choose your account type.'
    return
  }

  if (!termsAccepted.value) {
    errorMessage.value =
      'You must accept the Terms and Conditions and Privacy Policy.'
    return
  }

  if (!captchaToken.value) {
    errorMessage.value = 'Please complete the CAPTCHA verification.'
    return
  }

  loading.value = true

  try {
    await $fetch(`${config.public.apiBase}/api/auth/register`, {
      method: 'POST',
      body: {
        full_name: form.full_name,
        username: form.username,
        email: form.email,
        password: form.password,
        role: form.role,
        terms_accepted: termsAccepted.value,
        captcha_token: captchaToken.value
      }
    })

    await navigateTo('/login')

  } catch (error: any) {
    errorMessage.value =
      error.data?.detail instanceof Array
        ? error.data.detail.map((item: any) => item.msg).join(' ')
        : error.data?.detail || 'Registration failed. Please try again.'

  } finally {
    loading.value = false
    resetCaptcha()
  }
}

// GOOGLE REGISTRATION

async function registerWithGoogle() {
  errorMessage.value = ''
  successMessage.value = ''

  if (!googleCredential.value) {
    errorMessage.value = 'Please sign in with Google first.'
    return
  }

  if (!usernameValid.value) {
    errorMessage.value = 'Please enter a valid username.'
    return
  }

  if (!form.role) {
    errorMessage.value = 'Please choose your account type.'
    return
  }

  if (!termsAccepted.value) {
    errorMessage.value =
      'You must accept the Terms and Conditions and Privacy Policy.'
    return
  }

  if (!captchaToken.value) {
    errorMessage.value = 'Please complete the CAPTCHA verification.'
    return
  }

  googleLoading.value = true

  try {
    await $fetch(`${config.public.apiBase}/api/auth/google/register`, {
      method: 'POST',
      body: {
        credential: googleCredential.value,
        username: form.username,
        role: form.role,
        terms_accepted: termsAccepted.value,
        captcha_token: captchaToken.value
      }
    })

    await navigateTo('/login')

  } catch (error: any) {
    const detail = error.data?.detail

    errorMessage.value =
      Array.isArray(detail)
        ? detail.map((item: any) => item.msg).join(' ')
        : detail || 'Google registration failed. Please try again.'

  } finally {
    googleLoading.value = false
    googleCredential.value = ''
    resetCaptcha()
  }
}

// GOOGLE SIGN-IN INITIALIZATION

onMounted(() => {
  function initializeGoogle() {
    if (!window.google?.accounts?.id || !googleButton.value) {
      errorMessage.value = 'Google Sign-In could not initialize.'
      return
    }

    window.google.accounts.id.initialize({
      client_id: config.public.googleClientId,

      callback: (response) => {
        googleCredential.value = response.credential
        errorMessage.value = ''
        successMessage.value = ''
      }
    })

    const buttonWidth = Math.floor(
      googleButton.value.getBoundingClientRect().width
    )

    window.google.accounts.id.renderButton(
      googleButton.value,
      {
        theme: 'outline',
        size: 'large',
        text: 'signup_with',
        shape: 'rectangular',
        logo_alignment: 'left',
        width: buttonWidth
      }
    )
  }

  function loadGoogleScript() {
    if (window.google?.accounts?.id) {
      initializeGoogle()
      return
    }

    const script = document.createElement('script')

    script.src = 'https://accounts.google.com/gsi/client'
    script.async = true
    script.onload = initializeGoogle

    script.onerror = () => {
      errorMessage.value =
        'Unable to load Google Sign-In. Check your internet connection or browser extensions.'
    }

    document.head.appendChild(script)
  }

  requestAnimationFrame(() => {
    loadGoogleScript()
    loadTurnstileScript()
  })
})

onUnmounted(() => {
  if (window.turnstile && captchaWidgetId.value) {
    window.turnstile.remove(captchaWidgetId.value)
    captchaWidgetId.value = null
  }
})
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

    <!-- RIGHT REGISTRATION PANEL -->
    <section class="form-panel">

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

          <CardHeader class="form-header">
            <CardTitle class="form-title">
              Create your account
            </CardTitle>

            <p class="form-subtitle">
              Fill in the details below to get started with GigWiser.
            </p>
          </CardHeader>

          <CardContent class="form-content">

            <!-- GOOGLE REGISTRATION BUTTON -->
            <div
              v-if="!googleCredential"
              class="google-signin"
            >
              <div
                ref="googleButton"
                class="google-button-container"
              ></div>
            </div>

            <!-- CLOUDFLARE TURNSTILE CAPTCHA -->
            <div class="captcha-section">
              <div
                ref="captchaContainer"
                class="captcha-container"
              ></div>
            </div>

            <!-- GOOGLE REGISTRATION FORM -->
            <form
              v-if="googleCredential"
              @submit.prevent="registerWithGoogle"
            >

              <div class="form-divider">
                <span>COMPLETE YOUR GOOGLE REGISTRATION</span>
              </div>

              <p class="google-instruction">
                Complete your account details to finish Google registration.
              </p>

              <!-- USERNAME -->
              <div class="field">
                <Label for="googleUsername">Username</Label>

                <Input
                  id="googleUsername"
                  v-model="form.username"
                  type="text"
                  placeholder="e.g. alex_student"
                  minlength="3"
                  maxlength="30"
                  autocomplete="username"
                  required
                  class="form-input"
                />

                <p class="field-hint">
                  Start with a letter. Use letters, numbers, and underscores only.
                  (3–30 characters)
                </p>

                <p
                  v-if="form.username && !usernameValid"
                  class="field-error"
                >
                  Invalid username format.
                </p>
              </div>

              <!-- ACCOUNT ROLE -->
              <div class="field">
                <Label for="googleRole">I want to join as a</Label>

                <Select v-model="form.role">
                  <SelectTrigger id="googleRole" class="form-select">
                    <SelectValue>
                      {{ form.role === 'freelancer' ? 'Freelancer' : form.role === 'client' ? 'Client' : 'Choose a role' }}
                    </SelectValue>
                  </SelectTrigger>

                  <SelectContent>
                    <SelectItem value="freelancer">
                      <span>
                        <strong>Freelancer</strong><span class="text-muted-foreground"> — I offer services</span>
                      </span>
                    </SelectItem>

                    <SelectItem value="client">
                      <span>
                        <strong>Client</strong><span class="text-muted-foreground"> — I need a service</span>
                      </span>
                    </SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <!-- TERMS AND PRIVACY -->
              <div class="terms-field">
                <label for="googleTerms" class="terms-label">
                  <input
                    id="googleTerms"
                    v-model="termsAccepted"
                    type="checkbox"
                    required
                    class="terms-checkbox"
                  />

                  <span>
                    I have read and agree to GigWiser's
                    <NuxtLink to="/terms" class="terms-link">
                      Terms of Service
                    </NuxtLink>
                    and
                    <NuxtLink to="/privacy" class="terms-link">
                      Privacy Policy
                    </NuxtLink>.
                  </span>
                </label>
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

              <!-- SUBMIT -->
              <Button
                type="submit"
                class="submit-button"
                :disabled="googleLoading"
              >
                {{ googleLoading ? 'Creating account...' : 'Complete Registration' }}
              </Button>

            </form>

            <!-- REGULAR REGISTRATION FORM -->
            <form
              v-else
              @submit.prevent="register"
            >

              <div class="form-divider">
                <span>OR REGISTER WITH EMAIL</span>
              </div>

              <!-- FULL NAME -->
              <div class="field">
                <Label for="full_name">Full Name</Label>

                <Input
                  id="full_name"
                  v-model="form.full_name"
                  type="text"
                  placeholder="Enter your full name"
                  minlength="2"
                  maxlength="150"
                  autocomplete="name"
                  required
                  class="form-input"
                />
              </div>

              <!-- USERNAME -->
              <div class="field">
                <Label for="username">Username</Label>

                <Input
                  id="username"
                  v-model="form.username"
                  type="text"
                  placeholder="e.g. alex_student"
                  minlength="3"
                  maxlength="30"
                  autocomplete="username"
                  required
                  class="form-input"
                />

                <p class="field-hint">
                  Start with a letter. Use letters, numbers, and underscores only.
                  (3–30 characters)
                </p>

                <p
                  v-if="form.username && !usernameValid"
                  class="field-error"
                >
                  Invalid username format.
                </p>
              </div>

              <!-- EMAIL -->
              <div class="field">
                <Label for="email">Email Address</Label>

                <Input
                  id="email"
                  v-model="form.email"
                  type="email"
                  placeholder="you@example.com"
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
                    placeholder="Create a password"
                    minlength="8"
                    maxlength="128"
                    autocomplete="new-password"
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

                <div
                  v-if="form.password && !passwordValid"
                  class="requirements"
                >
                  <p class="requirements-heading">
                    Password requirements:
                  </p>

                  <p
                    v-for="requirement in unmetPasswordRequirements"
                    :key="requirement.key"
                  >
                    <span></span>
                    {{ requirement.label }}
                  </p>
                </div>
              </div>

              <!-- CONFIRM PASSWORD -->
              <div class="field">
                <Label for="confirmPassword">Confirm Password</Label>

                <div class="password-wrapper">
                  <Input
                    id="confirmPassword"
                    v-model="confirmPassword"
                    :type="showConfirmPassword ? 'text' : 'password'"
                    placeholder="Enter your password again"
                    autocomplete="new-password"
                    required
                    class="form-input password-input"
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

                <p
                  v-if="confirmPassword && !passwordsMatch"
                  class="field-error"
                >
                  Passwords do not match.
                </p>

                <p
                  v-else-if="passwordsMatch"
                  class="field-success"
                >
                  Passwords match.
                </p>
              </div>

              <!-- ACCOUNT ROLE -->
              <div class="field">
                <Label for="role">I want to join as a</Label>

                <Select v-model="form.role">
                  <SelectTrigger id="role" class="form-select">
                    <SelectValue>
                      {{ form.role === 'freelancer' ? 'Freelancer' : form.role === 'client' ? 'Client' : 'Choose a role' }}
                    </SelectValue>
                  </SelectTrigger>

                  <SelectContent>
                    <SelectItem value="freelancer">
                      <span>
                        <strong>Freelancer</strong><span class="text-muted-foreground"> — I offer services</span>
                      </span>
                    </SelectItem>

                    <SelectItem value="client">
                      <span>
                        <strong>Client</strong><span class="text-muted-foreground"> — I need a service</span>
                      </span>
                    </SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <!-- TERMS AND PRIVACY -->
              <div class="terms-field">
                <label for="termsAccepted" class="terms-label">
                  <input
                    id="termsAccepted"
                    v-model="termsAccepted"
                    type="checkbox"
                    required
                    class="terms-checkbox"
                  />

                  <span>
                    I have read and agree to GigWiser's
                    <NuxtLink to="/terms" class="terms-link">
                      Terms of Service
                    </NuxtLink>
                    and
                    <NuxtLink to="/privacy" class="terms-link">
                      Privacy Policy
                    </NuxtLink>.
                  </span>
                </label>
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
                {{ loading ? 'Creating account...' : 'Create Account' }}
              </Button>

            </form>

          </CardContent>

          <!-- FOOTER -->
          <CardFooter class="form-footer-section">
            <p class="form-footer">
              Already have an account?
              <NuxtLink to="/login">Log in</NuxtLink>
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

/* BLUE BACKGROUND GLOWS */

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
  max-width: 400px;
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

/* GOOGLE REGISTRATION */

.google-signin {
  width: 100%;
  margin: 22px 0;
}

.google-button-container {
  display: block;
  width: 100%;
  min-height: 40px;
}

.google-instruction {
  margin: 15px 0 20px;
  color: #68758a;
  font-size: 11px;
  line-height: 1.6;
  text-align: center;
}

/* CLOUDFLARE TURNSTILE CAPTCHA */

.captcha-section {
  display: flex;
  justify-content: center;
  width: 100%;
  margin: 18px 0;
}

.captcha-container {
  display: flex;
  justify-content: center;
  width: 100%;
  min-height: 65px;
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

.form-input,
.form-select {
  width: 100%;
  height: 43px;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  background: #ffffff;
  color: #243047;
  font-family: 'Inter', sans-serif;
  font-size: 11px;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
}

.form-input::placeholder {
  color: #8793a5;
}

.form-input:hover,
.form-select:hover {
  border-color: #94a3b8;
}

.form-input:focus-visible,
.form-select:focus-visible {
  border-color: #2563eb;
  outline: none;
  --tw-ring-color: rgba(37, 99, 235, 0.16);
  --tw-ring-offset-width: 0px;
}

/* PASSWORD FIELDS */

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

.field-hint {
  margin-top: 6px;
  color: #68758a;
  font-size: 9px;
  line-height: 1.5;
}

.field-error {
  margin-top: 6px;
  color: #c24141;
  font-size: 10px;
}

.field-success {
  margin-top: 6px;
  color: #16804a;
  font-size: 10px;
}

/* PASSWORD REQUIREMENTS */

.requirements {
  display: flex;
  flex-direction: column;
  gap: 7px;
  margin-top: 10px;
  padding: 10px 12px;
  border: 1px solid #e8bcbc;
  border-radius: 8px;
  background: #fff8f8;
}

.requirements-heading {
  margin: 0 0 2px;
  color: #7f3434;
  font-size: 10px;
  font-weight: 700;
}

.requirements p:not(.requirements-heading) {
  display: flex;
  align-items: center;
  gap: 7px;
  margin: 0;
  color: #b42323;
  font-size: 10px;
  line-height: 1.4;
}

.requirements p span {
  width: 6px;
  height: 6px;
  flex: 0 0 6px;
  border-radius: 50%;
  background: #c24141;
}

/* STATUS MESSAGES */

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

/* SUBMIT BUTTON */

.submit-button {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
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

/* INPUT FOCUS EFFECT */

.form-input:focus,
.form-select:focus {
  outline: none;
  border-color: #2563eb !important;
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.13) !important;
  transition: all 0.2s ease;
}

.form-input,
.form-select {
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

/* TERMS AND PRIVACY AGREEMENT */

.terms-field {
  margin: 5px 0 18px;
}

.terms-label {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  color: #68758a;
  font-size: 10px;
  line-height: 1.6;
  cursor: pointer;
}

.terms-checkbox {
  width: 14px;
  height: 14px;
  flex: 0 0 14px;
  margin-top: 1px;
  accent-color: #2563eb;
  cursor: pointer;
}

.terms-link {
  color: #2563eb;
  font-weight: 700;
  text-decoration: none;
}

.terms-link:hover {
  text-decoration: underline;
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
    display: flex;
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
    max-width: 400px;
    margin: 0 auto;
  }

  .form-title {
    font-size: 25px;
  }
}

@media (max-width: 380px) {
  .cover-panel {
    padding: 38px 22px;
  }

  .cover-content h1 {
    font-size: 34px;
  }

  .form-panel {
    padding-right: 18px;
    padding-left: 18px;
  }

  .requirements {
    gap: 6px;
  }
}
</style>