import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { OaCanvasEdge, OaCanvasNode } from '../types/flow'
import { createSampleFlow, nextNodeId } from '../utils/flowUtils'

export const useFlowStore = defineStore('flow', () => {
  const nodes = ref<OaCanvasNode[]>([])
  const edges = ref<OaCanvasEdge[]>([])
  const selectedNodeId = ref<string | null>(null)

  /** 按当前 nodes 顺序生成线性连线（首节点 → … → 结束） */
  function rebuildLinearEdges() {
    const ordered = nodes.value
    const next: OaCanvasEdge[] = []
    for (let i = 0; i < ordered.length - 1; i++) {
      const a = ordered[i]
      const b = ordered[i + 1]
      next.push({
        id: `e-${a.id}-${b.id}`,
        source: a.id,
        target: b.id,
        type: 'smoothstep',
      })
    }
    edges.value = next
  }

  /** 移除已废弃的「开始」节点（oaStart / n-start）；旧版会误显示为标题「开始」的审批块 */
  function dropLegacyStartNodes() {
    const filtered = nodes.value.filter((n) => n.type !== 'oaStart' && n.id !== 'n-start')
    nodes.value = filtered
    if (selectedNodeId.value && !filtered.some((n) => n.id === selectedNodeId.value)) {
      selectedNodeId.value = null
    }
    rebuildLinearEdges()
  }

  function loadSample() {
    const sample = createSampleFlow()
    nodes.value = sample.nodes
    selectedNodeId.value = null
    dropLegacyStartNodes()
  }

  function resetEmpty() {
    nodes.value = [{ id: 'n-end', type: 'oaEnd', position: { x: 0, y: 0 }, data: { title: '结束' } }]
    selectedNodeId.value = null
    dropLegacyStartNodes()
  }

  function setSelection(id: string | null) {
    selectedNodeId.value = id
  }

  /** 合并更新节点 data，替换数组项以触发视图刷新 */
  function updateNodeData(nodeId: string, patch: Record<string, unknown>) {
    const i = nodes.value.findIndex((n) => n.id === nodeId)
    if (i === -1) return
    const cur = nodes.value[i]
    const next: OaCanvasNode = {
      ...cur,
      data: { ...(cur.data ?? {}), ...patch },
    }
    const copy = nodes.value.slice()
    copy[i] = next
    nodes.value = copy
  }

  function indexBeforeEnd(): number {
    const endIdx = nodes.value.findIndex((n) => n.type === 'oaEnd')
    return endIdx === -1 ? nodes.value.length : endIdx
  }

  function addApprovalNode() {
    const id = nextNodeId('approval')
    const insertAt = indexBeforeEnd()
    const newNode: OaCanvasNode = {
      id,
      type: 'oaApproval',
      position: { x: 0, y: insertAt * 100 },
      data: { title: '新审批节点', mode: 'serial', assignee_user_ids: [] },
    }
    const copy = nodes.value.slice()
    copy.splice(insertAt, 0, newNode)
    nodes.value = copy
    rebuildLinearEdges()
    selectedNodeId.value = id
  }

  function addCcNode() {
    const id = nextNodeId('cc')
    const insertAt = indexBeforeEnd()
    const newNode: OaCanvasNode = {
      id,
      type: 'oaCc',
      position: { x: 0, y: insertAt * 100 },
      data: { title: '抄送', assignee_user_ids: [] },
    }
    const copy = nodes.value.slice()
    copy.splice(insertAt, 0, newNode)
    nodes.value = copy
    rebuildLinearEdges()
    selectedNodeId.value = id
  }

  function removeNode(nodeId: string) {
    const n = nodes.value.find((x) => x.id === nodeId)
    if (!n || n.type === 'oaEnd') return
    nodes.value = nodes.value.filter((x) => x.id !== nodeId)
    if (selectedNodeId.value === nodeId) selectedNodeId.value = null
    rebuildLinearEdges()
  }

  function moveNode(nodeId: string, delta: number) {
    const idx = nodes.value.findIndex((n) => n.id === nodeId)
    if (idx < 0) return
    const cur = nodes.value[idx]
    if (cur.type === 'oaEnd') return
    const endIdx = nodes.value.findIndex((x) => x.type === 'oaEnd')
    if (endIdx === -1) return
    const newIdx = idx + delta
    if (newIdx < 0) return
    if (newIdx >= endIdx) return
    const target = nodes.value[newIdx]
    if (target.type === 'oaEnd') return
    const copy = nodes.value.slice()
    const [removed] = copy.splice(idx, 1)
    copy.splice(newIdx, 0, removed)
    nodes.value = copy
    rebuildLinearEdges()
  }

  /** 用服务端或其它来源替换整条流程图（如加载模板）；连线按节点顺序自动重建 */
  function importGraph(nextNodes: OaCanvasNode[]) {
    nodes.value = nextNodes.map((n) => ({ ...n, data: n.data ? { ...n.data } : {} }))
    selectedNodeId.value = null
    dropLegacyStartNodes()
  }

  function setMiddleNodeType(nodeId: string, type: 'oaApproval' | 'oaCc') {
    const i = nodes.value.findIndex((n) => n.id === nodeId)
    if (i === -1) return
    const cur = nodes.value[i]
    if (cur.type === 'oaEnd' || cur.type === 'oaStart') return
    const data: Record<string, unknown> = { ...(cur.data ?? {}) }
    if (type === 'oaCc') {
      delete data.mode
      if (typeof data.title !== 'string' || !data.title.trim()) data.title = '抄送'
      if (!Array.isArray(data.assignee_user_ids)) data.assignee_user_ids = []
    } else {
      if (data.mode !== 'any' && data.mode !== 'serial') data.mode = 'serial'
      if (typeof data.title !== 'string' || !data.title.trim()) data.title = '审批节点'
      if (!Array.isArray(data.assignee_user_ids)) data.assignee_user_ids = []
    }
    const copy = nodes.value.slice()
    copy[i] = { ...cur, type, data }
    nodes.value = copy
  }

  return {
    nodes,
    edges,
    selectedNodeId,
    dropLegacyStartNodes,
    loadSample,
    resetEmpty,
    setSelection,
    updateNodeData,
    addApprovalNode,
    addCcNode,
    removeNode,
    moveNode,
    setMiddleNodeType,
    importGraph,
  }
})
