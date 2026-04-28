<script setup lang="ts">
import { useFlowStore } from '../../stores/flow'
import { useFormDesignerStore, type DesignerFieldType } from '../../stores/formDesigner'
import { Trash2 } from 'lucide-vue-next'

const props = withDefaults(
  defineProps<{
    /** 外层已有「流程信息填写」标题时设为 true，避免重复 */
    hideBuiltInTitle?: boolean
    /** 仅展示字段列表，不可拖拽、删除或选中（如模板管理页） */
    readOnly?: boolean
  }>(),
  { hideBuiltInTitle: false, readOnly: false },
)

const flow = useFlowStore()
const form = useFormDesignerStore()

const DRAG_MIME = 'application/x-oa-field-type'

function onDragOver(e: DragEvent) {
  if (props.readOnly) return
  e.preventDefault()
  if (e.dataTransfer) e.dataTransfer.dropEffect = 'copy'
}

function onDrop(e: DragEvent) {
  if (props.readOnly) return
  e.preventDefault()
  const raw = e.dataTransfer?.getData(DRAG_MIME)
  if (!raw) return
  flow.setSelection(null)
  form.addField(raw as DesignerFieldType)
}

function selectField(id: string) {
  if (props.readOnly) return
  flow.setSelection(null)
  form.selectField(id)
}

function removeField(e: Event, id: string) {
  if (props.readOnly) return
  e.stopPropagation()
  flow.setSelection(null)
  form.removeField(id)
}

function typeLabel(t: DesignerFieldType): string {
  const m: Record<DesignerFieldType, string> = {
    text: '单行文本',
    textarea: '多行文本',
    date: '日期',
    attachment: '附件',
    related: '关联流程',
    select: '下拉框',
    department: '部门',
    personnel: '人员',
    radio: '单选框',
    checkbox: '复选框',
  }
  return m[t] ?? t
}
</script>

<template>
  <div
    class="form-panel"
    :class="{ 'form-panel--readonly': readOnly }"
    @dragover="onDragOver"
    @drop="onDrop"
  >
    <template v-if="!hideBuiltInTitle">
      <h2 class="panel-title">流程信息填写</h2>
      <p class="panel-drop-hint">{{ readOnly ? '以下为只读预览' : '将左侧控件拖入此区域' }}</p>
    </template>
    <p v-else class="panel-drop-hint">{{ readOnly ? '以下为只读预览，编辑请进入流程设计' : '将上方控件拖入此区域' }}</p>

    <div class="form-panel-body">
      <div v-if="!form.fields.length" class="form-empty">
        {{ readOnly ? '该模板暂无表单字段' : '暂无字段，请拖拽上方控件添加' }}
      </div>

      <ul v-else class="form-field-list">
        <li
          v-for="f in form.fields"
          :key="f.id"
          class="form-field-row"
          :class="{ 'form-field-row--active': !readOnly && form.selectedFieldId === f.id }"
          @click="selectField(f.id)"
        >
          <div class="form-field-label">
            <span class="ftype">{{ typeLabel(f.type) }}</span>
            <span class="flabel">{{ f.label }}</span>
          </div>
          <div v-if="f.type === 'attachment'" class="form-field-ph form-field-ph--attach">
            <span class="fd-attach-caption">{{ f.label || '附件' }}</span>
            <span class="fd-attach-btn">添加附件</span>
          </div>
          <div v-else-if="f.type === 'select' || f.type === 'radio' || f.type === 'checkbox'" class="form-field-ph">
            {{ (f.options && f.options.length ? f.options : ['未配置选项']).join('、') }}
          </div>
          <div v-else class="form-field-ph">{{ f.placeholder || '—' }}</div>
          <button
            v-if="!readOnly"
            type="button"
            class="form-field-del"
            title="删除"
            @click="(e) => removeField(e, f.id)"
          >
            <Trash2 class="h-3.5 w-3.5" aria-hidden="true" />
          </button>
        </li>
      </ul>
    </div>
  </div>
</template>

<style scoped>
.form-panel {
  display: flex;
  flex-direction: column;
  min-height: 0;
  height: 100%;
  padding: 0.85rem 0.9rem;
  overflow: hidden;
  border-radius: 0.75rem;
  border: 1px solid rgba(148, 163, 184, 0.35);
  background: rgba(255, 255, 255, 0.94);
}

.panel-title,
.panel-drop-hint {
  flex-shrink: 0;
}

.form-panel-body {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  scrollbar-gutter: stable;
}

.panel-title {
  margin: 0 0 0.35rem;
  font-size: 0.9375rem;
  font-weight: 600;
  color: #0f172a;
}

.panel-drop-hint {
  margin: 0 0 0.85rem;
  font-size: 0.6875rem;
  color: #64748b;
}

.form-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: min(12rem, 40%);
  font-size: 0.8125rem;
  color: #94a3b8;
  border: 1px dashed rgba(148, 163, 184, 0.5);
  border-radius: 0.65rem;
}

.form-field-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.form-field-row {
  display: grid;
  grid-template-columns: minmax(0, 7rem) 1fr auto;
  align-items: center;
  gap: 0.5rem;
  padding: 0.55rem 0.6rem;
  border-radius: 0.5rem;
  border: 1px solid rgba(148, 163, 184, 0.35);
  background: #f8fafc;
  cursor: pointer;
  transition:
    border-color 0.15s ease,
    box-shadow 0.15s ease;
}

.form-field-row:hover {
  border-color: rgba(34, 211, 238, 0.45);
}

.form-field-row--active {
  border-color: rgba(14, 165, 233, 0.55);
  box-shadow: 0 0 0 1px rgba(14, 165, 233, 0.2);
}

.form-field-label {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  min-width: 0;
}

.ftype {
  font-size: 0.625rem;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.flabel {
  font-size: 0.8125rem;
  font-weight: 600;
  color: #0f172a;
  word-break: break-word;
}

.form-field-ph {
  font-size: 0.75rem;
  color: #94a3b8;
  border: 1px solid #e2e8f0;
  border-radius: 0.35rem;
  padding: 0.35rem 0.5rem;
  background: #fff;
  min-height: 1.75rem;
}

.form-field-ph--attach {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.65rem;
  color: #64748b;
  background: #f1f5f9;
  border-color: #cbd5e1;
}

.fd-attach-caption {
  flex-shrink: 0;
  font-size: 0.8125rem;
  font-weight: 500;
  color: #475569;
}

.fd-attach-btn {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0.28rem 0.65rem;
  font-size: 0.75rem;
  font-weight: 500;
  color: #334155;
  border: 1px solid #94a3b8;
  border-radius: 0.4rem;
  background: transparent;
  pointer-events: none;
  user-select: none;
}

.form-field-del {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0.35rem;
  border: none;
  border-radius: 0.35rem;
  background: transparent;
  color: #94a3b8;
  cursor: pointer;
}

.form-field-del:hover {
  color: #ef4444;
  background: rgba(239, 68, 68, 0.08);
}

.form-panel--readonly .form-field-row {
  grid-template-columns: minmax(0, 7rem) 1fr;
  cursor: default;
}

.form-panel--readonly .form-field-row:hover {
  border-color: rgba(148, 163, 184, 0.35);
}
</style>
