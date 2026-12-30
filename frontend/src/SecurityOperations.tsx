import SecurityInvestigations from './SecurityInvestigations'
import { useEffect, useState } from 'react'
import './SecurityOperations.css'

type SecurityStats = {
  total_alerts: number
  blocked: number
  allowed: number
  unmatched: number
  ambiguous: number
  unique_sources: number
  unique_signatures: number
  recent_alerts: number
}

type SecurityAlert = {
  alert_id: number
  event_time: string
  source_ip: string
  destination_ip: string
  source_port: number
  destination_port: number
  protocol: string
  signature_id: number
  signature: string
  severity: number
  firewall_event_id: number | null
  firewall_action: string | null
  correlation_status: string
}

type TimelinePoint = {
  timestamp: string
  total: number
  blocked: number
  allowed: number
  unmatched: number
  ambiguous: number
}

type Signature = {
  signature_id: number
  signature: string
  severity: number
  alert_count: number
  last_seen: string
}

async function getJson<T>(
  url: string,
  signal: AbortSignal
): Promise<T> {
  const response = await fetch(url, { signal })

  if (!response.ok) {
    throw new Error(`API error: ${response.status}`)
  }

  return response.json()
}

const statusLabels: Record<string, string> = {
  DETECTED_AND_BLOCKED: 'Detected and blocked',
  DETECTED_AND_ALLOWED: 'Detected and allowed',
  UNMATCHED: 'Unmatched',
  AMBIGUOUS: 'Ambiguous',
  UNKNOWN: 'Unknown'
}

export default function SecurityOperations() {
  const [stats, setStats] = useState<SecurityStats | null>(null)
  const [alerts, setAlerts] = useState<SecurityAlert[]>([])
  const [timeline, setTimeline] = useState<TimelinePoint[]>([])
  const [signatures, setSignatures] = useState<Signature[]>([])
  const [filter, setFilter] = useState('ALL')
  const [error, setError] = useState('')
  const [updated, setUpdated] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout>

    async function loadSecurityData() {
      try {
        const filterQuery =
          filter === 'ALL'
            ? ''
            : `&status=${encodeURIComponent(filter)}`

        const [s, a, t, d] = await Promise.all([
          getJson<SecurityStats>(
            '/api/security/stats',
            controller.signal
          ),
          getJson<SecurityAlert[]>(
            `/api/security/alerts?limit=25${filterQuery}`,
            controller.signal
          ),
          getJson<TimelinePoint[]>(
            '/api/security/timeline',
            controller.signal
          ),
          getJson<Signature[]>(
            '/api/security/signatures',
            controller.signal
          )
        ])

        setStats(s)
        setAlerts(a)
        setTimeline(t)
        setSignatures(d)
        setUpdated(new Date().toLocaleTimeString())
        setError('')
      } catch {
        if (!controller.signal.aborted) {
          setError('Unable to retrieve security data')
        }
      } finally {
        if (!controller.signal.aborted) {
          timer = setTimeout(loadSecurityData, 3000)
        }
      }
    }

    loadSecurityData()

    return () => {
      controller.abort()
      clearTimeout(timer)
    }
  }, [filter])

  const maxAlerts = Math.max(
    1,
    ...timeline.map(point => point.total)
  )

  const metrics = [
    {
      label: 'Total IDS alerts',
      value: stats?.total_alerts,
      color: ''
    },
    {
      label: 'Detected and blocked',
      value: stats?.blocked,
      color: 'soc-green'
    },
    {
      label: 'Detected and allowed',
      value: stats?.allowed,
      color: 'soc-red'
    },
    {
      label: 'Unmatched alerts',
      value: stats?.unmatched,
      color: 'soc-amber'
    },
    {
      label: 'Ambiguous matches',
      value: stats?.ambiguous,
      color: 'soc-amber'
    },
    {
      label: 'Last 5 minutes',
      value: stats?.recent_alerts,
      color: 'soc-blue'
    }
  ]

  return (
    <section className="soc-section">
      <header className="soc-header">
        <div>
          <h2>Security Operations</h2>
          <p>Intrusion detection and firewall correlation</p>
        </div>

        <span className={`soc-live ${error ? 'soc-offline' : ''}`}>
          {error
            ? 'Data unavailable'
            : updated
              ? '● Live'
              : 'Connecting'}
        </span>
      </header>

      {error && (
        <div className="soc-error">
          {error}. Displayed records may be outdated.
        </div>
      )}

      <div className="soc-metrics">
        {metrics.map(metric => (
          <div className="soc-card" key={metric.label}>
            <span>{metric.label}</span>
            <strong className={metric.color}>
              {metric.value?.toLocaleString() ?? '—'}
            </strong>
          </div>
        ))}
      </div>

      <div className="soc-panel">
        <div className="soc-panel-heading">
          <div>
            <h3>Security Alert Timeline</h3>
            <p>Detection events over the last 60 minutes</p>
          </div>

          <div className="soc-legend">
            <span className="soc-green">● Blocked</span>
            <span className="soc-red">● Allowed</span>
            <span className="soc-amber">● Unconfirmed</span>
          </div>
        </div>

        <div className="soc-chart">
          {timeline.map(point => (
            <div
              className="soc-bar-column"
              key={point.timestamp}
              title={`${new Date(point.timestamp).toLocaleTimeString()}
Total: ${point.total}
Blocked: ${point.blocked}
Allowed: ${point.allowed}
Unmatched: ${point.unmatched}
Ambiguous: ${point.ambiguous}`}
            >
              <div
                className="soc-bar-other"
                style={{
                  height: `${Math.max(
                    0,
                    point.total - point.blocked - point.allowed
                  ) / maxAlerts * 100}%`
                }}
              />
              <div
                className="soc-bar-allowed"
                style={{
                  height: `${point.allowed / maxAlerts * 100}%`
                }}
              />
              <div
                className="soc-bar-blocked"
                style={{
                  height: `${point.blocked / maxAlerts * 100}%`
                }}
              />
            </div>
          ))}
        </div>

        <div className="soc-chart-axis">
          <span>60 minutes ago</span>
          <span>30 minutes ago</span>
          <span>Now</span>
        </div>
      </div>

      <div className="soc-panel">
        <h3>Detection Signatures</h3>

        {signatures.length === 0 && (
          <p>No detection signatures recorded.</p>
        )}

        {signatures.map(signature => (
          <div
            className="soc-signature"
            key={`${signature.signature_id}-${signature.severity}`}
          >
            <div>
              <strong>{signature.signature}</strong>
              <p>
                SID: {signature.signature_id}
                {' · '}
                IDS priority: {signature.severity}
              </p>
            </div>

            <span className="soc-signature-count">
              {signature.alert_count} alerts
            </span>
          </div>
        ))}
      </div>

      <div className="soc-panel">
        <div className="soc-panel-heading">
          <div>
            <h3>Security Event Investigation</h3>
            <p>Correlated IDS and firewall records</p>
          </div>

          <select
            className="soc-filter"
            value={filter}
            onChange={event => setFilter(event.target.value)}
          >
            <option value="ALL">All events</option>
            <option value="DETECTED_AND_BLOCKED">
              Detected and blocked
            </option>
            <option value="DETECTED_AND_ALLOWED">
              Detected and allowed
            </option>
            <option value="UNMATCHED">Unmatched</option>
            <option value="AMBIGUOUS">Ambiguous</option>
          </select>
        </div>

        <div className="soc-table-wrapper">
          <table className="soc-table">
            <thead>
              <tr>
                <th>Time</th>
                <th>Source</th>
                <th>Destination</th>
                <th>Protocol</th>
                <th>Signature</th>
                <th>Firewall ID</th>
                <th>Status</th>
              </tr>
            </thead>

            <tbody>
              {alerts.map(alert => (
                <tr key={alert.alert_id}>
                  <td>
                    {new Date(alert.event_time).toLocaleString()}
                  </td>
                  <td>{alert.source_ip}:{alert.source_port}</td>
                  <td>
                    {alert.destination_ip}:{alert.destination_port}
                  </td>
                  <td>{alert.protocol}</td>
                  <td>{alert.signature}</td>
                  <td>{alert.firewall_event_id ?? '—'}</td>
                  <td>
                    <span className={
                      `soc-status ${alert.correlation_status.toLowerCase()}`
                    }>
                      {statusLabels[alert.correlation_status]
                        ?? alert.correlation_status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {alerts.length === 0 && (
            <p className="soc-empty">No matching security events.</p>
          )}
        </div>
      </div>

      <SecurityInvestigations />

      <div className="soc-footer">
        {stats?.unique_sources ?? 0} unique sources
        {' · '}
        {stats?.unique_signatures ?? 0} detection signatures
        {' · '}
        Last updated: {updated || 'Waiting for data'}
      </div>
    </section>
  )
}