import React, { useState, useEffect } from 'react';
import { Routes, Route, NavLink, useLocation } from 'react-router-dom';
import { healthAPI } from './api/client';
import Header from './components/Header';

import Dashboard from './pages/Dashboard';
import Investigation from './pages/Investigation';
import KnowledgeBase from './pages/KnowledgeBase';
import AgentExecution from './pages/AgentExecution';
import Evaluation from './pages/Evaluation';
import Monitoring from './pages/Monitoring';

const NAV_ITEMS = [
  { path: '/', label: 'Dashboard', icon: '⬡', end: true },
  { path: '/investigate', label: 'Investigate', icon: '🔍' },
  { path: '/knowledge', label: 'Knowledge Base', icon: '📚' },
  { path: '/agents', label: 'Agent Execution', icon: '🤖' },
  { path: '/evaluation', label: 'Evaluation', icon: '📊' },
  { path: '/monitoring', label: 'Monitoring', icon: '📡' },
];

function Sidebar({ health }) {
  const location = useLocation();

  return (
    <aside className="sidebar">
      <div className="sidebar-logo">
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span style={{ fontSize: 18, color: 'var(--primary)' }}>⬡</span>
          <h1 style={{ margin: 0 }}>EnterpriseOps AI</h1>
        </div>
        <p>Enterprise Incident Command Platform</p>
      </div>

      <nav className="sidebar-nav">
        <div className="sidebar-section-label">Operations Console</div>
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            end={item.end}
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <span className="nav-icon">{item.icon}</span>
            {item.label}
          </NavLink>
        ))}
      </nav>

      <div className="sidebar-status">
        <div className="sidebar-section-label" style={{ padding: '0 0 8px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span>AI Engine & Cluster</span>
          <span style={{
            fontSize: '9px',
            textTransform: 'uppercase',
            letterSpacing: '0.05em',
            padding: '2px 7px',
            borderRadius: '4px',
            fontWeight: 700,
            background: 'rgba(16, 185, 129, 0.15)',
            color: '#34d399',
            border: '1px solid rgba(16, 185, 129, 0.3)'
          }}>
            ENTERPRISE CLOUD
          </span>
        </div>
        <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '3px' }}>
          {health?.provider || 'NVIDIA NIM'}
        </div>
        <div style={{ fontSize: '11px', color: 'var(--text-secondary)', fontFamily: 'monospace' }}>
          LLM: {health?.model || 'nvidia/nemotron-3-super-120b-a12b'}
        </div>
        <div style={{ fontSize: '10px', color: 'var(--text-muted)', fontFamily: 'monospace', marginBottom: '8px' }}>
          Emb: {health?.embedding_model || 'nvidia/nemotron-3.5-embed-1b'} ({health?.embedding_dimensions ?? 2048}d)
        </div>

        <div className="status-indicator" style={{ borderTop: '1px solid rgba(255, 255, 255, 0.08)', paddingTop: '8px' }}>
          <span className={`dot ${health?.status === 'healthy' ? '' : 'degraded'}`} />
          <span style={{ fontSize: '12px' }}>{health?.status === 'healthy' ? 'Cluster Operational' : 'Degraded'}</span>
        </div>
        <div style={{ marginTop: 4, fontSize: 10, color: 'var(--text-muted)' }}>
          DB: {health?.database || 'healthy'} · pgvector: {health?.vector_store || 'healthy'}
        </div>
      </div>
    </aside>
  );
}

export default function App() {
  const [health, setHealth] = useState(null);

  useEffect(() => {
    healthAPI.check()
      .then(setHealth)
      .catch(() => setHealth({ status: 'unavailable', version: '1.0.0', database: 'unknown', vector_store: 'unknown', provider: 'NVIDIA NIM', model: 'nvidia/nemotron-3-super-120b-a12b', embedding_model: 'nvidia/nemotron-3.5-embed-1b', embedding_dimensions: 2048, mode: 'Enterprise Cloud' }));
  }, []);

  return (
    <div className="app-layout">
      <Sidebar health={health} />
      <main className="main-content">
        <Header health={health} />
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/investigate" element={<Investigation />} />
          <Route path="/knowledge" element={<KnowledgeBase health={health} />} />
          <Route path="/agents" element={<AgentExecution />} />
          <Route path="/evaluation" element={<Evaluation />} />
          <Route path="/monitoring" element={<Monitoring />} />
        </Routes>
      </main>
    </div>
  );
}
