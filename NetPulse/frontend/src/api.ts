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

  create(payload: DeviceCreate): Promise<Device> {
    return request<Device>('/devices', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })
  },
}