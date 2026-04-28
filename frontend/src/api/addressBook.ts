import http from './http'

export interface AddressBookMember {
  id: number
  name: string
  username: string
  department_name: string
  employee_no: string
}

export interface AddressBookDepartment {
  name: string
  members: AddressBookMember[]
}

export async function fetchAddressBook() {
  const { data } = await http.get<{ departments: AddressBookDepartment[] }>('/meta/address-book')
  return data.departments
}
