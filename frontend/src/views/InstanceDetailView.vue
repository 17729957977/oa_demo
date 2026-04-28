<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { NButton, NInput, NSelect, NSpin } from 'naive-ui'
import { ArrowLeft } from 'lucide-vue-next'
import * as api from '../api/instances'
import type { RejectTarget } from '../api/instances'
import { useAuthStore } from '../stores/auth'
import type { InstanceOut, TaskOut } from '../types'

const route = useRoute()
const auth = useAuthStore()
const id = computed(() => Number(route.params.id))

const inst = ref<InstanceOut | null>(null)
const loading = ref(true)
const err = ref('')
const comment = ref('')
const acting = ref(false)

const editTitle = ref('')
const editForm = ref<Record<string, unknown>>({})

const rejectTarget = ref<RejectTarget>('end')
const rejectNodeKey = ref('')
const transferToId = ref<number | ''>('')
const addSignToId = ref<number | ''>('')
const addSignPos = ref<'before' | 'after'>('before')

const pendingTask = computed(() => {
  if (!inst.value || !auth.user) return null
  return inst.value.tasks.find((t) => t.assignee_id === auth.user!.id && t.status === 'pending') || null
})

/** 按节点聚合任务，顺序为任务表中首次出现的 node_key（与流程推进顺序一致） */
const flowStepsByNode = computed(() => {
  if (!inst.value?.tasks?.length) return [] as { node_key: string; items: TaskOut[] }[]
  const order: string[] = []
  const map = new Map<string, TaskOut[]>()
  for (const t of inst.value.tasks) {
    if (!map.has(t.node_key)) {
      order.push(t.node_key)
      map.set(t.node_key, [])
    }
    map.get(t.node_key)!.push(t)
  }
  return order.map((k) => ({ node_key: k, items: map.get(k)! }))
})

function instanceHeadline(i: InstanceOut): string {
  const n = i.applicant?.name || '—'
  const flow = (i.template_name || '').trim() || i.title?.trim() || '流程'
  return `${n}-${flow}`
}

const isApplicant = computed(() => inst.value && auth.user && inst.value.applicant_id === auth.user.id)
const canRequestWithdraw = computed(() => inst.value && isApplicant.value && inst.value.status === 'in_progress')

const hasAnyPendingTask = computed(() => {
  if (!inst.value) return false
  return inst.value.tasks.some((t) => t.status === 'pending')
})

const canEditContent = computed(
  () => inst.value && isApplicant.value && inst.value.status === 'in_progress' && !hasAnyPendingTask.value,
)

const visibleEditFormKeys = computed(() =>
  Object.keys(editForm.value).filter((k) => !k.startsWith('__')),
)

watch(
  () => inst.value,
  (v) => {
    if (!v) return
    editTitle.value = v.title
    editForm.value = { ...v.form_data }
  },
  { immediate: true },
)

const ccReadSucceededForId = ref<number | null>(null)
const ccReadInFlight = ref(false)

async function loadDetail() {
  loading.value = true
  err.value = ''
  try {
    inst.value = await api.fetchInstance(id.value)
  } catch {
    err.value = '加载失败或单据不存在'
    inst.value = null
  } finally {
    loading.value = false
  }
}

watch(
  id,
  (newId, oldId) => {
    if (oldId !== undefined && newId !== oldId) {
      ccReadSucceededForId.value = null
    }
    void loadDetail()
  },
  { immediate: true },
)

watch(
  () => [id.value, inst.value, route.query.from] as const,
  async ([nid, data, from]) => {
    if (!data || data.id !== nid || from !== 'cc' || ccReadInFlight.value) return
    if (ccReadSucceededForId.value === nid) return
    ccReadInFlight.value = true
    try {
      inst.value = await api.markCcRead(nid)
      ccReadSucceededForId.value = nid
    } catch {
      /* 静默失败 */
    } finally {
      ccReadInFlight.value = false
    }
  },
)

function statusLabel(s: string) {
  const m: Record<string, string> = {
    in_progress: '审批中',
    approved: '已通过',
    rejected: '已驳回',
    withdrawn: '已撤回',
  }
  return m[s] || s
}

function statusClass(s: string) {
  if (s === 'approved') return 'd-badge--ok'
  if (s === 'in_progress') return 'd-badge--progress'
  if (s === 'rejected') return 'd-badge--reject'
  if (s === 'withdrawn') return 'd-badge--withdraw'
  return 'd-badge--muted'
}

function taskChipClass(status: string) {
  if (status === 'pending') return 'flow-chip--pending'
  if (status === 'approved') return 'flow-chip--ok'
  if (status === 'rejected') return 'flow-chip--reject'
  if (status === 'withdrawn') return 'flow-chip--muted'
  return 'flow-chip--muted'
}

function actionLabel(a: string) {
  const m: Record<string, string> = {
    create: '创建',
    submit: '提交',
    approve: '同意',
    reject: '驳回',
    transfer: '转交',
    add_sign: '加签',
    cc_notify: '抄送通知',
    cc_read: '抄送已读',
    withdraw: '撤回',
    reject_to_applicant: '退回发起人',
    node_enter: '进入节点',
    finish: '结束',
  }
  return m[a] || a
}

function formatLogTime(iso: string | undefined) {
  if (!iso) return '—'
  return iso.replace('T', ' ').slice(0, 19)
}

function formDisplayValue(val: unknown): string {
  if (val === null || val === undefined) return '—'
  if (typeof val === 'object') return JSON.stringify(val)
  return String(val)
}

/** 不向普通用户展示 form_data 中以 __ 开头的内部字段（如节点人员覆盖） */
function publicFormEntries(data: Record<string, unknown> | undefined): [string, unknown][] {
  if (!data) return []
  return Object.entries(data).filter(([k]) => !k.startsWith('__'))
}

function setEditField(key: string, v: string) {
  editForm.value = { ...editForm.value, [key]: v }
}

async function saveContent() {
  if (!inst.value || !canEditContent.value) return
  acting.value = true
  err.value = ''
  try {
    inst.value = await api.patchInstance(inst.value.id, {
      title: editTitle.value,
      form_data: editForm.value,
    })
  } catch {
    err.value = '保存失败'
  } finally {
    acting.value = false
  }
}

async function submitFlow() {
  if (!inst.value || !canEditContent.value) return
  acting.value = true
  err.value = ''
  try {
    await api.patchInstance(inst.value.id, {
      title: editTitle.value,
      form_data: editForm.value,
    })
    inst.value = await api.submitDraft(inst.value.id)
  } catch {
    err.value = '提交失败'
  } finally {
    acting.value = false
  }
}

async function approve() {
  if (!pendingTask.value) return
  acting.value = true
  err.value = ''
  try {
    inst.value = await api.approveTask(pendingTask.value.id, comment.value)
    comment.value = ''
  } catch {
    err.value = '操作失败'
  } finally {
    acting.value = false
  }
}

async function reject() {
  if (!pendingTask.value) return
  const trimmedComment = comment.value.trim()
  if (!trimmedComment) {
    err.value = '驳回时请填写意见'
    return
  }
  acting.value = true
  err.value = ''
  try {
    const payload: { comment?: string; target?: RejectTarget; node_key?: string } = {
      comment: trimmedComment,
      target: rejectTarget.value,
    }
    if (rejectTarget.value === 'node') {
      payload.node_key = rejectNodeKey.value.trim()
      if (!payload.node_key) {
        err.value = '请填写要退回的节点 key'
        acting.value = false
        return
      }
    }
    inst.value = await api.rejectTask(pendingTask.value.id, payload)
    comment.value = ''
  } catch {
    err.value = '操作失败'
  } finally {
    acting.value = false
  }
}

async function transfer() {
  if (!pendingTask.value || transferToId.value === '') return
  acting.value = true
  err.value = ''
  try {
    inst.value = await api.transferTask(pendingTask.value.id, Number(transferToId.value), comment.value)
    transferToId.value = ''
    comment.value = ''
  } catch {
    err.value = '转交失败'
  } finally {
    acting.value = false
  }
}

async function addSign() {
  if (!pendingTask.value || addSignToId.value === '') return
  acting.value = true
  err.value = ''
  try {
    inst.value = await api.addSignTask(
      pendingTask.value.id,
      Number(addSignToId.value),
      addSignPos.value,
      comment.value,
    )
    addSignToId.value = ''
    comment.value = ''
  } catch {
    err.value = '加签失败'
  } finally {
    acting.value = false
  }
}

async function withdraw() {
  if (!inst.value || !canRequestWithdraw.value) return
  acting.value = true
  err.value = ''
  try {
    inst.value = await api.withdrawInstance(inst.value.id)
  } catch {
    err.value = '撤回失败：当前节点可能已处理'
  } finally {
    acting.value = false
  }
}

const rejectTargetOptions = [
  { label: '结束（整单驳回）', value: 'end' },
  { label: '退回发起人', value: 'applicant' },
  { label: '退回上一节点', value: 'previous' },
  { label: '指定节点', value: 'node' },
]

const addSignPosOptions = [
  { label: '前加签', value: 'before' },
  { label: '后加签', value: 'after' },
]
</script>

<template>
  <div class="detail-page">
    <RouterLink to="/instances" class="back-link">
      <ArrowLeft class="h-4 w-4" aria-hidden="true" />
      返回审批列表
    </RouterLink>

    <NSpin v-if="loading" class="detail-spin" :show="loading" description="加载单据中…" />
    <p v-else-if="err && !inst" class="detail-err">{{ err }}</p>

    <template v-else-if="inst">
      <div class="detail-split">
        <div class="detail-split-main">
          <header class="detail-head glass">
            <div class="detail-head-main">
              <NInput
                v-if="canEditContent"
                v-model:value="editTitle"
                class="detail-title-input"
                placeholder="标题"
                size="large"
              />
              <h1 v-else class="detail-title">{{ instanceHeadline(inst) }}</h1>
              <p class="detail-meta">
                审批编号 {{ inst.instance_sn || '#' + inst.id }} ·
                {{ inst.template_name ? `模板 ${inst.template_name}` : `模板 #${inst.template_id}` }}
                <template v-if="inst.current_node_key"> · 当前节点 {{ inst.current_node_key }}</template>
              </p>
            </div>
            <div class="detail-head-actions">
              <span class="d-badge" :class="statusClass(inst.status)">{{ statusLabel(inst.status) }}</span>
              <NButton v-if="canRequestWithdraw" quaternary :disabled="acting" @click="withdraw">撤回</NButton>
            </div>
          </header>

          <section class="detail-section glass">
            <h2 class="detail-h2">流程信息</h2>
            <table v-if="!canEditContent" class="kv">
              <tbody>
                <tr v-for="([key, val]) in publicFormEntries(inst.form_data)" :key="key">
                  <th>{{ key }}</th>
                  <td>{{ formDisplayValue(val) }}</td>
                </tr>
              </tbody>
            </table>
            <div v-else class="edit-fields">
              <div v-for="key in visibleEditFormKeys" :key="key" class="edit-field">
                <label class="edit-label">{{ key }}</label>
                <NInput
                  :value="editForm[key] != null ? String(editForm[key]) : ''"
                  type="text"
                  @update:value="(v) => setEditField(key, v)"
                />
              </div>
            </div>
          </section>

          <section v-if="canEditContent" class="detail-section glass detail-actions">
            <p class="hint">可修改后重新提交审批。</p>
            <div class="btn-row">
              <NButton size="large" :disabled="acting" @click="saveContent">保存</NButton>
              <NButton type="primary" size="large" :loading="acting" :disabled="acting" @click="submitFlow">
                提交审批
              </NButton>
            </div>
            <p v-if="err" class="detail-err">{{ err }}</p>
          </section>

          <section v-if="inst.status === 'in_progress' && pendingTask" class="detail-section glass detail-actions">
            <h2 class="detail-h2">审批</h2>
            <div class="field-block">
              <label class="edit-label">意见</label>
              <NInput v-model:value="comment" type="textarea" placeholder="选填" :rows="3" />
            </div>

            <div class="field-block row-line">
              <span class="field-label">驳回至</span>
              <NSelect v-model:value="rejectTarget" :options="rejectTargetOptions" class="flex-1 min-w-[10rem]" />
              <NInput
                v-if="rejectTarget === 'node'"
                v-model:value="rejectNodeKey"
                placeholder="节点 key，如 leader_or"
                class="flex-1 min-w-[8rem]"
              />
            </div>

            <div class="btn-row">
              <NButton type="primary" size="large" :disabled="acting" @click="approve">同意</NButton>
              <NButton type="error" size="large" :disabled="acting" @click="reject">驳回</NButton>
            </div>

            <div class="field-block row-line">
              <span class="field-label">转交给用户 ID</span>
              <NInput
                :value="transferToId === '' ? '' : String(transferToId)"
                placeholder="如 3"
                class="w-28"
                @update:value="(v) => (transferToId = v === '' ? '' : Number(v) || '')"
              />
              <NButton :disabled="acting" @click="transfer">转交</NButton>
            </div>

            <div class="field-block row-line">
              <span class="field-label">加签用户 ID</span>
              <NInput
                :value="addSignToId === '' ? '' : String(addSignToId)"
                class="w-28"
                @update:value="(v) => (addSignToId = v === '' ? '' : Number(v) || '')"
              />
              <NSelect v-model:value="addSignPos" :options="addSignPosOptions" class="w-32" />
              <NButton :disabled="acting" @click="addSign">加签</NButton>
            </div>
            <p v-if="err" class="detail-err">{{ err }}</p>
          </section>

          <section v-if="inst.cc_records && inst.cc_records.length" class="detail-section glass">
            <h2 class="detail-h2">抄送</h2>
            <ul class="cc-list">
              <li v-for="c in inst.cc_records" :key="c.id" class="cc-item">
                {{ c.user?.name || '用户' }}（ID {{ c.user_id }}）· 节点 {{ c.node_key }}
              </li>
            </ul>
          </section>
        </div>

        <aside class="detail-split-aside glass">
          <h2 class="detail-h2 detail-h2--aside">审批流程</h2>
          <p class="aside-hint">节点与审批人来自当前单据任务。</p>
          <ol v-if="flowStepsByNode.length" class="flow-aside-steps">
            <li v-for="step in flowStepsByNode" :key="step.node_key" class="flow-aside-step">
              <div class="flow-aside-dot" />
              <div class="flow-aside-step-body">
                <div class="flow-aside-node">{{ step.node_key }}</div>
                <div class="flow-aside-chips">
                  <span
                    v-for="t in step.items"
                    :key="t.id"
                    class="flow-chip"
                    :class="taskChipClass(t.status)"
                  >
                    {{ t.assignee?.department_name ? `${t.assignee.department_name} · ` : '' }}{{ t.assignee?.name || `用户#${t.assignee_id}` }}
                  </span>
                </div>
              </div>
            </li>
          </ol>
          <p v-else class="aside-empty">暂无任务节点</p>

          <h2 class="detail-h2 detail-h2--aside detail-h2--logs">审批记录</h2>
          <ul class="timeline timeline--aside">
            <li v-for="log in inst.logs" :key="log.id" class="tl-item">
              <div class="tl-dot" />
              <div class="tl-body">
                <div class="tl-line1">
                  <strong>{{ log.actor?.name || '系统' }}</strong>
                  <span class="tl-action"> · {{ actionLabel(log.action) }}</span>
                  <span v-if="log.node_key" class="tl-node"> · {{ log.node_key }}</span>
                </div>
                <div class="tl-time">{{ formatLogTime(log.created_at) }}</div>
                <div v-if="log.comment" class="tl-comment">{{ log.comment }}</div>
              </div>
            </li>
          </ul>
        </aside>
      </div>
    </template>
  </div>
</template>

<style scoped>
.detail-page {
  width: 100%;
  max-width: none;
  margin: 0;
  padding-bottom: 3rem;
}

.detail-split {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  align-items: stretch;
}

@media (min-width: 960px) {
  .detail-split {
    flex-direction: row;
    align-items: flex-start;
  }

  .detail-split-main {
    flex: 1;
    min-width: 0;
  }

  .detail-split-aside {
    width: 22rem;
    flex-shrink: 0;
  }
}

.detail-split-aside {
  padding: 1.15rem 1.1rem;
  border-radius: 1rem;
}

.detail-h2--aside {
  margin-bottom: 0.5rem;
}

.detail-h2--logs {
  margin-top: 1.25rem;
  padding-top: 1rem;
  border-top: 1px solid var(--border-light);
}

.aside-hint {
  margin: 0 0 1rem;
  font-size: 0.75rem;
  color: var(--text-muted);
  line-height: 1.45;
}

.aside-empty {
  margin: 0 0 1rem;
  font-size: 0.8125rem;
  color: var(--text-muted);
}

.flow-aside-steps {
  list-style: none;
  margin: 0;
  padding: 0;
}

.flow-aside-step {
  display: flex;
  gap: 0.65rem;
  position: relative;
  padding-bottom: 0.9rem;
}

.flow-aside-step:not(:last-child)::before {
  content: '';
  position: absolute;
  left: 5px;
  top: 14px;
  bottom: 0;
  width: 2px;
  background: linear-gradient(180deg, var(--primary) 0%, transparent 100%);
  opacity: 0.3;
  border-radius: 1px;
}

.flow-aside-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: var(--primary);
  margin-top: 2px;
  flex-shrink: 0;
  box-shadow: 0 0 0 3px rgba(34, 211, 238, 0.15);
}

.flow-aside-step-body {
  flex: 1;
  min-width: 0;
}

.flow-aside-node {
  font-size: 0.8125rem;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 0.35rem;
}

.flow-aside-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
}

.flow-chip {
  font-size: 0.6875rem;
  padding: 0.25rem 0.45rem;
  border-radius: 0.35rem;
  border: 1px solid var(--border-light);
  max-width: 100%;
  word-break: break-word;
}

.flow-chip--pending {
  background: rgba(34, 211, 238, 0.12);
  border-color: rgba(34, 211, 238, 0.35);
  color: var(--primary-light);
}

.flow-chip--ok {
  background: rgba(34, 197, 94, 0.1);
  border-color: rgba(34, 197, 94, 0.28);
  color: var(--success);
}

.flow-chip--reject {
  background: rgba(239, 68, 68, 0.1);
  border-color: rgba(239, 68, 68, 0.3);
  color: var(--danger);
}

.flow-chip--muted {
  background: var(--card-bg-light);
  color: var(--text-muted);
}

.timeline--aside .tl-item {
  padding-bottom: 0.85rem;
}

.timeline--aside .tl-comment {
  font-size: 0.75rem;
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

.detail-spin {
  min-height: 14rem;
  display: flex;
  align-items: center;
  justify-content: center;
}

.detail-err {
  margin: 0;
  color: var(--danger);
  font-size: 0.875rem;
}

.detail-head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
  padding: 1.25rem 1.35rem;
  border-radius: 1rem;
  margin-bottom: 1rem;
}

.detail-head-main {
  flex: 1;
  min-width: 0;
}

.detail-title {
  margin: 0 0 0.5rem;
  font-size: 1.25rem;
  font-weight: 600;
  color: var(--text-primary);
  line-height: 1.35;
  word-break: break-word;
}

.detail-title-input {
  margin-bottom: 0.5rem;
  max-width: 100%;
}

.detail-meta {
  margin: 0;
  font-size: 0.8125rem;
  color: var(--text-muted);
}

.detail-head-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
}

.d-badge {
  font-size: 0.6875rem;
  font-weight: 600;
  padding: 0.25rem 0.55rem;
  border-radius: 0.375rem;
}

.d-badge--ok {
  color: var(--success);
  background: rgba(34, 197, 94, 0.12);
  border: 1px solid rgba(34, 197, 94, 0.25);
}

.d-badge--progress {
  color: var(--primary-light);
  background: rgba(34, 211, 238, 0.1);
  border: 1px solid rgba(34, 211, 238, 0.28);
}

.d-badge--reject {
  color: var(--danger);
  background: rgba(239, 68, 68, 0.1);
  border: 1px solid rgba(239, 68, 68, 0.28);
}

.d-badge--withdraw {
  color: var(--text-muted);
  background: rgba(148, 163, 184, 0.08);
  border: 1px solid var(--border-light);
}

.d-badge--muted {
  color: var(--text-secondary);
  background: var(--card-bg-light);
  border: 1px solid var(--border-light);
}

.detail-section {
  padding: 1.25rem 1.35rem;
  border-radius: 1rem;
  margin-bottom: 1rem;
}

.detail-h2 {
  margin: 0 0 1rem;
  font-size: 0.9375rem;
  font-weight: 600;
  color: var(--text-primary);
}

.kv {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.875rem;
}

.kv th,
.kv td {
  border-bottom: 1px solid var(--border-light);
  padding: 0.65rem 0;
  text-align: left;
  vertical-align: top;
}

.kv th {
  width: 8rem;
  color: var(--text-muted);
  font-weight: 500;
}

.kv td {
  color: var(--text-primary);
  word-break: break-word;
}

.edit-fields {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.edit-field {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.edit-label,
.field-label {
  font-size: 0.8125rem;
  color: var(--text-secondary);
}

.field-block {
  margin-bottom: 1rem;
}

.row-line {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
}

.hint {
  margin: 0 0 0.75rem;
  font-size: 0.8125rem;
  color: var(--text-muted);
}

.btn-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.cc-list {
  margin: 0;
  padding: 0;
  list-style: none;
}

.cc-item {
  font-size: 0.8125rem;
  color: var(--text-secondary);
  padding: 0.35rem 0;
  border-bottom: 1px solid var(--border-light);
}

.cc-item:last-child {
  border-bottom: none;
}

.timeline {
  list-style: none;
  padding: 0;
  margin: 0;
}

.tl-item {
  display: flex;
  gap: 0.85rem;
  padding-bottom: 1.1rem;
  position: relative;
}

.tl-item:not(:last-child)::before {
  content: '';
  position: absolute;
  left: 5px;
  top: 16px;
  bottom: 0;
  width: 2px;
  background: linear-gradient(180deg, var(--primary) 0%, transparent 100%);
  opacity: 0.35;
  border-radius: 1px;
}

.tl-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: var(--primary);
  margin-top: 3px;
  flex-shrink: 0;
  box-shadow: 0 0 0 3px rgba(34, 211, 238, 0.2);
}

.tl-body {
  flex: 1;
  min-width: 0;
}

.tl-line1 {
  font-size: 0.875rem;
  color: var(--text-primary);
}

.tl-action,
.tl-node {
  color: var(--text-muted);
  font-weight: 400;
}

.tl-time {
  font-size: 0.75rem;
  color: var(--text-muted);
  margin-top: 0.2rem;
}

.tl-comment {
  margin-top: 0.45rem;
  padding: 0.5rem 0.65rem;
  border-radius: 0.5rem;
  background: var(--card-bg-light);
  border: 1px solid var(--border-light);
  font-size: 0.8125rem;
  color: var(--text-secondary);
}

:deep(.detail-title-input .n-input) {
  font-size: 1.125rem !important;
  font-weight: 600 !important;
}

:deep(.detail-section .n-input),
:deep(.detail-section .n-base-selection) {
  background: var(--card-bg-light) !important;
  border: 1px solid var(--border-light) !important;
  border-radius: 0.65rem !important;
}

:deep(.detail-section .n-input__input-el),
:deep(.detail-section .n-base-selection-label) {
  color: var(--text-primary) !important;
}
</style>
