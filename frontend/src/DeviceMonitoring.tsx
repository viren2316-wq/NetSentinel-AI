import { useEffect, useState } from 'react'
import './monitoring.css'

type Interface = {
  interface_index: number
  interface_name: string
  operational_status: number
  in_bps: number | null
  out_bps: number | null
  in_errors: number | null
  out_errors: number | null
  speed_mbps: number | null
}

type History = {
  sample_time: string
  interface_name: string
  in_bps: number | null
  out_bps: number | null
}

type Device = {
  device: string
  management_ip: string
  sample_time: string
  status: string
  uptime_ticks: number | null
  poll_duration_ms: number | null
  interfaces: Interface[]
  history: History[]
}

function formatRate(value: number | null) {
  if (value === null) return '—'
  if (value >= 1000000) {
    return `${(value / 1000000).toFixed(2)} Mbps`
  }

  if (value >= 1000) {
    return `${(value / 1000).toFixed(2)} Kbps`
  }

  return `${value.toFixed(0)} bps`
}

function formatUptime(ticks: number | null) {
  if (ticks === null) return '—'

  const seconds = Math.floor(ticks / 100)

  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)

  return `${hours}h ${minutes}m ${seconds % 60}s`
}

function DeviceCard({ device }: { device: Device }) {
  const [selected, setSelected] = useState('')

  const activeInterface =
    device.interfaces.find(
      (item) => item.interface_name === selected
    )?.interface_name ??
    device.interfaces.find(
      (item) => item.interface_name !== 'lo'
    )?.interface_name ??
    ''

  const history = device.history.filter(
    (item) => item.interface_name === activeInterface
  )

  const maximum = Math.max(
    1,
    ...history.flatMap(
      (item) => [item.in_bps ?? 0, item.out_bps ?? 0]
    )
  )

  const activeCount = device.interfaces.filter(
    (item) => item.operational_status === 1
  ).length

  return (
    <article className="monitor-device">
      <div className="monitor-heading">
        <div>
          <h3>{device.device}</h3>
          <span>{device.management_ip} · SNMPv3</span>
        </div>

        <span className={
          device.status === 'ONLINE' ? 'green' : 'red'
        }>
          ● {device.status}
        </span>
      </div>

      <div className="monitor-metrics">
        <div>
          <small>System uptime</small>
          <strong>{formatUptime(device.uptime_ticks)}</strong>
        </div>

        <div>
          <small>Interfaces up</small>
          <strong>
            {activeCount}/{device.interfaces.length}
          </strong>
        </div>

        <div>
          <small>SNMP poll duration</small>
          <strong>
            {device.poll_duration_ms?.toFixed(1) ?? '—'} ms
          </strong>
        </div>
      </div>

      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>Interface</th>
              <th>Status</th>
              <th>Inbound</th>
              <th>Outbound</th>
              <th>RX errors</th>
              <th>TX errors</th>
            </tr>
          </thead>

          <tbody>
            {device.interfaces.map((item) => (
              <tr key={item.interface_index}>
                <td>{item.interface_name}</td>

                <td className={
                  item.operational_status === 1
                    ? 'green'
                    : 'red'
                }>
                  {item.operational_status === 1
                    ? 'UP'
                    : `STATUS ${item.operational_status}`}
                </td>

                <td>{formatRate(item.in_bps)}</td>
                <td>{formatRate(item.out_bps)}</td>
                <td>{item.in_errors ?? '—'}</td>
                <td>{item.out_errors ?? '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="monitor-heading history-heading">
        <h3>Interface Throughput · Last 60 seconds</h3>

        <select
          value={activeInterface}
          onChange={(event) => setSelected(event.target.value)}
        >
          {device.interfaces.map((item) => (
            <option
              key={item.interface_index}
              value={item.interface_name}
            >
              {item.interface_name}
            </option>
          ))}
        </select>
      </div>

      <div className="throughput-scale">
        Maximum: {formatRate(maximum)}
      </div>

      <div className="throughput-chart">
        {history.map((item) => (
          <div
            className="throughput-pair"
            key={item.sample_time}
            title={
              `${new Date(item.sample_time).toLocaleTimeString()}`
              + ` | RX: ${formatRate(item.in_bps)}`
              + ` | TX: ${formatRate(item.out_bps)}`
            }
          >
            <div
              className="throughput-in"
              style={{
                height: `${(item.in_bps ?? 0) / maximum * 100}%`
              }}
            />

            <div
              className="throughput-out"
              style={{
                height: `${(item.out_bps ?? 0) / maximum * 100}%`
              }}
            />
          </div>
        ))}
      </div>

      <div className="legend">
        <span className="green">● Inbound</span>
        <span className="blue">● Outbound</span>
      </div>

      <p>
        Last poll: {new Date(device.sample_time).toLocaleTimeString()}
      </p>
    </article>
  )
}

export default function DeviceMonitoring() {
  const [devices, setDevices] = useState<Device[]>([])
  const [error, setError] = useState(false)

  useEffect(() => {
    let disposed = false

    async function refresh() {
      try {
        const response = await fetch('/api/monitoring/overview')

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

  return (
    <section className="panel">
      <h2>Network Device Monitoring</h2>
      <p>Authenticated SNMPv3 telemetry</p>

      {error && <p className="red">Monitoring API unavailable</p>}

      {devices.length === 0 && !error && (
        <p>Waiting for monitoring samples...</p>
      )}

      {devices.map((device) => (
        <DeviceCard key={device.device} device={device} />
      ))}
    </section>
  )
}