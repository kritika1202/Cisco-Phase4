import { useEffect, useState, type FormEvent } from 'react'
import { fetchDevices, registerDevice, type Device, type DeviceStatus, type DeviceType, type Filters } from './api'
import AnalyticsPanel from './AnalyticsPanel'

type InventoryState =
  | { kind: 'loading' }
  | { kind: 'error'; message: string }
  | { kind: 'ready'; devices: Device[] }

const emptyFilters: Filters = { search: '', status: '', device_type: '' }
const emptyDevice: Device = { device_id: '', name: '', device_type: 'router', ip_address: '', status: 'online' }

function message(error: unknown): string {
  return error instanceof Error ? error.message : 'Something went wrong. Please try again.'
}

function isIPv4(value: string): boolean {
  const parts = value.split('.')
  return parts.length === 4 && parts.every((part) => /^(0|[1-9]\d{0,2})$/.test(part) && Number(part) <= 255)
}

export default function App() {
  const [inventory, setInventory] = useState<InventoryState>({ kind: 'loading' })
  const [filtered, setFiltered] = useState<InventoryState>({ kind: 'loading' })
  const [filters, setFilters] = useState<Filters>(emptyFilters)
  const [reload, setReload] = useState(0)
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState<Device>(emptyDevice)
  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState('')
  const [success, setSuccess] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    setInventory({ kind: 'loading' })
    fetchDevices(controller.signal)
      .then((devices) => setInventory({ kind: 'ready', devices }))
      .catch((error: unknown) => {
        if (!controller.signal.aborted) setInventory({ kind: 'error', message: message(error) })
      })
    return () => controller.abort()
  }, [reload])

  useEffect(() => {
    const controller = new AbortController()
    setFiltered({ kind: 'loading' })
    fetchDevices(controller.signal, filters)
      .then((devices) => setFiltered({ kind: 'ready', devices }))
      .catch((error: unknown) => {
        if (!controller.signal.aborted) setFiltered({ kind: 'error', message: message(error) })
      })
    return () => controller.abort()
  }, [filters, reload])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const device = { ...form, device_id: form.device_id.trim(), name: form.name.trim(), ip_address: form.ip_address.trim() }
    if (!device.device_id || !device.name) {
      setFormError('Device ID and name are required.')
      return
    }
    if (!isIPv4(device.ip_address)) {
      setFormError('Enter a valid IPv4 address.')
      return
    }
    setSubmitting(true)
    setFormError('')
    setSuccess('')
    try {
      await registerDevice(device)
      setForm(emptyDevice)
      setShowForm(false)
      setSuccess('Device added successfully.')
      setReload((value) => value + 1)
    } catch (error: unknown) {
      setFormError(message(error))
    } finally {
      setSubmitting(false)
    }
  }

  const devices = inventory.kind === 'ready' ? inventory.devices : []
  const online = devices.filter((device) => device.status === 'online').length

  return (
    <main className="shell">
      <header className="header">
        <div><p className="eyebrow">NETWORK OPERATIONS</p><h1>NetPulse</h1>
          <p className="subheading">A clear view of your network inventory.</p></div>
        <button className="primary" onClick={() => { setShowForm((open) => !open); setFormError(''); setSuccess('') }}
          aria-expanded={showForm} aria-controls="add-device-form">{showForm ? 'Close form' : 'Add device'}</button>
      </header>
      {success && <p className="notice" role="status">{success}</p>}
      {showForm && <form id="add-device-form" className="panel device-form" onSubmit={submit}>
        <h2>Add device</h2>
        <div className="form-grid">
          <label>Device ID<input required value={form.device_id} onChange={(event) => setForm({ ...form, device_id: event.target.value })} /></label>
          <label>Name<input required value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} /></label>
          <label>Type<select value={form.device_type} onChange={(event) => setForm({ ...form, device_type: event.target.value as DeviceType })}>
            <option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option>
          </select></label>
          <label>IPv4 address<input required inputMode="decimal" placeholder="192.168.1.1" value={form.ip_address} onChange={(event) => setForm({ ...form, ip_address: event.target.value })} /></label>
          <label>Status<select value={form.status} onChange={(event) => setForm({ ...form, status: event.target.value as DeviceStatus })}>
            <option value="online">Online</option><option value="offline">Offline</option>
          </select></label>
        </div>
        {formError && <p className="form-error" role="alert">{formError}</p>}
        <button className="primary" type="submit" disabled={submitting}>{submitting ? 'Adding…' : 'Save device'}</button>
      </form>}
      <section className="cards" aria-label="Inventory summary">
        <article className="card"><span>Total devices</span><strong>{inventory.kind === 'ready' ? devices.length : '—'}</strong></article>
        <article className="card"><span>Online</span><strong className="online-text">{inventory.kind === 'ready' ? online : '—'}</strong></article>
        <article className="card"><span>Offline</span><strong className="offline-text">{inventory.kind === 'ready' ? devices.length - online : '—'}</strong></article>
      </section>
      {inventory.kind === 'error' && <p className="message" role="alert">Summary: {inventory.message} <button onClick={() => setReload((value) => value + 1)}>Try again</button></p>}
      <AnalyticsPanel reload={reload} />
      <section className="panel" aria-labelledby="inventory-title">
        <div className="panel-heading"><div><h2 id="inventory-title">Device inventory</h2><p>Current status of your connected devices</p></div></div>
        <div className="filters">
          <label>Search<input type="search" value={filters.search} placeholder="Name, ID or IP" onChange={(event) => setFilters({ ...filters, search: event.target.value })} /></label>
          <label>Status<select value={filters.status} onChange={(event) => setFilters({ ...filters, status: event.target.value as Filters['status'] })}>
            <option value="">All statuses</option><option value="online">Online</option><option value="offline">Offline</option>
          </select></label>
          <label>Type<select value={filters.device_type} onChange={(event) => setFilters({ ...filters, device_type: event.target.value as Filters['device_type'] })}>
            <option value="">All types</option><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option>
          </select></label>
          <button onClick={() => setFilters(emptyFilters)}>Clear filters</button>
        </div>
        {filtered.kind === 'loading' && <p className="message" role="status">Loading devices…</p>}
        {filtered.kind === 'error' && <div className="message" role="alert">{filtered.message} <button onClick={() => setReload((value) => value + 1)}>Try again</button></div>}
        {filtered.kind === 'ready' && filtered.devices.length === 0 && <p className="message">No devices found.</p>}
        {filtered.kind === 'ready' && filtered.devices.length > 0 && <div className="table-wrap">
          <table><thead><tr><th>Device ID</th><th>Name</th><th>Type</th><th>IP address</th><th>Status</th></tr></thead>
            <tbody>{filtered.devices.map((device) => <tr key={device.device_id}>
              <td>{device.device_id}</td><td className="device-name">{device.name}</td>
              <td className="capitalize">{device.device_type}</td><td>{device.ip_address}</td>
              <td><span className={`status ${device.status}`}>{device.status}</span></td>
            </tr>)}</tbody>
          </table>
        </div>}
      </section>
    </main>
  )
}
