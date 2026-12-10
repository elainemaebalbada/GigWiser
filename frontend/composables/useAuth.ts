export function useAuth() {
  const token = useCookie<string | null>('gigwiser_token')

  const { api } = useApi()

  const currentUser = useState<any | null>(
    'gigwiser_current_user',
    () => null
  )

  const isAuthenticated = computed(() => !!token.value)

  const role = computed(
    () => currentUser.value?.role ?? null
  )

  const isClient = computed(
    () => role.value === 'client'
  )

  const isFreelancer = computed(
    () => role.value === 'freelancer'
  )

  const isAdmin = computed(
    () => role.value === 'admin'
  )

  async function fetchCurrentUser() {
    if (!token.value) {
      currentUser.value = null
      return null
    }

    try {
      const user = await api<any>('/api/auth/me')

      currentUser.value = user

      return user
    } catch (error) {
      currentUser.value = null
      throw error
    }
  }

  function setCurrentUser(user: any) {
    currentUser.value = user
  }

  function logout() {
    token.value = null
    currentUser.value = null
  }

  return {
    token,
    currentUser,
    role,
    isAuthenticated,
    isClient,
    isFreelancer,
    isAdmin,
    fetchCurrentUser,
    setCurrentUser,
    logout
  }
}