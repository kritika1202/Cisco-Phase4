export type DeviceType = 'router' | 'switch' | 'server'
export type DeviceStatus = 'online' | 'offline'

export type Device = {
  id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

export type DeviceCreate = Omit<Device, 'id'>

export type DeviceFilters = {
  search?: string
  status?: DeviceStatus
  device_type?: DeviceType
}

export type DeviceTypeStatusCount = {
  device_type: DeviceType
  status: DeviceStatus
  count: number
}

export type DeviceAlertCount = {
  device_id: string
  device_name: string
  alert_count: number
}

export type LatestAlert = {
  id: string
  device_id: string
  device_name: string
  message: string
  created_at: string
}

export type DeviceAnalytics = {
  total_devices: number
  online_devices: number
  offline_devices: number
  device_counts_by_type_and_status: DeviceTypeStatusCount[]
  total_alerts: number
  alert_counts_per_device: DeviceAlertCount[]
  devices_with_repeated_alerts: DeviceAlertCount[]
  latest_alerts: LatestAlert[]
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init)
  const body: unknown = await response.json().catch(() => null)

  if (!response.ok) {
    const detail = typeof body === 'object' && body !== null && 'detail' in body
      ? body.detail
      : null
    const message = typeof detail === 'string'
      ? detail
      : Array.isArray(detail)
        ? detail.map((item) => typeof item === 'object' && item !== null && 'msg' in item ? item.msg : '').filter(Boolean).join(' ')
        : `Request failed with status ${response.status}`
    throw new Error(message)
  }

  if (body === null) throw new Error('The API returned an invalid JSON response.')
  return body as T
}

export const deviceApi = {
  list(filters: DeviceFilters = {}, signal?: AbortSignal): Promise<Device[]> {
    const params = new URLSearchParams()
    if (filters.search) params.set('search', filters.search)
    if (filters.status) params.set('status', filters.status)
    if (filters.device_type) params.set('device_type', filters.device_type)
    const query = params.toString()
    return request<Device[]>(`/devices${query ? `?${query}` : ''}`, { signal })
  },

  analytics(signal?: AbortSignal): Promise<DeviceAnalytics> {
    return request<DeviceAnalytics>('/analytics/devices', { signal })
  },

  create(payload: DeviceCreate): Promise<Device> {
    return request<Device>('/devices', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })
  },
}