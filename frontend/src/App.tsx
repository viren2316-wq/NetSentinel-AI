import ConfigurationCompliance from './ConfigurationCompliance'
import SNMPTrapMonitoring from './SNMPTrapMonitoring'
import SyslogMonitoring from './SyslogMonitoring'
import RemediationCenter from './RemediationCenter'
import NotificationCenter from './NotificationCenter'
import AIAssistant from './AIAssistant'
import SecurityOperations from './SecurityOperations'
import { useEffect, useState } from 'react'
import './index.css'
import NetworkHealth from './NetworkHealth'
import DeviceMonitoring from './DeviceMonitoring'
import TrafficAnalytics from './TrafficAnalytics'

type FirewallEvent = {
  id: number
  event_time: string
  source_ip: string
  destination_ip: string
  source_port: number | null
  destination_port: number | null
  protocol: string
  action: 'ALLOW' | 'BLOCK'
  device: string
}

type Stats = {
  total: number
  allowed: number
  blocked: number
  unique_sources: number
  packets_last_minute: number
}

function App() {
  const [events, setEvents] = useState<FirewallEvent[]>([])
  const [packets, setPackets] = useState<FirewallEvent[]>([])
  const [stats, setStats] = useState<Stats | null>(null)
  const [status, setStatus] = useState('Connecting')
  const [filter, setFilter] = useState('ALL')
  const [search, setSearch] = useState('')

  useEffect(() => {
    let socket: WebSocket | undefined
    let reconnectTimer: number | undefined
    let disposed = false
    let cursor = 0

    async function loadStats() {
      try {
        const response = await fetch('/api/firewall/stats')

        if (!response.ok) return

        const data = await response.json()

        if (!disposed) setStats(data)
      } catch {
        // Retry during the next polling interval.
      }
    }

    function connect() {
      if (disposed) return

      const protocol =
        window.location.protocol === 'https:' ? 'wss:' : 'ws:'

      socket = new WebSocket(
        `${protocol}//${window.location.host}/ws/firewall?after_id=${cursor}`
      )

      socket.onopen = () => {
        if (!disposed) setStatus('Live')
      }

      socket.onmessage = (message) => {
        if (disposed) return

        const data = JSON.parse(message.data)

        const incoming: FirewallEvent[] =
          data.events.filter(
            (event: FirewallEvent) => event.id > cursor
          )

        if (incoming.length === 0) return

        cursor = incoming[incoming.length - 1].id

        setEvents((previous) =>
          [...incoming.slice().reverse(), ...previous].slice(0, 100)
        )

        setPackets((previous) =>
          [...previous, ...incoming].slice(-40)
        )

        void loadStats()
      }

      socket.onclose = () => {
        if (disposed) return

        setStatus('Reconnecting')

        reconnectTimer = window.setTimeout(connect, 2000)
      }
    }

    async function initialize() {
      try {
        const response = await fetch(
          '/api/firewall/events?limit=100'
        )

        if (response.ok) {
          const history: FirewallEvent[] = await response.json()

          if (disposed) return

          setEvents(history)

          if (history.length > 0) {
            cursor = history[0].id
          }
        }
      } finally {
        if (!disposed) connect()
      }
    }

    void initialize().catch(() => {})
    void loadStats()

    const statsTimer = window.setInterval(loadStats, 3000)

    return () => {
      disposed = true
      socket?.close()
      window.clearInterval(statsTimer)
      window.clearTimeout(reconnectTimer)
    }
  }, [])

  function matches(event: FirewallEvent) {
    const text = [
      event.source_ip,
      event.destination_ip,
      event.source_port,
      event.destination_port,
      event.protocol,
      event.action
    ].join(' ').toLowerCase()

    return (
      (filter === 'ALL' || event.action === filter) &&
      text.includes(search.toLowerCase())
    )
  }

  const visibleEvents = events.filter(matches)

  const metrics = [
    { label: 'Total packets', value: stats?.total },
    { label: 'Allowed', value: stats?.allowed, color: 'green' },
    { label: 'Blocked', value: stats?.blocked, color: 'red' },
    {
      label: 'Last 60 seconds',
      value: stats?.packets_last_minute
    }
  ]

  return (
    <main className="dashboard">
      <header className="header">
        <div>
          <div className="brand">NETSENTINEL AI</div>
          <h1>Network Operations</h1>
        </div>

        <div className={`status ${status === 'Live' ? 'online' : ''}`}>
          <span className="status-dot"></span>
          {status}
        </div>
      </header>

      <section className="metrics">
        {metrics.map((metric) => (
          <article className="metric" key={metric.label}>
            <span>{metric.label}</span>
            <strong className={metric.color || ''}>
              {metric.value?.toLocaleString() ?? '—'}
            </strong>
          </article>
        ))}
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Live Traffic Observatory</h2>
            <p>Packet flow across two network segments</p>
          </div>

          <div className="legend">
            <span className="green">● Allowed</span>
            <span className="red">● Blocked</span>
          </div>
        </div>

        <div className="topology">
          <div className="zone zone-left">
            CLIENT SEGMENT
            <span>10.77.10.0/24</span>
          </div>

          <div className="zone zone-right">
            SERVER SEGMENT
            <span>10.77.20.0/24</span>
          </div>

          <div className="network-line line-one"></div>
          <div className="network-line line-two"></div>

          <div className="device client">
            <small>ENDPOINT</small>
            <strong>Client</strong>
            <span>10.77.10.10</span>
          </div>

          <div className="device firewall">
            <small>POLICY ENGINE</small>
            <strong>Firewall</strong>
            <span>ns-router</span>
          </div>

          <div className="device server">
            <small>APPLICATION</small>
            <strong>Web Server</strong>
            <span>10.77.20.10</span>
          </div>

          {packets.filter(matches).map((packet) => {
            const direction =
              packet.source_ip === '10.77.10.10'
                ? 'forward'
                : 'reverse'

            const action =
              packet.action === 'ALLOW' ? 'allow' : 'block'

            return (
              <div
                key={packet.id}
                className={`packet ${action}-${direction}`}
                style={{
                  top: `${39 + packet.id % 7 * 3}%`,
                  animationDelay: `${packet.id % 8 * 65}ms`
                }}
                title={`${packet.protocol} ${packet.action}`}
              />
            )
          })}
        </div>
      </section>

      <TrafficAnalytics />

      <NetworkHealth />
      <NotificationCenter />
      <SecurityOperations />
      <SyslogMonitoring />
      <SNMPTrapMonitoring />
      <ConfigurationCompliance />
      <AIAssistant />
      <RemediationCenter />

      <DeviceMonitoring />

      <section className="panel event-panel">
        <div className="panel-heading event-heading">
          <h2>Firewall Events</h2>

          <div className="controls">
            <input
              placeholder="Search IP, port or protocol"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />

            <select
              value={filter}
              onChange={(event) => setFilter(event.target.value)}
            >
              <option value="ALL">All traffic</option>
              <option value="ALLOW">Allowed</option>
              <option value="BLOCK">Blocked</option>
            </select>
          </div>
        </div>

        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Time</th>
                <th>Source</th>
                <th>Destination</th>
                <th>Port</th>
                <th>Protocol</th>
                <th>Action</th>
              </tr>
            </thead>

            <tbody>
              {visibleEvents.map((event) => (
                <tr key={event.id}>
                  <td>
                    {new Date(event.event_time).toLocaleTimeString()}
                  </td>
                  <td>{event.source_ip}</td>
                  <td>{event.destination_ip}</td>
                  <td>{event.destination_port ?? '—'}</td>
                  <td>{event.protocol}</td>
                  <td>
                    <span className={`action ${event.action.toLowerCase()}`}>
                      {event.action}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {visibleEvents.length === 0 && (
            <p className="empty">No matching firewall events.</p>
          )}
        </div>
      </section>

      <footer>
        NetSentinel AI · Isolated Virtual Network Lab
      </footer>
    </main>
  )
}

export default App