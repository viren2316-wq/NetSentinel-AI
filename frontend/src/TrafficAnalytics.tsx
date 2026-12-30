import { useEffect, useState } from 'react'
import './analytics.css'

type AnalyticsData = {
  traffic: {
    timestamp: string
    allowed: number
    blocked: number
  }[]

  protocols: {
    protocol: string
    packets: number
  }[]

  blocked_ports: {
    port: number
    packets: number
  }[]
}

export default function TrafficAnalytics() {
  const [data, setData] = useState<AnalyticsData | null>(null)
  const [error, setError] = useState(false)

  useEffect(() => {
    let disposed = false

    async function refresh() {
      try {
        const response = await fetch('/api/firewall/analytics')

        if (!response.ok) throw new Error('Analytics unavailable')

        const result = await response.json()

        if (!disposed) {
          setData(result)
          setError(false)
        }
      } catch {
        if (!disposed) setError(true)
      }
    }

    void refresh()

    const timer = window.setInterval(refresh, 3000)

    return () => {
      disposed = true
      window.clearInterval(timer)
    }
  }, [])

  if (!data) {
    return (
      <section className="panel">
        {error ? 'Analytics unavailable' : 'Loading analytics...'}
      </section>
    )
  }

  const maximum = Math.max(
    10,
    Math.ceil(
      Math.max(
        0,
        ...data.traffic.flatMap(
          (point) => [point.allowed, point.blocked]
        )
      ) / 10
    ) * 10
  )

  const protocolTotal = data.protocols.reduce(
    (sum, item) => sum + item.packets,
    0
  )

  return (
    <section className="analytics-grid">
      <article className="panel analytics-panel">
        <h2>Traffic Rate</h2>
        <p>Packets per 5-second interval</p>

        <div className="rate-chart">
          <div className="axis">
            <span>{maximum}</span>
            <span>{maximum / 2}</span>
            <span>0</span>
          </div>

          <div className="chart-content">
            {data.traffic.map((point, index) => (
              <div className="chart-column" key={point.timestamp}>
                <div className="bar-pair">
                  <div
                    className="traffic-bar allowed-bar"
                    style={{
                      height: `${point.allowed / maximum * 100}%`
                    }}
                    title={`Allowed: ${point.allowed}`}
                  />

                  <div
                    className="traffic-bar blocked-bar"
                    style={{
                      height: `${point.blocked / maximum * 100}%`
                    }}
                    title={`Blocked: ${point.blocked}`}
                  />
                </div>

                <span className="chart-time">
                  {index % 3 === 0
                    ? new Date(point.timestamp).toLocaleTimeString(
                        [],
                        {
                          minute: '2-digit',
                          second: '2-digit'
                        }
                      )
                    : ''}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="legend">
          <span className="green">● Allowed</span>
          <span className="red">● Blocked</span>
        </div>
      </article>

      <article className="panel analytics-panel">
        <h2>Protocols</h2>
        <p>Last 5 minutes</p>

        {data.protocols.length === 0 && (
          <p>No recent traffic</p>
        )}

        {data.protocols.map((item) => {
          const percent = protocolTotal
            ? item.packets / protocolTotal * 100
            : 0

          return (
            <div className="protocol-item" key={item.protocol}>
              <div className="analytics-row">
                <strong>{item.protocol}</strong>
                <span>{item.packets}</span>
              </div>

              <div className="progress-track">
                <div
                  className="progress-value"
                  style={{ width: `${percent}%` }}
                />
              </div>

              <small>{percent.toFixed(1)}%</small>
            </div>
          )
        })}
      </article>

      <article className="panel analytics-panel">
        <h2>Top Blocked Ports</h2>
        <p>Last 5 minutes</p>

        {data.blocked_ports.length === 0 && (
          <p>No blocked traffic</p>
        )}

        {data.blocked_ports.map((item) => (
          <div className="blocked-port-row" key={item.port}>
            <div>
              <strong>{item.port}</strong>
              <small>Destination port</small>
            </div>

            <span className="red">{item.packets} packets</span>
          </div>
        ))}
      </article>
    </section>
  )
}