/**
 * Utility formatters for metrics, currency, tokens, latency, and dates.
 */

export function formatCurrency(amount) {
  if (amount === null || amount === undefined) return '$0.00';
  if (amount < 0.01 && amount > 0) {
    return `$${amount.toFixed(4)}`;
  }
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    minimumFractionDigits: 2,
    maximumFractionDigits: 4,
  }).format(amount);
}

export function formatTokens(count) {
  if (!count) return '0';
  return new Intl.NumberFormat('en-US').format(count);
}

export function formatLatency(ms) {
  if (!ms) return '0ms';
  if (ms >= 1000) {
    return `${(ms / 1000).toFixed(2)}s`;
  }
  return `${Math.round(ms)}ms`;
}

export function formatPercent(value) {
  if (value === null || value === undefined) return '0%';
  return `${Math.round(value)}%`;
}

export function truncateText(text, maxLength = 80) {
  if (!text) return '';
  if (text.length <= maxLength) return text;
  return `${text.slice(0, maxLength)}…`;
}

export function formatDate(dateStr) {
  if (!dateStr) return '—';
  try {
    const d = new Date(dateStr);
    return d.toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  } catch {
    return dateStr;
  }
}
