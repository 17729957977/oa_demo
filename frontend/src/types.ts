export interface UserBrief {
  id: number
  username: string
  email: string
  name: string
  department_name: string
  employee_no: string
  is_admin?: boolean
}

export interface FormField {
  key: string
  label: string
  type: string
  required?: boolean
  options?: string[]
  /** 下拉选项来源：部门名列表 / 通讯录人员（值为用户 id 字符串） */
  optionsSource?: 'department' | 'personnel'
}

export interface TemplateOut {
  id: number
  name: string
  description: string
  form_schema: FormField[]
  flow_json: Record<string, unknown>
  category_code?: string | null
  category_label?: string | null
  visible_departments?: string[]
  is_published: boolean
  created_at: string
}

export interface FlowCategoryOut {
  id: number
  code: string
  label: string
  sort_order: number
}

export interface TaskOut {
  id: number
  assignee_id: number
  node_key: string
  task_kind?: string
  status: string
  result: string | null
  created_at: string
  finished_at: string | null
  assignee?: UserBrief | null
}

export interface LogOut {
  id: number
  actor_id: number
  node_key?: string | null
  action: string
  comment: string
  created_at: string
  actor?: UserBrief | null
}

export interface CcOut {
  id: number
  user_id: number
  node_key: string
  created_at: string
  user?: UserBrief | null
}

export interface InstanceOut {
  id: number
  template_id: number
  template_name?: string
  /** 审批编号，每条申请唯一 */
  instance_sn?: string
  applicant_id: number
  title: string
  form_data: Record<string, unknown>
  status: string
  current_node_key?: string | null
  created_at: string
  updated_at: string
  applicant?: UserBrief | null
  tasks: TaskOut[]
  logs: LogOut[]
  cc_records?: CcOut[]
}
