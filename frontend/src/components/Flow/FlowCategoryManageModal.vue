<script setup lang="ts">
import { ref, watch } from 'vue'
import { NButton, NForm, NFormItem, NInput, NInputNumber, NModal, NSpace, useMessage } from 'naive-ui'
import * as api from '../../api/flowCategories'
import type { FlowCategoryOut } from '../../types'

const show = defineModel<boolean>('show', { default: false })
const emit = defineEmits<{ updated: [] }>()

const message = useMessage()
const rows = ref<FlowCategoryOut[]>([])
const loading = ref(false)

const newCode = ref('')
const newLabel = ref('')
const newSort = ref(0)

function errDetail(e: unknown): string {
  const ax = e as { response?: { data?: { detail?: unknown } } }
  const d = ax?.response?.data?.detail
  if (typeof d === 'string') return d
  return '操作失败'
}

async function load() {
  loading.value = true
  try {
    rows.value = await api.fetchFlowCategories()
  } catch {
    message.error('加载分类失败')
    rows.value = []
  } finally {
    loading.value = false
  }
}

watch(show, (v) => {
  if (v) void load()
})

async function onAdd() {
  const code = newCode.value.trim()
  const label = newLabel.value.trim()
  if (!code || !label) {
    message.warning('请填写分类代码与显示名称')
    return
  }
  try {
    await api.createFlowCategory({ code, label, sort_order: newSort.value })
    message.success('已添加分类')
    newCode.value = ''
    newLabel.value = ''
    newSort.value = 0
    await load()
    emit('updated')
  } catch (e) {
    message.error(errDetail(e))
  }
}

async function onSaveRow(row: FlowCategoryOut, label: string, sort: number | null) {
  try {
    await api.patchFlowCategory(row.id, { label: label.trim(), sort_order: sort ?? 0 })
    message.success('已保存')
    await load()
    emit('updated')
  } catch (e) {
    message.error(errDetail(e))
  }
}

async function onDeleteRow(row: FlowCategoryOut) {
  try {
    await api.deleteFlowCategory(row.id)
    message.success('已删除')
    await load()
    emit('updated')
  } catch (e) {
    message.error(errDetail(e))
  }
}
</script>

<template>
  <NModal
    v-model:show="show"
    preset="card"
    title="流程分类管理"
    class="max-w-lg"
    :bordered="false"
    size="huge"
    :segmented="{ content: true, footer: 'soft' }"
  >
    <p class="modal-hint">默认含 A/B/C/D 四类；代码用于与模板关联，删除前请确保无模板使用。</p>
    <div v-if="loading" class="modal-loading">加载中…</div>
    <ul v-else class="cat-list">
      <li v-for="r in rows" :key="r.id" class="cat-row">
        <span class="cat-code">{{ r.code }}</span>
        <NInput v-model:value="r.label" size="small" class="cat-label" placeholder="显示名称" />
        <NInputNumber v-model:value="r.sort_order" :min="0" :max="9999" size="small" class="cat-sort" />
        <NSpace size="small">
          <NButton size="tiny" type="primary" secondary @click="onSaveRow(r, r.label, r.sort_order)">
            保存
          </NButton>
          <NButton size="tiny" quaternary type="error" @click="onDeleteRow(r)">删除</NButton>
        </NSpace>
      </li>
    </ul>

    <NForm class="cat-add" label-placement="left" label-width="72">
      <NFormItem label="新增">
        <div class="add-row">
          <NInput v-model:value="newCode" size="small" placeholder="代码，如 E" class="add-code" />
          <NInput v-model:value="newLabel" size="small" placeholder="显示名称" class="add-label" />
          <NInputNumber v-model:value="newSort" :min="0" :max="9999" size="small" class="add-sort" />
          <NButton size="small" type="primary" @click="onAdd">添加</NButton>
        </div>
      </NFormItem>
    </NForm>
  </NModal>
</template>

<style scoped>
.modal-hint {
  margin: 0 0 1rem;
  font-size: 0.8125rem;
  line-height: 1.5;
  color: #475569;
}

.modal-loading {
  padding: 1rem 0;
  font-size: 0.875rem;
  color: #64748b;
}

.cat-list {
  list-style: none;
  margin: 0 0 1rem;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
  max-height: 16rem;
  overflow-y: auto;
}

.cat-row {
  display: grid;
  grid-template-columns: 2.5rem 1fr 5.5rem auto;
  gap: 0.5rem;
  align-items: center;
}

.cat-code {
  font-size: 0.75rem;
  font-weight: 700;
  color: #0f172a;
}

.cat-label,
.cat-sort {
  min-width: 0;
}

.add-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
  width: 100%;
}

.add-code {
  width: 5rem;
}

.add-label {
  flex: 1;
  min-width: 6rem;
}

.add-sort {
  width: 5.5rem;
}
</style>
