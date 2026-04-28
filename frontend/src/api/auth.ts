import http from './http'
import type { UserBrief } from '../types'

export async function login(username: string, password: string) {
  const { data } = await http.post<{ access_token: string; token_type: string }>('/auth/login', {
    username,
    password,
  })
  return data
}

export async function fetchMe() {
  const { data } = await http.get<UserBrief>('/auth/me')
  return data
}
