
import tailwindcss from '@tailwindcss/vite'

export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',

  devtools: {
    enabled: true
  },

  experimental: {
    appManifest: false
  },

  vite: {
    server: {
      allowedHosts: [
        'guitars-jade-montana-anti.trycloudflare.com'
      ]
    },
    plugins: [
      tailwindcss()
    ]
  },

  css: ['~/assets/css/tailwind.css'],

  app: {
    head: {
      title: 'GigWiser',
      meta: [
        {
          name: 'description',
          content: 'A Student Gig and Freelance Marketplace'
        }
      ],
      link: [
        {
          rel: 'preconnect',
          href: 'https://fonts.googleapis.com'
        },
        {
          rel: 'preconnect',
          href: 'https://fonts.gstatic.com',
          crossorigin: 'anonymous'
        },
        {
          href: 'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap',
          rel: 'stylesheet'
        }
      ],
    }
  },

  runtimeConfig: {
    public: {
      apiBase: 'https://sleeve-bannister-paramedic.ngrok-free.dev',
      googleClientId: '',
      turnstileSiteKey: ''
    }
  },

  modules: [
    'shadcn-nuxt',
  ]
})
