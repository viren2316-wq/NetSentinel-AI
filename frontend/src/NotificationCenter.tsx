import { useEffect, useState } from 'react'
import './NotificationCenter.css'

type Notification = {
  id: number
  category: string
  priority: string
  title: string
  message: string
  observed_at: string
  acknowledged_at: string | null
  details: {
    anomaly_id?: number
    source_ip?: string
    destination_ip?: string
    destination_port?: number
  }
}

export default function NotificationCenter() {

  const [notifications, setNotifications] =
    useState<Notification[]>([])

  const [unread, setUnread] = useState(0)
  const [open, setOpen] = useState(false)
  const [error, setError] = useState('')
  const [processing, setProcessing] =
    useState<number | null>(null)


  async function refresh() {

    try {

      const [listResponse, statsResponse] =
        await Promise.all([
          fetch('/api/notifications?limit=20'),
          fetch('/api/notifications/stats')
        ])

      if (!listResponse.ok || !statsResponse.ok) {
        throw new Error('Notifications unavailable')
      }

      const list = await listResponse.json()
      const stats = await statsResponse.json()

      setNotifications(list)
      setUnread(stats.unread)
      setError('')

    } catch {
      setError('Unable to retrieve notifications')
    }
  }


  useEffect(() => {

    refresh()

    const timer = setInterval(refresh, 5000)

    return () => clearInterval(timer)

  }, [])


  async function acknowledge(id: number) {

    setProcessing(id)

    try {

      const response = await fetch(
        `/api/notifications/${id}/acknowledge`,
        { method: 'POST' }
      )

      if (!response.ok) {
        throw new Error('Acknowledgement unsuccessful')
      }

      await refresh()

    } catch {
      setError('Unable to acknowledge notification')
    } finally {
      setProcessing(null)
    }
  }


  function investigate(id: number) {

    window.dispatchEvent(
      new CustomEvent('netsentinel:investigate', {
        detail: { incidentId: id }
      })
    )

    document.getElementById('ai-assistant')
      ?.scrollIntoView({
        behavior: 'smooth',
        block: 'start'
      })
  }


  return (

    <section className="notification-center">

      <div className="notification-header">

        <div>
          <h3>Security Notifications</h3>
          <p>Automated network security alerts</p>
        </div>

        <button
          className="notification-bell"
          onClick={() => setOpen(!open)}
          aria-expanded={open}
        >
          🔔 Notifications

          <span className="notification-count">
            {unread}
          </span>
        </button>

      </div>

      {error && (
        <p className="notification-error">{error}</p>
      )}

      {open && (

        <div className="notification-list">

          {notifications.length === 0 && (
            <p>No notifications recorded.</p>
          )}

          {notifications.map(notification => (

            <article
              key={notification.id}
              className={
                `notification-item ${
                  notification.acknowledged_at
                    ? 'notification-reviewed'
                    : ''
                }`
              }
            >

              <div className="notification-item-header">

                <strong>{notification.title}</strong>

                <span className="notification-priority">
                  {notification.priority}
                </span>

              </div>

              <p>{notification.message}</p>

              <p className="notification-time">
                {new Date(
                  notification.observed_at
                ).toLocaleString()}
              </p>

              <div className="notification-actions">

                {!notification.acknowledged_at ? (

                  <button
                    disabled={processing !== null}
                    onClick={() =>
                      acknowledge(notification.id)
                    }
                  >
                    {processing === notification.id
                      ? 'Acknowledging...'
                      : 'Acknowledge'}
                  </button>

                ) : (

                  <span className="notification-reviewed-label">
                    ✓ Acknowledged
                  </span>
                )}

                {notification.details.anomaly_id && (

                  <button
                    onClick={() =>
                      investigate(
                        notification.details.anomaly_id!
                      )
                    }
                  >
                    Investigate with AI
                  </button>
                )}

              </div>

            </article>
          ))}

        </div>
      )}

    </section>
  )
}