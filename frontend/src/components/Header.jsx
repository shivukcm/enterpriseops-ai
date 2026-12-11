import React from 'react';
import { useLocation, useNavigate } from 'react-router-dom';

const ROUTE_TITLES = {
  '/': { title: 'Executive Overview', subtitle: 'Platform health, multi-agent operations & cost attribution' },
  '/investigate': { title: 'Autonomous Incident Resolution', subtitle: 'Multi-agent LangGraph triage & root-cause forensic engine' },
  '/knowledge': { title: 'Enterprise Knowledge Fabric', subtitle: 'pgvector semantic retrieval over standard operating procedures' },
  '/agents': { title: 'Multi-Agent Trace & Telemetry', subtitle: 'Supervisor routing, state graphs, and node execution latency' },
  '/evaluation': { title: 'LLM-as-a-Judge Evaluation Suite', subtitle: 'Faithfulness, relevance, and hallucination scoring' },
  '/monitoring': { title: 'System Observability & Guardrails', subtitle: 'Live token consumption, security filters, and audit trails' },
};

export default function Header({ health }) {
  const location = useLocation();
  const navigate = useNavigate();
  const current = ROUTE_TITLES[location.pathname] || { title: 'EnterpriseOps Console', subtitle: 'AI Operations' };

  return (
    <header className="enterprise-topbar">
      <div className="topbar-left">
        <div className="topbar-breadcrumb">
          <span className="crumb-org">Acme Enterprise</span>
          <span className="crumb-sep">/</span>
          <span className="crumb-project">Incident Operations</span>
          <span className="crumb-sep">/</span>
          <span className="crumb-active">{current.title}</span>
        </div>
        <div className="topbar-sub">{current.subtitle}</div>
      </div>

      <div className="topbar-right">
        {/* Environment pill */}
        <div className="env-pill">
          <span className="env-dot" />
          <span>PRODUCTION CLOUD</span>
        </div>

        {/* AI Provider Chip */}
        <div className="provider-pill">
          <span className="provider-icon">⚡</span>
          <span className="provider-label">{health?.provider || 'NVIDIA NIM'}</span>
          <span className="provider-model">{health?.model || 'nvidia/nemotron-3-super-120b-a12b'}</span>
        </div>

        {/* Quick action button */}
        <button
          className="btn btn-sm btn-primary"
          onClick={() => navigate('/investigate')}
          style={{ display: 'flex', alignItems: 'center', gap: 6 }}
        >
          <span>+</span>
          <span>New Investigation</span>
        </button>
      </div>
    </header>
  );
}
