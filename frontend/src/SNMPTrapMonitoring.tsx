import { useEffect, useState } from 'react'
import './SNMPTrapMonitoring.css'

type TrapStats = {
  total_traps: number
  automatic_traps: number
  test_traps: number
  warnings: number
  device_restarts: number
  recent_traps: number
  last_seen: string | null
}

type TrapEvent = {
  id: number
  received_at: string
  source_ip: string
  device: string
  trap_oid: string
  trap_name: string
  severity: string
  category: string
  test_marker: boolean
  raw_varbinds: string
}

type EventFilter = 'all' | 'device' | 'test'

export default function SNMPTrapMonitoring() {
  const [stats, setStats] = useState<TrapStats | null>(null)
  const [events, setEvents] = useState<TrapEvent[]>([])
  const [filter, setFilter] = useState<EventFilter>('all')
  const [status, setStatus] = useState('Connecting')

  useEffect(() => {
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout>

    async function loadTraps() {
      const params = new URLSearchParams({ limit: '50' })

      if (filter !== 'all') {
        params.set(
          'test_marker',
          filter === 'test' ? 'true' : 'false'
        )
      }

      try {
        const [statsResponse, eventsResponse] = await Promise.all([
          fetch('/api/snmp-traps/stats', {
            signal: controller.signal
          }),
          fetch(`/api/snmp-traps/events?${params}`, {
            signal: controller.signal
          })
        ])

        if (!statsResponse.ok || !eventsResponse.ok) {
          throw new Error('SNMP trap API unavailable')
        }

        const [statsData, eventsData] = await Promise.all([
          statsResponse.json(),
          eventsResponse.json()
        ])

        if (!controller.signal.aborted) {
          setStats(statsData)
          setEvents(eventsData)
          setStatus('Live')
        }
      } catch {
        if (!controller.signal.aborted) {
          setStatus('Connection unavailable')
        }
      } finally {
        if (!controller.signal.aborted) {
          timer = setTimeout(loadTraps, 5000)
        }
      }
    }

    setEvents([])
    setStatus('Connecting')
    loadTraps()

    return () => {
      controller.abort()
      clearTimeout(timer)
    }
  }, [filter])

  const metrics = [
    { label: 'Total notifications', value: stats?.total_traps },
    { label: 'Device-generated', value: stats?.automatic_traps, color: '#63d2bc' },
    { label: 'Test notifications', value: stats?.test_traps, color: '#91aaff' },
    { label: 'Warnings (all events)', value: stats?.warnings, color: '#f5bd62' },
    { label: 'Startup / restart traps', value: stats?.device_restarts },
    { label: 'Last 5 minutes', value: stats?.recent_traps }
  ]

  return (
    <section className="snmp-trap-section">
      <header className="snmp-trap-header">
        <div>
          <h2>SNMP Trap Monitoring</h2>
          <p>Authenticated device notifications and interface events</p>
        </div>

        <span
          className={`snmp-trap-status ${
            status === 'Live' ? 'online' : 'offline'
          }`}
          aria-live="polite"
        >
          ● {status}
        </span>
      </header>

      <div className="snmp-trap-metrics">
        {metrics.map(metric => (
          <div className="snmp-trap-card" key={metric.label}>
            <span>{metric.label}</span>
            <strong style={{ color: metric.color }}>
              {metric.value?.toLocaleString() ?? '—'}
            </strong>
          </div>
        ))}
      </div>

      <div className="snmp-trap-panel">
        <div className="snmp-trap-toolbar">
          <h3>Notification History</h3>

          <select
            aria-label="Filter SNMP notifications"
            value={filter}
            onChange={event =>
              setFilter(event.target.value as EventFilter)
            }
          >
            <option value="all">All notifications</option>
            <option value="device">Device-generated only</option>
            <option value="test">Test notifications only</option>
          </select>
        </div>

        <p className="snmp-trap-last-seen">
          Last received: {
            stats?.last_seen
              ? new Date(stats.last_seen).toLocaleString()
              : 'No notifications'
          }
        </p>

        <div className="snmp-trap-table-wrap">
          <table className="snmp-trap-table">
            <thead>
              <tr>
                <th>Received</th>
                <th>Device</th>
                <th>Notification</th>
                <th>Severity</th>
                <th>Origin</th>
                <th>Details</th>
              </tr>
            </thead>

            <tbody>
              {events.map(event => (
                <tr key={event.id}>
                  <td>
                    {new Date(event.received_at).toLocaleString()}
                  </td>

                  <td>
                    {event.device}
                    <small>{event.source_ip}</small>
                  </td>

                  <td>
                    {event.trap_name}
                    <small>{event.category}</small>
                  </td>

                  <td>
                    <span className={`snmp-trap-badge ${
                      event.severity.toLowerCase()
                    }`}>
                      {event.severity}
                    </span>
                  </td>

                  <td>
                    <span className={`snmp-trap-badge ${
                      event.test_marker ? 'test' : 'device'
                    }`}>
                      {event.test_marker ? 'Test' : 'Device'}
                    </span>
                  </td>

                  <td>
                    <details>
                      <summary>View</summary>
                      <small>OID: {event.trap_oid}</small>
                      <pre>{event.raw_varbinds}</pre>
                    </details>
                  </td>
                </tr>
              ))}

              {events.length === 0 && (
                <tr>
                  <td colSpan={6}>
                    {status === 'Live'
                      ? 'No matching notifications'
                      : status}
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