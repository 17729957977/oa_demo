export type NotificationOut = {
  id: number
  user_id: number
  type: string
  instance_id: number | null
  is_read: boolean
  created_at: string
  read_at: string | null
}

export type UnreadCountResponse = {
  count: number
}
