import { useAddressBookStore } from '../stores/addressBook'
import type { DesignerField, DesignerFieldType } from '../stores/formDesigner'
import type { FormField } from '../types'
import type { OaCanvasNode } from '../types/flow'

const PREVIEW_TONES = ['light', 'blue', 'gray', 'green', 'amber'] as const

function previewTagForUser(uid: number, index: number) {
  const book = useAddressBookStore()
  const label = book.loaded ? book.labelForUserId(uid) : `用户${uid}`
  return { label, tone: PREVIEW_TONES[index % PREVIEW_TONES.length] }
}

function sanitizeNodeKey(id: string, fallback: string): string {
  const s = id.replace(/[^\w-]/g, '_').replace(/_+/g, '_')
  return s || fallback
}

/** 流程设计器状态 → 后端 flow_json */
export function buildFlowJsonFromCanvas(nodes: OaCanvasNode[]): Record<string, unknown> {
  const out: Record<string, unknown>[] = []
  let i = 0
  for (const n of nodes) {
    if (n.type === 'oaEnd' || n.type === 'oaStart') continue
    const key = sanitizeNodeKey(String(n.id), `node_${i}`)
    i += 1
    const title = typeof n.data?.title === 'string' ? n.data.title : '节点'
    const rawIds = n.data?.assignee_user_ids
    const ids = Array.isArray(rawIds) ? rawIds.filter((x): x is number => typeof x === 'number') : []
    const assigneeEditable = n.data?.assignee_editable === true
    const approvalCommentRequired = n.data?.approval_comment_required === true
    if (n.type === 'oaCc') {
      out.push({
        key,
        type: 'cc',
        name: title,
        cc_user_ids: ids,
        assignee_editable: assigneeEditable,
        preview_tags: ids.map((uid, j) => previewTagForUser(uid, j)),
      })
    } else {
      const m = n.data?.mode
      const approval_mode = m === 'serial' ? 'serial' : m === 'and' ? 'and' : 'or'
      out.push({
        key,
        type: 'approval',
        name: title,
        approval_mode,
        approver_type: 'fixed',
        approver_user_ids: ids,
        assignee_editable: assigneeEditable,
        ...(approvalCommentRequired ? { approval_comment_required: true } : {}),
        reject_policy: { default: 'applicant' },
        preview_tags: ids.map((uid, j) => previewTagForUser(uid, j)),
      })
    }
  }
  return { nodes: out, edges: [] }
}

function designerTypeToFormType(t: DesignerFieldType): string {
  const m: Record<DesignerFieldType, string> = {
    text: 'text',
    textarea: 'textarea',
    date: 'datetime_text',
    attachment: 'attachment',
    related: 'text',
    select: 'select',
    department: 'select',
    personnel: 'select',
    radio: 'select',
    checkbox: 'select',
  }
  return m[t] ?? 'text'
}

/** 表单设计器 → 后端 form_schema */
export function buildFormSchemaFromDesignerFields(fields: DesignerField[]): FormField[] {
  return fields.map((f) => {
    const type = designerTypeToFormType(f.type)
    const row: FormField = {
      key: f.id,
      label: f.label,
      type,
      required: f.required,
    }
    if (f.type === 'department') {
      row.optionsSource = 'department'
      row.options = []
    } else if (f.type === 'personnel') {
      row.optionsSource = 'personnel'
      row.options = []
    } else if (type === 'select') {
      const opts = f.options && f.options.length > 0 ? [...f.options] : ['请选择']
      row.options = opts
    }
    return row
  })
}

function formTypeToDesigner(t: string): DesignerFieldType {
  const m: Record<string, DesignerFieldType> = {
    text: 'text',
    textarea: 'textarea',
    attachment: 'attachment',
    select: 'select',
    datetime_text: 'date',
    number: 'text',
    sub_items: 'textarea',
  }
  return m[t] || 'text'
}

/** 后端 form_schema → 表单设计器 */
export function designerFieldsFromFormSchema(schema: FormField[]): DesignerField[] {
  return schema.map((f) => {
    let t = formTypeToDesigner(f.type || 'text')
    if (f.type === 'select' && f.optionsSource === 'department') t = 'department'
    if (f.type === 'select' && f.optionsSource === 'personnel') t = 'personnel'
    const needsOptions = t === 'select' || t === 'radio' || t === 'checkbox'
    const rawOpts = Array.isArray(f.options) ? f.options.filter((x) => typeof x === 'string' && x.trim()) : []
    return {
      id: f.key,
      type: t,
      label: f.label,
      placeholder: '请输入',
      required: f.required ?? false,
      noDuplicate: false,
      ...(needsOptions
        ? { options: rawOpts.length > 0 ? [...rawOpts] : ['选项1', '选项2'] }
        : {}),
    }
  })
}

/** 后端 flow_json → 画布节点（含结束节点；边由 store 按顺序重建） */
export function canvasStateFromFlowJson(flow: Record<string, unknown>): OaCanvasNode[] {
  const rawNodes = Array.isArray(flow.nodes) ? (flow.nodes as Record<string, unknown>[]) : []
  const nodes: OaCanvasNode[] = []
  let y = 0
  for (let i = 0; i < rawNodes.length; i++) {
    const n = rawNodes[i]
    const key = typeof n.key === 'string' ? n.key : `n_${i}`
    const name = typeof n.name === 'string' ? n.name : key
    const t = String(n.type || 'approval').toLowerCase()
    y += 100
    if (t === 'cc') {
      const ccIds = Array.isArray(n.cc_user_ids)
        ? (n.cc_user_ids as unknown[]).filter((x): x is number => typeof x === 'number')
        : []
      const assigneeEditable = n.assignee_editable === true
      nodes.push({
        id: key,
        type: 'oaCc',
        position: { x: 0, y },
        data: { title: name, assignee_user_ids: ccIds, assignee_editable: assigneeEditable },
      })
    } else if (t === 'end' || t === 'start') {
      continue
    } else {
      const am = String(n.approval_mode || 'or').toLowerCase()
      const mode = am === 'serial' ? 'serial' : am === 'and' ? 'and' : 'any'
      const ids = Array.isArray(n.approver_user_ids)
        ? (n.approver_user_ids as unknown[]).filter((x): x is number => typeof x === 'number')
        : []
      const assigneeEditable = n.assignee_editable === true
      const approvalCommentRequired = n.approval_comment_required === true
      nodes.push({
        id: key,
        type: 'oaApproval',
        position: { x: 0, y },
        data: {
          title: name,
          mode,
          assignee_user_ids: ids,
          assignee_editable: assigneeEditable,
          ...(approvalCommentRequired ? { approval_comment_required: true } : {}),
        },
      })
    }
  }
  nodes.push({
    id: 'n-end',
    type: 'oaEnd',
    position: { x: 0, y: y + 100 },
    data: { title: '结束' },
  })
  return nodes
}
