export interface NotificationItem {
  id: number
  user_id: number
  title: string
  message: string
  notification_type: string
  related_type: string | null
  related_id: number | null
  is_read: boolean
  created_at: string
  read_at: string | null
}

interface UnreadCountResponse {
  unread_count: number
}

export function useNotifications() {
  const { api } = useApi()
  const { token, role } = useAuth()

  const notifications = useState<NotificationItem[]>(
    'gigwiser_notifications',
    () => []
  )

  const unreadCount = useState<number>(
    'gigwiser_unread_notification_count',
    () => 0
  )

  const isLoading = useState<boolean>(
    'gigwiser_notifications_loading',
    () => false
  )

  async function refreshNotifications(
    skip = 0,
    limit = 5
  ): Promise<NotificationItem[]> {
    if (!token.value) {
      notifications.value = []
      return []
    }

    isLoading.value = true

    try {
      const result = await api<NotificationItem[]>(
        '/api/notifications/',
        {
          query: { skip, limit }
        }
      )

      // The bell stores only the five most recent notifications.
      if (skip === 0 && limit === 5) {
        notifications.value = result
      }

      return result
    } finally {
      isLoading.value = false
    }
  }

  async function refreshUnreadCount(): Promise<number> {
    if (!token.value) {
      unreadCount.value = 0
      return 0
    }

    const result = await api<UnreadCountResponse>(
      '/api/notifications/unread-count'
    )

    unreadCount.value = result.unread_count
    return result.unread_count
  }

  async function refreshAll(): Promise<void> {
    if (!token.value) {
      notifications.value = []
      unreadCount.value = 0
      return
    }

    await Promise.all([
      refreshNotifications(),
      refreshUnreadCount()
    ])
  }

  async function markAsRead(notificationId: number): Promise<void> {
    if (!token.value) return

    const existing = notifications.value.find(
      item => item.id === notificationId
    )

    if (existing?.is_read) return

    await api(`/api/notifications/${notificationId}/read`, {
      method: 'PATCH'
    })

    notifications.value = notifications.value.map(item =>
      item.id === notificationId
        ? {
            ...item,
            is_read: true,
            read_at: new Date().toISOString()
          }
        : item
    )

    unreadCount.value = Math.max(0, unreadCount.value - 1)
  }

  async function markAllAsRead(): Promise<void> {
    if (!token.value || unreadCount.value === 0) return

    await api('/api/notifications/read-all', {
      method: 'PATCH'
    })

    const readAt = new Date().toISOString()

    notifications.value = notifications.value.map(item => ({
      ...item,
      is_read: true,
      read_at: item.read_at ?? readAt
    }))

    unreadCount.value = 0
  }

  function getNotificationRoute(
    notification: NotificationItem
  ): string {
    const type = notification.notification_type
    const relatedId = notification.related_id
    const currentRole = role.value

    if (type === 'user_registered') {
      return '/admin/users'
    }

    if (type === 'contract_awaiting_payout_review') {
      return '/admin/contracts'
    }

    if (type === 'new_bid') {
      return '/dashboard/bids'
    }

    if (
      type === 'bid_rejected' ||
      type === 'bid_not_selected' ||
      type === 'contract_funded'
    ) {
      if (type === 'contract_funded' && relatedId) {
        return `/dashboard/contracts/${relatedId}`
      }

      return '/dashboard/my-bids'
    }

    if (type === 'gig_awaiting_approval' && currentRole === 'admin') {
      return '/admin/gig-approvals'
    }

    if (type === 'gig_reviewed') {
      return '/dashboard/gigs'
    }

    if (type === 'payment_confirmed') {
      return '/dashboard/payments'
    }

    if (type === 'payout_details_confirmed' && currentRole === 'admin') {
      return '/admin/payouts'
    }

    if (type === 'contract_ready_for_payout' || type === 'payout_processed') {
      return '/dashboard/earnings'
    }

    if (type === 'contract_message' && relatedId) {
      return `/dashboard/tickets/${relatedId}`
    }

    if (
      [
        'deliverable_submitted',
        'deliverable_resubmitted',
        'deliverable_approved',
        'contract_funded'
      ].includes(type) &&
      relatedId
    ) {
      return `/dashboard/contracts/${relatedId}`
    }

    if (currentRole === 'admin') {
      return '/admin'
    }

    return '/dashboard'
  }

  return {
    notifications,
    unreadCount,
    isLoading,
    refreshNotifications,
    refreshUnreadCount,
    refreshAll,
    markAsRead,
    markAllAsRead,
    getNotificationRoute
  }
}