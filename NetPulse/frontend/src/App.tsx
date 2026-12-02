import { useEffect, useState } from 'react'

type Device = {
  id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: 'online' | 'offline'
}

function App() {
  const [devices, setDevices] = useState<Device[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [retry, setRetry] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    setDevices(null)
    setError(null)

    fetch('/devices', { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error(`Request failed with status ${response.status}`)
        return response.json() as Promise<Device[]>
      })
      .then(setDevices)
      .catch((cause: unknown) => {
        if (cause instanceof DOMException && cause.name === 'AbortError') return
        setError(cause instanceof Error ? cause.message : 'Unable to load devices.')
      })

    return () => controller.abort()
  }, [retry])

  const onlineCount = devices?.filter((device) => device.status === 'online').length ?? 0
  const offlineCount = devices?.filter((device) => device.status === 'offline').length ?? 0

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#overview" aria-label="NetPulse overview">
          <span className="brand-mark" aria-hidden="true"><i /><i /><i /></span>
          <span>netpulse<span className="brand-period">.</span></span>
        </a>
        <div className="topbar-meta">
          <span className="live-dot" aria-hidden="true" />
          <span>NETWORK OVERVIEW</span>
        </div>
      </header>

      <main id="overview" className="main-content">
        <section className="page-heading" aria-labelledby="page-title">
          <div>
            <p className="eyebrow">DEVICE MONITORING <span> / </span> OVERVIEW</p>
            <h1 id="page-title">Your network,<br className="mobile-break" /> at a glance.</h1>
          </div>
          <div className="heading-note">
            <span className="note-rule" />
            <p>Live inventory<br />and operational status</p>
          </div>
        </section>

        {error ? (
          <section className="state-panel error-panel" role="alert">
            <span className="state-symbol error-symbol" aria-hidden="true">!</span>
            <div>
              <h2>Couldn’t load the network</h2>
              <p>{error}. Check that the API is running, then try again.</p>
            </div>
            <button className="retry-button" onClick={() => setRetry((value) => value + 1)}>
              Retry <span aria-hidden="true">↗</span>
            </button>
          </section>
        ) : devices === null ? (
          <section className="state-panel loading-panel" role="status" aria-live="polite">
            <span className="loading-mark" aria-hidden="true" />
            <p>Connecting to your device inventory…</p>
          </section>
        ) : (
          <>
            <section className="metric-grid" aria-label="Device totals">
              <article className="metric metric-total">
                <div className="metric-topline"><span>Total devices</span><span className="metric-index">01</span></div>
                <strong>{devices.length}</strong>
                <span className="metric-caption">Across your network</span>
              </article>
              <article className="metric metric-online">
                <div className="metric-topline"><span>Online</span><span className="metric-index">02</span></div>
                <strong>{onlineCount}</strong>
                <span className="metric-caption"><span className="status-dot online-dot" />Operational</span>
              </article>
              <article className="metric metric-offline">
                <div className="metric-topline"><span>Offline</span><span className="metric-index">03</span></div>
                <strong>{offlineCount}</strong>
                <span className="metric-caption"><span className="status-dot offline-dot" />Needs attention</span>
              </article>
            </section>

            <section className="inventory-section" aria-labelledby="inventory-title">
              <div className="section-heading">
                <div>
                  <p className="eyebrow">INVENTORY</p>
                  <h2 id="inventory-title">All devices <span>{devices.length.toString().padStart(2, '0')}</span></h2>
                </div>
                <p className="inventory-caption">Sorted by device ID</p>
              </div>
              {devices.length === 0 ? (
                <div className="empty-state" role="status">
                  <span className="empty-line" />
                  <h3>No devices in your inventory</h3>
                  <p>When devices are available, they’ll appear here.</p>
                </div>
              ) : (
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th scope="col">Device ID</th>
                        <th scope="col">Name</th>
                        <th scope="col">Type</th>
                        <th scope="col">IP address</th>
                        <th scope="col">Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {devices.map((device) => (
                        <tr key={device.id}>
                          <td className="id-cell">{device.id}</td>
                          <td className="name-cell">{device.name}</td>
                          <td><span className={`type-label type-${device.device_type}`}>{device.device_type}</span></td>
                          <td className="ip-cell">{device.ip_address}</td>
                          <td>
                            <span className={`status-label ${device.status}`}>
                              <span className="status-dot" />{device.status}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </>
        )}
      </main>
      <footer className="footer"><span>NETPULSE</span><span>NETWORK STATUS DASHBOARD</span></footer>
    </div>
  )
}

export default App