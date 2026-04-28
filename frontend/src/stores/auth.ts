import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import * as authApi from '../api/auth'
import type { UserBrief } from '../types'

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string | null>(localStorage.getItem('oa_token'))
  const user = ref<UserBrief | null>(null)

  const isAuthenticated = computed(() => !!token.value)

  function setToken(t: string | null) {
    token.value = t
    if (t) localStorage.setItem('oa_token', t)
    else localStorage.removeItem('oa_token')
  }

  async function login(username: string, password: string) {
    const res = await authApi.login(username, password)
    setToken(res.access_token)
    await loadMe()
  }

  async function loadMe() {
    if (!token.value) {
      user.value = null
      return
    }
    user.value = await authApi.fetchMe()
  }

  function logout() {
    setToken(null)
    user.value = null
  }

  return { token, user, isAuthenticated, login, loadMe, logout, setToken }
})
