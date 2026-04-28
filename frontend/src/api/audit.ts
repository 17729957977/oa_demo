import http from './http'

export type UserBrief = {
  id: number
  username: string
  email: string
  name: string
  department_name: string
  employee_no: string
}

export type AuditLogRow = {
  id: number
  instance_id: number
  actor_id: number
  node_key: string | null
  action: string
  comment: string
  created_at: string
  trace_id: string
  before_status: string
  after_status: string
  operator_role: string
  ip: string
  user_agent: string
  payload_snapshot: string
  actor: UserBrief | null
}

export type ListAuditLogsParams = {
  instance_id?: number
  operator_id?: number
  applicant_id?: number
  page?: number
  page_size?: number
}

export async function listAuditLogs(params: ListAuditLogsParams = {}) {
  const { page = 1, page_size = 50, instance_id, operator_id, applicant_id } = params
  const query: Record<string, number> = { page, page_size }
  if (instance_id !== undefined) query.instance_id = instance_id
  if (operator_id !== undefined) query.operator_id = operator_id
  if (applicant_id !== undefined) query.applicant_id = applicant_id
  const { data } = await http.get<AuditLogRow[]>('/audit-logs', { params: query })
  return data
}
