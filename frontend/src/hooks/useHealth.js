import { useState, useEffect } from 'react';
import { healthAPI } from '../api/client';

/**
 * Custom hook to track real-time platform health and active AI provider info.
 */
export function useHealth(pollIntervalMs = 30000) {
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const check = async () => {
    try {
      const data = await healthAPI.check();
      setHealth(data);
      setError(null);
    } catch (err) {
      setError(err);
      setHealth({
        status: 'degraded',
        version: '1.0.0',
        database: 'unhealthy',
        vector_store: 'unavailable',
        provider: 'Unknown',
        model: 'unknown',
        mode: 'Offline',
      });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    check();
    if (pollIntervalMs > 0) {
      const timer = setInterval(check, pollIntervalMs);
      return () => clearInterval(timer);
    }
  }, [pollIntervalMs]);

  return { health, loading, error, refresh: check };
}
