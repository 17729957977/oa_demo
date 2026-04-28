import { defineStore } from 'pinia'
import { ref } from 'vue'

export type DesignerFieldType =
  | 'text'
  | 'textarea'
  | 'date'
  | 'attachment'
  | 'related'
  | 'select'
  | 'department'
  | 'personnel'
  | 'radio'
  | 'checkbox'

export interface DesignerField {
  id: string
  type: DesignerFieldType
  label: string
  placeholder: string
  required: boolean
  noDuplicate: boolean
  /** 下拉框 / 单选 / 复选（存为后端 select）的选项文案 */
  options?: string[]
}

const DEFAULT_SELECT_OPTIONS = ['选项1', '选项2']

const TYPE_DEFAULTS: Record<DesignerFieldType, { label: string }> = {
  text: { label: '单行文本' },
  textarea: { label: '多行文本' },
  date: { label: '日期' },
  attachment: { label: '附件' },
  related: { label: '关联流程' },
  select: { label: '下拉框' },
  department: { label: '部门' },
  personnel: { label: '人员' },
  radio: { label: '单选框' },
  checkbox: { label: '复选框' },
}

let idSeq = 0

function makeId() {
  idSeq += 1
  return `fld_${idSeq}_${Date.now()}`
}

export const useFormDesignerStore = defineStore('formDesigner', () => {
  const fields = ref<DesignerField[]>([])
  const selectedFieldId = ref<string | null>(null)

  function addField(type: DesignerFieldType) {
    const d = TYPE_DEFAULTS[type]
    const id = makeId()
    const base = {
      id,
      type,
      label: d.label,
      placeholder: '请输入',
      required: false,
      noDuplicate: false,
    }
    if (type === 'select' || type === 'radio' || type === 'checkbox') {
      fields.value.push({ ...base, options: [...DEFAULT_SELECT_OPTIONS] })
    } else {
      fields.value.push(base)
    }
    selectedFieldId.value = id
  }

  function selectField(id: string | null) {
    selectedFieldId.value = id
  }

  function updateField(id: string, patch: Partial<Omit<DesignerField, 'id' | 'type'>>) {
    const i = fields.value.findIndex((f) => f.id === id)
    if (i === -1) return
    fields.value[i] = { ...fields.value[i], ...patch }
  }

  function removeField(id: string) {
    fields.value = fields.value.filter((f) => f.id !== id)
    if (selectedFieldId.value === id) selectedFieldId.value = null
  }

  /** 从模板加载或重置整表字段 */
  function setFields(next: DesignerField[]) {
    fields.value = next.length ? next.map((f) => ({ ...f })) : []
    selectedFieldId.value = null
  }

  return {
    fields,
    selectedFieldId,
    addField,
    selectField,
    updateField,
    removeField,
    setFields,
  }
})
