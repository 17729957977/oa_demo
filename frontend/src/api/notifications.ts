import http from './http'
import type { NotificationOut, UnreadCountResponse } from '../types/notifications'

export async function fetchUnreadCount() {
  const { data } = await http.get<UnreadCountResponse>('/notifications/unread-count')
  return data.count
}

export async function listNotifications() {
  const { data } = await http.get<NotificationOut[]>('/notifications')
  return data
}

export async function markNotificationRead(id: number) {
  const { data } = await http.post<NotificationOut>(`/notifications/${id}/read`)
  return data
}
