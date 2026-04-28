<script setup lang="ts">
/**
 * PRD 线框原型：流程分类管理（最多三级）。
 * 数据仅存在于内存，不与后端或 Pinia 业务 store 联动。
 */
import { computed, ref } from 'vue'
import {
  NAlert,
  NButton,
  NCard,
  NInput,
  NModal,
  NPopconfirm,
  NSpace,
  NTag,
  useMessage,
} from 'naive-ui'
import { FolderTree, Pencil, Plus, RotateCcw, Trash2 } from 'lucide-vue-next'

export interface PrdCatNode {
  id: string
  name: string
  children: PrdCatNode[]
}

const MAX_DEPTH = 3
const message = useMessage()

function rid(): string {
  return `prd_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`
}

function seedTree(): PrdCatNode[] {
  return [
    {
      id: rid(),
      name: '人事行政',
      children: [
        {
          id: rid(),
          name: '请假休假',
          children: [{ id: rid(), name: '年假', children: [] }],
        },
        { id: rid(), name: '用印申请', children: [] },
      ],
    },
    {
      id: rid(),
      name: '财务',
      children: [{ id: rid(), name: '费用报销', children: [] }],
    },
  ]
}

const roots = ref<PrdCatNode[]>(seedTree())

type FlatRow = { node: PrdCatNode; depth: number }

const flatRows = computed<FlatRow[]>(() => {
  const out: FlatRow[] = []
  function walk(list: PrdCatNode[], depth: number) {
    for (const n of list) {
      out.push({ node: n, depth })
      if (n.children.length) walk(n.children, depth + 1)
    }
  }
  walk(roots.value, 1)
  return out
})

const editOpen = ref(false)
const editName = ref('')
const editingId = ref<string | null>(null)

function openEdit(node: PrdCatNode) {
  editingId.value = node.id
  editName.value = node.name
  editOpen.value = true
}

function confirmEdit() {
  const id = editingId.value
  const name = editName.value.trim()
  if (!id || !name) {
    message.warning('请输入分类名称')
    return
  }
  const n = findNodeById(roots.value, id)
  if (!n) return
  n.name = name
  editOpen.value = false
  message.success('已更新（仅原型内存）')
}

function findNodeById(list: PrdCatNode[], id: string): PrdCatNode | null {
  for (const n of list) {
    if (n.id === id) return n
    const c = findNodeById(n.children, id)
    if (c) return c
  }
  return null
}

function removeFromParent(list: PrdCatNode[], id: string): boolean {
  const i = list.findIndex((n) => n.id === id)
  if (i !== -1) {
    list.splice(i, 1)
    return true
  }
  for (const n of list) {
    if (removeFromParent(n.children, id)) return true
  }
  return false
}

function addRoot() {
  roots.value.push({ id: rid(), name: '新一级分类', children: [] })
  message.info('已添加一级分类（未保存到服务器）')
}

function addChild(parent: PrdCatNode, parentDepth: number) {
  if (parentDepth >= MAX_DEPTH) {
    message.warning(`分类最深为 ${MAX_DEPTH} 级，无法再添加子类`)
    return
  }
  parent.children.push({ id: rid(), name: '新子分类', children: [] })
  message.info('已添加子分类（未保存到服务器）')
}

function onDelete(node: PrdCatNode) {
  removeFromParent(roots.value, node.id)
  message.success('已删除该节点及其下级（仅原型）')
}

function resetDemo() {
  roots.value = seedTree()
  message.success('已恢复示例数据')
}
</script>

<template>
  <div class="prd-fc">
    <header class="prd-fc-head">
      <div class="prd-fc-head-text">
        <h1 class="prd-fc-title">流程分类管理（PRD 原型）</h1>
        <p class="prd-fc-sub">
          模拟管理员维护「发起申请」侧流程模板的三级分类树；交互用于文档配图与评审，与真实模板分类接口无关。
        </p>
      </div>
    </header>

    <NAlert type="info" class="prd-fc-banner" :bordered="false">
      本页为<strong>线框 / 原型</strong>：数据仅存于当前浏览器标签页内存，刷新即丢失，不调用后端、不写库。
    </NAlert>

    <NCard class="prd-fc-card glass" :bordered="false" size="small">
      <template #header>
        <div class="prd-fc-card-h">
          <span class="prd-fc-card-title">分类结构（最多 {{ MAX_DEPTH }} 级）</span>
          <NSpace size="small" wrap>
            <NButton type="primary" size="small" @click="addRoot">
              <template #icon>
                <Plus class="h-3.5 w-3.5" aria-hidden="true" />
              </template>
              添加一级分类
            </NButton>
            <NButton quaternary size="small" @click="resetDemo">
              <template #icon>
                <RotateCcw class="h-3.5 w-3.5" aria-hidden="true" />
              </template>
              重置示例
            </NButton>
          </NSpace>
        </div>
      </template>

      <div v-if="!flatRows.length" class="prd-fc-empty">
        <FolderTree class="prd-fc-empty-ic" aria-hidden="true" />
        <p>暂无分类，点击「添加一级分类」开始。</p>
      </div>

      <ul v-else class="prd-fc-list" role="list">
        <li
          v-for="{ node, depth } in flatRows"
          :key="node.id"
          class="prd-fc-row"
          :style="{ paddingLeft: `${0.65 + (depth - 1) * 1.15}rem` }"
        >
          <span class="prd-fc-row-bar" aria-hidden="true" />
          <NTag size="small" round :bordered="false" class="prd-fc-lv">L{{ depth }}</NTag>
          <span class="prd-fc-name">{{ node.name }}</span>
          <NSpace class="prd-fc-actions" size="small" justify="end" @click.stop>
            <NButton
              size="tiny"
              quaternary
              :disabled="depth >= MAX_DEPTH"
              @click="addChild(node, depth)"
            >
              <template #icon>
                <Plus class="h-3 w-3" aria-hidden="true" />
              </template>
              子类
            </NButton>
            <NButton size="tiny" quaternary @click="openEdit(node)">
              <template #icon>
                <Pencil class="h-3 w-3" aria-hidden="true" />
              </template>
              重命名
            </NButton>
            <NPopconfirm @positive-click="onDelete(node)">
              <template #trigger>
                <NButton size="tiny" quaternary type="error">
                  <template #icon>
                    <Trash2 class="h-3 w-3" aria-hidden="true" />
                  </template>
                  删除
                </NButton>
              </template>
              确定删除「{{ node.name }}」及其全部子分类？
            </NPopconfirm>
          </NSpace>
        </li>
      </ul>
    </NCard>

    <NModal
      v-model:show="editOpen"
      preset="card"
      title="重命名分类"
      class="max-w-md"
      @after-leave="editingId = null"
    >
      <NInput v-model:value="editName" maxlength="40" show-count placeholder="分类显示名称" />
      <template #footer>
        <NSpace justify="end">
          <NButton @click="editOpen = false">取消</NButton>
          <NButton type="primary" @click="confirmEdit">确定</NButton>
        </NSpace>
      </template>
    </NModal>
  </div>
</template>

<style scoped>
.prd-fc {
  width: 100%;
  max-width: 52rem;
}

.prd-fc-head {
  margin-bottom: 0.75rem;
}

.prd-fc-title {
  margin: 0 0 0.35rem;
  font-size: 1.25rem;
  font-weight: 600;
  color: var(--text-primary);
}

.prd-fc-sub {
  margin: 0;
  font-size: 0.8125rem;
  line-height: 1.5;
  color: var(--text-muted);
}

.prd-fc-banner {
  margin-bottom: 1rem;
  border-radius: 0.5rem;
}

.prd-fc-card {
  border-radius: 0.65rem;
}

.prd-fc-card-h {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.prd-fc-card-title {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--text-primary);
}

.prd-fc-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.5rem;
  padding: 2rem 1rem;
  color: var(--text-muted);
  font-size: 0.875rem;
}

.prd-fc-empty-ic {
  width: 2rem;
  height: 2rem;
  opacity: 0.45;
}

.prd-fc-list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.prd-fc-row {
  position: relative;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.4rem 0.5rem;
  padding: 0.5rem 0.5rem 0.5rem 0.35rem;
  border-radius: 0.45rem;
  border: 1px solid var(--border-light);
  margin-bottom: 0.4rem;
  background: var(--card-bg-light);
}

.prd-fc-row-bar {
  position: absolute;
  left: 0.2rem;
  top: 0.35rem;
  bottom: 0.35rem;
  width: 3px;
  border-radius: 2px;
  background: rgba(34, 211, 238, 0.35);
}

.prd-fc-lv {
  flex-shrink: 0;
  font-variant-numeric: tabular-nums;
}

.prd-fc-name {
  flex: 1;
  min-width: 6rem;
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--text-primary);
}

.prd-fc-actions {
  flex-shrink: 0;
}
</style>
