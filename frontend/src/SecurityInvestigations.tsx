import { useEffect, useState } from 'react'

type Incident = {
  incident_id: number
  source_ip: string
  destination_ip: string
  destination_port: number
  signature: string
  alert_count: number
  blocked_count: number
  allowed_count: number
  unmatched_count: number
  ambiguous_count: number
  last_seen: string
}

type Anomaly = {
  anomaly_id: number
  detected_at: string
  source_ip: string
  destination_ip: string
  destination_port: number
  anomaly_type: string
  attempts_in_window: number
  related_alerts: number
  blocked_alerts: number
  investigation_status: string
}

type Evidence = {
  alert_id: number
  event_time: string
  firewall_event_id: number | null
  firewall_action: string | null
  correlation_status: string
}

type Investigation = {
  incident: Incident
  evidence: Evidence[]
}

async function readData<T>(
  url: string,
  signal: AbortSignal
): Promise<T> {
  const response = await fetch(url, { signal })

  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`)
  }

  return response.json()
}

export default function SecurityInvestigations() {
  const [incidents, setIncidents] = useState<Incident[]>([])
  const [anomalies, setAnomalies] = useState<Anomaly[]>([])
  const [selected, setSelected] = useState<number | null>(null)
  const [details, setDetails] = useState<Investigation | null>(null)
  const [error, setError] = useState('')
  const [detailError, setDetailError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout>

    async function refresh() {
      try {
        const [i, a] = await Promise.all([
          readData<Incident[]>(
            '/api/security/incidents?limit=10',
            controller.signal
          ),
          readData<Anomaly[]>(
            '/api/security/anomalies?limit=5',
            controller.signal
          )
        ])

        setIncidents(i)
        setAnomalies(a)
        setError('')
      } catch {
        if (!controller.signal.aborted) {
          setError('Investigation data unavailable')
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
  }, [])

  useEffect(() => {
    if (selected === null) return

    const controller = new AbortController()

    setDetails(null)
    setDetailError('')

    readData<Investigation>(
      `/api/security/incidents/${selected}`,
      controller.signal
    )
      .then(setDetails)
      .catch(() => {
        if (!controller.signal.aborted) {
          setDetailError('Unable to load incident evidence')
        }
      })

    return () => controller.abort()
  }, [selected])

  return (
    <>
      {error && <div className="soc-error">{error}</div>}

      <div className="soc-panel">
        <h3>Automated Anomaly Detection</h3>
        <p>Latest behavioral detection results</p>

        {!anomalies.length && (
          <p>No anomalies recorded.</p>
        )}

        {anomalies.map(anomaly => (
          <div
            className="soc-signature"
            key={anomaly.anomaly_id}
          >
            <div>
              <strong className="soc-amber">
                {anomaly.anomaly_type}
              </strong>

              <p>
                {anomaly.source_ip} → {anomaly.destination_ip}:
                {anomaly.destination_port}
              </p>

              <p>
                {anomaly.attempts_in_window} connection attempts
                {' · '}
                {anomaly.related_alerts} related alerts
                {' · '}
                {anomaly.blocked_alerts} confirmed blocked
              </p>

              <p>
                {new Date(anomaly.detected_at).toLocaleString()}
              </p>
            </div>

            <span className="soc-status unmatched">
              {anomaly.investigation_status}
            </span>
          </div>
        ))}
      </div>

      <div className="soc-panel">
        <h3>Grouped Security Incidents</h3>
        <p>Select an incident to investigate its evidence</p>

        <div className="soc-table-wrapper">
          <table className="soc-table">
            <thead>
              <tr>
                <th>Incident</th>
                <th>Source</th>
                <th>Destination</th>
                <th>Alerts</th>
                <th>Blocked</th>
                <th>Unconfirmed</th>
                <th>Investigation</th>
              </tr>
            </thead>

            <tbody>
              {incidents.map(incident => (
                <tr key={incident.incident_id}>
                  <td>#{incident.incident_id}</td>
                  <td>{incident.source_ip}</td>
                  <td>
                    {incident.destination_ip}:
                    {incident.destination_port}
                  </td>
                  <td>{incident.alert_count}</td>
                  <td className="soc-green">
                    {incident.blocked_count}
                  </td>
                  <td className="soc-amber">
                    {incident.unmatched_count +
                      incident.ambiguous_count}
                  </td>
                  <td>
                    <button
                      className="soc-filter"
                      onClick={() =>
                        setSelected(incident.incident_id)
                      }
                    >
                      Investigate
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {!incidents.length && (
            <p>No grouped incidents recorded.</p>
          )}
        </div>
      </div>

      {selected !== null && (
        <div className="soc-panel">
          <div className="soc-panel-heading">
            <div>
              <h3>Incident Investigation #{selected}</h3>
              <p>IDS and firewall evidence</p>
            </div>

            <button
              className="soc-filter"
              onClick={() => {
                setSelected(null)
                setDetails(null)
              }}
            >
              Close
            </button>
          </div>

          {detailError && (
            <div className="soc-error">{detailError}</div>
          )}

          {!details && !detailError && (
            <p>Loading evidence...</p>
          )}

          {details && (
            <>
              <div className="soc-signature">
                <div>
                  <strong>{details.incident.signature}</strong>

                  <p>
                    {details.incident.source_ip} →
                    {' '}
                    {details.incident.destination_ip}:
                    {details.incident.destination_port}
                  </p>
                </div>

                <span>
                  {details.incident.alert_count} alerts
                </span>
              </div>

              <div className="soc-table-wrapper">
                <table className="soc-table">
                  <thead>
                    <tr>
                      <th>Alert ID</th>
                      <th>Time</th>
                      <th>Firewall ID</th>
                      <th>Action</th>
                      <th>Correlation</th>
                    </tr>
                  </thead>

                  <tbody>
                    {details.evidence.map(event => (
                      <tr key={event.alert_id}>
                        <td>{event.alert_id}</td>
                        <td>
                          {new Date(
                            event.event_time
                          ).toLocaleString()}
                        </td>
                        <td>
                          {event.firewall_event_id ?? '—'}
                        </td>
                        <td>
                          {event.firewall_action ?? 'Unknown'}
                        </td>
                        <td>
                          <span className={
                            `soc-status ${
                              event.correlation_status.toLowerCase()
                            }`
                          }>
                            {event.correlation_status.replaceAll(
                              '_', ' '
                            )}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <p>Evidence snapshot: up to 100 related alerts.</p>
            </>
          )}
        </div>
      )}
    </>
  )
}