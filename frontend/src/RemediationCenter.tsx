import { useEffect, useState } from 'react'

type RecoveryRequest = {
  id: number
  action: string
  target: string
  reason: string
  status: string
  created_at: string
  expires_at: string
  approved_by: string | null
  completed_at: string | null
  result: string | null
}

type AuditEvent = {
  id: number
  request_id: number
  event: string
  actor: string
  event_time: string
  details: string
}

export default function RemediationCenter() {

  const [requests, setRequests] =
    useState<RecoveryRequest[]>([])

  const [audit, setAudit] = useState<AuditEvent[]>([])

  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')


  async function refresh() {

    try {

      const [r, a] = await Promise.all([

        fetch('/api/remediation/requests'),

        fetch('/api/remediation/audit')

      ])

      if (!r.ok || !a.ok) {
        throw new Error('Remediation service unavailable')
      }

      setRequests(await r.json())
      setAudit(await a.json())
      setError('')

    } catch {
      setError('Unable to refresh remediation records')
    }
  }


  useEffect(() => {

    refresh()

    const timer = setInterval(refresh, 5000)

    return () => clearInterval(timer)

  }, [])


  async function propose() {

    setBusy(true)
    setMessage('')

    try {

      const response = await fetch(
        '/api/remediation/propose',
        { method: 'POST' }
      )

      const result = await response.json()

      if (!response.ok) {
        throw new Error(
          result.detail || 'Recovery proposal failed'
        )
      }

      setMessage(
        `Recovery request #${result.id} created. ` +
        'Administrator approval required.'
      )

      await refresh()

    } catch (err) {

      setMessage(
        err instanceof Error
          ? err.message
          : 'Unable to create recovery request'
      )

    } finally {
      setBusy(false)
    }
  }


  function displayStatus(request: RecoveryRequest) {

    if (
      request.status === 'PENDING' &&
      new Date(request.expires_at).getTime() <= Date.now()
    ) {
      return 'APPROVAL WINDOW EXPIRED'
    }

    return request.status
  }


  function statusClass(status: string) {

    if (status === 'SUCCEEDED') {
      return 'detected_and_blocked'
    }

    if (status === 'FAILED' || status === 'REJECTED') {
      return 'detected_and_allowed'
    }

    return 'unmatched'
  }


  return (

    <section className="soc-section">

      <header className="soc-header">

        <div>
          <h2>Automated Remediation</h2>
          <p>Human-approved network recovery</p>
        </div>

        <span className="soc-live">
          Approval required
        </span>

      </header>

      {error && (
        <div className="soc-error">{error}</div>
      )}

      <div className="soc-metrics">

        <div className="soc-card">
          <span>Recent recovery requests</span>
          <strong>{requests.length}</strong>
        </div>

        <div className="soc-card">
          <span>Successful recoveries</span>
          <strong className="soc-green">
            {requests.filter(
              item => item.status === 'SUCCEEDED'
            ).length}
          </strong>
        </div>

        <div className="soc-card">
          <span>Awaiting approval</span>
          <strong className="soc-amber">
            {requests.filter(
              item => displayStatus(item) === 'PENDING'
            ).length}
          </strong>
        </div>

      </div>

      <div className="soc-panel">

        <div className="soc-panel-heading">

          <div>

            <h3>Controlled Recovery Actions</h3>

            <p>
              Start the stopped lab web server after
              verifying a device outage.
            </p>

          </div>

          <button
            className="soc-filter"
            disabled={busy}
            onClick={propose}
          >
            {busy
              ? 'Checking availability...'
              : 'Propose web server recovery'}
          </button>

        </div>

        {message && <p role="status">{message}</p>}

        {requests.map(request => (

          <div
            className="soc-signature"
            key={request.id}
          >

            <div>

              <strong>
                Request #{request.id} — {request.target}
              </strong>

              <p>{request.action}</p>
              <p>{request.reason}</p>

              {request.approved_by && (
                <p>
                  Approved by: {request.approved_by}
                </p>
              )}

              {request.result && (
                <p>{request.result}</p>
              )}

              {displayStatus(request) === 'PENDING' && (

                <div>

                  <p>
                    Approval expires:
                    {' '}
                    {new Date(
                      request.expires_at
                    ).toLocaleTimeString()}
                  </p>

                  <p>Approve through the local administrator terminal:</p>

                  <pre style={{
                    whiteSpace: 'pre-wrap',
                    overflowWrap: 'anywhere'
                  }}>
                    python -m backend.remediation.executor {request.id}
                  </pre>

                </div>

              )}

            </div>

            <span className={
              `soc-status ${statusClass(request.status)}`
            }>
              {displayStatus(request)}
            </span>

          </div>

        ))}

        {!requests.length && (
          <p>No recovery requests recorded.</p>
        )}

      </div>

      <div className="soc-panel">

        <h3>Remediation Audit Trail</h3>

        <div className="soc-table-wrapper">

          <table className="soc-table">

            <thead>
              <tr>
                <th>Time</th>
                <th>Request</th>
                <th>Event</th>
                <th>Actor</th>
                <th>Details</th>
              </tr>
            </thead>

            <tbody>

              {audit.map(event => (

                <tr key={event.id}>

                  <td>
                    {new Date(
                      event.event_time
                    ).toLocaleString()}
                  </td>

                  <td>#{event.request_id}</td>

                  <td>
                    <span className={
                      `soc-status ${statusClass(event.event)}`
                    }>
                      {event.event}
                    </span>
                  </td>

                  <td>{event.actor}</td>

                  <td>{event.details}</td>

                </tr>

              ))}

            </tbody>

          </table>

        </div>

      </div>

    </section>

  )
}