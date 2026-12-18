export type DeviceType = 'router' | 'switch' | 'server'
export type DeviceStatus = 'online' | 'offline'

export interface Device {
  device_id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

export async function fetchDevices(signal?: AbortSignal): Promise<Device[]> {
  const response = await fetch('/devices', { signal })
  if (!response.ok) throw new Error(`Could not load devices (HTTP ${response.status}).`)
  return response.json() as Promise<Device[]>
}
