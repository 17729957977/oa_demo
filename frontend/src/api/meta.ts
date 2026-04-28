import http from './http'

export async function fetchDepartments() {
  const { data } = await http.get<{ departments: string[] }>('/meta/departments')
  return data.departments
}
