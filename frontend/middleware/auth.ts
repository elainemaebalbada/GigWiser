export default defineNuxtRouteMiddleware(async (to) => {
  const {
    token,
    currentUser,
    fetchCurrentUser,
    logout
  } = useAuth()

  // User must be logged in.
  if (!token.value) {
    return navigateTo('/login')
  }

  // Fetch user details if they are not yet available.
  if (!currentUser.value) {
    try {
      await fetchCurrentUser()
    } catch {
      logout()
      return navigateTo('/login')
    }
  }

  const userRole = currentUser.value?.role

  // Admins should use their dedicated dashboard.
  if (userRole === 'admin' && to.path === '/dashboard') {
    return navigateTo('/admin')
  }

  // Check whether the page requires a specific role.
  const allowedRoles = to.meta.roles as
    | string[]
    | undefined

  if (
    allowedRoles?.length &&
    !allowedRoles.includes(userRole)
  ) {
    return navigateTo('/dashboard')
  }
})