<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { NSelect, NSpin } from 'naive-ui'
import type { SelectOption } from 'naive-ui'
import * as api from '../api/instances'
import type { InstanceOut } from '../types'
import type { InstanceListView } from '../api/instances'

const route = useRoute()

const list = ref<InstanceOut[]>([])
const loading = ref(true)
const err = ref('')

const filterStatus = ref<string>('all')
const filterTemplate = ref<string>('all')
const filterApplicant = ref<string>('all')
const filterDate = ref<string>('all')

const view = computed<InstanceListView>(() => {
  const v = route.query.view as string
  if (v === 'todo' || v === 'done' || v === 'created' || v === 'cc') return v
  return 'created'
})

async function load() {
  loading.value = true
  err.value = ''
  try {
    list.value = await api.listInstances({
      view: view.value,
      page: 1,
      page_size: 200,
      sort: 'updated_at_desc',
    })
  } catch {
    err.value = '加载失败'
  } finally {
    loading.value = false
  }
}

onMounted(load)
watch(view, () => {
  void load()
  filterStatus.value = 'all'
  filterTemplate.value = 'all'
  filterApplicant.value = 'all'
  filterDate.value = 'all'
})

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
  if (s === 'approved') return 'inst-badge--ok'
  if (s === 'in_progress') return 'inst-badge--progress'
  if (s === 'rejected') return 'inst-badge--reject'
  if (s === 'withdrawn') return 'inst-badge--withdraw'
  return 'inst-badge--muted'
}

function detailTo(item: InstanceOut) {
  const q = view.value === 'cc' ? { from: 'cc' } : {}
  return { path: `/instances/${item.id}`, query: q }
}

/** 列表主标题：姓名-流程名称（流程名取模板名，缺省时用申请标题） */
function processLine(item: InstanceOut) {
  const n = item.applicant?.name || '—'
  const flow = (item.template_name || '').trim() || (item.title || '').trim() || '流程'
  return `${n}-${flow}`
}

function clockOnly(iso: string | undefined) {
  if (!iso) return '—'
  try {
    return new Intl.DateTimeFormat('zh-CN', {
      hour: '2-digit',
      minute: '2-digit',
      hour12: false,
    }).format(new Date(iso))
  } catch {
    return iso.slice(11, 16)
  }
}

function ymd(iso: string | undefined) {
  if (!iso) return ''
  return iso.slice(0, 10)
}

function bodyDescription(item: InstanceOut) {
  const fd = item.form_data || {}
  const chunks: string[] = []
  for (const [, v] of Object.entries(fd)) {
    if (v == null) continue
    if (typeof v === 'string' && v.trim()) chunks.push(v.trim())
    else if (typeof v === 'number' || typeof v === 'boolean') chunks.push(String(v))
  }
  const s = chunks.join('；')
  if (!s) return '—'
  return s.length > 160 ? `${s.slice(0, 160)}…` : s
}

function attachmentLine(item: InstanceOut) {
  const fd = item.form_data || {}
  const att = fd.attachments ?? fd.attachment ?? fd['附件']
  if (att == null || att === '') return '无'
  if (typeof att === 'string') return att
  return JSON.stringify(att)
}

const statusOptions = computed<SelectOption[]>(() => [
  { label: '全部', value: 'all' },
  { label: '审批中', value: 'in_progress' },
  { label: '已通过', value: 'approved' },
  { label: '已驳回', value: 'rejected' },
  { label: '已撤回', value: 'withdrawn' },
])

const templateOptions = computed<SelectOption[]>(() => {
  const ids = [...new Set(list.value.map((i) => i.template_id))].sort((a, b) => a - b)
  const nameById = new Map<number, string>()
  for (const i of list.value) {
    const nm = (i.template_name || '').trim()
    if (nm) nameById.set(i.template_id, nm)
  }
  const opts: SelectOption[] = [{ label: '全部', value: 'all' }]
  for (const id of ids) {
    const nm = nameById.get(id)
    opts.push({ label: nm ? `${nm} (#${id})` : `模板 #${id}`, value: String(id) })
  }
  return opts
})

const applicantOptions = computed<SelectOption[]>(() => {
  const names = [
    ...new Set(
      list.value.map((i) => i.applicant?.name).filter((n): n is string => Boolean(n && n.trim())),
    ),
  ].sort()
  const opts: SelectOption[] = [{ label: '全部', value: 'all' }]
  for (const n of names) {
    opts.push({ label: n, value: n })
  }
  return opts
})

const dateOptions = computed<SelectOption[]>(() => {
  const dates = [...new Set(list.value.map((i) => ymd(i.updated_at)).filter(Boolean))].sort()
  const opts: SelectOption[] = [{ label: '全部', value: 'all' }]
  for (const d of dates) {
    opts.push({ label: d, value: d })
  }
  return opts
})

const filtered = computed(() => {
  let out = list.value
  if (filterStatus.value !== 'all') {
    out = out.filter((i) => i.status === filterStatus.value)
  }
  if (filterTemplate.value !== 'all') {
    out = out.filter((i) => String(i.template_id) === filterTemplate.value)
  }
  if (filterApplicant.value !== 'all') {
    out = out.filter((i) => (i.applicant?.name || '') === filterApplicant.value)
  }
  if (filterDate.value !== 'all') {
    out = out.filter((i) => ymd(i.updated_at) === filterDate.value)
  }
  return out
})
</script>

<template>
  <div class="inst-proto">
    <!-- 原型：次级侧栏已承担视图切换，主区仅筛选 + 列表 -->
    <div class="inst-filters">
      <NSelect
        v-model:value="filterStatus"
        class="inst-filter-select"
        :options="statusOptions"
        placeholder="审批状态"
        size="small"
      />
      <NSelect
        v-model:value="filterTemplate"
        class="inst-filter-select"
        :options="templateOptions"
        placeholder="模板名称"
        size="small"
      />
      <NSelect
        v-model:value="filterApplicant"
        class="inst-filter-select"
        :options="applicantOptions"
        placeholder="申请人"
        size="small"
      />
      <NSelect
        v-model:value="filterDate"
        class="inst-filter-select"
        :options="dateOptions"
        placeholder="处理日期"
        size="small"
      />
    </div>

    <NSpin v-if="loading" class="inst-spin" :show="loading" description="加载列表中…" />
    <p v-else-if="err" class="inst-err">{{ err }}</p>

    <div v-else class="inst-body">
      <div v-if="!list.length" class="inst-empty glass">暂无数据</div>
      <div v-else-if="!filtered.length" class="inst-empty glass">当前筛选条件下没有单据。</div>
      <ul v-else class="inst-card-list">
        <li v-for="item in filtered" :key="item.id" class="inst-card glass">
          <div class="inst-card-inner">
            <RouterLink :to="detailTo(item)" class="inst-card-link">
              <div class="inst-card-head">
                <span class="inst-process-name">{{ processLine(item) }}</span>
                <span class="inst-badge" :class="statusClass(item.status)">
                  {{ statusLabel(item.status) }}
                </span>
              </div>
              <div class="inst-card-time">{{ clockOnly(item.updated_at) }}</div>
              <div class="inst-field">
                <span class="inst-field-label">审批编号</span>
                <span class="inst-field-val">{{ item.instance_sn || '#' + item.id }}</span>
              </div>
              <div class="inst-field">
                <span class="inst-field-label">标题</span>
                <span class="inst-field-val">{{ item.title || '—' }}</span>
              </div>
              <div class="inst-field">
                <span class="inst-field-label">任务需求描述及内容</span>
                <span class="inst-field-val">{{ bodyDescription(item) }}</span>
              </div>
              <div class="inst-field">
                <span class="inst-field-label">附件</span>
                <span class="inst-field-val">{{ attachmentLine(item) }}</span>
              </div>
            </RouterLink>
            <div v-if="view === 'todo'" class="inst-card-actions">
              <RouterLink :to="detailTo(item)" class="proto-btn proto-btn--ghost">驳回</RouterLink>
              <RouterLink :to="detailTo(item)" class="proto-btn proto-btn--primary">同意</RouterLink>
            </div>
          </div>
        </li>
      </ul>
    </div>
  </div>
</template>

<style scoped>
.inst-proto {
  width: 100%;
  max-width: 56rem;
  margin: 0 auto;
}

.inst-filters {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.5rem;
  margin-bottom: 1rem;
}

@media (min-width: 768px) {
  .inst-filters {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}

:deep(.inst-filter-select.n-select) {
  width: 100%;
}

:deep(.inst-filter-select .n-base-selection) {
  background: var(--card-bg-light) !important;
  border: 1px solid var(--border-light) !important;
  border-radius: 0.35rem !important;
}

:deep(.inst-filter-select .n-base-selection-label) {
  color: var(--text-primary) !important;
  font-size: 0.75rem !important;
}

.inst-spin {
  min-height: 12rem;
  display: flex;
  align-items: center;
  justify-content: center;
}

.inst-err {
  margin: 0;
  color: var(--danger);
  font-size: 0.875rem;
}

.inst-empty {
  padding: 2rem 1rem;
  text-align: center;
  font-size: 0.875rem;
  color: var(--text-muted);
  border-radius: 0.35rem;
}

.inst-card-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.inst-card {
  border-radius: 0.7rem;
  border: 1px solid rgba(148, 163, 184, 0.38);
  background: rgba(30, 41, 59, 0.55);
  backdrop-filter: blur(10px);
  box-shadow:
    0 0 0 1px rgba(15, 23, 42, 0.4) inset,
    0 8px 28px -14px rgba(0, 0, 0, 0.55);
}

.inst-card-inner {
  display: flex;
  flex-wrap: wrap;
  align-items: stretch;
  gap: 0.75rem;
  padding: 1rem 1.05rem;
}

.inst-card-link {
  flex: 1;
  min-width: 0;
  text-decoration: none;
  color: inherit;
}

.inst-card-link:hover {
  text-decoration: none;
}

.inst-card-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.75rem;
  margin-bottom: 0.35rem;
}

.inst-process-name {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--text-primary);
  line-height: 1.35;
  word-break: break-word;
}

.inst-card-time {
  font-size: 0.75rem;
  color: var(--text-muted);
  margin-bottom: 0.5rem;
}

.inst-field {
  display: grid;
  grid-template-columns: 7.5rem minmax(0, 1fr);
  gap: 0.5rem;
  font-size: 0.75rem;
  margin-top: 0.35rem;
  align-items: baseline;
}

@media (max-width: 480px) {
  .inst-field {
    grid-template-columns: 1fr;
  }
}

.inst-field-label {
  color: var(--text-muted);
  flex-shrink: 0;
}

.inst-field-val {
  color: var(--text-secondary);
  word-break: break-word;
}

.inst-badge {
  flex-shrink: 0;
  font-size: 0.625rem;
  font-weight: 600;
  padding: 0.15rem 0.45rem;
  border-radius: 0.25rem;
}

.inst-badge--ok {
  color: var(--success);
  background: rgba(34, 197, 94, 0.12);
  border: 1px solid rgba(34, 197, 94, 0.25);
}

.inst-badge--progress {
  color: var(--primary-light);
  background: rgba(34, 211, 238, 0.1);
  border: 1px solid rgba(34, 211, 238, 0.28);
}

.inst-badge--reject {
  color: var(--danger);
  background: rgba(239, 68, 68, 0.1);
  border: 1px solid rgba(239, 68, 68, 0.28);
}

.inst-badge--withdraw {
  color: var(--text-muted);
  background: rgba(148, 163, 184, 0.08);
  border: 1px solid var(--border-light);
}

.inst-badge--muted {
  color: var(--text-secondary);
  background: var(--card-bg-light);
  border: 1px solid var(--border-light);
}

.inst-card-actions {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 0.35rem;
  padding-left: 0.25rem;
  border-left: 1px solid var(--border-light);
}

.proto-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 3.25rem;
  padding: 0.35rem 0.55rem;
  border-radius: 0.35rem;
  font-size: 0.75rem;
  font-weight: 500;
  text-decoration: none;
  border: 1px solid var(--border-light);
  transition:
    border-color 0.15s ease,
    background 0.15s ease;
}

.proto-btn:hover {
  text-decoration: none;
}

.proto-btn--ghost {
  color: var(--text-primary);
  background: rgba(248, 250, 252, 0.9);
}

.proto-btn--primary {
  color: var(--bg-darker);
  background: rgba(34, 197, 94, 0.85);
  border-color: rgba(34, 197, 94, 0.5);
}
</style>
