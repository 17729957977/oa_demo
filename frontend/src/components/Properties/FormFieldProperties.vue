<script setup lang="ts">
import { computed, ref } from 'vue'
import { GripVertical, Trash2 } from 'lucide-vue-next'
import { NButton, NForm, NFormItem, NInput, NSwitch } from 'naive-ui'
import { useFormDesignerStore, type DesignerFieldType } from '../../stores/formDesigner'

const form = useFormDesignerStore()

const selected = computed(() => {
  if (!form.selectedFieldId) return null
  return form.fields.find((f) => f.id === form.selectedFieldId) ?? null
})

const labelModel = computed({
  get: () => selected.value?.label ?? '',
  set(v: string) {
    const id = form.selectedFieldId
    if (!id) return
    form.updateField(id, { label: v })
  },
})

const placeholderModel = computed({
  get: () => selected.value?.placeholder ?? '',
  set(v: string) {
    const id = form.selectedFieldId
    if (!id) return
    form.updateField(id, { placeholder: v })
  },
})

const requiredModel = computed({
  get: () => selected.value?.required ?? false,
  set(v: boolean) {
    const id = form.selectedFieldId
    if (!id) return
    form.updateField(id, { required: v })
  },
})

const noDupModel = computed({
  get: () => selected.value?.noDuplicate ?? false,
  set(v: boolean) {
    const id = form.selectedFieldId
    if (!id) return
    form.updateField(id, { noDuplicate: v })
  },
})

const showOptionsEditor = computed(() => {
  const t = selected.value?.type
  return t === 'select' || t === 'radio' || t === 'checkbox'
})

/** 与 store 同步的选项列表（只读展示用） */
const optionsRows = computed(() => {
  if (!selected.value) return []
  const o = selected.value.options
  return Array.isArray(o) && o.length ? [...o] : ['选项1']
})

const dragFromIndex = ref<number | null>(null)
const dragOverIndex = ref<number | null>(null)

function commitOptions(opts: string[]) {
  const id = form.selectedFieldId
  if (!id) return
  const cleaned = opts.map((s) => s.trim()).filter(Boolean)
  form.updateField(id, { options: cleaned.length > 0 ? cleaned : ['选项1'] })
}

function updateOptionAt(i: number, v: string) {
  const next = [...optionsRows.value]
  next[i] = v
  commitOptions(next)
}

function removeOptionAt(i: number) {
  const next = [...optionsRows.value]
  if (next.length <= 1) return
  next.splice(i, 1)
  commitOptions(next)
}

function addOption() {
  const next = [...optionsRows.value]
  next.push(`选项${next.length + 1}`)
  commitOptions(next)
}

function onDragStart(i: number, e: DragEvent) {
  dragFromIndex.value = i
  if (e.dataTransfer) {
    e.dataTransfer.effectAllowed = 'move'
    e.dataTransfer.setData('text/plain', String(i))
  }
}

function onDragOver(i: number, e: DragEvent) {
  e.preventDefault()
  dragOverIndex.value = i
  if (e.dataTransfer) e.dataTransfer.dropEffect = 'move'
}

function onDrop(i: number, e: DragEvent) {
  e.preventDefault()
  const from = dragFromIndex.value
  dragFromIndex.value = null
  dragOverIndex.value = null
  if (from === null || from === i) return
  const next = [...optionsRows.value]
  const [item] = next.splice(from, 1)
  next.splice(i, 0, item)
  commitOptions(next)
}

function onDragEnd() {
  dragFromIndex.value = null
  dragOverIndex.value = null
}

function bulletClass(t: DesignerFieldType | undefined) {
  if (t === 'checkbox') return 'opt-bullet opt-bullet--square'
  return 'opt-bullet'
}
</script>

<template>
  <div v-if="selected" class="field-props">
    <NForm label-placement="top" size="small" class="field-props-form">
      <NFormItem label="控件标题">
        <NInput v-model:value="labelModel" type="text" placeholder="显示名称" :maxlength="40" show-count />
      </NFormItem>
      <NFormItem v-if="showOptionsEditor" :show-label="false" class="options-field-item">
        <div class="options-block">
          <div class="options-block-head">
            <span class="options-block-title">选项</span>
            <span class="options-block-sub">下拉框、单选框、复选框；可拖拽排序</span>
          </div>
          <ul class="option-rows" role="list">
            <li
              v-for="(opt, i) in optionsRows"
              :key="`${form.selectedFieldId}-${i}`"
              class="option-row"
              :class="{ 'option-row--over': dragOverIndex === i && dragFromIndex !== i }"
              @dragover="onDragOver(i, $event)"
              @drop="onDrop(i, $event)"
            >
              <span :class="bulletClass(selected.type)" aria-hidden="true" />
              <NInput
                class="option-row-input"
                size="small"
                :value="opt"
                :placeholder="`选项${i + 1}`"
                :maxlength="200"
                @update:value="(v) => updateOptionAt(i, v ?? '')"
              />
              <button
                type="button"
                class="opt-drag"
                title="拖动排序"
                draggable="true"
                @dragstart="onDragStart(i, $event)"
                @dragend="onDragEnd"
              >
                <GripVertical class="h-4 w-4" aria-hidden="true" />
              </button>
              <button
                type="button"
                class="opt-del"
                title="删除"
                :disabled="optionsRows.length <= 1"
                @click="removeOptionAt(i)"
              >
                <Trash2 class="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            </li>
          </ul>
          <NButton size="small" secondary class="opt-add" @click="addOption">添加选项</NButton>
        </div>
      </NFormItem>
      <NFormItem label="提示文字">
        <NInput v-model:value="placeholderModel" type="text" placeholder="占位提示" :maxlength="80" />
      </NFormItem>
      <NFormItem label="显隐规则">
        <NButton disabled size="small" secondary>设置（占位）</NButton>
      </NFormItem>
      <NFormItem v-if="selected.type === 'department' || selected.type === 'personnel'" label="选项数据">
        <p class="abook-hint">与系统通讯录联动：发起申请时下拉为上述标准部门或在职人员（无需在此填选项）。</p>
      </NFormItem>
      <NFormItem label="校验">
        <div class="check-group">
          <div class="check-row">
            <span class="check-label">必填</span>
            <NSwitch v-model:value="requiredModel" />
          </div>
          <div class="check-row">
            <span class="check-label">不允许重复值</span>
            <NSwitch v-model:value="noDupModel" />
          </div>
        </div>
      </NFormItem>
    </NForm>
  </div>
</template>

<style scoped>
.field-props {
  padding: 0.5rem 0.35rem 1rem;
}

.check-group {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}

.check-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
}

.check-label {
  font-size: 0.8125rem;
  color: var(--text-secondary);
}

.abook-hint {
  margin: 0;
  font-size: 0.75rem;
  line-height: 1.5;
  color: var(--text-muted);
}

:deep(.field-props-form .n-form-item-label) {
  color: var(--text-secondary);
  font-size: 0.75rem;
}

.options-field-item {
  margin-bottom: 0.35rem;
}

.options-block {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  padding: 0.5rem 0.45rem 0.55rem;
  border-radius: 0.45rem;
  border: 1px solid rgba(148, 163, 184, 0.45);
  background: rgba(241, 245, 249, 0.65);
}

.options-block-head {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
}

.options-block-title {
  font-size: 0.8125rem;
  font-weight: 600;
  color: var(--text-primary, #0f172a);
}

.options-block-sub {
  font-size: 0.6875rem;
  line-height: 1.4;
  color: var(--text-muted, #64748b);
}

.option-rows {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.option-row {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  min-width: 0;
  padding: 0.2rem 0.15rem;
  border-radius: 0.4rem;
  border: 1px solid transparent;
  transition:
    border-color 0.12s ease,
    background 0.12s ease;
}

.option-row--over {
  border-color: rgba(14, 165, 233, 0.55);
  background: rgba(224, 242, 254, 0.5);
}

.opt-bullet {
  flex-shrink: 0;
  width: 0.7rem;
  height: 0.7rem;
  border-radius: 999px;
  border: 2px solid #94a3b8;
  box-sizing: border-box;
}

.opt-bullet--square {
  border-radius: 3px;
}

.option-row-input {
  flex: 1;
  min-width: 0;
}

:deep(.option-row-input.n-input) {
  --n-height: 1.85rem;
}

.opt-drag {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0.2rem;
  border: none;
  border-radius: 0.3rem;
  background: transparent;
  color: #94a3b8;
  cursor: grab;
}

.opt-drag:active {
  cursor: grabbing;
}

.opt-drag:hover {
  color: #64748b;
  background: rgba(148, 163, 184, 0.15);
}

.opt-del {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0.25rem;
  border: none;
  border-radius: 0.3rem;
  background: transparent;
  color: #94a3b8;
  cursor: pointer;
}

.opt-del:hover:not(:disabled) {
  color: #ef4444;
  background: rgba(239, 68, 68, 0.08);
}

.opt-del:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.opt-add {
  align-self: flex-start;
  margin-top: 0.1rem;
}
</style>
