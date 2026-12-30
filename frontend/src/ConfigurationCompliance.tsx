import { useEffect, useState } from 'react'
import './SNMPTrapMonitoring.css'
import './ConfigurationCompliance.css'

type ConfigEvent = {
  id: number
  sample_time: string
  device: string
  status: string
  previous_status?: string | null
  baseline_hash: string | null
  current_hash: string | null
  differences: string
  error_message: string | null
  test_marker?: boolean
  data_freshness?: string
}

type ConfigStatistics = {
  total_changes: number
  operational_drift_events: number
  test_drift_events: number
  operational_recoveries: number
  test_recoveries: number
}

type ConfigStatus = {
  current: ConfigEvent | null
  statistics: ConfigStatistics
}

type Filter = 'all' | 'operational' | 'test'

export default function ConfigurationCompliance() {
  const [data, setData] = useState<ConfigStatus | null>(null)
  const [events, setEvents] = useState<ConfigEvent[]>([])
  const [filter, setFilter] = useState<Filter>('all')
  const [connection, setConnection] = useState('Connecting')

  useEffect(() => {
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout>

    async function loadConfiguration() {
      const params = new URLSearchParams({ limit: '50' })

      if (filter !== 'all') {
        params.set(
          'test_marker',
          filter === 'test' ? 'true' : 'false'
        )
      }

      try {
        const [statusResponse, eventsResponse] = await Promise.all([
          fetch('/api/config-drift/status', {
            signal: controller.signal
          }),
          fetch(`/api/config-drift/events?${params}`, {
            signal: controller.signal
          })
        ])

        if (!statusResponse.ok || !eventsResponse.ok) {
          throw new Error('Configuration API unavailable')
        }

        const [statusData, eventsData] = await Promise.all([
          statusResponse.json(),
          eventsResponse.json()
        ])

        if (!controller.signal.aborted) {
          setData(statusData)
          setEvents(eventsData)
          setConnection('Live')
        }
      } catch {
        if (!controller.signal.aborted) {
          setConnection('Connection unavailable')
        }
      } finally {
        if (!controller.signal.aborted) {
          timer = setTimeout(loadConfiguration, 5000)
        }
      }
    }

    setConnection('Connecting')
    setEvents([])
    loadConfiguration()

    return () => {
      controller.abort()
      clearTimeout(timer)
    }
  }, [filter])

  const current = data?.current
  const stats = data?.statistics

  const fresh =
    connection === 'Live' &&
    current?.data_freshness === 'FRESH' &&
    current.status !== 'COLLECTION_ERROR'

  const status = fresh
    ? current.status
    : 'UNKNOWN'

  const metrics = [
    {
      label: 'Operational drift events',
      value: stats?.operational_drift_events
    },
    {
      label: 'Test drift events',
      value: stats?.test_drift_events
    },
    {
      label: 'Operational recoveries',
      value: stats?.operational_recoveries
    },
    {
      label: 'Test recoveries',
      value: stats?.test_recoveries
    }
  ]

  return (
    <section className="snmp-trap-section">
      <header className="snmp-trap-header">
        <div>
          <h2>Configuration Compliance</h2>
          <p>IPv4 firewall policy and approved baseline monitoring</p>
        </div>

        <span className={`snmp-trap-status ${
          connection === 'Live' ? 'online' : 'offline'
        }`}>
          ● {connection}
        </span>
      </header>

      <div className={`config-status ${status.toLowerCase()}`}>
        <strong>{status.replaceAll('_', ' ')}</strong>

        <p>
          {current?.device ?? 'ns-router'} · {
            fresh
              ? 'Fresh configuration sample'
              : 'Current configuration not verified'
          }
        </p>

        {current && (
          <p>
            Last recorded status: {current.status}
            {' · '}
            {new Date(current.sample_time).toLocaleString()}
          </p>
        )}

        {current?.error_message && (
          <p>{current.error_message}</p>
        )}
      </div>

      <div className="snmp-trap-metrics">
        {metrics.map(metric => (
          <div className="snmp-trap-card" key={metric.label}>
            <span>{metric.label}</span>
            <strong>{metric.value ?? '—'}</strong>
          </div>
        ))}
      </div>

      <div className="snmp-trap-panel config-fingerprints">
        <h3>Configuration Fingerprints</h3>

        <span>Approved baseline SHA-256 (last sample)</span>
        <code>{current?.baseline_hash ?? 'Unavailable'}</code>

        <span>Observed configuration SHA-256 (last sample)</span>
        <code>{current?.current_hash ?? 'Unavailable'}</code>

        {current?.differences && (
          <details>
            <summary>View latest recorded differences</summary>
            <pre className="config-diff">
              {current.differences}
            </pre>
          </details>
        )}
      </div>

      <div className="snmp-trap-panel">
        <div className="snmp-trap-toolbar">
          <h3>Configuration Change History</h3>

          <select
            aria-label="Filter configuration events"
            value={filter}
            onChange={event =>
              setFilter(event.target.value as Filter)
            }
          >
            <option value="all">All events</option>
            <option value="operational">Operational only</option>
            <option value="test">Test events only</option>
          </select>
        </div>

        <div className="snmp-trap-table-wrap">
          <table className="snmp-trap-table">
            <thead>
              <tr>
                <th>Time</th>
                <th>Device</th>
                <th>Previous status</th>
                <th>Current status</th>
                <th>Origin</th>
                <th>Evidence</th>
              </tr>
            </thead>

            <tbody>
              {events.map(event => (
                <tr key={event.id}>
                  <td>
                    {new Date(event.sample_time).toLocaleString()}
                  </td>

                  <td>{event.device}</td>

                  <td>{event.previous_status ?? 'Initial check'}</td>

                  <td>
                    <span className={`config-event-badge ${
                      event.status.toLowerCase()
                    }`}>
                      {event.status}
                    </span>
                  </td>

                  <td>
                    <span className={`snmp-trap-badge ${
                      event.test_marker ? 'test' : 'device'
                    }`}>
                      {event.test_marker ? 'Test' : 'Operational'}
                    </span>
                  </td>

                  <td>
                    <details>
                      <summary>View</summary>

                      <small>Observed SHA-256:</small>
                      <pre>{event.current_hash ?? 'Unavailable'}</pre>

                      <pre className="config-diff">
                        {event.differences ||
                          event.error_message ||
                          'No configuration differences'}
                      </pre>
                    </details>
                  </td>
                </tr>
              ))}

              {events.length === 0 && (
                <tr>
                  <td colSpan={6}>
                    {connection === 'Live'
                      ? 'No matching events'
                      : connection}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  )
}