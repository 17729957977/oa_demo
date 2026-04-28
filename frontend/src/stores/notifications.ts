import { defineStore } from 'pinia'
import { ref } from 'vue'
import * as notificationsApi from '../api/notifications'

export const useNotificationsStore = defineStore('notifications', () => {
  const unreadCount = ref(0)

  async function fetchUnreadCount() {
    unreadCount.value = await notificationsApi.fetchUnreadCount()
  }

  return { unreadCount, fetchUnreadCount }
})
