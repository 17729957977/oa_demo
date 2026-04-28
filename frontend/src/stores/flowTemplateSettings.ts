import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { TemplateOut } from '../types'

export const useFlowTemplateSettingsStore = defineStore('flowTemplateSettings', () => {
  const flowName = ref('')
  const categoryCode = ref<string | null>(null)
  const visibleDepartments = ref<string[]>([])

  function applyFromTemplate(t: TemplateOut) {
    flowName.value = t.name
    categoryCode.value = t.category_code ?? null
    visibleDepartments.value = Array.isArray(t.visible_departments) ? [...t.visible_departments] : []
  }

  function reset() {
    flowName.value = ''
    categoryCode.value = null
    visibleDepartments.value = []
  }

  return { flowName, categoryCode, visibleDepartments, applyFromTemplate, reset }
})
