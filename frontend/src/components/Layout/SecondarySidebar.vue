<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import {
  BookUser,
  FilePlus2,
  FolderTree,
  Inbox,
  CheckCircle2,
  Mail,
  Send,
  GitBranch,
  LayoutTemplate,
  ScrollText,
} from 'lucide-vue-next'
import { useNotificationsStore } from '../../stores/notifications'

const route = useRoute()
const notifications = useNotificationsStore()

type InstancesView = 'created' | 'todo' | 'done' | 'cc'

function instancesActive(view: InstancesView) {
  if (route.name !== 'instances') return false
  const q = route.query.view as string | undefined
  if (view === 'created') {
    return q === undefined || q === '' || q === 'created'
  }
  return q === view
}

/** 发起申请：模板列表或新建页 */
const initiateActive = computed(
  () => route.name === 'templates' || route.name === 'instance-new',
)

const flowDesignActive = computed(() => route.name === 'flow-design')

const templateManagementActive = computed(() => route.name === 'template-management')

const prdFlowCategoryPrototypeActive = computed(
  () => route.name === 'prd-flow-category-prototype',
)

const prdAddressBookPrototypeActive = computed(
  () => route.name === 'prd-address-book-prototype',
)

const todoBadge = computed(() => {
  const n = notifications.unreadCount
  return n > 99 ? '99+' : n > 0 ? String(n) : ''
})
</script>

<template>
  <aside
    class="secondary-side glass flex w-[11.5rem] shrink-0 flex-col gap-3 border-r border-[var(--border-light)] px-2.5 py-4 md:w-[12.5rem]"
    aria-label="操作与筛选"
  >
    <RouterLink
      to="/templates"
      class="sec-item"
      :class="{ 'sec-item--active': initiateActive }"
    >
      <FilePlus2 class="sec-ic h-4 w-4" aria-hidden="true" />
      <span class="sec-item-text">发起申请</span>
    </RouterLink>

    <div class="sec-group">
      <p class="sec-group-label">我收到的</p>
      <RouterLink
        to="/instances?view=todo"
        class="sec-item"
        :class="{ 'sec-item--active': instancesActive('todo') }"
      >
        <Inbox class="sec-ic h-4 w-4" aria-hidden="true" />
        <span class="sec-item-text">待处理</span>
        <span v-if="todoBadge" class="sec-badge">{{ todoBadge }}</span>
      </RouterLink>
      <RouterLink
        to="/instances?view=done"
        class="sec-item"
        :class="{ 'sec-item--active': instancesActive('done') }"
      >
        <CheckCircle2 class="sec-ic h-4 w-4" aria-hidden="true" />
        <span class="sec-item-text">已处理</span>
      </RouterLink>
      <RouterLink
        to="/instances?view=cc"
        class="sec-item"
        :class="{ 'sec-item--active': instancesActive('cc') }"
      >
        <Mail class="sec-ic h-4 w-4" aria-hidden="true" />
        <span class="sec-item-text">抄送我的</span>
      </RouterLink>
    </div>

    <div class="sec-group">
      <p class="sec-group-label">我发起的</p>
      <RouterLink
        to="/instances?view=created"
        class="sec-item"
        :class="{ 'sec-item--active': instancesActive('created') }"
      >
        <Send class="sec-ic h-4 w-4" aria-hidden="true" />
        <span class="sec-item-text">已提交</span>
      </RouterLink>
    </div>

    <div class="sec-divider" />

    <RouterLink
      to="/flow-design"
      class="sec-item"
      :class="{ 'sec-item--active': flowDesignActive }"
    >
      <GitBranch class="sec-ic h-4 w-4" aria-hidden="true" />
      <span class="sec-item-text">流程设计</span>
    </RouterLink>
    <RouterLink
      to="/template-management"
      class="sec-item"
      :class="{ 'sec-item--active': templateManagementActive }"
    >
      <LayoutTemplate class="sec-ic h-4 w-4" aria-hidden="true" />
      <span class="sec-item-text">模板管理</span>
    </RouterLink>
    <RouterLink
      to="/audit-logs"
      class="sec-item"
      :class="{ 'sec-item--active': route.name === 'audit-logs' }"
    >
      <ScrollText class="sec-ic h-4 w-4" aria-hidden="true" />
      <span class="sec-item-text">审计日志</span>
    </RouterLink>

    <div class="sec-group sec-group--prd">
      <p class="sec-group-label">PRD 原型</p>
      <RouterLink
        to="/prd/flow-category-prototype"
        class="sec-item"
        :class="{ 'sec-item--active': prdFlowCategoryPrototypeActive }"
      >
        <FolderTree class="sec-ic h-4 w-4" aria-hidden="true" />
        <span class="sec-item-text">流程分类</span>
      </RouterLink>
      <div class="sec-prd-sub">
        <p class="sec-prd-sub-label">示例</p>
        <RouterLink
          to="/prd/address-book-prototype"
          class="sec-item sec-item--sub"
          :class="{ 'sec-item--active': prdAddressBookPrototypeActive }"
        >
          <BookUser class="sec-ic h-3.5 w-3.5" aria-hidden="true" />
          <span class="sec-item-text">通讯录</span>
        </RouterLink>
      </div>
    </div>
  </aside>
</template>

<style scoped>
/* 次级导航统一：未选中 = 半透明浅块 + 浅色字；选中 = 实心浅底 + 深色字（与原型一致） */
.sec-item {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.5rem 0.6rem;
  border-radius: 0.625rem;
  font-size: 0.8125rem;
  font-weight: 500;
  text-decoration: none;
  border: 1px solid rgba(255, 255, 255, 0.1);
  background: rgba(248, 250, 252, 0.1);
  color: rgba(248, 250, 252, 0.88);
  transition:
    background 0.15s ease,
    color 0.15s ease,
    border-color 0.15s ease;
}

.sec-item:hover {
  text-decoration: none;
  background: rgba(248, 250, 252, 0.16);
  border-color: rgba(255, 255, 255, 0.18);
  color: #fff;
}

.sec-item--active {
  background: rgba(248, 250, 252, 0.92);
  border-color: rgba(255, 255, 255, 0.42);
  color: #0f172a;
  font-weight: 600;
}

.sec-item--active:hover {
  text-decoration: none;
  background: rgba(248, 250, 252, 0.96);
  color: #0f172a;
}

.sec-ic {
  flex-shrink: 0;
  opacity: 0.92;
}

.sec-item--active .sec-ic {
  opacity: 1;
  color: inherit;
}

.sec-item-text {
  flex: 1;
  min-width: 0;
  text-align: left;
}

.sec-group {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.sec-group-label {
  margin: 0;
  padding: 0 0.25rem;
  font-size: 0.65rem;
  font-weight: 500;
  letter-spacing: 0.04em;
  color: var(--text-muted);
  text-transform: uppercase;
}

/* PRD 区块跟在审计日志后，与上方管理项略留间距 */
.sec-group--prd {
  margin-top: 0.15rem;
}

.sec-badge {
  min-width: 1.25rem;
  padding: 0 0.3rem;
  border-radius: 0.35rem;
  font-size: 0.65rem;
  font-weight: 700;
  line-height: 1.4;
  text-align: center;
  flex-shrink: 0;
  background: rgba(239, 68, 68, 0.28);
  color: #fecaca;
  border: 1px solid rgba(239, 68, 68, 0.4);
}

.sec-item--active .sec-badge {
  background: rgba(239, 68, 68, 0.14);
  color: #b91c1c;
  border-color: rgba(239, 68, 68, 0.35);
}

.sec-divider {
  height: 1px;
  margin: 0.15rem 0;
  background: var(--border-light);
}

/* PRD 子目录：缩进 + 左侧线，表示从属于「PRD 原型」 */
.sec-prd-sub {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
  margin-top: 0.1rem;
  padding-left: 0.45rem;
  border-left: 2px solid rgba(248, 250, 252, 0.22);
  margin-left: 0.35rem;
}

.sec-prd-sub-label {
  margin: 0;
  padding: 0 0.25rem;
  font-size: 0.6rem;
  font-weight: 500;
  letter-spacing: 0.06em;
  color: var(--text-muted);
  text-transform: uppercase;
  opacity: 0.9;
}

.sec-item--sub {
  padding: 0.42rem 0.55rem;
  font-size: 0.78rem;
}

.sec-item--sub .sec-ic {
  opacity: 0.88;
}
</style>
