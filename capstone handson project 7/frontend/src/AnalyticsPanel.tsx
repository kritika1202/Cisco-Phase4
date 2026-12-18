import { useEffect, useState } from 'react'
import { fetchAnalytics, type Analytics } from './api'

type State = { kind: 'loading' } | { kind: 'error'; message: string } | { kind: 'ready'; data: Analytics }

export default function AnalyticsPanel({ reload }: { reload: number }) {
  const [state, setState] = useState<State>({ kind: 'loading' })
  const [retry, setRetry] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    setState({ kind: 'loading' })
    fetchAnalytics(controller.signal).then((data) => setState({ kind: 'ready', data }))
      .catch((error: unknown) => {
        if (!controller.signal.aborted) setState({ kind: 'error', message: error instanceof Error ? error.message : 'Could not load analytics.' })
      })
    return () => controller.abort()
  }, [reload, retry])

  if (state.kind === 'loading') return <section className="panel analytics"><h2>Analytics</h2><p role="status">Loading analytics…</p></section>
  if (state.kind === 'error') return <section className="panel analytics"><h2>Analytics</h2><p role="alert">{state.message} <button onClick={() => setRetry((value) => value + 1)}>Try again</button></p></section>
  const { data } = state
  return <section className="analytics-grid" aria-label="Network analytics">
    <article className="panel analytics">
      <h2>Device analytics</h2><p>Online and offline devices by type</p>
      {data.total_devices === 0 ? <p>No devices to analyze.</p> : data.by_type.map((group) => {
        const total = group.online + group.offline
        return <div className="distribution" key={group.device_type}>
          <div className="bar-label"><strong className="capitalize">{group.device_type}</strong><span>{group.online} online · {group.offline} offline</span></div>
          <div className="bar" aria-label={`${group.device_type}: ${group.online} online, ${group.offline} offline`}>
            <span className="bar-online" style={{ width: `${total ? group.online / total * 100 : 0}%` }} />
            <span className="bar-offline" style={{ width: `${total ? group.offline / total * 100 : 0}%` }} />
          </div>
        </div>
      })}
    </article>
    <article className="panel analytics">
      <h2>Alert analytics</h2>
      <div className="alert-totals"><span>Total alerts <strong>{data.total_alerts}</strong></span><span>Repeated-alert devices <strong>{data.repeated_alert_devices.length}</strong></span></div>
      <h3>Repeated alerts</h3>
      {data.repeated_alert_devices.length === 0 ? <p>No repeated alerts.</p> : <div className="table-wrap">
        <table className="analytics-table"><thead><tr><th>Device</th><th>Alerts</th></tr></thead><tbody>
          {data.repeated_alert_devices.map((device) => <tr key={device.device_id}><td>{device.device_name} ({device.device_id})</td><td>{device.alert_count}</td></tr>)}
        </tbody></table>
      </div>}
      <h3>Latest alerts by device</h3>
      {data.latest_alerts.length === 0 ? <p>No alerts yet.</p> : <ul className="alert-list">
        {data.latest_alerts.map((alert) => <li key={alert.id}><strong>{alert.device_name}</strong><span>{alert.message}</span><time dateTime={alert.timestamp}>{new Date(alert.timestamp.endsWith('Z') || /[+-]\d\d:\d\d$/.test(alert.timestamp) ? alert.timestamp : `${alert.timestamp}Z`).toLocaleString()}</time></li>)}
      </ul>}
    </article>
  </section>
}
