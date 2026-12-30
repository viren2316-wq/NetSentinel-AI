import { useEffect, useState } from 'react'

type SyslogStats = {
  total_logs: number
  errors: number
  warnings: number
  devices: number
  recent_logs: number
}

type SyslogEvent = {
  id: number
  received_at: string
  device: string
  source_ip: string
  severity: number | null
  severity_name: string
  category: string
  message: string
}

export default function SyslogMonitoring() {

  const [stats, setStats] = useState<SyslogStats | null>(null)

  const [events, setEvents] = useState<SyslogEvent[]>([])

  const [severity, setSeverity] = useState('ALL')
  const [search, setSearch] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {

    const controller = new AbortController()

    let timer: ReturnType<typeof setTimeout>

    async function refresh() {

      try {

        const filter =
          severity === 'ALL'
            ? ''
            : `&severity=${severity}`

        const [s, e] = await Promise.all([

          fetch(
            '/api/syslog/stats',
            { signal: controller.signal }
          ),

          fetch(
            `/api/syslog/events?limit=50${filter}`,
            { signal: controller.signal }
          )

        ])

        if (!s.ok || !e.ok) {
          throw new Error('Syslog API unavailable')
        }

        setStats(await s.json())
        setEvents(await e.json())
        setError('')

      } catch {

        if (!controller.signal.aborted) {
          setError('Unable to retrieve syslog data')
        }

      } finally {

        if (!controller.signal.aborted) {
          timer = setTimeout(refresh, 3000)
        }
      }
    }

    refresh()

    return () => {

      controller.abort()
      clearTimeout(timer)

    }

  }, [severity])


  const filtered = events.filter(event =>

    `${event.device} ${event.category} ${event.message}`
      .toLowerCase()
      .includes(search.toLowerCase())
  )


  function severityColor(value: number | null) {

    if (value !== null && value <= 3) {
      return 'detected_and_allowed'
    }

    if (value === 4) {
      return 'unmatched'
    }

    return 'detected_and_blocked'
  }


  return (

    <section className="soc-section">

      <header className="soc-header">

        <div>

          <h2>Centralized Syslog</h2>

          <p>
            Network device logs and event categorization
          </p>

        </div>

        <span className="soc-live">
          {error ? 'Data unavailable' : 'Live updates'}
        </span>

      </header>

      {error && (
        <div className="soc-error">{error}</div>
      )}

      <div className="soc-metrics">

        <div className="soc-card">
          <span>Total logs</span>
          <strong>{stats?.total_logs ?? '—'}</strong>
        </div>

        <div className="soc-card">
          <span>Error or higher</span>
          <strong className="soc-red">
            {stats?.errors ?? '—'}
          </strong>
        </div>

        <div className="soc-card">
          <span>Warnings</span>
          <strong className="soc-amber">
            {stats?.warnings ?? '—'}
          </strong>
        </div>

        <div className="soc-card">
          <span>Reporting devices</span>
          <strong className="soc-green">
            {stats?.devices ?? '—'}
          </strong>
        </div>

        <div className="soc-card">
          <span>Last 5 minutes</span>
          <strong className="soc-blue">
            {stats?.recent_logs ?? '—'}
          </strong>
        </div>

      </div>

      <div className="soc-panel">

        <div className="soc-panel-heading">

          <h3>System Log Explorer</h3>

          <div style={{
            display: 'flex',
            gap: 10,
            flexWrap: 'wrap'
          }}>

            <input
              className="soc-filter"
              placeholder="Search displayed logs..."
              aria-label="Search logs"
              value={search}
              onChange={event =>
                setSearch(event.target.value)
              }
            />

            <select
              className="soc-filter"
              value={severity}
              onChange={event =>
                setSeverity(event.target.value)
              }
            >
              <option value="ALL">All severities</option>
              <option value="0">Emergency</option>
              <option value="1">Alert</option>
              <option value="2">Critical</option>
              <option value="3">Error</option>
              <option value="4">Warning</option>
              <option value="5">Notice</option>
              <option value="6">Informational</option>
              <option value="7">Debug</option>
            </select>

          </div>

        </div>

        <div className="soc-table-wrapper">

          <table className="soc-table">

            <thead>
              <tr>
                <th>Received</th>
                <th>Device</th>
                <th>Source</th>
                <th>Severity</th>
                <th>Category</th>
                <th>Message</th>
              </tr>
            </thead>

            <tbody>

              {filtered.map(event => (

                <tr key={event.id}>

                  <td>
                    {new Date(
                      event.received_at
                    ).toLocaleString()}
                  </td>

                  <td>{event.device}</td>

                  <td>{event.source_ip}</td>

                  <td>

                    <span className={
                      `soc-status ${
                        severityColor(event.severity)
                      }`
                    }>
                      {event.severity_name}
                    </span>

                  </td>

                  <td>{event.category}</td>

                  <td style={{
                    whiteSpace: 'normal',
                    overflowWrap: 'anywhere'
                  }}>
                    {event.message}
                  </td>

                </tr>

              ))}

            </tbody>

          </table>

          {!filtered.length && (
            <p className="soc-empty">
              No matching log records.
            </p>
          )}

        </div>

      </div>

    </section>
  )
}