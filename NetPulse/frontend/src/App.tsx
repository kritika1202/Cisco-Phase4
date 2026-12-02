import { useEffect, useState } from 'react'

import AddDeviceDialog from './AddDeviceDialog'
import { deviceApi, type Device, type DeviceAnalytics, type DeviceStatus, type DeviceType } from './api'

type DashboardFilters = {
  search: string
  status: DeviceStatus | ''
  deviceType: DeviceType | ''
}

function App() {
  const [inventory, setInventory] = useState<Device[] | null>(null)
  const [analytics, setAnalytics] = useState<DeviceAnalytics | null>(null)
  const [analyticsLoading, setAnalyticsLoading] = useState(true)
  const [analyticsError, setAnalyticsError] = useState<string | null>(null)
  const [matchingDevices, setMatchingDevices] = useState<Device[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [filterError, setFilterError] = useState<string | null>(null)
  const [filterLoading, setFilterLoading] = useState(false)
  const [refreshVersion, setRefreshVersion] = useState(0)
  const [filters, setFilters] = useState<DashboardFilters>({ search: '', status: '', deviceType: '' })
  const [showAddDialog, setShowAddDialog] = useState(false)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)

  const hasFilters = Boolean(filters.search.trim() || filters.status || filters.deviceType)

  useEffect(() => {
    const controller = new AbortController()
    setError(null)

    deviceApi.list({}, controller.signal)
      .then(setInventory)
      .catch((cause: unknown) => {
        if (controller.signal.aborted) return
        setError(cause instanceof Error ? cause.message : 'Unable to load devices.')
      })

    return () => controller.abort()
  }, [refreshVersion])

  useEffect(() => {
    const controller = new AbortController()
    setAnalytics(null)
    setAnalyticsLoading(true)
    setAnalyticsError(null)

    deviceApi.analytics(controller.signal)
      .then(setAnalytics)
      .catch((cause: unknown) => {
        if (controller.signal.aborted) return
        setAnalyticsError(cause instanceof Error ? cause.message : 'Unable to load device analytics.')
      })
      .finally(() => {
        if (!controller.signal.aborted) setAnalyticsLoading(false)
      })

    return () => controller.abort()
  }, [refreshVersion])

  useEffect(() => {
    if (!hasFilters) {
      setMatchingDevices(null)
      setFilterLoading(false)
      setFilterError(null)
      return
    }

    const controller = new AbortController()
    setFilterLoading(true)
    setFilterError(null)

    deviceApi.list({
      ...(filters.search.trim() ? { search: filters.search.trim() } : {}),
      ...(filters.status ? { status: filters.status } : {}),
      ...(filters.deviceType ? { device_type: filters.deviceType } : {}),
    }, controller.signal)
      .then(setMatchingDevices)
      .catch((cause: unknown) => {
        if (controller.signal.aborted) return
        setFilterError(cause instanceof Error ? cause.message : 'Unable to filter devices.')
      })
      .finally(() => {
        if (!controller.signal.aborted) setFilterLoading(false)
      })

    return () => controller.abort()
  }, [filters.search, filters.status, filters.deviceType, hasFilters, refreshVersion])

  const onlineCount = inventory?.filter((device) => device.status === 'online').length ?? 0
  const offlineCount = inventory?.filter((device) => device.status === 'offline').length ?? 0
  const visibleDevices = hasFilters ? matchingDevices : inventory
  const deviceTypeAnalytics = (['router', 'switch', 'server'] as DeviceType[]).map((deviceType) => {
    const online = analytics?.device_counts_by_type_and_status.find(
      (row) => row.device_type === deviceType && row.status === 'online',
    )?.count ?? 0
    const offline = analytics?.device_counts_by_type_and_status.find(
      (row) => row.device_type === deviceType && row.status === 'offline',
    )?.count ?? 0
    return { deviceType, online, offline, total: online + offline }
  })

  function clearFilters() {
    setFilters({ search: '', status: '', deviceType: '' })
  }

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
            <button
              className="retry-button"
              onClick={() => {
                setInventory(null)
                setError(null)
                setRefreshVersion((version) => version + 1)
              }}
            >
              Retry <span aria-hidden="true">↗</span>
            </button>
          </section>
        ) : inventory === null ? (
          <section className="state-panel loading-panel" role="status" aria-live="polite">
            <span className="loading-mark" aria-hidden="true" />
            <p>Connecting to your device inventory…</p>
          </section>
        ) : (
          <>
            <section className="metric-grid" aria-label="Device totals">
              <article className="metric metric-total">
                <div className="metric-topline"><span>Total devices</span><span className="metric-index">01</span></div>
                <strong>{inventory.length}</strong>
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

            <section className="analytics-section device-analytics" aria-labelledby="device-analytics-title">
              <div className="analytics-heading">
                <div>
                  <p className="eyebrow">NETWORK BREAKDOWN</p>
                  <h2 id="device-analytics-title">Device Analytics</h2>
                </div>
                <div className="stack-legend" aria-label="Chart legend">
                  <span><i className="legend-online" />Online</span>
                  <span><i className="legend-offline" />Offline</span>
                </div>
              </div>
              {analyticsLoading ? (
                <p className="analytics-state" role="status">Loading device analytics…</p>
              ) : analyticsError ? (
                <p className="analytics-error" role="alert">Couldn’t load device analytics: {analyticsError}</p>
              ) : analytics && deviceTypeAnalytics.every((row) => row.total === 0) ? (
                <p className="analytics-empty" role="status">No device analytics are available yet.</p>
              ) : (
                <div className="device-chart">
                  {deviceTypeAnalytics.map(({ deviceType, online, offline, total }) => (
                    <div className="device-chart-row" key={deviceType}>
                      <div className="device-chart-label">
                        <span>{deviceType}</span>
                        <strong>{total}</strong>
                      </div>
                      <div
                        className="stack-track"
                        role="img"
                        aria-label={`${deviceType}: ${online} online, ${offline} offline`}
                      >
                        <span className="stack-online" style={{ width: `${total ? online / total * 100 : 0}%` }} />
                        <span className="stack-offline" style={{ width: `${total ? offline / total * 100 : 0}%` }} />
                      </div>
                      <div className="device-chart-values">
                        <span><i className="legend-online" />{online} online</span>
                        <span><i className="legend-offline" />{offline} offline</span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>

            <section className="analytics-section alert-analytics" aria-labelledby="alert-analytics-title">
              <div className="analytics-heading">
                <div>
                  <p className="eyebrow">EVENT OVERVIEW</p>
                  <h2 id="alert-analytics-title">Alert Analytics</h2>
                </div>
              </div>
              {analyticsLoading ? (
                <p className="analytics-state" role="status">Loading alert analytics…</p>
              ) : analyticsError ? (
                <p className="analytics-error" role="alert">Couldn’t load alert analytics: {analyticsError}</p>
              ) : analytics ? (
                <>
                  <div className="alert-summary" aria-label="Alert totals">
                    <article className="alert-summary-item">
                      <span>Total alerts</span>
                      <strong>{analytics.total_alerts}</strong>
                    </article>
                    <article className="alert-summary-item">
                      <span>Devices with repeated alerts</span>
                      <strong>{analytics.devices_with_repeated_alerts.length}</strong>
                    </article>
                  </div>
                  <div className="alert-details-grid">
                    <section className="alert-detail" aria-labelledby="repeated-alerts-title">
                      <div className="alert-detail-heading">
                        <h3 id="repeated-alerts-title">Repeated alerts</h3>
                        <span>{analytics.devices_with_repeated_alerts.length}</span>
                      </div>
                      {analytics.devices_with_repeated_alerts.length === 0 ? (
                        <p className="analytics-empty compact-empty" role="status">No devices have repeated alerts.</p>
                      ) : (
                        <div className="analytics-table-wrap">
                          <table className="analytics-table">
                            <thead>
                              <tr><th scope="col">Device</th><th scope="col">Device ID</th><th scope="col">Alerts</th></tr>
                            </thead>
                            <tbody>
                              {analytics.devices_with_repeated_alerts.map((device) => (
                                <tr key={device.device_id}>
                                  <td className="name-cell">{device.device_name}</td>
                                  <td className="id-cell">{device.device_id}</td>
                                  <td><strong>{device.alert_count}</strong></td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      )}
                    </section>
                    <section className="alert-detail" aria-labelledby="latest-alerts-title">
                      <div className="alert-detail-heading">
                        <h3 id="latest-alerts-title">Latest alerts</h3>
                        <span>{analytics.latest_alerts.length}</span>
                      </div>
                      {analytics.latest_alerts.length === 0 ? (
                        <p className="analytics-empty compact-empty" role="status">No alerts to show.</p>
                      ) : (
                        <div className="latest-alert-list">
                          {analytics.latest_alerts.map((alert) => (
                            <article className="latest-alert-card" key={alert.id}>
                              <div className="latest-alert-meta">
                                <strong>{alert.device_name}</strong>
                                <time dateTime={alert.created_at}>{new Date(alert.created_at).toLocaleString()}</time>
                              </div>
                              <p>{alert.message}</p>
                            </article>
                          ))}
                        </div>
                      )}
                    </section>
                  </div>
                </>
              ) : null}
            </section>

            <section className="inventory-section" aria-labelledby="inventory-title">
              <div className="section-heading">
                <div>
                  <p className="eyebrow">INVENTORY</p>
                  <h2 id="inventory-title">{hasFilters ? 'Matching devices' : 'All devices'} <span>{visibleDevices?.length.toString().padStart(2, '0') ?? '…'}</span></h2>
                </div>
                <div className="section-actions">
                  <p className="inventory-caption">Sorted by device ID</p>
                  <button
                    className="add-device-button"
                    type="button"
                    onClick={() => {
                      setSuccessMessage(null)
                      setShowAddDialog(true)
                    }}
                  >
                    <span aria-hidden="true">+</span> Add Device
                  </button>
                </div>
              </div>
              <div className="filter-bar" aria-label="Search and filter devices">
                <label className="filter-field search-field">
                  <span>Search devices</span>
                  <input
                    type="search"
                    value={filters.search}
                    placeholder="Search by device name"
                    onChange={(event) => setFilters((current) => ({ ...current, search: event.target.value }))}
                  />
                </label>
                <label className="filter-field">
                  <span>Status</span>
                  <select
                    value={filters.status}
                    onChange={(event) => setFilters((current) => ({ ...current, status: event.target.value as DeviceStatus | '' }))}
                  >
                    <option value="">All</option>
                    <option value="online">Online</option>
                    <option value="offline">Offline</option>
                  </select>
                </label>
                <label className="filter-field">
                  <span>Device type</span>
                  <select
                    value={filters.deviceType}
                    onChange={(event) => setFilters((current) => ({ ...current, deviceType: event.target.value as DeviceType | '' }))}
                  >
                    <option value="">All</option>
                    <option value="router">Router</option>
                    <option value="switch">Switch</option>
                    <option value="server">Server</option>
                  </select>
                </label>
                <button className="clear-filters-button" type="button" disabled={!hasFilters} onClick={clearFilters}>
                  Clear filters
                </button>
              </div>

              {successMessage && <p className="success-message" role="status">{successMessage}</p>}
              {filterError && <p className="filter-error" role="alert">Couldn’t load filtered devices: {filterError}</p>}
              {filterLoading && <p className="filter-progress" role="status">Updating device list…</p>}
              {filterError ? null : filterLoading && visibleDevices === null ? (
                <section className="state-panel loading-panel" role="status" aria-live="polite">
                  <span className="loading-mark" aria-hidden="true" />
                  <p>Loading matching devices…</p>
                </section>
              ) : visibleDevices?.length === 0 ? (
                <div className="empty-state" role="status">
                  <span className="empty-line" />
                  <h3>{hasFilters ? 'No devices match these filters' : 'No devices in your inventory'}</h3>
                  <p>{hasFilters ? 'Try another search or clear the selected filters.' : 'When devices are available, they’ll appear here.'}</p>
                  {hasFilters && <button className="empty-clear-button" type="button" onClick={clearFilters}>Clear filters</button>}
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
                      {visibleDevices?.map((device) => (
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
      {showAddDialog && (
        <AddDeviceDialog
          onClose={() => setShowAddDialog(false)}
          onCreated={(device) => {
            setSuccessMessage(`${device.name} was registered successfully.`)
            setRefreshVersion((version) => version + 1)
          }}
        />
      )}
    </div>
  )
}

export default App