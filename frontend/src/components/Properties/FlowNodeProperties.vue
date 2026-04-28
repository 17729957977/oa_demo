<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { storeToRefs } from 'pinia'
import { NForm, NFormItem, NInput, NSelect, NSwitch } from 'naive-ui'
import { useAddressBookStore } from '../../stores/addressBook'
import { useFlowStore } from '../../stores/flow'

const flow = useFlowStore()
const book = useAddressBookStore()
const { personnelSelectOptions } = storeToRefs(book)

onMounted(() => {
  void book.ensureLoaded()
})

const assigneeOptions = personnelSelectOptions

const nodeKindOptions = [
  { label: '审批节点', value: 'oaApproval' },
  { label: '抄送节点', value: 'oaCc' },
]

const selectedNode = computed(() => {
  if (!flow.selectedNodeId) return null
  return flow.nodes.find((n) => n.id === flow.selectedNodeId) ?? null
})

const nodeTypeLabel = computed(() => {
  const t = selectedNode.value?.type
  const map: Record<string, string> = {
    oaStart: '开始',
    oaApproval: '审批',
    oaCc: '抄送',
    oaEnd: '结束',
  }
  return t ? map[t] ?? t : '—'
})

const titleModel = computed({
  get() {
    const t = selectedNode.value?.data?.title
    return typeof t === 'string' ? t : ''
  },
  set(v: string) {
    const id = flow.selectedNodeId
    if (!id) return
    flow.updateNodeData(id, { title: v })
  },
})

type ApprovalMode = 'serial' | 'any' | 'and'

const modeModel = computed({
  get(): ApprovalMode {
    const m = selectedNode.value?.data?.mode
    if (m === 'any') return 'any'
    if (m === 'and') return 'and'
    return 'serial'
  },
  set(v: ApprovalMode) {
    const id = flow.selectedNodeId
    if (!id) return
    flow.updateNodeData(id, { mode: v })
  },
})

const showMode = computed(() => selectedNode.value?.type === 'oaApproval')

const showAssignees = computed(() => {
  const t = selectedNode.value?.type
  return t === 'oaApproval' || t === 'oaCc'
})

const showKindEditor = computed(() => showAssignees.value)

const modeOptions = [
  { label: '依次审批（按顺序，前一人通过后再到下一审批人）', value: 'serial' },
  { label: '会签（多人可同时处理，须全部同意）', value: 'and' },
  { label: '或签（一人同意即可）', value: 'any' },
]

const assigneesModel = computed({
  get(): number[] {
    const raw = selectedNode.value?.data?.assignee_user_ids
    return Array.isArray(raw) ? raw.filter((x): x is number => typeof x === 'number') : []
  },
  set(v: number[]) {
    const id = flow.selectedNodeId
    if (!id) return
    flow.updateNodeData(id, { assignee_user_ids: v })
  },
})

const assigneeEditableModel = computed({
  get(): boolean {
    return selectedNode.value?.data?.assignee_editable === true
  },
  set(v: boolean) {
    const id = flow.selectedNodeId
    if (!id) return
    flow.updateNodeData(id, { assignee_editable: v })
  },
})

const approvalCommentRequiredModel = computed({
  get(): boolean {
    return selectedNode.value?.data?.approval_comment_required === true
  },
  set(v: boolean) {
    const id = flow.selectedNodeId
    if (!id) return
    flow.updateNodeData(id, { approval_comment_required: v })
  },
})

/** 节点 ID 与类型只读展示 */
const nodeIdDisplay = computed(() => selectedNode.value?.id ?? '—')
</script>

<template>
  <div v-if="selectedNode" class="flow-props">
    <p class="hint">时间轴仅展示概览；节点名称、类型、审批方式与人员均在此栏编辑。</p>

    <NForm label-placement="top" size="small" class="flow-props-form">
      <NFormItem v-if="showKindEditor" label="节点类型">
        <NSelect
          :value="selectedNode.type === 'oaCc' ? 'oaCc' : 'oaApproval'"
          :options="nodeKindOptions"
          @update:value="(v) => flow.setMiddleNodeType(selectedNode!.id, v as 'oaApproval' | 'oaCc')"
        />
      </NFormItem>
      <NFormItem v-else label="节点类型">
        <span class="readonly">{{ nodeTypeLabel }}</span>
      </NFormItem>
      <NFormItem label="节点 ID">
        <span class="readonly mono">{{ nodeIdDisplay }}</span>
      </NFormItem>
      <NFormItem label="显示名称">
        <NInput
          v-model:value="titleModel"
          type="text"
          placeholder="请输入节点名称"
          :maxlength="80"
          show-count
        />
      </NFormItem>
      <NFormItem v-if="showMode" label="审批方式">
        <NSelect v-model:value="modeModel" :options="modeOptions" />
      </NFormItem>
      <NFormItem v-if="showAssignees" :label="selectedNode.type === 'oaCc' ? '抄送人员' : '审批人员'">
        <NSelect
          v-model:value="assigneesModel"
          multiple
          filterable
          placeholder="选择人员"
          :options="assigneeOptions"
          max-tag-count="responsive"
        />
      </NFormItem>
      <NFormItem v-if="showAssignees" label="发起申请时可调整人员">
        <div class="switch-row">
          <NSwitch v-model:value="assigneeEditableModel" />
          <span class="switch-hint">开启后，用户在发起申请时可按实际情况增删本节点人员（默认人员仍作为初始值）。</span>
        </div>
      </NFormItem>
      <NFormItem v-if="showMode" label="是否必须填写审批意见">
        <div class="switch-row">
          <NSwitch v-model:value="approvalCommentRequiredModel" />
          <span class="switch-hint">
            开启后表示本节点通过/驳回时需填写审批意见（当前为前端配置示例，保存进流程 JSON；执行侧尚未强制校验）。
          </span>
        </div>
      </NFormItem>
    </NForm>
  </div>
  <div v-else class="flow-props-empty text-[var(--text-muted)]">
    <p class="m-0 text-sm leading-relaxed">
      在第三列时间轴上单击某个节点，在此编辑完整信息；单击时间轴空白处取消选中。
    </p>
  </div>
</template>

<style scoped>
.flow-props,
.flow-props-empty {
  padding: 0.75rem 0.5rem 1rem;
}

.hint {
  margin: 0 0 1rem;
  font-size: 0.75rem;
  color: var(--text-muted);
  line-height: 1.5;
}

.readonly {
  font-size: 0.8125rem;
  color: var(--text-secondary);
}

.readonly.mono {
  font-family: ui-monospace, monospace;
  font-size: 0.75rem;
  word-break: break-all;
}

:deep(.flow-props-form .n-form-item-label) {
  color: var(--text-secondary);
  font-size: 0.75rem;
}

.switch-row {
  display: flex;
  align-items: flex-start;
  gap: 0.65rem;
}

.switch-hint {
  flex: 1;
  font-size: 0.6875rem;
  line-height: 1.45;
  color: var(--text-muted);
}
</style>
