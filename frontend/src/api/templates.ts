import http from './http'
import type { FormField, TemplateOut } from '../types'

export async function fetchTemplates(options?: { all?: boolean }) {
  const { data } = await http.get<TemplateOut[]>('/templates', {
    params: options?.all ? { all_templates: true } : undefined,
  })
  return data
}

export async function fetchTemplate(id: number) {
  const { data } = await http.get<TemplateOut>(`/templates/${id}`)
  return data
}

export type TemplateCreateBody = {
  name: string
  description?: string
  form_schema?: FormField[]
  flow_json?: Record<string, unknown>
  category_code?: string | null
  visible_departments?: string[]
  is_published?: boolean
}

export async function createTemplate(body: TemplateCreateBody) {
  const { data } = await http.post<TemplateOut>('/templates', body)
  return data
}

export type TemplatePatchBody = {
  name?: string
  description?: string
  form_schema?: FormField[]
  flow_json?: Record<string, unknown>
  category_code?: string | null
  visible_departments?: string[]
  is_published?: boolean
}

export async function patchTemplate(id: number, body: TemplatePatchBody) {
  const { data } = await http.patch<TemplateOut>(`/templates/${id}`, body)
  return data
}

/** 仅将库中已保存的 flow 标为发布（不提交新 JSON） */
export async function publishTemplate(id: number) {
  const { data } = await http.post<TemplateOut>(`/templates/${id}/publish`)
  return data
}

export async function deleteTemplate(id: number) {
  await http.delete(`/templates/${id}`)
}
