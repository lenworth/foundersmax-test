import { useCallback, useEffect, useState } from 'react'
import { AgentTrace, fetchTrace, fetchTraces, fetchCustomers, CustomerSummary } from '../api'

interface Props {
  selectedTraceId?: string
}

function formatTime(iso: string) {
  return new Date(iso).toLocaleTimeString()
}

function formatDuration(ms?: number) {
  if (!ms) return '—'
  return ms < 1000 ? `${Math.round(ms)}ms` : `${(ms / 1000).toFixed(2)}s`
}

export default function AdminDashboard({ selectedTraceId }: Props) {
  const [traces, setTraces] = useState<AgentTrace[]>([])
  const [selected, setSelected] = useState<AgentTrace | null>(null)
  const [customers, setCustomers] = useState<CustomerSummary[]>([])

  const loadTraces = useCallback(async () => {
    try {
      const data = await fetchTraces()
      setTraces(data)
    } catch {
      /* ignore */
    }
  }, [])

  useEffect(() => {
    loadTraces()
    fetchCustomers().then(setCustomers).catch(() => {})
    const interval = setInterval(loadTraces, 5000)
    return () => clearInterval(interval)
  }, [loadTraces])

  useEffect(() => {
    if (selectedTraceId) {
      fetchTrace(selectedTraceId)
        .then(setSelected)
        .catch(() => {})
      loadTraces()
    }
  }, [selectedTraceId, loadTraces])

  const selectTrace = async (traceId: string) => {
    const trace = await fetchTrace(traceId)
    setSelected(trace)
  }

  return (
    <div className="admin-container">
      <div className="trace-list">
        {traces.length === 0 ? (
          <div className="empty-state" style={{ height: '200px' }}>
            No traces yet — send a chat message to generate one
          </div>
        ) : (
          traces.map(t => (
            <div
              key={t.trace_id}
              className={`trace-item ${selected?.trace_id === t.trace_id ? 'selected' : ''}`}
              onClick={() => selectTrace(t.trace_id)}
            >
              <div className="trace-item-header">
                <span className={`decision-tag ${t.final_decision || 'pending'}`}>
                  {t.final_decision || t.status}
                </span>
                <span>{formatTime(t.started_at)}</span>
              </div>
              <div className="trace-item-id">{t.trace_id.slice(0, 8)}…</div>
            </div>
          ))
        )}
      </div>

      <div className="trace-detail">
        {!selected ? (
          <div className="empty-state">
            <p>Select a trace to view agent reasoning</p>
            <p style={{ fontSize: '0.8rem' }}>
              Traces include LLM calls, tool I/O, token usage, and latency
            </p>
          </div>
        ) : (
          <>
            <div className="trace-summary">
              <div className="stat-card">
                <div className="stat-label">Status</div>
                <div className="stat-value">{selected.status}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Decision</div>
                <div className="stat-value">{selected.final_decision || '—'}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Total Tokens</div>
                <div className="stat-value">{selected.total_tokens.toLocaleString()}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Latency</div>
                <div className="stat-value">{formatDuration(selected.total_latency_ms)}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Steps</div>
                <div className="stat-value">{selected.steps.length}</div>
              </div>
            </div>

            {selected.steps.map(step => (
              <div key={step.step_id} className="step-card">
                <div className="step-header">
                  <span className={`step-type ${step.step_type}`}>{step.step_type}</span>
                  {step.tokens && (
                    <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>
                      {step.tokens.total} tokens
                    </span>
                  )}
                  {step.duration_ms && (
                    <span className="step-time">{formatDuration(step.duration_ms)}</span>
                  )}
                  <span className="step-time">{formatTime(step.timestamp)}</span>
                </div>
                <div className="step-body">
                  {JSON.stringify(step.content, null, 2)}
                </div>
              </div>
            ))}
          </>
        )}
      </div>

      <div className="customers-sidebar">
        <h3>Test Customers (15 profiles)</h3>
        {customers.map(c => (
          <span key={c.customer_id} className="customer-chip" title={c.email}>
            {c.name} ({c.email})
          </span>
        ))}
      </div>
    </div>
  )
}
