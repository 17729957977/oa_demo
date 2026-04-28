<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import {
  NButton,
  NForm,
  NFormItem,
  NInput,
  NSelect,
  NSpin,
  useDialog,
  useMessage,
} from 'naive-ui'
import type { SelectOption } from 'naive-ui'
import { storeToRefs } from 'pinia'
import * as catApi from '../api/flowCategories'
import * as metaApi from '../api/meta'
import * as tplApi from '../api/templates'
import FlowCategoryManageModal from '../components/Flow/FlowCategoryManageModal.vue'
import FlowNodeTimelineEditor from '../components/Flow/FlowNodeTimelineEditor.vue'
import FormDesignerPanel from '../components/Flow/FormDesignerPanel.vue'
import { useAddressBookStore } from '../stores/addressBook'
import { useAuthStore } from '../stores/auth'
import { useFlowStore } from '../stores/flow'
import { useFlowTemplateSettingsStore } from '../stores/flowTemplateSettings'
import { useFormDesignerStore } from '../stores/formDesigner'
import { useUIStore } from '../stores/ui'
import type { FlowCategoryOut, TemplateOut } from '../types'
import { canvasStateFromFlowJson, designerFieldsFromFormSchema } from '../utils/templateDesignSync'

const auth = useAuthStore()
const route = useRoute()
const message = useMessage()
const dialog = useDialog()
const flow = useFlowStore()
const form = useFormDesignerStore()
const flowSettings = useFlowTemplateSettingsStore()
const addressBook = useAddressBookStore()
const ui = useUIStore()

const { flowName, categoryCode, visibleDepartments } = storeToRefs(flowSettings)

const list = ref<TemplateOut[]>([])
const loading = ref(true)
const loadingTpl = ref(false)
const saving = ref(false)
const deleting = ref(false)
const selectedId = ref<number | null>(null)
const tplPublished = ref(false)

const categoryRows = ref<FlowCategoryOut[]>([])
const departmentOptions = ref<SelectOption[]>([])
const catModalShow = ref(false)

const isAdmin = computed(() => !!auth.user?.is_admin)

const categorySelectOptions = computed(() =>
  categoryRows.value.map((c) => ({ label: `${c.label}（${c.code}）`, value: c.code })),
)

const groupedTemplates = computed(() => {
  const map = new Map<string, TemplateOut[]>()
  for (const t of list.value) {
    const key = t.category_label || t.category_code || '未分类'
    if (!map.has(key)) map.set(key, [])
    map.get(key)!.push(t)
  }
  const keys = [...map.keys()].sort((a, b) => a.localeCompare(b, 'zh-CN'))
  return keys.map((label) => ({
    label,
    items: (map.get(label) ?? []).slice().sort((a, b) => a.name.localeCompare(b.name, 'zh-CN')),
  }))
})

const selectedTemplate = computed(() => list.value.find((t) => t.id === selectedId.value) ?? null)

function extractErrorDetail(err: unknown): string {
  const ax = err as { response?: { data?: { detail?: unknown } } }
  const d = ax?.response?.data?.detail
  if (typeof d === 'string') return d
  if (Array.isArray(d))
    return d
      .map((x) => (typeof x === 'object' && x && 'msg' in x ? String((x as { msg: string }).msg) : String(x)))
      .join('；')
  return '操作失败'
}

function clearSelectionState() {
  flowSettings.reset()
  form.setFields([])
  flow.resetEmpty()
  tplPublished.value = false
}

async function loadTemplateSettings(id: number) {
  loadingTpl.value = true
  try {
    const t = await tplApi.fetchTemplate(id)
    const i = list.value.findIndex((x) => x.id === id)
    if (i >= 0) list.value[i] = t
    flowSettings.applyFromTemplate(t)
    tplPublished.value = t.is_published
    form.setFields(designerFieldsFromFormSchema(t.form_schema))
    flow.importGraph(canvasStateFromFlowJson(t.flow_json))
  } catch {
    message.error('加载模板失败（无权限或模板不存在）')
    selectedId.value = null
    clearSelectionState()
  } finally {
    loadingTpl.value = false
  }
}

async function selectTemplate(t: TemplateOut) {
  selectedId.value = t.id
  await loadTemplateSettings(t.id)
}

async function loadCategories() {
  try {
    categoryRows.value = await catApi.fetchFlowCategories()
  } catch {
    message.error('加载流程分类失败')
  }
}

async function loadDepartments() {
  try {
    const names = await metaApi.fetchDepartments()
    departmentOptions.value = names.map((d) => ({ label: d, value: d }))
  } catch {
    message.error('加载部门列表失败')
  }
}

async function loadList() {
  loading.value = true
  try {
    if (auth.token && !auth.user) {
      try {
        await auth.loadMe()
      } catch {
        /* 由路由处理 */
      }
    }
    list.value = await tplApi.fetchTemplates({ all: !!auth.user?.is_admin })

    const q = route.query.select
    const raw = Array.isArray(q) ? q[0] : q
    const want = Number(raw)
    if (Number.isFinite(want) && want > 0) {
      const hit = list.value.find((t) => t.id === want)
      if (hit) {
        await selectTemplate(hit)
      } else if (isAdmin.value) {
        try {
          const t = await tplApi.fetchTemplate(want)
          list.value = [...list.value, t].sort((a, b) => a.id - b.id)
          await selectTemplate(t)
        } catch {
          selectedId.value = null
          clearSelectionState()
        }
      } else {
        selectedId.value = null
        clearSelectionState()
      }
    } else if (list.value.length && !selectedId.value) {
      await selectTemplate(list.value[0])
    } else if (selectedId.value && !list.value.some((t) => t.id === selectedId.value)) {
      selectedId.value = null
      clearSelectionState()
    } else if (!list.value.length) {
      selectedId.value = null
      clearSelectionState()
    }
  } catch {
    message.error('加载模板列表失败')
    list.value = []
    clearSelectionState()
  } finally {
    loading.value = false
  }
}

/** 模板管理页的「发布」：将流程设置写回服务端（名称、分类、谁可见），不改变是否已对外发布状态 */
async function onPublishSettings() {
  if (!selectedId.value) {
    message.warning('请先选择一个模板。')
    return
  }
  if (!isAdmin.value) {
    message.error('需要管理员账号才能更新流程设置')
    return
  }
  const name = flowName.value.trim()
  if (!name) {
    message.warning('流程名称不能为空')
    return
  }
  saving.value = true
  try {
    const t = await tplApi.patchTemplate(selectedId.value, {
      name,
      category_code: categoryCode.value,
      visible_departments: [...visibleDepartments.value],
    })
    const i = list.value.findIndex((x) => x.id === t.id)
    if (i >= 0) list.value[i] = t
    else list.value.push(t)
    flowSettings.applyFromTemplate(t)
    tplPublished.value = t.is_published
    message.success('已更新当前模板的流程设置')
  } catch (e) {
    message.error(extractErrorDetail(e))
  } finally {
    saving.value = false
  }
}

function promptDeleteTemplate() {
  if (!selectedId.value || !isAdmin.value || !selectedTemplate.value) return
  const id = selectedId.value
  const nm = flowName.value.trim() || selectedTemplate.value.name
  dialog.warning({
    title: '删除模板',
    content: `确定删除「${nm}」？将同时删除基于该模板产生的申请单、任务与相关数据，且不可恢复。`,
    positiveText: '删除',
    negativeText: '取消',
    onPositiveClick: () => onDeleteTemplateConfirm(id),
  })
}

async function onDeleteTemplateConfirm(id: number) {
  deleting.value = true
  try {
    await tplApi.deleteTemplate(id)
    list.value = list.value.filter((t) => t.id !== id)
    const wasSelected = selectedId.value === id
    if (wasSelected) {
      selectedId.value = null
      clearSelectionState()
      if (list.value.length) {
        await selectTemplate(list.value[0])
      }
    }
    message.success('已删除模板')
    return true
  } catch (e) {
    message.error(extractErrorDetail(e))
    return false
  } finally {
    deleting.value = false
  }
}

function onCategoryUpdated() {
  void loadCategories()
  void loadList()
}

const creatingDraft = ref(false)

async function onCreateDraftTemplate() {
  if (!isAdmin.value) return
  creatingDraft.value = true
  try {
    const t = await tplApi.createTemplate({
      name: `新建流程 ${new Date().toLocaleString('zh-CN', { hour12: false })}`,
      is_published: false,
    })
    await loadList()
    const hit = list.value.find((x) => x.id === t.id)
    if (hit) await selectTemplate(hit)
    message.success('已创建草稿模板，可点击「流程设计」编辑')
  } catch (e) {
    message.error(extractErrorDetail(e))
  } finally {
    creatingDraft.value = false
  }
}

watch(
  () => route.query.select,
  () => {
    void loadList()
  },
)

onMounted(() => {
  void addressBook.ensureLoaded()
  ui.propertyPanelOpen = false
  void loadCategories()
  void loadDepartments()
  void loadList()
})
</script>

<template>
  <div class="tm-page flex h-full min-h-0 w-full flex-1 flex-col gap-3">
    <div class="tm-head flex flex-shrink-0 flex-wrap items-start justify-between gap-3">
      <div class="min-w-0">
        <h2 class="tm-title">模板管理</h2>
        <p class="tm-desc">
          选择模板后可查看表单与节点（只读）。修改名称、分类与谁可见后，点击「发布」将设置保存到当前模板；是否出现在「发起申请」由流程设计页的发布决定。
        </p>
      </div>
      <div class="tm-actions flex flex-shrink-0 flex-wrap gap-2">
        <NButton v-if="isAdmin" secondary :loading="creatingDraft" @click="onCreateDraftTemplate">
          新建草稿模板
        </NButton>
        <NButton
          v-if="isAdmin"
          type="primary"
          :loading="saving"
          :disabled="loadingTpl || !selectedId"
          @click="onPublishSettings"
        >
          发布
        </NButton>
      </div>
    </div>

    <NSpin v-if="loading" class="tm-spin" :show="loading" description="加载中…" />

    <div v-else class="tm-grid-wrap min-h-0 flex-1">
      <NSpin class="tm-grid-spin" :show="loadingTpl" description="加载模板…">
        <div class="tm-grid">
          <aside class="tm-col tm-col--dir glass" aria-label="流程模版目录">
            <h2 class="tm-col-title">流程模版目录</h2>
            <p v-if="!list.length" class="tm-list-empty">
              暂无模板。{{
                isAdmin ? '请点击右上角「新建草稿模板」创建；勿反复从侧栏进入空的流程设计页。' : '请联系管理员配置。'
              }}
            </p>
            <div v-else class="tm-groups">
              <section v-for="g in groupedTemplates" :key="g.label" class="tm-group">
                <h3 class="tm-group-title">{{ g.label }}</h3>
                <ul class="tm-items">
                  <li v-for="t in g.items" :key="t.id">
                    <button
                      type="button"
                      class="tm-item"
                      :class="{ 'tm-item--active': selectedId === t.id }"
                      @click="selectTemplate(t)"
                    >
                      <span class="tm-item-name">{{ t.name }}</span>
                      <span v-if="isAdmin && !t.is_published" class="tm-item-badge">未发布</span>
                    </button>
                  </li>
                </ul>
              </section>
            </div>
          </aside>

          <div class="tm-col tm-col--form" :class="{ 'tm-col--dim': !selectedTemplate }">
            <h2 class="tm-col-title tm-flow-heading">流程信息（查看）</h2>
            <FormDesignerPanel read-only hide-built-in-title class="tm-form-panel" />
          </div>

          <div class="tm-col tm-col--flow" :class="{ 'tm-col--dim': !selectedTemplate }">
            <h2 class="tm-col-title tm-flow-heading">流程节点（查看）</h2>
            <div class="tm-flow-timeline">
              <FlowNodeTimelineEditor read-only />
            </div>
          </div>

          <section class="tm-col tm-col--settings glass" aria-label="流程设置">
            <template v-if="!selectedTemplate">
              <h2 class="tm-col-title">流程设置</h2>
              <p class="tm-detail-empty">请从左侧目录选择一个模板，以查看并维护其设置。</p>
            </template>
            <template v-else>
              <div class="tm-settings-top">
                <div>
                  <h2 class="tm-col-title tm-settings-title">流程设置</h2>
                  <p class="tm-detail-meta">
                    模板 ID {{ selectedTemplate.id }}
                    <span v-if="tplPublished" class="tm-pub">· 已发布</span>
                    <span v-else class="tm-draft">· 未发布</span>
                  </p>
                </div>
                <RouterLink
                  class="tm-flow-design-btn"
                  :to="{ path: '/flow-design', query: { templateId: String(selectedTemplate.id) } }"
                >
                  流程设计
                </RouterLink>
              </div>

              <p class="tm-hint-block">
                中间两列为只读预览；编辑表单与节点请点「流程设计」。修改右侧设置后点右上角「发布」写回服务器。
              </p>

              <template v-if="!isAdmin">
                <p class="tm-readonly">仅管理员可修改流程设置；你仍可打开「流程设计」查看布局（保存需管理员权限）。</p>
              </template>

              <NForm label-placement="top" size="medium" class="tm-form" :disabled="!isAdmin">
                <NFormItem label="流程名称">
                  <NInput v-model:value="flowName" placeholder="例如：技术审批流程" />
                </NFormItem>
                <NFormItem label="流程分类">
                  <div class="tm-cat-row">
                    <NSelect
                      v-model:value="categoryCode"
                      :options="categorySelectOptions"
                      placeholder="选择分类"
                      clearable
                      filterable
                      class="tm-cat-select"
                    />
                    <NButton v-if="isAdmin" secondary @click="catModalShow = true">管理分类</NButton>
                  </div>
                </NFormItem>
                <NFormItem label="谁可看">
                  <p class="tm-hint">不选表示全部部门可见；选择后仅所列部门成员可在发起申请中看到该模板。</p>
                  <NSelect
                    v-model:value="visibleDepartments"
                    multiple
                    :options="departmentOptions"
                    placeholder="选择可见部门（可多选）"
                    max-tag-count="responsive"
                    filterable
                  />
                </NFormItem>
              </NForm>

              <div v-if="isAdmin" class="tm-delete-zone">
                <NButton
                  type="error"
                  secondary
                  block
                  :loading="deleting"
                  :disabled="saving || loadingTpl"
                  @click="promptDeleteTemplate"
                >
                  删除模板
                </NButton>
                <p class="tm-delete-hint">删除后不可恢复；若该模板下已有申请单，将一并清理。</p>
              </div>
            </template>
          </section>
        </div>
      </NSpin>
    </div>

    <FlowCategoryManageModal v-model:show="catModalShow" @updated="onCategoryUpdated" />
  </div>
</template>

<style scoped>
.tm-page {
  min-height: 0;
}

.tm-title {
  margin: 0 0 0.35rem;
  font-size: 1.0625rem;
  font-weight: 600;
  color: var(--text-primary);
}

.tm-desc {
  margin: 0;
  font-size: 0.8125rem;
  line-height: 1.55;
  color: var(--text-muted);
  max-width: 52rem;
}

.tm-spin {
  min-height: 12rem;
  display: flex;
  align-items: center;
  justify-content: center;
}

.tm-grid-wrap {
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.tm-grid-spin {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.tm-grid-spin :deep(.n-spin-content) {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.tm-grid {
  display: grid;
  grid-template-columns: 11.5rem minmax(0, 1fr) minmax(0, 1.1fr) 16.5rem;
  grid-template-rows: minmax(0, 1fr);
  gap: 0.65rem;
  align-items: stretch;
  flex: 1;
  min-height: 0;
}

@media (max-width: 1280px) {
  .tm-grid {
    grid-template-columns: 1fr 1fr;
    grid-auto-rows: minmax(12rem, auto);
  }

  .tm-col--dir {
    grid-column: 1 / -1;
    max-height: min(36vh, 16rem);
  }

  .tm-col--flow {
    grid-column: 1 / -1;
    min-height: min(42vh, 22rem);
  }

  .tm-col--settings {
    grid-column: 1 / -1;
  }
}

@media (max-width: 768px) {
  .tm-grid {
    grid-template-columns: 1fr;
  }
}

.tm-col-title {
  margin: 0 0 0.45rem;
  flex-shrink: 0;
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--text-primary);
}

.tm-settings-title {
  margin-bottom: 0.25rem;
}

.tm-col--dir {
  display: flex;
  flex-direction: column;
  min-height: 0;
  min-width: 0;
  border-radius: 0.75rem;
  border: 1px solid var(--border-light);
  padding: 0.65rem 0.65rem 0.5rem;
  overflow: hidden;
}

.tm-list-empty {
  margin: 0;
  font-size: 0.8125rem;
  color: var(--text-muted);
}

.tm-groups {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  scrollbar-gutter: stable;
}

.tm-group-title {
  margin: 0 0 0.35rem;
  font-size: 0.625rem;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--text-muted);
}

.tm-items {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.tm-item {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  text-align: left;
  padding: 0.4rem 0.5rem;
  border-radius: 0.5rem;
  border: 1px solid transparent;
  background: rgba(15, 23, 42, 0.25);
  color: rgba(248, 250, 252, 0.92);
  font-size: 0.75rem;
  cursor: pointer;
  transition:
    background 0.15s ease,
    border-color 0.15s ease;
}

.tm-item:hover {
  background: rgba(30, 41, 59, 0.55);
  border-color: rgba(148, 163, 184, 0.25);
}

.tm-item--active {
  background: rgba(14, 165, 233, 0.18);
  border-color: rgba(56, 189, 248, 0.45);
  font-weight: 600;
}

.tm-item-name {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tm-item-badge {
  flex-shrink: 0;
  font-size: 0.625rem;
  font-weight: 700;
  color: #fbbf24;
}

.tm-col--form {
  display: flex;
  flex-direction: column;
  min-height: 0;
  min-width: 0;
}

.tm-form-panel {
  flex: 1;
  min-height: 0;
  min-width: 0;
}

.tm-col--flow {
  display: flex;
  min-height: 0;
  min-width: 0;
  flex-direction: column;
  border-radius: 0.75rem;
  border: 1px solid rgba(148, 163, 184, 0.35);
  background: rgba(255, 255, 255, 0.94);
  padding: 0.65rem 0.65rem 0.5rem;
  overflow: hidden;
}

.tm-flow-heading {
  color: #0f172a;
}

.tm-flow-timeline {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.tm-flow-timeline :deep(.ftl) {
  flex: 1;
  min-height: 0;
}

.tm-col--dim {
  pointer-events: none;
  opacity: 0.5;
}

.tm-col--settings {
  display: flex;
  flex-direction: column;
  min-height: 0;
  min-width: 0;
  border-radius: 0.75rem;
  border: 1px solid var(--border-light);
  padding: 0.85rem 1rem 1rem;
  overflow: hidden;
  overflow-y: auto;
  scrollbar-gutter: stable;
}

.tm-settings-top {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.75rem;
  margin-bottom: 0.5rem;
}

.tm-flow-design-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0.45rem 1rem;
  font-size: 0.8125rem;
  font-weight: 600;
  border-radius: 0.5rem;
  text-decoration: none;
  color: #fff;
  background: rgba(14, 165, 233, 0.88);
  border: 1px solid rgba(56, 189, 248, 0.55);
  box-shadow: 0 2px 12px -4px rgba(14, 165, 233, 0.45);
  transition:
    background 0.15s ease,
    border-color 0.15s ease,
    transform 0.15s ease;
}

.tm-flow-design-btn:hover {
  background: rgba(2, 132, 199, 0.95);
  border-color: rgba(125, 211, 252, 0.65);
  color: #fff;
  transform: translateY(-1px);
}

.tm-detail-meta {
  margin: 0;
  font-size: 0.75rem;
  color: var(--text-muted);
}

.tm-pub {
  color: #86efac;
}

.tm-draft {
  color: #fcd34d;
}

.tm-detail-empty {
  margin: 0;
  font-size: 0.8125rem;
  color: var(--text-muted);
}

.tm-hint-block {
  margin: 0 0 1rem;
  font-size: 0.75rem;
  line-height: 1.5;
  color: var(--text-muted);
}

.tm-readonly {
  margin: 0 0 0.65rem;
  font-size: 0.75rem;
  line-height: 1.5;
  color: var(--text-muted);
}

.tm-form :deep(.n-form-item-label) {
  font-weight: 600;
  color: var(--text-primary) !important;
}

.tm-hint {
  margin: 0 0 0.35rem;
  font-size: 0.75rem;
  line-height: 1.45;
  color: var(--text-muted);
}

.tm-cat-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
}

.tm-cat-select {
  flex: 1;
  min-width: 10rem;
}

.tm-delete-zone {
  margin-top: 1.25rem;
  padding-top: 1rem;
  border-top: 1px solid rgba(148, 163, 184, 0.22);
}

.tm-delete-hint {
  margin: 0.5rem 0 0;
  font-size: 0.6875rem;
  line-height: 1.45;
  color: var(--text-muted);
}
</style>
