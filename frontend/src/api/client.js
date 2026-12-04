import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '',  // relative (Vite proxy/Nginx) or direct online backend
  timeout: 120000,  // 2 minute timeout for agent workflows
  headers: { 'Content-Type': 'application/json' },
});

api.interceptors.response.use(
  (res) => res.data,
  (err) => {
    const message = err.response?.data?.detail || err.response?.data?.error || err.message;
    return Promise.reject(new Error(message));
  }
);

// ── Investigation API ─────────────────────────────────────────────────────────

export const investigateAPI = {
  start: (payload) => api.post('/api/investigate', payload),
  listRuns: (limit = 20, offset = 0) => api.get(`/api/investigate/runs?limit=${limit}&offset=${offset}`),
  getRunDetail: (runId) => api.get(`/api/investigate/runs/${runId}`),
};

// ── Knowledge Base API ────────────────────────────────────────────────────────

export const knowledgeAPI = {
  upload: (payload) => api.post('/api/knowledge/upload', payload),
  search: (payload) => api.post('/api/knowledge/search', payload),
  listDocuments: () => api.get('/api/knowledge/documents'),
  getDocument: (docId) => api.get(`/api/knowledge/documents/${docId}`),
};

// ── SQL API ───────────────────────────────────────────────────────────────────

export const sqlAPI = {
  analyze: (question) => api.post('/api/sql/analyze', { question }),
};

// ── Monitoring API ────────────────────────────────────────────────────────────

export const monitoringAPI = {
  getEvents: (params = {}) => {
    const q = new URLSearchParams(params).toString();
    return api.get(`/api/monitoring/events?${q}`);
  },
  getStats: () => api.get('/api/monitoring/stats'),
};

// ── Cost API ──────────────────────────────────────────────────────────────────

export const costAPI = {
  getSummary: (days = 7) => api.get(`/api/cost/summary?days=${days}`),
};

// ── Evaluation API ────────────────────────────────────────────────────────────

export const evaluationAPI = {
  runSuite: (payload = {}) => api.post('/api/evaluation/run', payload),
  getResults: (limit = 20) => api.get(`/api/evaluation/results?limit=${limit}`),
};

// ── Health API ────────────────────────────────────────────────────────────────

export const healthAPI = {
  check: () => api.get('/health'),
};
