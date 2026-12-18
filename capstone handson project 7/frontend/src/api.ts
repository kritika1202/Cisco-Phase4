export type DeviceType = 'router' | 'switch' | 'server'
export type DeviceStatus = 'online' | 'offline'

export interface Device {
  device_id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

export interface Filters {
  search: string
  status: '' | DeviceStatus
  device_type: '' | DeviceType
}

export interface Analytics {
  total_devices: number
  online_devices: number
  offline_devices: number
  by_type: { device_type: string; online: number; offline: number }[]
  total_alerts: number
  alert_counts: { device_id: string; device_name: string; alert_count: number }[]
  repeated_alert_devices: { device_id: string; device_name: string; alert_count: number }[]
  latest_alerts: { id: number; device_id: string; device_name: string; message: string; timestamp: string }[]
}

export async function fetchAnalytics(signal?: AbortSignal): Promise<Analytics> {
  const response = await fetch('/analytics/devices', { signal })
  if (!response.ok) throw new Error(`Could not load analytics (HTTP ${response.status}).`)
  return response.json() as Promise<Analytics>
}

export async function fetchDevices(signal?: AbortSignal, filters?: Filters): Promise<Device[]> {
  const params = new URLSearchParams()
  if (filters) {
    if (filters.search.trim()) params.set('search', filters.search.trim())
    if (filters.status) params.set('status', filters.status)
    if (filters.device_type) params.set('device_type', filters.device_type)
  }
  const query = params.toString()
  const response = await fetch(`/devices${query ? `?${query}` : ''}`, { signal })
  if (!response.ok) throw new Error(`Could not load devices (HTTP ${response.status}).`)
  return response.json() as Promise<Device[]>
}

export async function registerDevice(device: Device): Promise<void> {
  const response = await fetch('/devices', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(device),
  })
  if (!response.ok) {
    const body: unknown = await response.json()
    const detail = typeof body === 'object' && body !== null && 'detail' in body
      ? body.detail : undefined
    throw new Error(typeof detail === 'string' ? detail : `Could not add device (HTTP ${response.status}).`)
  }
}
