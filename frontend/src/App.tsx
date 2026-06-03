import { useState } from 'react'
import ChatWindow, { useHealthCheck } from './components/ChatWindow'
import AdminDashboard from './components/AdminDashboard'
import './index.css'

export default function App() {
  const [activeTab, setActiveTab] = useState<'split' | 'chat' | 'admin'>('split')
  const [selectedTraceId, setSelectedTraceId] = useState<string>()
  const { healthy, openaiConfigured } = useHealthCheck()

  return (
    <div className="app">
      <header className="header">
        <h1>
          <span>FoundersMax</span> Refund Agent
        </h1>
        <div className="header-actions">
          <div className="status-badge">
            <span className={`status-dot ${healthy && openaiConfigured ? '' : 'offline'}`} />
            {healthy ? (openaiConfigured ? 'API Connected' : 'OpenAI Key Missing') : 'Backend Offline'}
          </div>
        </div>
      </header>

      <nav className="tab-bar">
        <button
          className={`tab ${activeTab === 'split' ? 'active' : ''}`}
          onClick={() => setActiveTab('split')}
        >
          Split View
        </button>
        <button
          className={`tab ${activeTab === 'chat' ? 'active' : ''}`}
          onClick={() => setActiveTab('chat')}
        >
          Customer Chat
        </button>
        <button
          className={`tab ${activeTab === 'admin' ? 'active' : ''}`}
          onClick={() => setActiveTab('admin')}
        >
          Admin Dashboard
        </button>
      </nav>

      {!openaiConfigured && (
        <div className="error-banner">
          Set OPENAI_API_KEY in backend/.env to enable the agent. Copy backend/.env.example to get started.
        </div>
      )}

      <main className="main">
        {(activeTab === 'split' || activeTab === 'chat') && (
          <section className="panel">
            <div className="panel-header">Customer Support Chat</div>
            <ChatWindow onTraceSelect={setSelectedTraceId} />
          </section>
        )}
        {(activeTab === 'split' || activeTab === 'admin') && (
          <section className="panel">
            <div className="panel-header">Agent Reasoning Trace</div>
            <AdminDashboard selectedTraceId={selectedTraceId} />
          </section>
        )}
      </main>
    </div>
  )
}
