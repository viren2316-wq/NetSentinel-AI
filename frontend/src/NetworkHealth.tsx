import { useEffect, useState } from 'react'
import './network-health.css'

type Health = {
  device: string
  target_ip: string
  sample_time: string
  packet_loss: number | null
  avg_latency_ms: number | null
  reachability_percent: number | null
  status: string
}

const inventory = [
  { id: 'ns-client', name: 'Client', ip: '10.77.10.10' },
  { id: 'ns-router', name: 'Router / Firewall', ip: '10.77.30.2' },
  { id: 'ns-webserver', name: 'Web Server', ip: '10.77.20.10' }
]

export default function NetworkHealth() {
  const [devices, setDevices] = useState<Health[]>([])
  const [error, setError] = useState(false)

  useEffect(() => {
    let disposed = false

    async function refresh() {
      try {
        const response = await fetch(
          '/api/monitoring/reachability'
        )

        if (!response.ok) throw new Error()

        const data = await response.json()

        if (!disposed) {
          setDevices(data.devices)
          setError(false)
        }
      } catch {
        if (!disposed) setError(true)
      }
    }

    void refresh()

    const timer = window.setInterval(refresh, 5000)

    return () => {
      disposed = true
      window.clearInterval(timer)
    }
  }, [])

  const reachable = error
    ? 0
    : devices.filter(
        item => item.status === 'REACHABLE'
      ).length

  return (
    <section className="panel">
      <div className="panel-heading">
        <div>
          <h2>Network Health Topology</h2>
          <p>Live ICMP monitoring from the WSL host</p>
        </div>

        <strong className={
          reachable === inventory.length ? 'green' : 'red'
        }>
          {error
            ? 'Monitoring unavailable'
            : `${reachable}/${inventory.length} reachable`}
        </strong>
      </div>

      <div className="health-topology">
        {inventory.map((node, index) => {
          const data = devices.find(
            item => item.device === node.id
          )

          const status = error
            ? 'STALE'
            : data?.status ?? 'NO_DATA'

          const state =
            status === 'REACHABLE'
              ? 'healthy'
              : status === 'UNREACHABLE'
                ? 'unhealthy'
                : 'unknown'

          return (
            <div className="health-node-group" key={node.id}>
              {index > 0 && (
                <div className="health-link" />
              )}

              <article className={`health-node ${state}`}>
                <div className="health-state">
                  ● {status.replaceAll('_', ' ')}
                </div>

                <h3>{node.name}</h3>

                <p>{node.ip}</p>

                <div className="health-values">
                  <div>
                    <small>Latency</small>
                    <strong>
                      {status !== 'STALE' &&
                      data?.avg_latency_ms != null
                        ? `${data.avg_latency_ms.toFixed(3)} ms`
                        : '—'}
                    </strong>
                  </div>

                  <div>
                    <small>Packet loss</small>
                    <strong>
                      {status !== 'STALE' &&
                      data?.packet_loss != null
                        ? `${data.packet_loss.toFixed(1)}%`
                        : '—'}
                    </strong>
                  </div>

                  <div>
                    <small>5-min probe success</small>
                    <strong>
                      {status !== 'STALE' &&
                      data?.reachability_percent != null
                        ? `${data.reachability_percent}%`
                        : '—'}
                    </strong>
                  </div>
                </div>

                <p>
                  {data
                    ? `Last probe: ${new Date(
                        data.sample_time
                      ).toLocaleTimeString()}`
                    : 'Waiting for probe'}
                </p>
              </article>
            </div>
          )
        })}
      </div>
    </section>
  )
}