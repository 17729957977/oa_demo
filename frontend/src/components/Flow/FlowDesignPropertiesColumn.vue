<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { NButton, NForm, NFormItem, NInput, NSelect, NTabPane, NTabs, useMessage } from 'naive-ui'
import type { SelectOption } from 'naive-ui'
import * as catApi from '../../api/flowCategories'
import * as metaApi from '../../api/meta'
import FlowNodeProperties from '../Properties/FlowNodeProperties.vue'
import FormFieldProperties from '../Properties/FormFieldProperties.vue'
import FlowCategoryManageModal from './FlowCategoryManageModal.vue'
import { useAuthStore } from '../../stores/auth'
import { useFlowStore } from '../../stores/flow'
import { useFlowTemplateSettingsStore } from '../../stores/flowTemplateSettings'
import { useFormDesignerStore } from '../../stores/formDesigner'
import type { FlowCategoryOut } from '../../types'

const route = useRoute()
const flow = useFlowStore()
const formDesigner = useFormDesignerStore()
const settings = useFlowTemplateSettingsStore()
const auth = useAuthStore()
const message = useMessage()

const activeTab = ref<'properties' | 'flow'>('properties')
const categoryRows = ref<FlowCategoryOut[]>([])
const departmentOptions = ref<SelectOption[]>([])
const catModalShow = ref(false)

const templateId = computed(() => {
  const raw = route.query.templateId ?? route.query.id
  const n = Number(Array.isArray(raw) ? raw[0] : raw)
  return Number.isFinite(n) && n > 0 ? n : null
})

const propsTitle = computed(() => {
  if (flow.selectedNodeId) return '节点属性'
  if (formDesigner.selectedFieldId) return '控件属性'
  return '属性'
})

const categorySelectOptions = computed(() =>
  categoryRows.value.map((c) => ({ label: `${c.label}（${c.code}）`, value: c.code })),
)

const isAdmin = computed(() => !!auth.user?.is_admin)

async function loadCategories() {
  try {
    categoryRows.value = await catApi.fetchFlowCategories()
  } catch {
    message.error('加载流程分类失败')
  }
}

async function loadDepartments() {
  try {
    const list = await metaApi.fetchDepartments()
    departmentOptions.value = list.map((d) => ({ label: d, value: d }))
  } catch {
    message.error('加载部门列表失败')
  }
}

onMounted(() => {
  void loadCategories()
  void loadDepartments()
})

function onCategoryUpdated() {
  void loadCategories()
}
</script>

<template>
  <aside class="props-col">
    <NTabs
      v-model:value="activeTab"
      type="line"
      size="small"
      class="props-tabs"
      pane-class="props-pane"
    >
      <NTabPane name="properties" tab="属性">
        <p class="props-sub">{{ propsTitle }}</p>
        <div class="props-body">
          <FlowNodeProperties v-if="flow.selectedNodeId" />
          <FormFieldProperties v-else-if="formDesigner.selectedFieldId" />
          <p v-else class="props-empty">
            选中流程节点，或点击中间「流程信息填写」里的表单字段，即可在此编辑属性。下拉框、单选框、复选框可在「选项」列表中增删、排序。
          </p>
        </div>
      </NTabPane>
      <NTabPane name="flow" tab="流程设置">
        <div class="props-body flow-settings">
          <template v-if="!templateId">
            <p class="props-empty">
              未打开具体后端模板（缺少 templateId）。请通过带模板 ID 的编辑链接进入本页，以便配置整条流程；保存并发布后，该流程才会出现在「发起申请」中。
            </p>
          </template>
          <template v-else-if="!isAdmin">
            <p class="props-empty">仅管理员可修改流程名称、分类与可见部门。</p>
          </template>
          <NForm v-else label-placement="top" size="small" class="flow-form">
            <NFormItem label="流程名称">
              <NInput v-model:value="settings.flowName" placeholder="例如：技术Aj流程" />
            </NFormItem>
            <NFormItem label="流程分类">
              <div class="cat-actions">
                <NSelect
                  v-model:value="settings.categoryCode"
                  :options="categorySelectOptions"
                  placeholder="选择分类"
                  clearable
                  filterable
                  class="cat-select"
                />
                <NButton size="small" secondary @click="catModalShow = true">管理分类</NButton>
              </div>
            </NFormItem>
            <NFormItem label="谁可看">
              <p class="field-hint">不选表示全部部门可见；选择后仅所列部门的成员可在发起申请中看到该模板。</p>
              <NSelect
                v-model:value="settings.visibleDepartments"
                multiple
                :options="departmentOptions"
                placeholder="选择可见部门（可多选）"
                max-tag-count="responsive"
                filterable
              />
            </NFormItem>
          </NForm>
        </div>
      </NTabPane>
    </NTabs>

    <FlowCategoryManageModal v-model:show="catModalShow" @updated="onCategoryUpdated" />
  </aside>
</template>

<style scoped>
.props-col {
  display: flex;
  flex-direction: column;
  min-height: 0;
  height: 100%;
  padding: 0.65rem 0.6rem 0.85rem;
  overflow: hidden;
  border-radius: 0.75rem;
  border: 1px solid rgba(148, 163, 184, 0.35);
  background: rgba(255, 255, 255, 0.94);
}

.props-tabs {
  display: flex;
  flex-direction: column;
  min-height: 0;
  flex: 1;
}

.props-tabs :deep(.n-tabs-nav) {
  flex-shrink: 0;
}

.props-tabs :deep(.n-tabs-pane-wrapper) {
  flex: 1;
  min-height: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.props-tabs :deep(.n-tab-pane) {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.props-pane {
  padding-top: 0.35rem;
}

.props-sub {
  flex-shrink: 0;
  margin: 0 0 0.5rem;
  font-size: 0.8125rem;
  font-weight: 600;
  color: #334155;
}

.props-body {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  scrollbar-gutter: stable;
}

.props-empty {
  margin: 0;
  font-size: 0.8125rem;
  line-height: 1.55;
  color: #475569;
}

.flow-form :deep(.n-form-item-label) {
  font-weight: 600;
  color: #1e293b !important;
}

.field-hint {
  margin: 0 0 0.35rem;
  font-size: 0.75rem;
  line-height: 1.45;
  color: #64748b;
}

.cat-actions {
  display: flex;
  gap: 0.5rem;
  align-items: center;
  flex-wrap: wrap;
}

.cat-select {
  flex: 1;
  min-width: 8rem;
}

:deep(.flow-props),
:deep(.flow-props-empty) {
  padding-left: 0;
  padding-right: 0;
}

:deep(.hint) {
  color: #64748b;
}
</style>
