<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { useMessage } from 'naive-ui'
import FlowNodeTimelineEditor from '../components/Flow/FlowNodeTimelineEditor.vue'
import FlowToolbar from '../components/Flow/FlowToolbar.vue'
import FormDesignerPalette from '../components/Flow/FormDesignerPalette.vue'
import FormDesignerPanel from '../components/Flow/FormDesignerPanel.vue'
import FlowDesignPropertiesColumn from '../components/Flow/FlowDesignPropertiesColumn.vue'
import * as tplApi from '../api/templates'
import { useAddressBookStore } from '../stores/addressBook'
import { useAuthStore } from '../stores/auth'
import { useFlowStore } from '../stores/flow'
import { useFlowTemplateSettingsStore } from '../stores/flowTemplateSettings'
import { useFormDesignerStore } from '../stores/formDesigner'
import { useUIStore } from '../stores/ui'
import {
  buildFlowJsonFromCanvas,
  buildFormSchemaFromDesignerFields,
  canvasStateFromFlowJson,
  designerFieldsFromFormSchema,
} from '../utils/templateDesignSync'

const route = useRoute()
const flow = useFlowStore()
const form = useFormDesignerStore()
const ui = useUIStore()
const auth = useAuthStore()
const addressBook = useAddressBookStore()
const message = useMessage()
const flowSettings = useFlowTemplateSettingsStore()

const templateId = computed(() => {
  const raw = route.query.templateId ?? route.query.id
  const n = Number(Array.isArray(raw) ? raw[0] : raw)
  return Number.isFinite(n) && n > 0 ? n : null
})

const tplPublished = ref(true)
const loadingTpl = ref(false)
const saving = ref(false)

function extractErrorDetail(err: unknown): string {
  const ax = err as { response?: { data?: { detail?: unknown } } }
  const d = ax?.response?.data?.detail
  if (typeof d === 'string') return d
  if (Array.isArray(d)) return d.map((x) => (typeof x === 'object' && x && 'msg' in x ? String((x as { msg: string }).msg) : String(x))).join('；')
  return '操作失败'
}

async function loadTemplateIntoStores(id: number) {
  loadingTpl.value = true
  try {
    const t = await tplApi.fetchTemplate(id)
    flowSettings.applyFromTemplate(t)
    tplPublished.value = t.is_published
    form.setFields(designerFieldsFromFormSchema(t.form_schema))
    flow.importGraph(canvasStateFromFlowJson(t.flow_json))
  } catch {
    message.error('加载模板失败（无权限或模板不存在）')
    flowSettings.reset()
    form.setFields([])
    flow.dropLegacyStartNodes()
    if (flow.nodes.length === 0) flow.loadSample()
  } finally {
    loadingTpl.value = false
  }
}

onMounted(async () => {
  if (auth.token && !auth.user) {
    try {
      await auth.loadMe()
    } catch {
      /* router 会处理 */
    }
  }
  void addressBook.ensureLoaded()
  flow.dropLegacyStartNodes()
  if (templateId.value) {
    await loadTemplateIntoStores(templateId.value)
  } else if (auth.user?.is_admin) {
    /** 勿在每次进入时自动创建模板，否则侧栏反复点「流程设计」会产生大量未发布草稿 */
    flowSettings.reset()
    form.setFields([])
    flow.resetEmpty()
    tplPublished.value = false
  } else if (flow.nodes.length === 0) {
    flow.loadSample()
  }
  ui.propertyPanelOpen = false
})

async function onSave() {
  if (!templateId.value) {
    message.warning('缺少模板：请先到「模板管理」新建草稿或选择模板，再点「流程设计」进入（地址栏需带 templateId）')
    return
  }
  if (!auth.user?.is_admin) {
    message.error('需要管理员账号才能保存模板')
    return
  }
  saving.value = true
  try {
    const flowJson = buildFlowJsonFromCanvas(flow.nodes)
    const formSchema = buildFormSchemaFromDesignerFields(form.fields)
    const t = await tplApi.patchTemplate(templateId.value, {
      flow_json: flowJson,
      form_schema: formSchema,
      name: flowSettings.flowName.trim(),
      category_code: flowSettings.categoryCode,
      visible_departments: [...flowSettings.visibleDepartments],
    })
    flowSettings.applyFromTemplate(t)
    tplPublished.value = t.is_published
    message.success('已保存草稿，下次打开将延续当前设计')
  } catch (e) {
    message.error(extractErrorDetail(e))
  } finally {
    saving.value = false
  }
}

async function onPublish() {
  if (!templateId.value) {
    message.warning('缺少模板：请先到「模板管理」选择模板后再进入流程设计')
    return
  }
  if (!auth.user?.is_admin) {
    message.error('需要管理员账号才能发布模板')
    return
  }
  saving.value = true
  try {
    const flowJson = buildFlowJsonFromCanvas(flow.nodes)
    const formSchema = buildFormSchemaFromDesignerFields(form.fields)
    const t = await tplApi.patchTemplate(templateId.value, {
      flow_json: flowJson,
      form_schema: formSchema,
      name: flowSettings.flowName.trim(),
      category_code: flowSettings.categoryCode,
      visible_departments: [...flowSettings.visibleDepartments],
      is_published: true,
    })
    flowSettings.applyFromTemplate(t)
    tplPublished.value = true
    message.success('已发布；用户将在「发起申请」中看到并可使用该流程')
  } catch (e) {
    message.error(extractErrorDetail(e))
  } finally {
    saving.value = false
  }
}

</script>

<template>
  <div class="fd-page flex h-full min-h-0 w-full flex-1 flex-col gap-3">
    <div class="fd-head flex flex-shrink-0 flex-wrap items-start justify-between gap-3">
      <div class="min-w-0">
        <h2 class="fd-title">流程设计</h2>
        <p v-if="auth.user?.is_admin" class="fd-sub">
          「保存」将当前设计存为草稿，再次进入同一模板可继续编辑；「发布」后，用户在「发起申请」中可见并可发起。
        </p>
      </div>
      <div v-if="auth.user?.is_admin" class="fd-actions flex flex-shrink-0 flex-wrap gap-2">
        <button
          type="button"
          class="fd-btn fd-btn--outline"
          :disabled="saving || loadingTpl"
          @click="onSave"
        >
          保存
        </button>
        <button
          type="button"
          class="fd-btn fd-btn--publish"
          :disabled="saving || loadingTpl"
          @click="onPublish"
        >
          发布
        </button>
      </div>
    </div>

    <div
      v-if="auth.user?.is_admin && !templateId"
      class="fd-warn rounded-lg border border-amber-400/40 bg-amber-500/10 px-3 py-2 text-[0.8125rem] leading-relaxed text-amber-100"
    >
      当前未绑定模板，编辑内容<strong class="font-semibold">不会保存</strong>。请打开
      <RouterLink to="/template-management" class="fd-warn-link">模板管理</RouterLink>
      ，使用「新建草稿模板」后从左侧选中模板，再点「流程设计」进入本页（勿反复从侧栏直接进入流程设计，以免误以为已保存）。
    </div>

    <div class="fd-grid min-h-0 flex-1">
      <FormDesignerPalette class="fd-palette" />
      <FormDesignerPanel class="fd-form" />
      <div class="fd-flow-col">
        <h2 class="fd-flow-title">流程节点编辑</h2>
        <FlowToolbar class="fd-flow-toolbar" />
        <div class="fd-flow-timeline">
          <FlowNodeTimelineEditor />
        </div>
      </div>
      <FlowDesignPropertiesColumn class="fd-props" />
    </div>
  </div>
</template>

<style scoped>
.fd-page {
  /* 高度由壳层 flex 撑满视口剩余区域 */
  min-height: 0;
}

.fd-title {
  margin: 0 0 0.35rem;
  font-size: 1.0625rem;
  font-weight: 600;
  color: var(--text-primary);
}

.fd-sub {
  margin: 0;
  font-size: 0.75rem;
  line-height: 1.5;
  color: var(--text-muted);
  max-width: 46rem;
}

.fd-btn {
  padding: 0.4rem 0.85rem;
  border-radius: 0.5rem;
  font-size: 0.8125rem;
  font-weight: 500;
  cursor: pointer;
  border: 1px solid transparent;
  transition:
    border-color 0.15s ease,
    background 0.15s ease,
    color 0.15s ease;
}

.fd-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.fd-btn--outline {
  color: var(--text-primary);
  background: transparent;
  border-color: rgba(248, 250, 252, 0.35);
}

.fd-btn--outline:hover:not(:disabled) {
  border-color: var(--border-accent);
  color: var(--primary);
}

.fd-btn--publish {
  color: #fff;
  background: rgba(34, 197, 94, 0.85);
  border-color: rgba(34, 197, 94, 0.5);
}

.fd-btn--publish:hover:not(:disabled) {
  background: rgba(34, 197, 94, 1);
}

.fd-grid {
  display: grid;
  grid-template-columns: 11.5rem minmax(0, 1fr) minmax(0, 1.15fr) 16.5rem;
  grid-template-rows: minmax(0, 1fr);
  gap: 0.65rem;
  align-items: stretch;
  flex: 1;
  min-height: 0;
}

@media (max-width: 1280px) {
  .fd-grid {
    grid-template-columns: 1fr 1fr;
    grid-auto-rows: minmax(12rem, auto);
  }

  .fd-palette {
    grid-column: 1 / -1;
    min-height: 10rem;
    max-height: min(40vh, 16rem);
  }

  .fd-flow-col {
    grid-column: 1 / -1;
    min-height: min(50vh, 28rem);
  }
}

.fd-palette {
  min-height: 0;
  min-width: 0;
}

.fd-form {
  min-height: 0;
  min-width: 0;
}

.fd-flow-col {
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

.fd-flow-title {
  margin: 0 0 0.3rem;
  flex-shrink: 0;
  font-size: 0.875rem;
  font-weight: 600;
  color: #0f172a;
}

.fd-flow-toolbar {
  flex-shrink: 0;
  margin-bottom: 0.3rem;
}

.fd-flow-timeline {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.fd-flow-timeline :deep(.ftl) {
  flex: 1;
  min-height: 0;
}

.fd-props {
  min-height: 0;
  min-width: 0;
}

.fd-warn-link {
  color: #fde68a;
  text-decoration: underline;
  font-weight: 600;
}

.fd-warn-link:hover {
  color: #fef9c3;
}
</style>
