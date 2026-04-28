<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { RouterView, useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { useNotificationsStore } from '../stores/notifications'
import { useUIStore } from '../stores/ui'
import OaShell from '../components/Layout/AppLayout.vue'
import { PanelRight, PanelRightClose } from 'lucide-vue-next'

const auth = useAuthStore()
const notifications = useNotificationsStore()
const ui = useUIStore()

const NOTIFICATION_POLL_MS = 30_000
let notificationPollTimer: ReturnType<typeof setInterval> | undefined
const router = useRouter()
const route = useRoute()

const clock = ref(new Date())
const nowText = computed(() =>
  new Intl.DateTimeFormat('zh-CN', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    weekday: 'long',
    hour: '2-digit',
    minute: '2-digit',
  }).format(clock.value),
)

let clockTimer: ReturnType<typeof setInterval> | undefined

onMounted(() => {
  void notifications.fetchUnreadCount().catch(() => {})
  notificationPollTimer = setInterval(() => {
    void notifications.fetchUnreadCount().catch(() => {})
  }, NOTIFICATION_POLL_MS)
  clockTimer = setInterval(() => {
    clock.value = new Date()
  }, 30_000)
})

onUnmounted(() => {
  if (notificationPollTimer !== undefined) {
    clearInterval(notificationPollTimer)
    notificationPollTimer = undefined
  }
  if (clockTimer !== undefined) {
    clearInterval(clockTimer)
    clockTimer = undefined
  }
})

function logout() {
  auth.logout()
  router.push('/login')
}
</script>

<template>
  <div class="layout-root flex h-full min-h-0 flex-col">
    <!-- 原型：顶栏全宽，标题居中，右侧日期时间 -->
    <header class="global-head glass flex h-[3.25rem] shrink-0 items-center border-b border-[var(--border-light)] px-3 md:px-4">
      <div class="global-head-spacer flex-1" />

      <h1 class="global-title truncate px-2 text-center text-sm font-semibold tracking-wide text-[var(--text-primary)] md:text-base">
        东金技术流程管理系统
      </h1>

      <div class="global-head-spacer flex flex-1 items-center justify-end gap-2 md:gap-3">
        <time class="hidden text-xs text-[var(--text-muted)] sm:inline md:text-sm" :datetime="clock.toISOString()">
          {{ nowText }}
        </time>

        <button
          v-if="route.name !== 'flow-design'"
          type="button"
          class="header-icon-btn"
          :title="ui.propertyPanelOpen ? '关闭属性面板' : '打开属性面板'"
          :aria-pressed="ui.propertyPanelOpen"
          @click="ui.togglePropertyPanel()"
        >
          <PanelRightClose v-if="ui.propertyPanelOpen" class="h-4 w-4" aria-hidden="true" />
          <PanelRight v-else class="h-4 w-4" aria-hidden="true" />
          <span class="hidden lg:inline">属性</span>
        </button>

        <div class="notify-pill" title="通知">
          <span class="hidden text-xs text-[var(--text-secondary)] sm:inline">通知</span>
          <span
            v-if="notifications.unreadCount > 0"
            class="notify-dot"
            aria-label="有未读通知"
          />
        </div>

        <div class="user-pill hidden items-center gap-2 md:flex">
          <span class="max-w-[7rem] truncate text-xs text-[var(--text-secondary)] lg:max-w-[10rem] lg:text-sm">
            {{ auth.user?.name }}
          </span>
          <button type="button" class="btn-logout" @click="logout">退出</button>
        </div>
      </div>
    </header>

    <OaShell class="min-h-0 flex-1">
      <RouterView :key="route.fullPath" />
    </OaShell>
  </div>
</template>

<style scoped>
.global-head {
  border-radius: 0;
}

.global-title {
  max-width: min(42vw, 20rem);
  text-shadow: 0 0 24px rgba(34, 211, 238, 0.12);
}

@media (min-width: 768px) {
  .global-title {
    max-width: none;
  }
}

.header-icon-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
  padding: 0.4rem 0.6rem;
  border-radius: 0.65rem;
  font-size: 0.8125rem;
  color: var(--text-secondary);
  border: 1px solid var(--border-light);
  background: var(--card-bg-light);
  cursor: pointer;
  transition:
    color 0.15s ease,
    border-color 0.15s ease,
    background 0.15s ease;
}

.header-icon-btn:hover {
  color: var(--primary);
  border-color: var(--border-accent);
}

.notify-pill {
  display: flex;
  align-items: center;
  gap: 0.375rem;
  padding: 0.4rem 0.6rem;
  border-radius: 0.65rem;
  border: 1px solid var(--border-light);
  background: var(--card-bg-light);
}

.notify-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--danger);
  flex-shrink: 0;
}

.user-pill {
  padding-left: 0.5rem;
  border-left: 1px solid var(--border-light);
}

.btn-logout {
  padding: 0.3rem 0.55rem;
  border-radius: 0.45rem;
  font-size: 0.75rem;
  color: var(--text-secondary);
  border: 1px solid var(--border-light);
  background: transparent;
  cursor: pointer;
  transition:
    color 0.15s ease,
    border-color 0.15s ease;
}

.btn-logout:hover {
  color: var(--danger);
  border-color: rgba(239, 68, 68, 0.4);
}
</style>
