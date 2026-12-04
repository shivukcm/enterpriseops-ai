import React from 'react';

/**
 * Reusable Badge component for status, severity, and modes.
 */
export default function Badge({ type = 'status', value, children }) {
  const content = children || value;
  const valStr = String(value || '').toUpperCase();

  let className = 'badge';

  if (type === 'severity') {
    if (valStr === 'P1') className += ' badge-danger';
    else if (valStr === 'P2') className += ' badge-warning';
    else if (valStr === 'P3') className += ' badge-info';
    else className += ' badge-secondary';
  } else if (type === 'mode') {
    if (valStr.includes('OFFLINE')) {
      return (
        <span
          style={{
            fontSize: '9px',
            textTransform: 'uppercase',
            letterSpacing: '0.05em',
            padding: '2px 6px',
            borderRadius: '4px',
            fontWeight: 700,
            background: 'rgba(139, 92, 246, 0.15)',
            color: '#a78bfa',
            border: '1px solid rgba(139, 92, 246, 0.3)',
          }}
        >
          {content}
        </span>
      );
    } else {
      return (
        <span
          style={{
            fontSize: '9px',
            textTransform: 'uppercase',
            letterSpacing: '0.05em',
            padding: '2px 6px',
            borderRadius: '4px',
            fontWeight: 700,
            background: 'rgba(16, 185, 129, 0.15)',
            color: '#34d399',
            border: '1px solid rgba(16, 185, 129, 0.3)',
          }}
        >
          {content}
        </span>
      );
    }
  } else {
    // General status
    if (['COMPLETED', 'SUCCESS', 'HEALTHY', 'TRUE'].includes(valStr)) {
      className += ' badge-success';
    } else if (['FAILED', 'UNHEALTHY', 'ERROR', 'FALSE'].includes(valStr)) {
      className += ' badge-danger';
    } else if (['RUNNING', 'PENDING', 'INVESTIGATING', 'REVIEW'].includes(valStr)) {
      className += ' badge-warning';
    } else {
      className += ' badge-secondary';
    }
  }

  return <span className={className}>{content}</span>;
}
