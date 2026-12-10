export function useApi() {
  const config = useRuntimeConfig()
  const token = useCookie<string | null>('gigwiser_token')

  const api = $fetch.create({
    baseURL: config.public.apiBase,

    onRequest({ options }) {
      const headers = new Headers(
        options.headers as HeadersInit | undefined
      )

      headers.set('ngrok-skip-browser-warning', 'true')

      if (token.value && !headers.has('Authorization')) {
        headers.set(
          'Authorization',
          `Bearer ${token.value}`
        )
      }

      options.headers = headers
    }
  })

  return {
    api
  }
}