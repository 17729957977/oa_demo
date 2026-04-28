import type { OaCanvasEdge, OaCanvasNode } from '../types/flow'

/** 与设计稿接近的示例流程：审批链 → 抄送 → 结束（顺序即执行顺序，无单独「开始」节点） */
export function createSampleFlow(): { nodes: OaCanvasNode[]; edges: OaCanvasEdge[] } {
  const nodes: OaCanvasNode[] = [
    {
      id: 'n-admin',
      type: 'oaApproval',
      position: { x: 0, y: 100 },
      data: { title: '部门行政', mode: 'serial', assignee_user_ids: [2] },
    },
    {
      id: 'n-submit',
      type: 'oaApproval',
      position: { x: 0, y: 200 },
      data: { title: '发起人提交任务', mode: 'serial', assignee_user_ids: [3] },
    },
    {
      id: 'n-lead',
      type: 'oaApproval',
      position: { x: 0, y: 300 },
      data: { title: '所在组组长', mode: 'any', assignee_user_ids: [3, 4] },
    },
    {
      id: 'n-head',
      type: 'oaApproval',
      position: { x: 0, y: 400 },
      data: { title: '部门负责人', mode: 'serial', assignee_user_ids: [5] },
    },
    {
      id: 'n-qc',
      type: 'oaApproval',
      position: { x: 0, y: 500 },
      data: { title: '质检', mode: 'serial', assignee_user_ids: [6] },
    },
    {
      id: 'n-cc',
      type: 'oaCc',
      position: { x: 0, y: 600 },
      data: { title: '抄送人', assignee_user_ids: [7, 8] },
    },
    { id: 'n-end', type: 'oaEnd', position: { x: 0, y: 700 }, data: { title: '结束' } },
  ]

  const edges: OaCanvasEdge[] = [
    { id: 'e1', source: 'n-admin', target: 'n-submit', type: 'smoothstep' },
    { id: 'e2', source: 'n-submit', target: 'n-lead', type: 'smoothstep' },
    { id: 'e3', source: 'n-lead', target: 'n-head', type: 'smoothstep' },
    { id: 'e4', source: 'n-head', target: 'n-qc', type: 'smoothstep' },
    { id: 'e5', source: 'n-qc', target: 'n-cc', type: 'smoothstep' },
    { id: 'e6', source: 'n-cc', target: 'n-end', type: 'smoothstep' },
  ]

  return { nodes, edges }
}

export function nextNodeId(prefix: string): string {
  const suffix =
    typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
      ? crypto.randomUUID().slice(0, 8)
      : `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`
  return `${prefix}-${suffix}`
}
