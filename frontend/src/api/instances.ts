import http from './http'
import type { InstanceOut } from '../types'

export type InstanceListView = 'todo' | 'done' | 'created' | 'cc'

export type RejectTarget = 'end' | 'applicant' | 'previous' | 'node'

function newIdempotencyKey(): string {
  if (typeof crypto !== 'undefined' && crypto.randomUUID) {
    return crypto.randomUUID()
  }
  return `${Date.now()}-${Math.random().toString(36).slice(2, 12)}`
}

export type ListInstancesParams = {
  view: InstanceListView
  page?: number
  page_size?: number
  sort?: string
}

export async function listInstances(params: ListInstancesParams) {
  const { view, page = 1, page_size = 200, sort = 'updated_at_desc' } = params
  const { data } = await http.get<InstanceOut[]>('/instances', {
    params: { view, page, page_size, sort },
  })
  return data
}

export async function fetchInstance(id: number) {
  const { data } = await http.get<InstanceOut>(`/instances/${id}`)
  return data
}

export async function patchInstance(id: number, payload: { title?: string; form_data?: Record<string, unknown> }) {
  const { data } = await http.patch<InstanceOut>(`/instances/${id}`, payload)
  return data
}

export async function createInstance(payload: {
  template_id: number
  title: string
  form_data: Record<string, unknown>
  submit: boolean
}) {
  const { data } = await http.post<InstanceOut>('/instances', payload)
  return data
}

export async function submitDraft(instanceId: number) {
  const { data } = await http.post<InstanceOut>(`/instances/${instanceId}/submit`)
  return data
}

export async function withdrawInstance(instanceId: number) {
  const { data } = await http.post<InstanceOut>(
    `/instances/${instanceId}/withdraw`,
    {},
    { headers: { 'Idempotency-Key': newIdempotencyKey() } },
  )
  return data
}

export async function markCcRead(instanceId: number) {
  const { data } = await http.post<InstanceOut>(`/instances/${instanceId}/cc-read`)
  return data
}

export async function approveTask(taskId: number, comment?: string) {
  const { data } = await http.post<InstanceOut>(
    `/instances/tasks/${taskId}/approve`,
    { comment: comment ?? '' },
    { headers: { 'Idempotency-Key': newIdempotencyKey() } },
  )
  return data
}

export async function rejectTask(taskId: number, payload: { comment?: string; target?: RejectTarget; node_key?: string }) {
  const { data } = await http.post<InstanceOut>(
    `/instances/tasks/${taskId}/reject`,
    {
      comment: payload.comment ?? '',
      target: payload.target,
      node_key: payload.node_key,
    },
    { headers: { 'Idempotency-Key': newIdempotencyKey() } },
  )
  return data
}

export async function transferTask(taskId: number, toUserId: number, comment?: string) {
  const { data } = await http.post<InstanceOut>(
    `/instances/tasks/${taskId}/transfer`,
    {
      to_user_id: toUserId,
      comment: comment ?? '',
    },
    { headers: { 'Idempotency-Key': newIdempotencyKey() } },
  )
  return data
}

export async function addSignTask(taskId: number, toUserId: number, position: 'before' | 'after', comment?: string) {
  const { data } = await http.post<InstanceOut>(
    `/instances/tasks/${taskId}/add-sign`,
    {
      to_user_id: toUserId,
      position,
      comment: comment ?? '',
    },
    { headers: { 'Idempotency-Key': newIdempotencyKey() } },
  )
  return data
}
