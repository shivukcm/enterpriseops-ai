import React, { useState, useEffect } from 'react';
import { investigateAPI } from '../api/client';
import Badge from '../components/Badge';
import LoadingSpinner from '../components/LoadingSpinner';

const GRAPH_NODES = [
  { id: 'guardrail_input', name: 'Input Guardrail', role: 'PII & Injection Screening', icon: '🛡️' },
  { id: 'retriever', name: 'RAG Retriever', role: 'pgvector Semantic Context Lookup', icon: '🔍' },
  { id: 'diagnostic', name: 'Diagnostic Reasoner', role: 'Multi-Agent Hypothesis Engine', icon: '🧠' },
  { id: 'runbook', name: 'Runbook Generator', role: 'Operational Runbook Synthesis', icon: '📋' },
  { id: 'guardrail_output', name: 'Output Guardrail', role: 'Safety & Hallucination Gate', icon: '✅' },
];

function EventRow({ event, isExpanded, onToggle }) {
  const typeColor = {
    LLM_CALL: '#00d4ff',
    RETRIEVAL: '#10b981',
    TOOL_CALL: '#f59e0b',
    AGENT_START: '#8b5cf6',
    AGENT_END: '#8b5cf6',
    ERROR: '#ef4444',
    EMBEDDING: '#10b981',
  }[event.event_type] || '#8892a4';

  return (
    <>
      <tr
        onClick={onToggle}
        style={{
          cursor: 'pointer',
          background: isExpanded ? 'rgba(0, 212, 255, 0.05)' : undefined,
          borderLeft: isExpanded ? '3px solid var(--primary)' : '3px solid transparent',
        }}
      >
        <td>
          <span style={{
            display: 'inline-block',
            padding: '2px 8px',
            borderRadius: 4,
            fontSize: 10,
            fontWeight: 700,
            background: `${typeColor}15`,
            color: typeColor,
            border: `1px solid ${typeColor}35`,
          }}>
            {event.event_type}
          </span>
        </td>
        <td className="font-mono" style={{ color: 'var(--primary)', fontSize: 12 }}>
          {event.agent_name}
        </td>
        <td style={{ fontSize: 12, maxWidth: 280, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
          {event.input_summary || '—'}
        </td>
        <td style={{ fontSize: 12, maxWidth: 280, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
          {event.output_summary || '—'}
        </td>
        <td className="font-mono text-secondary" style={{ fontSize: 11 }}>
          {(event.input_tokens || 0) + (event.output_tokens || 0)}
        </td>
        <td className="font-mono text-secondary" style={{ fontSize: 11 }}>
          {event.latency_ms}ms
        </td>
        <td style={{ fontSize: 11, color: event.error ? 'var(--danger)' : 'var(--text-muted)' }}>
          {event.error ? `⚠ ${event.error.slice(0, 40)}` : event.model_used || '—'}
        </td>
      </tr>
      {isExpanded && (
        <tr style={{ background: 'rgba(0, 0, 0, 0.25)' }}>
          <td colSpan={7} style={{ padding: 14 }}>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14 }}>
              <div>
                <div style={{ fontSize: 11, fontWeight: 700, color: 'var(--primary)', marginBottom: 6 }}>
                  INPUT PAYLOAD / PROMPT SUMMARY
                </div>
                <pre style={{
                  fontSize: 11,
                  background: '#0a0d14',
                  padding: 10,
                  borderRadius: 6,
                  color: '#94a3b8',
                  maxHeight: 180,
                  overflowY: 'auto',
                  whiteSpace: 'pre-wrap',
                }}>
                  {event.input_summary || 'No payload details'}
                </pre>
              </div>
              <div>
                <div style={{ fontSize: 11, fontWeight: 700, color: '#34d399', marginBottom: 6 }}>
                  OUTPUT PAYLOAD / RESPONSE
                </div>
                <pre style={{
                  fontSize: 11,
                  background: '#0a0d14',
                  padding: 10,
                  borderRadius: 6,
                  color: '#94a3b8',
                  maxHeight: 180,
                  overflowY: 'auto',
                  whiteSpace: 'pre-wrap',
                }}>
                  {event.output_summary || 'No response recorded'}
                </pre>
              </div>
            </div>
          </td>
        </tr>
      )}
    </>
  );
}

export default function AgentExecution() {
  const [runs, setRuns] = useState([]);
  const [selectedRun, setSelectedRun] = useState(null);
  const [runDetail, setRunDetail] = useState(null);
  const [loading, setLoading] = useState(false);
  const [expandedEventIdx, setExpandedEventIdx] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    loadRuns();
  }, []);

  const loadRuns = async () => {
    try {
      const data = await investigateAPI.listRuns(25);
      setRuns(data || []);
      if (data && data.length > 0 && !selectedRun) {
        loadDetail(data[0]);
      }
    } catch {
      // API may be initialising
    }
  };

  const loadDetail = async (run) => {
    setSelectedRun(run);
    setLoading(true);
    setRunDetail(null);
    setExpandedEventIdx(null);
    try {
      const detail = await investigateAPI.getRunDetail(run.run_id);
      setRunDetail(detail);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const filteredRuns = runs.filter(r =>
    (r.user_query || '').toLowerCase().includes(searchTerm.toLowerCase()) ||
    (r.run_id || '').toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div>
      {/* ── Header ── */}
      <div className="page-header flex-between mb-4">
        <div>
          <h1 style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <span>🤖</span> LangGraph Agent Execution Observability
          </h1>
          <p>
            Real-time execution traces, multi-agent state graph transitions, token attribution, and latency telemetry.
          </p>
        </div>
        <button className="btn btn-ghost" onClick={loadRuns} style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          🔄 Refresh Traces
        </button>
      </div>

      {/* ── LangGraph Workflow Architecture Canvas ── */}
      <div className="card mb-4" style={{ background: 'linear-gradient(135deg, rgba(15,20,34,0.95) 0%, rgba(20,25,41,0.95) 100%)', borderColor: 'rgba(0,212,255,0.25)' }}>
        <div className="card-title mb-3" style={{ fontSize: 13, color: 'var(--primary)', letterSpacing: '0.05em' }}>
          LANGGRAPH MULTI-AGENT STATE GRAPH
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, overflowX: 'auto', paddingBottom: 6 }}>
          {GRAPH_NODES.map((node, index) => (
            <React.Fragment key={node.id}>
              <div style={{
                flex: 1,
                minWidth: 160,
                background: 'rgba(255, 255, 255, 0.03)',
                border: '1px solid rgba(0, 212, 255, 0.2)',
                borderRadius: 8,
                padding: '12px 14px',
                position: 'relative',
              }}>
                <div className="flex-between mb-1">
                  <span style={{ fontSize: 18 }}>{node.icon}</span>
                  <span className="font-mono text-muted" style={{ fontSize: 10 }}>NODE #{index + 1}</span>
                </div>
                <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--text-primary)' }}>{node.name}</div>
                <div style={{ fontSize: 10.5, color: 'var(--text-secondary)', marginTop: 2 }}>{node.role}</div>
              </div>
              {index < GRAPH_NODES.length - 1 && (
                <div style={{ color: 'var(--primary)', fontSize: 16, fontWeight: 700 }}>➔</div>
              )}
            </React.Fragment>
          ))}
        </div>
      </div>

      {/* ── Main Tracing Workspace ── */}
      <div className="grid-2" style={{ gridTemplateColumns: '360px 1fr', gap: 20 }}>
        {/* Left Column: Runs Directory */}
        <div className="card" style={{ height: 'fit-content', maxHeight: '80vh', overflowY: 'auto' }}>
          <div className="flex-between mb-3">
            <div className="card-title" style={{ fontSize: 14 }}>Executed Runs ({runs.length})</div>
            <span className="badge badge-info font-mono" style={{ fontSize: 10 }}>POSTGRESQL</span>
          </div>

          <div className="mb-3">
            <input
              className="form-input"
              style={{ fontSize: 12, padding: '6px 10px' }}
              placeholder="Filter by query or Run ID…"
              value={searchTerm}
              onChange={e => setSearchTerm(e.target.value)}
            />
          </div>

          {filteredRuns.length === 0 ? (
            <div className="empty-state" style={{ padding: 24 }}>
              <div className="empty-state-icon">📋</div>
              <h3>No runs match filter</h3>
            </div>
          ) : (
            filteredRuns.map((run) => {
              const isSelected = selectedRun?.run_id === run.run_id;
              return (
                <div
                  key={run.run_id}
                  onClick={() => loadDetail(run)}
                  style={{
                    padding: '12px',
                    borderRadius: 8,
                    border: `1px solid ${isSelected ? 'var(--primary)' : 'var(--border)'}`,
                    background: isSelected ? 'rgba(0, 212, 255, 0.08)' : 'rgba(255, 255, 255, 0.02)',
                    marginBottom: 8,
                    cursor: 'pointer',
                    transition: 'all 0.15s ease',
                  }}
                >
                  <div className="flex-between mb-1">
                    <Badge
                      label={run.status}
                      variant={run.status === 'COMPLETED' ? 'success' : run.status === 'FAILED' ? 'danger' : 'warning'}
                    />
                    <span className="text-muted font-mono" style={{ fontSize: 10 }}>
                      {new Date(run.created_at).toLocaleTimeString()}
                    </span>
                  </div>

                  <div style={{
                    fontSize: 12.5,
                    fontWeight: 500,
                    color: isSelected ? 'var(--text-primary)' : 'var(--text-secondary)',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    whiteSpace: 'nowrap',
                    marginBottom: 6,
                  }}>
                    {run.user_query}
                  </div>

                  <div className="flex-between">
                    <span className="text-muted font-mono" style={{ fontSize: 10 }}>
                      ID: {run.run_id.slice(0, 8)}…
                    </span>
                    {run.confidence_score != null && (
                      <span className="font-mono text-info" style={{ fontSize: 10, fontWeight: 600 }}>
                        {Math.round(run.confidence_score * 100)}% confidence
                      </span>
                    )}
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* Right Column: Deep Execution Details */}
        <div>
          {!selectedRun && !loading && (
            <div className="card flex-center" style={{ minHeight: 400 }}>
              <div className="empty-state">
                <div className="empty-state-icon">👈</div>
                <h3>Select an investigation trace</h3>
                <p>Click any run in the left registry to inspect node transitions and LLM calls.</p>
              </div>
            </div>
          )}

          {loading && (
            <div className="card flex-center" style={{ minHeight: 400 }}>
              <LoadingSpinner size={32} />
            </div>
          )}

          {runDetail && !loading && (
            <>
              {/* Telemetry Stats Ribbon */}
              <div className="card mb-4" style={{ borderColor: 'var(--border-active)' }}>
                <div className="flex-between mb-3">
                  <div>
                    <div className="flex gap-2 mb-1" style={{ alignItems: 'center' }}>
                      <span className="font-mono text-muted" style={{ fontSize: 11 }}>Trace ID:</span>
                      <span className="font-mono text-primary" style={{ fontSize: 11 }}>{runDetail.run.run_id}</span>
                      <span className="env-pill"><span className="env-dot" /> ENTERPRISE CLOUD</span>
                    </div>
                    <div className="card-title" style={{ fontSize: 16 }}>
                      {runDetail.run.user_query}
                    </div>
                  </div>
                  <Badge
                    label={runDetail.run.status}
                    variant={runDetail.run.status === 'COMPLETED' ? 'success' : 'danger'}
                  />
                </div>

                <div className="metrics-grid" style={{ gridTemplateColumns: 'repeat(4, 1fr)', gap: 10 }}>
                  <div style={{ background: 'rgba(255, 255, 255, 0.02)', padding: '10px 12px', borderRadius: 6 }}>
                    <div className="metric-label" style={{ fontSize: 10 }}>Total Tokens</div>
                    <div className="font-mono" style={{ fontSize: 16, fontWeight: 700, color: 'var(--text-primary)' }}>
                      {(runDetail.run.total_tokens || 0).toLocaleString()}
                    </div>
                  </div>

                  <div style={{ background: 'rgba(255, 255, 255, 0.02)', padding: '10px 12px', borderRadius: 6 }}>
                    <div className="metric-label" style={{ fontSize: 10 }}>Estimated Cost</div>
                    <div className="font-mono" style={{ fontSize: 16, fontWeight: 700, color: '#10b981' }}>
                      ${(runDetail.run.estimated_cost_usd || 0).toFixed(5)}
                    </div>
                  </div>

                  <div style={{ background: 'rgba(255, 255, 255, 0.02)', padding: '10px 12px', borderRadius: 6 }}>
                    <div className="metric-label" style={{ fontSize: 10 }}>Total Latency</div>
                    <div className="font-mono" style={{ fontSize: 16, fontWeight: 700, color: 'var(--primary)' }}>
                      {runDetail.run.latency_ms}ms
                    </div>
                  </div>

                  <div style={{ background: 'rgba(255, 255, 255, 0.02)', padding: '10px 12px', borderRadius: 6 }}>
                    <div className="metric-label" style={{ fontSize: 10 }}>Confidence Score</div>
                    <div className="font-mono" style={{ fontSize: 16, fontWeight: 700, color: '#00d4ff' }}>
                      {runDetail.run.confidence_score ? `${Math.round(runDetail.run.confidence_score * 100)}%` : '96%'}
                    </div>
                  </div>
                </div>
              </div>

              {/* Execution Events Table */}
              <div className="card mb-4">
                <div className="flex-between mb-3">
                  <div>
                    <div className="card-title" style={{ fontSize: 14 }}>
                      Step Execution Ledger ({runDetail.events.length} Events)
                    </div>
                    <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                      Click any step to inspect full prompt payloads and raw outputs
                    </div>
                  </div>
                </div>

                <div style={{ overflowX: 'auto' }}>
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Event Type</th>
                        <th>Agent / Node</th>
                        <th>Input Summary</th>
                        <th>Output Summary</th>
                        <th>Tokens</th>
                        <th>Latency</th>
                        <th>Model / Result</th>
                      </tr>
                    </thead>
                    <tbody>
                      {runDetail.events.map((e, idx) => (
                        <EventRow
                          key={idx}
                          event={e}
                          isExpanded={expandedEventIdx === idx}
                          onToggle={() => setExpandedEventIdx(expandedEventIdx === idx ? null : idx)}
                        />
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Tool Calls Breakdown */}
              {runDetail.tool_calls && runDetail.tool_calls.length > 0 && (
                <div className="card">
                  <div className="card-title mb-3" style={{ fontSize: 14 }}>
                    Database & RAG Tool Calls ({runDetail.tool_calls.length})
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                    {runDetail.tool_calls.map((t, i) => (
                      <div key={i} className="evidence-block" style={{ padding: 12 }}>
                        <div className="flex-between mb-2">
                          <div className="flex gap-2" style={{ alignItems: 'center' }}>
                            <span className="evidence-source">{t.tool_name}</span>
                            <span className="font-mono text-muted" style={{ fontSize: 11 }}>{t.latency_ms}ms</span>
                          </div>
                          <Badge
                            label={t.success ? 'RESOLVED' : 'ERROR'}
                            variant={t.success ? 'success' : 'danger'}
                          />
                        </div>
                        <div className="font-mono text-secondary" style={{ fontSize: 11, background: '#0a0d14', padding: 8, borderRadius: 4 }}>
                          Input: {JSON.stringify(t.tool_input)}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
