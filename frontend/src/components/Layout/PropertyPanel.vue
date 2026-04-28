<script setup lang="ts">
import { watch } from 'vue'
import { useRoute } from 'vue-router'
import { NTabPane, NTabs } from 'naive-ui'
import { PanelRightClose, SlidersHorizontal, LayoutGrid, History } from 'lucide-vue-next'
import { useUIStore } from '../../stores/ui'
import { useFlowStore } from '../../stores/flow'
import FlowNodeProperties from '../Properties/FlowNodeProperties.vue'

const ui = useUIStore()
const route = useRoute()
const flow = useFlowStore()

function onTabUpdate(v: string | number) {
  if (v === 'properties' || v === 'controls' || v === 'history') {
    ui.setActivePanelTab(v)
  }
}

/** 流程设计页选中节点时自动切到「属性」标签 */
watch(
  () => [route.name, flow.selectedNodeId] as const,
  ([name, id]) => {
    if (name === 'flow-design' && id) {
      ui.setActivePanelTab('properties')
    }
  },
)
</script>

<template>
  <aside
    class="glass flex h-full min-h-0 shrink-0 flex-col border-l border-[var(--border-light)]"
    :style="{ width: `${ui.propertyPanelWidth}px` }"
  >
    <div
      class="flex h-14 shrink-0 items-center justify-between gap-2 border-b border-[var(--border-light)] px-4"
    >
      <span class="text-sm font-medium text-[var(--text-primary)]">属性面板</span>
      <button
        type="button"
        class="flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--border-light)] text-[var(--text-secondary)] transition hover:border-[var(--border-accent)] hover:text-[var(--primary)]"
        title="关闭属性面板"
        @click="ui.togglePropertyPanel()"
      >
        <PanelRightClose class="h-4 w-4" aria-hidden="true" />
      </button>
    </div>

    <NTabs
      :value="ui.activePanelTab"
      type="line"
      size="small"
      class="property-tabs min-h-0 flex-1 px-2 pt-2"
      pane-class="property-pane"
      @update:value="onTabUpdate"
    >
      <NTabPane name="properties">
        <template #tab>
          <span class="inline-flex items-center gap-1.5">
            <SlidersHorizontal class="h-3.5 w-3.5" aria-hidden="true" />
            属性
          </span>
        </template>
        <FlowNodeProperties v-if="route.name === 'flow-design'" />
        <div v-else class="panel-placeholder text-[var(--text-muted)]">
          <p class="m-0 text-sm leading-relaxed">
            在「流程设计」页选中节点后，可在此编辑节点名称与审批方式。表单控件属性将在表单设计器接入后展示。
          </p>
        </div>
      </NTabPane>
      <NTabPane name="controls">
        <template #tab>
          <span class="inline-flex items-center gap-1.5">
            <LayoutGrid class="h-3.5 w-3.5" aria-hidden="true" />
            控件
          </span>
        </template>
        <div class="panel-placeholder text-[var(--text-muted)]">
          <p class="m-0 text-sm leading-relaxed">
            表单控件库与字段属性将在此展示。当前为占位，便于布局联调。
          </p>
        </div>
      </NTabPane>
      <NTabPane name="history">
        <template #tab>
          <span class="inline-flex items-center gap-1.5">
            <History class="h-3.5 w-3.5" aria-hidden="true" />
            历史
          </span>
        </template>
        <div class="panel-placeholder text-[var(--text-muted)]">
          <p class="m-0 text-sm leading-relaxed">
            可在此查看与当前上下文相关的操作历史（与审计日志区分，侧重画布/模板编辑侧）。
          </p>
        </div>
      </NTabPane>
    </NTabs>
  </aside>
</template>

<style scoped>
.panel-placeholder {
  padding: 0.75rem 0.5rem 1rem;
}

:deep(.property-tabs.n-tabs) {
  display: flex;
  flex-direction: column;
  min-height: 0;
  height: 100%;
}

:deep(.property-tabs .n-tabs-nav) {
  flex-shrink: 0;
}

:deep(.property-tabs .n-tabs-pane-wrapper) {
  flex: 1;
  min-height: 0;
  overflow: auto;
}

:deep(.property-tabs .n-tab-pane) {
  height: 100%;
}
</style>
