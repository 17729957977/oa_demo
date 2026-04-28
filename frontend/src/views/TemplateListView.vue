<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { NInput, NSpin } from 'naive-ui'
import { Search } from 'lucide-vue-next'
import * as api from '../api/templates'
import { useAuthStore } from '../stores/auth'
import type { TemplateOut } from '../types'

const auth = useAuthStore()
const list = ref<TemplateOut[]>([])
const loading = ref(true)
const err = ref('')
const query = ref('')

const isAdmin = computed(() => !!auth.user?.is_admin)

onMounted(async () => {
  try {
    if (auth.token && !auth.user) {
      try {
        await auth.loadMe()
      } catch {
        /* 未登录等由路由处理 */
      }
    }
    /** 发起申请只展示已发布模板（管理员也不例外，草稿在「模板管理」中维护） */
    list.value = await api.fetchTemplates()
  } catch {
    err.value = '加载模板失败'
  } finally {
    loading.value = false
  }
})

const filtered = computed(() => {
  const q = query.value.trim().toLowerCase()
  if (!q) return list.value
  return list.value.filter(
    (t) =>
      t.name.toLowerCase().includes(q) || (t.description || '').toLowerCase().includes(q),
  )
})

/** 按分类代码与模板 ID 排序；列表数据来自后端（仅已发布 + 当前用户可见） */
const displayList = computed(() => {
  const pool = [...filtered.value]
  pool.sort((a, b) => {
    const ca = a.category_code || '\uffff'
    const cb = b.category_code || '\uffff'
    if (ca !== cb) return ca.localeCompare(cb, 'zh-CN')
    return a.id - b.id
  })
  return pool
})
</script>

<template>
  <div class="tpl-page">
    <header class="tpl-head">
      <div class="tpl-head-text">
        <h1 class="tpl-title">发起申请</h1>
        <p class="tpl-sub">此处列表来自已在「流程设计」中发布并对你可见的模板；在此发起，而非在此定义流程。</p>
      </div>
      <div class="tpl-search">
        <NInput
          v-model:value="query"
          clearable
          placeholder="搜索模板名称或说明…"
          size="medium"
          class="tpl-search-input"
        >
          <template #prefix>
            <Search class="h-4 w-4 text-[var(--text-muted)]" aria-hidden="true" />
          </template>
        </NInput>
      </div>
    </header>

    <NSpin v-if="loading" class="tpl-spin" :show="loading" description="加载模板中…" />
    <p v-else-if="err" class="tpl-err">{{ err }}</p>

    <template v-else>
      <div v-if="!displayList.length" class="tpl-empty">
        <template v-if="list.length === 0 && !query.trim()">
          <p v-if="isAdmin" class="tpl-empty-main">
            暂无可发起的流程。请打开侧栏
            <RouterLink to="/template-management" class="tpl-empty-link">模板管理</RouterLink>
            ，使用「新建草稿模板」与「流程设计」编辑并<strong>发布</strong>后，已发布模板将出现在此处。
          </p>
          <p v-else class="tpl-empty-main">暂无可发起的流程，请联系管理员在流程设计中配置并发布模板。</p>
        </template>
        <p v-else class="tpl-empty-main">没有匹配的模板，试试其它关键词。</p>
      </div>
      <div v-else class="tpl-row">
        <RouterLink
          v-for="t in displayList"
          :key="t.id"
          :to="`/templates/${t.id}/new`"
          class="tpl-card tpl-card--process glass"
        >
          <div class="tpl-card-icon" aria-hidden="true">
            <span class="tpl-oa">OA</span>
          </div>
          <div class="tpl-card-body">
            <p v-if="t.category_label || t.category_code" class="tpl-card-cat">
              {{ t.category_label || t.category_code }}
            </p>
            <h2 class="tpl-card-title">{{ t.name }}</h2>
          </div>
        </RouterLink>
      </div>
    </template>
  </div>
</template>

<style scoped>
.tpl-page {
  width: 100%;
  max-width: none;
  margin: 0;
  padding-bottom: 2.5rem;
}

.tpl-head {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  margin-bottom: 1.75rem;
}

@media (min-width: 768px) {
  .tpl-head {
    flex-direction: row;
    align-items: flex-end;
    justify-content: space-between;
  }
}

.tpl-title {
  margin: 0 0 0.35rem;
  font-size: 1.375rem;
  font-weight: 600;
  letter-spacing: -0.02em;
  color: var(--text-primary);
}

.tpl-sub {
  margin: 0;
  font-size: 0.875rem;
  color: var(--text-muted);
}

.tpl-search {
  width: 100%;
  max-width: 22rem;
}

:deep(.tpl-search-input.n-input) {
  background: var(--card-bg-light) !important;
  border: 1px solid var(--border-light) !important;
  border-radius: 0.75rem !important;
}

:deep(.tpl-search-input .n-input__input-el) {
  color: var(--text-primary) !important;
}

.tpl-spin {
  min-height: 12rem;
  display: flex;
  align-items: center;
  justify-content: center;
}

.tpl-err {
  margin: 0;
  color: var(--danger);
  font-size: 0.875rem;
}

.tpl-empty {
  margin: 2rem 0 0;
  text-align: center;
  font-size: 0.875rem;
  color: var(--text-muted);
}

.tpl-empty-main {
  margin: 0;
  line-height: 1.65;
}

.tpl-empty-link {
  font-weight: 600;
  color: rgba(125, 211, 252, 0.95);
  text-decoration: underline;
  text-underline-offset: 2px;
}

.tpl-empty-link:hover {
  color: #fff;
}

.tpl-row {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 1rem;
  align-items: start;
}

.tpl-card-badge {
  margin: 0.35rem 0 0;
  font-size: 0.625rem;
  font-weight: 600;
  color: #fbbf24;
}

@media (max-width: 1024px) {
  .tpl-row {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 520px) {
  .tpl-row {
    grid-template-columns: 1fr;
  }
}

.tpl-card {
  display: flex;
  gap: 0.85rem;
  align-items: center;
  min-width: 0;
  padding: 1rem 1.1rem;
  border-radius: 0.75rem;
  text-decoration: none;
  color: inherit;
  transition:
    transform 0.2s ease,
    border-color 0.2s ease,
    box-shadow 0.2s ease;
}

.tpl-card--process {
  background: rgba(30, 41, 59, 0.72) !important;
  border: 1px solid rgba(148, 163, 184, 0.22) !important;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.04);
}

.tpl-card:hover {
  transform: translateY(-2px);
  border-color: rgba(249, 115, 22, 0.35) !important;
  text-decoration: none;
  box-shadow: 0 12px 36px -14px rgb(0 0 0 / 0.55);
}

.tpl-card-icon {
  flex-shrink: 0;
  width: 3rem;
  height: 3rem;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 0.65rem;
  background: linear-gradient(145deg, rgba(14, 165, 233, 0.35), rgba(59, 130, 246, 0.5));
  color: #fff;
  border: 1px solid rgba(125, 211, 252, 0.45);
  font-size: 0.75rem;
  font-weight: 800;
  letter-spacing: 0.02em;
}

.tpl-oa {
  line-height: 1;
}

.tpl-card-body {
  min-width: 0;
  flex: 1;
  display: flex;
  flex-direction: column;
}

.tpl-card-cat {
  margin: 0 0 0.25rem;
  font-size: 0.6875rem;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: none;
  color: rgba(125, 211, 252, 0.85);
}

.tpl-card-title {
  margin: 0;
  font-size: 0.9375rem;
  font-weight: 600;
  color: rgba(248, 250, 252, 0.96);
  line-height: 1.4;
  word-break: break-word;
}
</style>
