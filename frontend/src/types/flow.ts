/** 业务节点类型（与 Vue Flow `type` 字段对应） */
export type OaFlowNodeType = 'oaStart' | 'oaApproval' | 'oaCc' | 'oaEnd'

export interface OaStartNodeData {
  title: string
}

export interface OaApprovalNodeData {
  title: string
  /** serial=依次审批；and=会签（须全部同意）；any=或签（映射后端 or） */
  mode?: 'serial' | 'any' | 'and'
  /** 审批人 user_id 列表 */
  assignee_user_ids?: number[]
  /** 发起申请时允许申请人增删本节点审批人 */
  assignee_editable?: boolean
  /** 是否必须填写审批意见（当前仅设计器与 flow_json 展示/存储，执行引擎未校验） */
  approval_comment_required?: boolean
}

export interface OaCcNodeData {
  title: string
  assignee_user_ids?: number[]
  /** 发起申请时允许申请人增删抄送对象 */
  assignee_editable?: boolean
}

export interface OaEndNodeData {
  title: string
}

export type OaFlowNodeData =
  | OaStartNodeData
  | OaApprovalNodeData
  | OaCcNodeData
  | OaEndNodeData

/** 画布用轻量结构，避免 Vue Flow 泛型在 Pinia 中递归过深 */
export interface OaCanvasNode {
  id: string
  type?: string
  position: { x: number; y: number }
  data?: Record<string, unknown>
}

export interface OaCanvasEdge {
  id: string
  source: string
  target: string
  type?: string
}
