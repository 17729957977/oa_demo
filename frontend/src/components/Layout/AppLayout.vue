<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import PrimaryRail from './PrimaryRail.vue'
import SecondarySidebar from './SecondarySidebar.vue'
import PropertyPanel from './PropertyPanel.vue'
import { useUIStore } from '../../stores/ui'

const ui = useUIStore()
const route = useRoute()

/** 流程设计 / 模板管理：内嵌右侧栏，不显示全局属性抽屉 */
const showGlobalPropertyPanel = computed(
  () => ui.propertyPanelOpen && route.name !== 'flow-design' && route.name !== 'template-management',
)

/** 流程设计、模板管理：主区占满顶栏下剩余高度，多列纵向拉满 */
const workspaceFillHeight = computed(
  () => route.name === 'flow-design' || route.name === 'template-management',
)
</script>

<template>
  <div class="oa-frame flex min-h-0 w-full flex-1">
    <PrimaryRail />
    <SecondarySidebar />

    <!-- 主工作区：原型中外框 + 列表/表单内容 -->
    <div class="workspace-col flex min-h-0 min-w-0 flex-1 flex-col">
      <main
        class="main-scroll min-h-0 flex-1"
        :class="workspaceFillHeight ? 'main-scroll--flow-fill' : 'overflow-auto'"
      >
        <div
          class="workspace-frame"
          :class="{ 'workspace-frame--flow-fill': workspaceFillHeight }"
        >
          <slot />
        </div>
      </main>
    </div>

    <Transition name="property-panel">
      <PropertyPanel v-if="showGlobalPropertyPanel" />
    </Transition>
  </div>
</template>

<style scoped>
.main-scroll {
  scrollbar-gutter: stable;
}

.main-scroll--flow-fill {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  min-height: 0;
}

.workspace-frame.workspace-frame--flow-fill {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

/* 原型主内容区橙色细框：低透明度以保留当前玻璃风 */
.workspace-frame {
  min-height: 100%;
  padding: 0.75rem 1rem 1.5rem;
  margin: 0.5rem 0.75rem 0.75rem 0;
  border: 1px solid rgba(249, 115, 22, 0.28);
  border-radius: 0.35rem;
}

@media (min-width: 768px) {
  .workspace-frame {
    padding: 1rem 1.25rem 2rem;
    margin: 0.65rem 1rem 1rem 0;
  }
}

.property-panel-enter-active,
.property-panel-leave-active {
  transition:
    opacity 0.2s ease,
    transform 0.2s ease;
}

.property-panel-enter-from,
.property-panel-leave-to {
  opacity: 0;
  transform: translateX(12px);
}
</style>
