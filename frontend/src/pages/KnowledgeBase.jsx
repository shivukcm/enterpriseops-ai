import React, { useState, useEffect } from 'react';
import { knowledgeAPI } from '../api/client';
import Badge from '../components/Badge';
import LoadingSpinner from '../components/LoadingSpinner';

const PRESET_QUERIES = [
  { label: '💳 Payment Gateway Fallbacks', query: 'What is the fallback procedure when Stripe latency exceeds 2000ms?' },
  { label: '⚡ Circuit Breaker Tripped', query: 'Circuit breaker tripped in payment routing service - recovery actions' },
  { label: '🗄️ DB Pool Exhaustion', query: 'PostgreSQL connection pool exhausted or max connections reached runbook' },
  { label: '🛡️ 3DS Auth Step-up Failure', query: '3D Secure 2.0 authentication step up verification failure escalation' },
  { label: '📈 Fraud Engine Latency', query: 'SVC-FRAUD latency spike causing checkout timeouts mitigation' },
];

const TEMPLATES = {
  payment: {
    title: 'Payment Gateway Circuit Breaker & Failover Runbook',
    doc_type: 'RUNBOOK',
    category: 'PAYMENT',
    content: `# Payment Gateway Circuit Breaker & Failover SOP

## 1. Scope & Triggers
- Triggered when primary payment gateway (Stripe) error rate exceeds 5% or p99 latency > 2500ms over a 2-minute rolling window.
- Affected microservices: \`payment-service\`, \`checkout-orchestrator\`, \`fraud-evaluator\`.

## 2. Immediate Triage Steps
1. Verify payment telemetry dashboard on Datadog: Monitor \`payment.gateway.http_5xx_rate\` and \`payment.gateway.latency_p99\`.
2. Check circuit breaker state:
   \`\`\`bash
   curl -X GET https://internal.enterprise.net/api/v1/circuits/payment-gateway/status
   \`\`\`
3. If state is OPEN or HALF-OPEN, initiate secondary payment provider failover (Razorpay / Adyen).

## 3. Failover Execution
- Update payment router dynamic config flag:
  \`\`\`json
  { "routing_strategy": "FAILOVER_SECONDARY", "primary_provider": "adyen", "dry_run": false }
  \`\`\`
- Purge stalled idempotency locks in Redis cluster:
  \`\`\`bash
  redis-cli -h redis-pay.internal EVAL "return redis.call('del', unpack(redis.call('keys', 'lock:payment:*')))" 0
  \`\`\`

## 4. Post-Mitigation Validation
- Verify transaction authorization rate recovers to >= 99.2%.
- Monitor consumer refund queue \`dlq.payment.transactions\`.
`,
  },
  database: {
    title: 'PostgreSQL Connection Pool Exhaustion Incident SOP',
    doc_type: 'SOP',
    category: 'DATABASE',
    content: `# PostgreSQL Connection Pool Exhaustion SOP

## 1. Symptoms & Incident Criteria
- Application errors: \`remaining connection slots are reserved for non-replication superuser connections\` or \`FATAL: sorry, too many clients already\`.
- Microservice pod crashloops on startup due to connection acquisition timeouts.

## 2. Diagnostics
1. Check active backend connections:
   \`\`\`sql
   SELECT count(*), state, usename, client_addr 
   FROM pg_stat_activity 
   GROUP BY state, usename, client_addr 
   ORDER BY count(*) DESC;
   \`\`\`
2. Identify long-running idle transactions in transaction block (\`idle in transaction\`):
   \`\`\`sql
   SELECT pid, now() - xact_start AS duration, query 
   FROM pg_stat_activity 
   WHERE state = 'idle in transaction' 
   ORDER BY duration DESC LIMIT 10;
   \`\`\`

## 3. Remediation Actions
1. Terminate orphaned backend processes exceeding 120 seconds:
   \`\`\`sql
   SELECT pg_terminate_backend(pid) 
   FROM pg_stat_activity 
   WHERE state = 'idle in transaction' AND now() - xact_start > interval '2 minutes';
   \`\`\`
2. Scale PgBouncer connection pooler instances or adjust max_client_conn from 100 to 300.
`,
  },
};

export default function KnowledgeBase({ health }) {
  const [documents, setDocuments] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState(null);
  const [searching, setSearching] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadForm, setUploadForm] = useState({ title: '', content: '', doc_type: 'RUNBOOK', category: 'PAYMENT' });
  const [uploadSuccess, setUploadSuccess] = useState('');
  const [error, setError] = useState('');
  const [activeTab, setActiveTab] = useState('search');
  const [categoryFilter, setCategoryFilter] = useState('ALL');
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [docLoading, setDocLoading] = useState(false);

  useEffect(() => {
    loadDocuments();
  }, []);

  const loadDocuments = async () => {
    try {
      const docs = await knowledgeAPI.listDocuments();
      setDocuments(docs || []);
    } catch {
      // Backend may be initializing
    }
  };

  const handleSearch = async (queryToRun) => {
    const q = (queryToRun || searchQuery).trim();
    if (!q) return;
    setSearching(true);
    setSearchResults(null);
    setError('');
    try {
      const res = await knowledgeAPI.search({ query: q, top_k: 5 });
      setSearchResults(res);
    } catch (e) {
      setError(e.message || 'Search execution failed');
    } finally {
      setSearching(false);
    }
  };

  const handleInspectDoc = async (docId) => {
    setDocLoading(true);
    try {
      const doc = await knowledgeAPI.getDocument(docId);
      setSelectedDoc(doc);
    } catch {
      const fallback = documents.find(d => d.doc_id === docId);
      setSelectedDoc(fallback || null);
    } finally {
      setDocLoading(false);
    }
  };

  const handleUpload = async () => {
    if (!uploadForm.title || !uploadForm.content) {
      setError('Title and document content are required');
      return;
    }
    setUploading(true);
    setError('');
    setUploadSuccess('');
    try {
      await knowledgeAPI.upload(uploadForm);
      setUploadSuccess(`Document "${uploadForm.title}" vectorized and stored into pgvector index.`);
      setUploadForm({ title: '', content: '', doc_type: 'RUNBOOK', category: 'PAYMENT' });
      await loadDocuments();
      setActiveTab('documents');
    } catch (e) {
      setError(e.message || 'Document upload failed');
    } finally {
      setUploading(false);
    }
  };

  const loadTemplate = (type) => {
    const t = TEMPLATES[type];
    if (t) {
      setUploadForm({ ...t });
    }
  };

  const filteredDocs = categoryFilter === 'ALL'
    ? documents
    : documents.filter(d => (d.category || '').toUpperCase() === categoryFilter);

  const categories = ['ALL', ...new Set(documents.map(d => (d.category || 'GENERAL').toUpperCase()))];

  return (
    <div>
      {/* ── Page Header ── */}
      <div className="page-header flex-between mb-4">
        <div>
          <h1 style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <span>📚</span> Knowledge Base & RAG Index
          </h1>
          <p>
            Enterprise Retrieval-Augmented Generation (RAG) repository indexed with PostgreSQL pgvector ({health?.embedding_dimensions ?? '—'}-d).
          </p>
        </div>
        <div className="flex gap-2">
          <button
            className={`btn ${activeTab === 'search' ? 'btn-primary' : 'btn-ghost'}`}
            onClick={() => setActiveTab('search')}
          >
            🔍 Semantic Search
          </button>
          <button
            className={`btn ${activeTab === 'documents' ? 'btn-primary' : 'btn-ghost'}`}
            onClick={() => setActiveTab('documents')}
          >
            📄 Index Registry ({documents.length})
          </button>
          <button
            className={`btn ${activeTab === 'upload' ? 'btn-primary' : 'btn-ghost'}`}
            onClick={() => setActiveTab('upload')}
          >
            ⬆ Ingest SOP
          </button>
        </div>
      </div>

      {/* ── Vector Index Architecture Banner ── */}
      <div className="card mb-4" style={{ background: 'linear-gradient(135deg, rgba(15,20,34,0.9) 0%, rgba(20,25,41,0.9) 100%)', borderColor: 'rgba(0,212,255,0.2)' }}>
        <div className="flex-between" style={{ flexWrap: 'wrap', gap: 16 }}>
          <div className="flex gap-4">
            <div>
              <div style={{ fontSize: 11, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: 0.5 }}>Vector Store</div>
              <div style={{ fontSize: 14, fontWeight: 700, color: 'var(--primary)', fontFamily: 'var(--font-mono)' }}>PostgreSQL pgvector</div>
            </div>
            <div style={{ width: 1, background: 'var(--border)' }} />
            <div>
              <div style={{ fontSize: 11, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: 0.5 }}>Embedding Dimensions</div>
              <div style={{ fontSize: 14, fontWeight: 700, color: '#34d399', fontFamily: 'var(--font-mono)' }}>
                {health?.embedding_dimensions ? `${health.embedding_dimensions.toLocaleString()}-dim` : '—'}
              </div>
            </div>
            <div style={{ width: 1, background: 'var(--border)' }} />
            <div>
              <div style={{ fontSize: 11, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: 0.5 }}>Model Engine</div>
              <div style={{ fontSize: 14, fontWeight: 700, color: 'var(--text-primary)', fontFamily: 'var(--font-mono)' }}>
                {health?.embedding_model || '—'}
              </div>
            </div>
            <div style={{ width: 1, background: 'var(--border)' }} />
            <div>
              <div style={{ fontSize: 11, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: 0.5 }}>Indexed Documents</div>
              <div style={{ fontSize: 14, fontWeight: 700, color: 'var(--text-primary)', fontFamily: 'var(--font-mono)' }}>{documents.length} SOPs</div>
            </div>
          </div>
          <div className="flex gap-2">
            <span className="env-pill">
              <span className="env-dot" /> RAG PIPELINE ACTIVE
            </span>
          </div>
        </div>
      </div>

      {error && (
        <div className="card mb-3" style={{ borderColor: 'rgba(239,68,68,0.4)', background: 'rgba(239,68,68,0.08)' }}>
          <span className="text-danger">⚠ {error}</span>
        </div>
      )}

      {/* ── Search Tab ── */}
      {activeTab === 'search' && (
        <div>
          <div className="card mb-4">
            <div className="card-title mb-2" style={{ fontSize: 14 }}>
              Natural Language Semantic Search
            </div>
            <div className="flex gap-2 mb-3">
              <input
                className="form-input"
                style={{ fontSize: 14, padding: '10px 14px' }}
                placeholder="e.g. What is the runbook for payment timeout spikes and circuit breaker failure?"
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && handleSearch()}
              />
              <button
                className="btn btn-primary"
                style={{ padding: '0 24px', display: 'flex', alignItems: 'center', gap: 8 }}
                onClick={() => handleSearch()}
                disabled={searching}
              >
                {searching ? <LoadingSpinner size={16} /> : 'Search Vectors'}
              </button>
            </div>

            {/* Quick Chips */}
            <div>
              <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 8, fontWeight: 600 }}>
                RECOMMENDED OPERATIONAL QUERIES:
              </div>
              <div className="flex gap-2" style={{ flexWrap: 'wrap' }}>
                {PRESET_QUERIES.map((p, i) => (
                  <button
                    key={i}
                    className="btn btn-ghost"
                    style={{ fontSize: 11, padding: '4px 10px', background: 'rgba(255,255,255,0.03)', borderRadius: 20 }}
                    onClick={() => {
                      setSearchQuery(p.query);
                      handleSearch(p.query);
                    }}
                  >
                    {p.label}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Search Results */}
          {searchResults && (
            <div>
              <div className="flex-between mb-3">
                <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
                  Retrieved <strong style={{ color: 'var(--primary)' }}>{searchResults.total_found}</strong> vector chunks for query: <em style={{ color: 'var(--text-primary)' }}>"{searchResults.query}"</em>
                </div>
              </div>

              {/* LLM Context Preview */}
              {searchResults.context_preview && (
                <div className="card mb-4" style={{ borderColor: 'var(--border-active)', background: 'rgba(0,212,255,0.02)' }}>
                  <div className="flex-between mb-2">
                    <div className="card-title" style={{ fontSize: 13, color: 'var(--primary)' }}>
                      🔍 Formatted RAG Context Injected to LLM
                    </div>
                    <span className="badge badge-info font-mono" style={{ fontSize: 10 }}>TOP_K = 5</span>
                  </div>
                  <pre style={{
                    fontSize: 11.5,
                    maxHeight: 220,
                    overflowY: 'auto',
                    background: '#0c0f18',
                    padding: 12,
                    borderRadius: 6,
                    color: '#94a3b8',
                    lineHeight: 1.5,
                  }}>
                    {searchResults.context_preview}
                  </pre>
                </div>
              )}

              {/* Individual Chunks */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                {searchResults.results.map((r, i) => {
                  const scorePct = Math.round(r.similarity * 100);
                  const isHigh = scorePct >= 75;
                  const isMed = scorePct >= 60;
                  const scoreColor = isHigh ? '#10b981' : isMed ? '#00d4ff' : '#f59e0b';

                  return (
                    <div key={i} className="card" style={{ borderLeft: `3px solid ${scoreColor}` }}>
                      <div className="flex-between mb-2">
                        <div className="flex gap-2" style={{ alignItems: 'center' }}>
                          <span className="card-title" style={{ fontSize: 14, color: 'var(--text-primary)' }}>
                            {r.doc_title}
                          </span>
                          <Badge label={r.doc_type || 'SOP'} variant="info" />
                          <Badge label={r.category || 'GENERAL'} variant="neutral" />
                        </div>
                        <div style={{ textAlign: 'right' }}>
                          <div className="font-mono" style={{ fontSize: 18, fontWeight: 700, color: scoreColor }}>
                            {scorePct}%
                          </div>
                          <div style={{ fontSize: 10, color: 'var(--text-muted)' }}>cosine similarity</div>
                        </div>
                      </div>

                      <div className="score-bar mb-3">
                        <div
                          className="score-fill"
                          style={{
                            width: `${scorePct}%`,
                            background: scoreColor,
                          }}
                        />
                      </div>

                      <div style={{
                        fontSize: 13,
                        color: 'var(--text-secondary)',
                        lineHeight: 1.6,
                        whiteSpace: 'pre-line',
                        background: 'rgba(255,255,255,0.02)',
                        padding: 12,
                        borderRadius: 6,
                      }}>
                        {r.content}
                      </div>

                      <div className="flex-between mt-3" style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                        <span className="font-mono">Chunk: {r.chunk_id}</span>
                        <span className="font-mono">Index: #{r.chunk_index ?? i}</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      )}

      {/* ── Documents Registry Tab ── */}
      {activeTab === 'documents' && (
        <div>
          {/* Filter Bar */}
          <div className="flex-between mb-3">
            <div className="flex gap-2" style={{ alignItems: 'center' }}>
              <span style={{ fontSize: 12, color: 'var(--text-muted)', fontWeight: 600 }}>FILTER BY DOMAIN:</span>
              {categories.map(cat => (
                <button
                  key={cat}
                  className={`btn ${categoryFilter === cat ? 'btn-primary' : 'btn-ghost'}`}
                  style={{ fontSize: 11, padding: '4px 12px', borderRadius: 20 }}
                  onClick={() => setCategoryFilter(cat)}
                >
                  {cat}
                </button>
              ))}
            </div>
            <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>
              Showing {filteredDocs.length} of {documents.length} procedures
            </div>
          </div>

          <div className="card">
            {filteredDocs.length === 0 ? (
              <div className="empty-state">
                <div className="empty-state-icon">📄</div>
                <h3>No documents in this category</h3>
                <p>Upload a new operational runbook or select "ALL"</p>
              </div>
            ) : (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>SOP / Runbook Title</th>
                    <th>Type</th>
                    <th>Domain</th>
                    <th>Vector Status</th>
                    <th>Indexed Date</th>
                    <th style={{ textAlign: 'right' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredDocs.map((doc, idx) => (
                    <tr key={idx} style={{ cursor: 'pointer' }} onClick={() => handleInspectDoc(doc.doc_id)}>
                      <td>
                        <div style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{doc.title}</div>
                        <div className="font-mono" style={{ fontSize: 10, color: 'var(--text-muted)' }}>{doc.doc_id}</div>
                      </td>
                      <td>
                        <Badge label={doc.doc_type || 'RUNBOOK'} variant="info" />
                      </td>
                      <td>
                        <span className="badge badge-neutral">{doc.category || 'OPERATIONS'}</span>
                      </td>
                      <td>
                        <Badge
                          label={doc.is_processed ? 'EMBEDDED' : 'PENDING'}
                          variant={doc.is_processed ? 'success' : 'warning'}
                        />
                      </td>
                      <td className="font-mono text-muted" style={{ fontSize: 11 }}>
                        {doc.created_at ? new Date(doc.created_at).toLocaleDateString() : 'Active'}
                      </td>
                      <td style={{ textAlign: 'right' }}>
                        <button
                          className="btn btn-ghost"
                          style={{ fontSize: 11, padding: '4px 8px', color: 'var(--primary)' }}
                          onClick={(e) => {
                            e.stopPropagation();
                            handleInspectDoc(doc.doc_id);
                          }}
                        >
                          View Content →
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      )}

      {/* ── Upload Tab ── */}
      {activeTab === 'upload' && (
        <div className="card">
          <div className="flex-between mb-3">
            <div>
              <div className="card-title" style={{ fontSize: 15 }}>Ingest Standard Operating Procedure into RAG</div>
              <p style={{ fontSize: 12, color: 'var(--text-secondary)', marginTop: 2 }}>
                Text will be chunked via recursive character splitter and embedded with NVIDIA NIM into pgvector.
              </p>
            </div>
            {/* Quick Templates */}
            <div className="flex gap-2">
              <button
                className="btn btn-ghost"
                style={{ fontSize: 11, padding: '4px 10px', background: 'rgba(255,255,255,0.04)' }}
                onClick={() => loadTemplate('payment')}
              >
                Load Payment Runbook Template
              </button>
              <button
                className="btn btn-ghost"
                style={{ fontSize: 11, padding: '4px 10px', background: 'rgba(255,255,255,0.04)' }}
                onClick={() => loadTemplate('database')}
              >
                Load DB Failover Template
              </button>
            </div>
          </div>

          {uploadSuccess && (
            <div className="mb-3 badge badge-success" style={{ fontSize: 13, padding: '10px 16px', display: 'block' }}>
              ✓ {uploadSuccess}
            </div>
          )}

          <div className="grid-2 mb-3">
            <div>
              <div className="form-group">
                <label className="form-label">Procedure Title</label>
                <input
                  className="form-input"
                  placeholder="e.g. Razorpay Fallback and Idempotency Lock SOP"
                  value={uploadForm.title}
                  onChange={e => setUploadForm(f => ({ ...f, title: e.target.value }))}
                />
              </div>

              <div className="form-group">
                <label className="form-label">Document Type</label>
                <select
                  className="form-select"
                  value={uploadForm.doc_type}
                  onChange={e => setUploadForm(f => ({ ...f, doc_type: e.target.value }))}
                >
                  {['RUNBOOK', 'SOP', 'POLICY', 'PROCEDURE', 'INCIDENT_POSTMORTEM', 'ARCHITECTURE'].map(t => (
                    <option key={t} value={t}>{t}</option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label className="form-label">System Domain / Category</label>
                <input
                  className="form-input"
                  placeholder="e.g. PAYMENT, DATABASE, SECURITY, AUTH, NETWORK"
                  value={uploadForm.category}
                  onChange={e => setUploadForm(f => ({ ...f, category: e.target.value.toUpperCase() }))}
                />
              </div>
            </div>

            <div>
              <div className="form-group" style={{ height: '100%' }}>
                <label className="form-label">Document Markdown Content</label>
                <textarea
                  className="form-textarea"
                  style={{ minHeight: 240, fontFamily: 'var(--font-mono)', fontSize: 12 }}
                  placeholder="Paste SOP instructions, troubleshooting steps, and mitigation commands..."
                  value={uploadForm.content}
                  onChange={e => setUploadForm(f => ({ ...f, content: e.target.value }))}
                />
              </div>
            </div>
          </div>

          <div className="flex-between">
            <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>
              Chunk size: 500 chars · Chunk overlap: 50 chars · Metric: Cosine Distance
            </div>
            <button
              className="btn btn-primary"
              style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '10px 24px' }}
              onClick={handleUpload}
              disabled={uploading}
            >
              {uploading ? <><LoadingSpinner size={16} /> Chunking & Vectorizing…</> : '⬆ Ingest & Vectorize'}
            </button>
          </div>
        </div>
      )}

      {/* ── Document Inspector Modal / Drawer ── */}
      {selectedDoc && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(0, 0, 0, 0.75)',
          backdropFilter: 'blur(4px)',
          zIndex: 999,
          display: 'flex',
          justifyContent: 'flex-end',
        }} onClick={() => setSelectedDoc(null)}>
          <div
            style={{
              width: '650px',
              maxWidth: '90vw',
              height: '100vh',
              background: '#0d111d',
              borderLeft: '1px solid var(--border)',
              padding: 24,
              overflowY: 'auto',
              boxShadow: '-10px 0 30px rgba(0,0,0,0.5)',
            }}
            onClick={e => e.stopPropagation()}
          >
            <div className="flex-between mb-3">
              <div>
                <span className="badge badge-info" style={{ marginBottom: 6 }}>{selectedDoc.doc_type || 'RUNBOOK'}</span>
                <h2 style={{ fontSize: 18, color: 'var(--text-primary)' }}>{selectedDoc.title}</h2>
                <div className="font-mono text-muted" style={{ fontSize: 11 }}>ID: {selectedDoc.doc_id}</div>
              </div>
              <button
                className="btn btn-ghost"
                style={{ fontSize: 18, padding: '4px 10px' }}
                onClick={() => setSelectedDoc(null)}
              >
                ✕
              </button>
            </div>

            <div className="flex gap-3 mb-4" style={{ padding: '8px 12px', background: 'rgba(255,255,255,0.03)', borderRadius: 6 }}>
              <div>
                <span className="text-muted" style={{ fontSize: 10 }}>DOMAIN:</span>{' '}
                <span className="font-mono" style={{ fontSize: 12 }}>{selectedDoc.category}</span>
              </div>
              <div style={{ width: 1, background: 'var(--border)' }} />
              <div>
                <span className="text-muted" style={{ fontSize: 10 }}>CHUNKS:</span>{' '}
                <span className="font-mono" style={{ fontSize: 12 }}>{selectedDoc.chunk_count ?? selectedDoc.chunks?.length ?? '—'}</span>
              </div>
              <div style={{ width: 1, background: 'var(--border)' }} />
              <div>
                <span className="text-muted" style={{ fontSize: 10 }}>STATUS:</span>{' '}
                <span className="font-mono text-success" style={{ fontSize: 12 }}>INDEXED</span>
              </div>
            </div>

            {selectedDoc.chunks && selectedDoc.chunks.length > 0 && (
              <div className="mb-4">
                <div className="card-title mb-2" style={{ fontSize: 13, color: 'var(--primary)' }}>
                  Vector Chunks ({selectedDoc.chunks.length})
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  {selectedDoc.chunks.map((c, i) => (
                    <div key={i} style={{
                      padding: 10,
                      background: '#141929',
                      borderRadius: 6,
                      border: '1px solid var(--border)',
                      fontSize: 11.5,
                      fontFamily: 'var(--font-mono)',
                      color: 'var(--text-secondary)',
                    }}>
                      <div className="flex-between mb-1" style={{ fontSize: 10, color: 'var(--text-muted)' }}>
                        <span>Chunk #{c.chunk_index}</span>
                        <span>{c.token_count} tokens</span>
                      </div>
                      <div style={{ whiteSpace: 'pre-line' }}>{c.content}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div>
              <div className="card-title mb-2" style={{ fontSize: 13, color: 'var(--primary)' }}>
                Full SOP Content
              </div>
              <pre style={{
                background: '#080b12',
                padding: 14,
                borderRadius: 8,
                fontSize: 12,
                fontFamily: 'var(--font-mono)',
                color: '#e2e8f0',
                whiteSpace: 'pre-wrap',
                lineHeight: 1.6,
                border: '1px solid var(--border)',
              }}>
                {selectedDoc.content || 'No raw content available'}
              </pre>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
