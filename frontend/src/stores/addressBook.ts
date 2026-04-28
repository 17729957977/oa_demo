import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import * as api from '../api/addressBook'
import type { AddressBookDepartment, AddressBookMember } from '../api/addressBook'

export const useAddressBookStore = defineStore('addressBook', () => {
  const departments = ref<AddressBookDepartment[]>([])
  const loaded = ref(false)
  const loading = ref(false)
  const error = ref('')

  const flatMembers = computed(() => {
    const out: AddressBookMember[] = []
    for (const d of departments.value) {
      for (const m of d.members) out.push(m)
    }
    return out
  })

  const memberById = computed(() => {
    const m = new Map<number, AddressBookMember>()
    for (const x of flatMembers.value) m.set(x.id, x)
    return m
  })

  /** 流程选人、时间轴标签 */
  function labelForUserId(id: number): string {
    const u = memberById.value.get(id)
    if (!u) return `用户${id}`
    const dept = (u.department_name || '').trim()
    return dept ? `${dept}-${u.name}` : u.name
  }

  const personnelSelectOptions = computed(() =>
    flatMembers.value.map((m) => ({
      label: `${m.department_name}-${m.name}`,
      value: m.id,
    })),
  )

  /** 发起申请表单 v-model 字符串 */
  const personnelSelectOptionsString = computed(() =>
    flatMembers.value.map((m) => ({
      label: `${m.department_name}-${m.name}`,
      value: String(m.id),
    })),
  )

  const departmentNames = computed(() => departments.value.map((d) => d.name))

  const departmentSelectOptions = computed(() =>
    departmentNames.value.map((name) => ({ label: name, value: name })),
  )

  async function ensureLoaded() {
    if (loaded.value || loading.value) return
    loading.value = true
    error.value = ''
    try {
      departments.value = await api.fetchAddressBook()
      loaded.value = true
    } catch {
      error.value = '加载通讯录失败'
      departments.value = []
    } finally {
      loading.value = false
    }
  }

  return {
    departments,
    loaded,
    loading,
    error,
    flatMembers,
    memberById,
    labelForUserId,
    personnelSelectOptions,
    personnelSelectOptionsString,
    departmentNames,
    departmentSelectOptions,
    ensureLoaded,
  }
})
