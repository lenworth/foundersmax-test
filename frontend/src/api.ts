export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  traceId?: string
  decision?: string
}

export interface TraceStep {
  step_id: string
  step_type: string
  timestamp: string
  content: Record<string, unknown>
  duration_ms?: number
  tokens?: { prompt?: number; completion?: number; total?: number }
}

export interface AgentTrace {
  trace_id: string
  session_id: string
  started_at: string
  ended_at?: string
  status: string
  steps: TraceStep[]
  total_tokens: number
  total_latency_ms: number
  final_decision?: string
  customer_email?: string
  order_id?: string
}

export interface CustomerSummary {
  customer_id: string
  name: string
  email: string
  order_count: number
}

const API = '/api'

export async function sendMessage(message: string, sessionId?: string) {
  const res = await fetch(`${API}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || 'Chat request failed')
  }
  return res.json() as Promise<{
    response: string
    session_id: string
    trace_id: string
    decision: string
  }>
}

export async function fetchTraces(limit = 50): Promise<AgentTrace[]> {
  const res = await fetch(`${API}/traces?limit=${limit}`)
  if (!res.ok) throw new Error('Failed to fetch traces')
  return res.json()
}

export async function fetchTrace(traceId: string): Promise<AgentTrace> {
  const res = await fetch(`${API}/traces/${traceId}`)
  if (!res.ok) throw new Error('Trace not found')
  return res.json()
}

export async function fetchCustomers(): Promise<CustomerSummary[]> {
  const res = await fetch(`${API}/customers`)
  if (!res.ok) throw new Error('Failed to fetch customers')
  return res.json()
}

export async function checkHealth(): Promise<{ status: string; openai_configured: boolean }> {
  const res = await fetch(`${API}/health`)
  if (!res.ok) throw new Error('Health check failed')
  return res.json()
}

export async function resetSession(sessionId: string) {
  await fetch(`${API}/sessions/${sessionId}/reset`, { method: 'POST' })
}
