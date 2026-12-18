import { useEffect, useState } from 'react'
import { fetchDevices, type Device } from './api'

type InventoryState =
  | { kind: 'loading' }
  | { kind: 'error'; message: string }
  | { kind: 'ready'; devices: Device[] }

export default function App() {
  const [inventory, setInventory] = useState<InventoryState>({ kind: 'loading' })
  const [reload, setReload] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    setInventory({ kind: 'loading' })
    fetchDevices(controller.signal)
      .then((devices) => setInventory({ kind: 'ready', devices }))
      .catch((error: unknown) => {
        if (!controller.signal.aborted) {
          setInventory({ kind: 'error', message: error instanceof Error ? error.message : 'Could not load devices.' })
        }
      })
    return () => controller.abort()
  }, [reload])

  const devices = inventory.kind === 'ready' ? inventory.devices : []
  const online = devices.filter((device) => device.status === 'online').length

  return (
    <main className="shell">
      <header className="header">
        <div><p className="eyebrow">NETWORK OPERATIONS</p><h1>NetPulse</h1>
          <p className="subheading">A clear view of your network inventory.</p></div>
        <span className="header-badge">Device overview</span>
      </header>
      <section className="cards" aria-label="Inventory summary">
        <article className="card"><span>Total devices</span><strong>{inventory.kind === 'ready' ? devices.length : '—'}</strong></article>
        <article className="card"><span>Online</span><strong className="online-text">{inventory.kind === 'ready' ? online : '—'}</strong></article>
        <article className="card"><span>Offline</span><strong className="offline-text">{inventory.kind === 'ready' ? devices.length - online : '—'}</strong></article>
      </section>
      <section className="panel" aria-labelledby="inventory-title">
        <div className="panel-heading"><div><h2 id="inventory-title">Device inventory</h2><p>Current status of your connected devices</p></div></div>
        {inventory.kind === 'loading' && <p className="message" role="status">Loading devices…</p>}
        {inventory.kind === 'error' && <div className="message" role="alert">{inventory.message} <button onClick={() => setReload((value) => value + 1)}>Try again</button></div>}
        {inventory.kind === 'ready' && devices.length === 0 && <p className="message">No devices found.</p>}
        {inventory.kind === 'ready' && devices.length > 0 && <div className="table-wrap">
          <table><thead><tr><th>Device ID</th><th>Name</th><th>Type</th><th>IP address</th><th>Status</th></tr></thead>
            <tbody>{devices.map((device) => <tr key={device.device_id}>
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
