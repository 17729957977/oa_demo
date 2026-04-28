<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { NButton, NForm, NFormItem, NInput, NSelect, NSpin } from 'naive-ui'
import { ArrowLeft, Send, Save, Paperclip, Plus } from 'lucide-vue-next'
import FlowPreviewTimeline from '../components/Flow/FlowPreviewTimeline.vue'
import * as tplApi from '../api/templates'
import * as instApi from '../api/instances'
import { useAddressBookStore } from '../stores/addressBook'
import type { TemplateOut, FormField } from '../types'

const OA_NODE_ASSIGNEES_KEY = '__oa_node_assignees'

const route = useRoute()
const router = useRouter()
const templateId = computed(() => Number(route.params.id))

const tpl = ref<TemplateOut | null>(null)
const form = ref<Record<string, string>>({})
const loading = ref(true)
const saving = ref(false)
const err = ref('')
const book = useAddressBookStore()
/** 可编辑节点：node_key → 用户 id 列表（与后端 form_data.__oa_node_assignees 对应） */
const nodeAssignees = ref<Record<string, number[]>>({})

onMounted(async () => {
  try {
    await book.ensureLoaded()
    tpl.value = await tplApi.fetchTemplate(templateId.value)
    for (const f of tpl.value.form_schema) {
      form.value[f.key] = ''
    }
  } catch {
    err.value = '模板不存在或加载失败'
  } finally {
    loading.value = false
  }
})

function flowNodesRaw(): unknown[] {
  const j = tpl.value?.flow_json
  if (!j || typeof j !== 'object') return []
  const raw = j as { nodes?: unknown[] }
  return Array.isArray(raw.nodes) ? raw.nodes : []
}

function initNodeAssigneesFromTemplate() {
  const out: Record<string, number[]> = {}
  for (const n of flowNodesRaw()) {
    if (typeof n !== 'object' || !n) continue
    const node = n as Record<string, unknown>
    if (node.assignee_editable !== true) continue
    const key = String(node.key || '')
    if (!key) continue
    const t = String(node.type || '').toLowerCase()
    let ids: number[] = []
    if (t === 'cc') {
      ids = Array.isArray(node.cc_user_ids)
        ? node.cc_user_ids.filter((x): x is number => typeof x === 'number')
        : []
    } else {
      ids = Array.isArray(node.approver_user_ids)
        ? node.approver_user_ids.filter((x): x is number => typeof x === 'number')
        : []
    }
    out[key] = [...ids]
  }
  nodeAssignees.value = out
}

watch(
  () => tpl.value?.id,
  () => initNodeAssigneesFromTemplate(),
  { immediate: true },
)

function validate(): string | null {
  if (!tpl.value) return '模板无效'
  for (const f of tpl.value.form_schema) {
    if (!f.required) continue
    const v = form.value[f.key]
    if (v === '' || v === null || v === undefined) {
      return `请填写「${f.label}」`
    }
  }
  for (const n of flowNodesRaw()) {
    if (typeof n !== 'object' || !n) continue
    const node = n as Record<string, unknown>
    if (node.assignee_editable !== true) continue
    const key = String(node.key || '')
    if (!key) continue
    const name = typeof node.name === 'string' ? node.name : key
    const ids = nodeAssignees.value[key]
    if (!ids || ids.length < 1) {
      return `请为节点「${name}」至少保留一名人员`
    }
  }
  return null
}

async function saveDraft() {
  const msg = validate()
  if (msg) {
    err.value = msg
    return
  }
  err.value = ''
  saving.value = true
  try {
    const payload = {
      template_id: templateId.value,
      title: instanceTitle.value,
      form_data: normalizeForm(),
      submit: false,
    }
    const inst = await instApi.createInstance(payload)
    router.push(`/instances/${inst.id}`)
  } catch {
    err.value = '保存失败'
  } finally {
    saving.value = false
  }
}

async function submit() {
  const msg = validate()
  if (msg) {
    err.value = msg
    return
  }
  err.value = ''
  saving.value = true
  try {
    const payload = {
      template_id: templateId.value,
      title: instanceTitle.value,
      form_data: normalizeForm(),
      submit: true,
    }
    const inst = await instApi.createInstance(payload)
    router.push(`/instances/${inst.id}`)
  } catch {
    err.value = '提交失败'
  } finally {
    saving.value = false
  }
}

const instanceTitle = computed(() => {
  const t = form.value.title?.trim()
  if (t) return t
  return tpl.value?.name ?? ''
})

function normalizeForm(): Record<string, unknown> {
  const out: Record<string, unknown> = {}
  if (!tpl.value) return out
  for (const f of tpl.value.form_schema) {
    const raw = form.value[f.key]
    if (f.optionsSource === 'personnel') {
      const n = parseInt(String(raw), 10)
      out[f.key] = Number.isFinite(n) ? n : raw
      continue
    }
    if (f.type === 'number') {
      const n = parseFloat(raw)
      out[f.key] = Number.isFinite(n) ? n : raw
    } else {
      out[f.key] = raw
    }
  }
  const overrides: Record<string, number[]> = {}
  for (const [k, ids] of Object.entries(nodeAssignees.value)) {
    if (Array.isArray(ids) && ids.length > 0) overrides[k] = ids
  }
  if (Object.keys(overrides).length > 0) {
    out[OA_NODE_ASSIGNEES_KEY] = overrides
  }
  return out
}

function selectOptions(f: FormField) {
  if (f.optionsSource === 'department') {
    return book.departmentSelectOptions
  }
  if (f.optionsSource === 'personnel') {
    return book.personnelSelectOptionsString
  }
  return (f.options || []).map((opt) => ({ label: opt, value: opt }))
}

type PreviewTag = { label: string; tone?: string }

type FlowPreviewStep = {
  key: string
  title: string
  type: string
  approval_mode?: string
  preview_tags?: PreviewTag[]
  assignee_editable?: boolean
}

const flowPreviewSteps = computed((): FlowPreviewStep[] => {
  const j = tpl.value?.flow_json
  if (!j || typeof j !== 'object') return []
  const raw = j as {
    nodes?: Array<{
      key?: string
      name?: string
      type?: string
      approval_mode?: string
      preview_tags?: PreviewTag[]
      assignee_editable?: boolean
    }>
  }
  if (!Array.isArray(raw.nodes)) return []
  return raw.nodes.map((n) => ({
    key: n.key || '',
    title: n.name || n.key || '节点',
    type: n.type || 'approval',
    approval_mode: n.approval_mode,
    preview_tags: Array.isArray(n.preview_tags) ? n.preview_tags : undefined,
    assignee_editable: n.assignee_editable === true,
  }))
})

const hasEditableAssigneeNodes = computed(() =>
  flowPreviewSteps.value.some((s) => s.assignee_editable === true),
)

/** 与流程设计页一致：末尾「结束」；排除废弃 start；若 flow_json 已含 end 则不重复追加 */
const flowPreviewDisplaySteps = computed((): FlowPreviewStep[] => {
  const base = flowPreviewSteps.value.filter((s) => {
    const t = (s.type || '').toLowerCase()
    return t !== 'start'
  })
  if (base.length === 0) return []
  const last = base[base.length - 1]
  if ((last.type || '').toLowerCase() === 'end') return base
  return [...base, { key: '__end__', title: '结束', type: 'end' }]
})

function appendSubItem(key: string) {
  const cur = form.value[key] || ''
  form.value[key] = cur ? `${cur}\n子项` : '子项'
}

function mockAddAttachment(key: string) {
  form.value[key] = form.value[key]?.trim() || '演示附件.pdf'
}
</script>

<template>
  <div class="form-page">
    <RouterLink to="/templates" class="back-link">
      <ArrowLeft class="h-4 w-4" aria-hidden="true" />
      返回模板列表
    </RouterLink>

    <NSpin v-if="loading" class="form-spin" :show="loading" description="加载模板中…" />
    <p v-else-if="err && !tpl" class="form-err">{{ err }}</p>

    <template v-else-if="tpl">
      <div class="form-toolbar">
        <div class="form-toolbar-left">
          <h1 class="form-title">发起申请</h1>
          <p class="form-sub">{{ tpl.name }}</p>
        </div>
        <div class="form-toolbar-actions">
          <NButton quaternary size="medium" :disabled="saving" @click="router.push('/templates')">
            取消
          </NButton>
          <NButton size="medium" :disabled="saving" @click="saveDraft">
            <template #icon>
              <Save class="h-4 w-4" />
            </template>
            保存草稿
          </NButton>
          <NButton type="success" size="medium" :loading="saving" :disabled="saving" @click="submit">
            <template #icon>
              <Send class="h-4 w-4" />
            </template>
            提交
          </NButton>
        </div>
      </div>

      <div class="form-split">
        <div class="form-panel form-panel--main">
          <h2 class="form-panel-title">流程信息填写</h2>
          <div class="form-panel-inner">
            <NForm
              label-placement="left"
              label-width="7.5rem"
              size="medium"
              class="oa-form"
            >
              <NFormItem
              v-for="f in tpl.form_schema"
              :key="f.key"
              :show-feedback="false"
              class="oa-form-row"
            >
              <template #label>
                <span class="oa-form-label-wrap">
                  <abbr v-if="f.required" class="oa-required-star" title="必填">*</abbr>
                  <span>{{ f.label }}</span>
                </span>
              </template>
              <NInput
                v-if="f.type === 'text'"
                v-model:value="form[f.key]"
                type="text"
                placeholder="请输入"
              />
              <NInput
                v-else-if="f.type === 'textarea'"
                v-model:value="form[f.key]"
                type="textarea"
                placeholder="请输入"
                :rows="5"
                show-count
                :maxlength="4000"
              />
              <NInput
                v-else-if="f.type === 'number'"
                v-model:value="form[f.key]"
                placeholder="请输入"
              />
              <NSelect
                v-else-if="f.type === 'select'"
                v-model:value="form[f.key]"
                :options="selectOptions(f)"
                placeholder="请选择"
                clearable
              />
              <NInput
                v-else-if="f.type === 'datetime_text'"
                v-model:value="form[f.key]"
                type="text"
                placeholder="时间选项"
              />
              <div v-else-if="f.type === 'attachment'" class="attach-row">
                <NButton size="small" secondary @click="mockAddAttachment(f.key)">
                  <template #icon>
                    <Paperclip class="h-3.5 w-3.5" />
                  </template>
                  添加附件
                </NButton>
                <NInput
                  v-model:value="form[f.key]"
                  size="small"
                  placeholder="附件说明（演示）"
                  class="attach-input"
                />
              </div>
              <div v-else-if="f.type === 'sub_items'" class="sub-items-row">
                <NInput
                  v-model:value="form[f.key]"
                  type="textarea"
                  placeholder="子项内容"
                  :rows="2"
                />
                <NButton size="small" quaternary class="sub-add" @click="appendSubItem(f.key)">
                  <template #icon>
                    <Plus class="h-3.5 w-3.5" />
                  </template>
                  添加
                </NButton>
              </div>
              <NInput
                v-else
                v-model:value="form[f.key]"
                type="text"
                placeholder="请输入"
              />
              </NFormItem>
            </NForm>
            <p v-if="err" class="form-err form-err--inline">{{ err }}</p>
          </div>
        </div>

        <aside class="form-panel form-panel--aside">
          <h2 class="form-panel-title form-panel-title--aside">审批流程</h2>
          <p v-if="hasEditableAssigneeNodes" class="form-aside-hint">
            部分节点允许在发起时增删审批/抄送人员（与模板默认人员一致时可不改动）；其余节点仍为模板预设。
          </p>
          <p v-else class="form-aside-hint">
            审批流程由管理员预设，此处仅作预览。
          </p>
          <div class="form-panel-inner form-panel-inner--aside form-panel-inner--flow-preview">
            <FlowPreviewTimeline
              v-if="flowPreviewDisplaySteps.length"
              v-model:node-assignees="nodeAssignees"
              :steps="flowPreviewDisplaySteps"
            />
            <p v-else class="form-aside-empty">暂无流程节点预览</p>
          </div>
        </aside>
      </div>
    </template>
  </div>
</template>

<style scoped>
.form-page {
  width: 100%;
  max-width: none;
  margin: 0;
  padding-bottom: 3rem;
}

.back-link {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  margin-bottom: 1.25rem;
  font-size: 0.8125rem;
  color: var(--text-secondary);
  text-decoration: none;
  transition: color 0.15s ease;
}

.back-link:hover {
  color: var(--primary);
  text-decoration: none;
}

.form-spin {
  min-height: 14rem;
  display: flex;
  align-items: center;
  justify-content: center;
}

.form-err {
  margin: 0;
  color: var(--danger);
  font-size: 0.875rem;
}

.form-err--inline {
  margin-top: 0.75rem;
}

.form-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 1.25rem;
}

.form-toolbar-left {
  min-width: 0;
  flex: 1;
}

.form-toolbar-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
}

.form-title {
  margin: 0 0 0.35rem;
  font-size: 1.375rem;
  font-weight: 600;
  color: var(--text-primary);
  letter-spacing: -0.02em;
}

.form-sub {
  margin: 0;
  font-size: 0.875rem;
  color: var(--text-muted);
  line-height: 1.5;
}

.form-split {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  align-items: stretch;
}

@media (min-width: 960px) {
  /* 等宽 + 等高：两列同宽，行高取较高一侧，另一列背景拉满 */
  .form-split {
    display: grid;
    grid-template-columns: 1fr 1fr;
    align-items: stretch;
    gap: 1.25rem;
  }
}

.form-panel {
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  padding: 1.25rem 1.2rem;
  border-radius: 0.75rem;
  border: 1px solid rgba(148, 163, 184, 0.25);
}

.form-panel-inner {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  scrollbar-gutter: stable;
}

.form-panel-inner--flow-preview {
  display: flex;
  flex-direction: column;
}

.form-panel--main {
  background: rgba(255, 255, 255, 0.96);
  box-shadow: 0 1px 0 rgba(255, 255, 255, 0.6) inset;
}

.form-panel--aside {
  background: rgba(30, 41, 59, 0.72);
  border-color: rgba(100, 116, 139, 0.35);
}

.form-panel-title {
  flex-shrink: 0;
  margin: 0 0 1rem;
  font-size: 1rem;
  font-weight: 700;
  color: #0f172a;
}

.form-panel-title--aside {
  color: rgba(248, 250, 252, 0.96);
}

.form-aside-hint {
  flex-shrink: 0;
  margin: -0.35rem 0 1rem;
  font-size: 0.6875rem;
  line-height: 1.45;
  color: rgba(148, 163, 184, 0.95);
}

.form-aside-empty {
  margin: 0;
  font-size: 0.8125rem;
  color: rgba(148, 163, 184, 0.85);
}

.attach-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
  width: 100%;
}

.attach-input {
  flex: 1;
  min-width: 8rem;
}

.sub-items-row {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  width: 100%;
}

.sub-add {
  align-self: flex-start;
}

:deep(.form-panel-inner--flow-preview .fpt) {
  flex: 1;
  min-height: 0;
}

:deep(.oa-form .n-form-item-label) {
  color: #475569 !important;
  font-size: 0.8125rem !important;
  font-weight: 500;
}

.oa-form-label-wrap {
  display: inline-flex;
  align-items: baseline;
  gap: 0.12em;
}

.oa-required-star {
  color: #ef4444;
  font-weight: 700;
  font-style: normal;
  text-decoration: none;
  margin-right: 0.08em;
  cursor: help;
}

:deep(.oa-form-row.n-form-item) {
  margin-bottom: 0.85rem;
}

:deep(.oa-form .n-input),
:deep(.oa-form .n-base-selection) {
  background: #f1f5f9 !important;
  border: 1px solid #cbd5e1 !important;
  border-radius: 0.4rem !important;
}

:deep(.oa-form .n-input__input-el),
:deep(.oa-form .n-base-selection-label) {
  color: #0f172a !important;
}

:deep(.oa-form .n-input .n-input__placeholder),
:deep(.oa-form .n-base-selection-placeholder) {
  color: #94a3b8 !important;
}
</style>
