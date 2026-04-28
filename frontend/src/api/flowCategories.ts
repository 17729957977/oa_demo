import http from './http'
import type { FlowCategoryOut } from '../types'

export async function fetchFlowCategories() {
  const { data } = await http.get<FlowCategoryOut[]>('/flow-categories')
  return data
}

export async function createFlowCategory(body: { code: string; label: string; sort_order?: number }) {
  const { data } = await http.post<FlowCategoryOut>('/flow-categories', {
    sort_order: 0,
    ...body,
  })
  return data
}

export async function patchFlowCategory(id: number, body: { label?: string; sort_order?: number }) {
  const { data } = await http.patch<FlowCategoryOut>(`/flow-categories/${id}`, body)
  return data
}

export async function deleteFlowCategory(id: number) {
  await http.delete(`/flow-categories/${id}`)
}
