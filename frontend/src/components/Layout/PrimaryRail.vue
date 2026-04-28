<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import {
  Database,
  LayoutDashboard,
  BarChart3,
  Award,
  Map,
  ShieldCheck,
} from 'lucide-vue-next'

const route = useRoute()

type RailKey = 'data' | 'overview' | 'stats' | 'excellence' | 'threezone' | 'oa'

/** 业务均归入「OA 审批」模块，仅该项可导航 */
const oaModuleActive = computed(() => {
  const n = route.name
  return (
    n === 'templates' ||
    n === 'instance-new' ||
    n === 'instances' ||
    n === 'instance-detail' ||
    n === 'audit-logs' ||
    n === 'flow-design'
  )
})

const items: { key: RailKey; label: string }[] = [
  { key: 'data', label: '流程数据' },
  { key: 'overview', label: '综合看板' },
  { key: 'stats', label: '统计看板' },
  { key: 'excellence', label: '评优看板' },
  { key: 'threezone', label: '三区看板' },
  { key: 'oa', label: 'OA审批' },
]

const icons = {
  data: Database,
  overview: LayoutDashboard,
  stats: BarChart3,
  excellence: Award,
  threezone: Map,
  oa: ShieldCheck,
} as const
</script>

<template>
  <nav
    class="primary-rail glass flex w-[3.25rem] shrink-0 flex-col items-center gap-1 border-r border-[var(--border-light)] py-3"
    aria-label="模块导航"
  >
    <template v-for="item in items" :key="item.key">
      <RouterLink
        v-if="item.key === 'oa'"
        to="/templates"
        class="rail-link"
        :class="{ 'rail-link--active': oaModuleActive }"
        :title="item.label"
      >
        <component :is="icons[item.key]" class="rail-icon" aria-hidden="true" />
        <span class="rail-label">{{ item.label }}</span>
      </RouterLink>
      <button
        v-else
        type="button"
        class="rail-link rail-link--stub"
        :title="`${item.label}（未开放）`"
        disabled
      >
        <component :is="icons[item.key]" class="rail-icon rail-icon--muted" aria-hidden="true" />
        <span class="rail-label">{{ item.label }}</span>
      </button>
    </template>
  </nav>
</template>

<style scoped>
.primary-rail {
  z-index: 2;
}

.rail-link {
  display: flex;
  width: 100%;
  flex-direction: column;
  align-items: center;
  gap: 0.2rem;
  padding: 0.45rem 0.15rem;
  border: none;
  border-left: 3px solid transparent;
  background: transparent;
  color: var(--text-muted);
  text-decoration: none;
  cursor: pointer;
  transition:
    color 0.15s ease,
    background 0.15s ease,
    border-color 0.15s ease;
}

.rail-link:hover:not(:disabled) {
  color: var(--text-primary);
  background: var(--card-bg-light);
}

.rail-link--active {
  color: var(--primary);
  border-left-color: var(--primary);
  background: rgba(34, 211, 238, 0.08);
}

.rail-link--stub {
  cursor: not-allowed;
  opacity: 0.45;
}

.rail-icon {
  width: 1.125rem;
  height: 1.125rem;
  flex-shrink: 0;
}

.rail-icon--muted {
  opacity: 0.8;
}

.rail-label {
  font-size: 0.5625rem;
  line-height: 1.15;
  text-align: center;
  max-width: 100%;
  word-break: break-all;
}
</style>
