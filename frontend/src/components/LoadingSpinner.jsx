import React from 'react';

/**
 * Standardized LoadingSpinner component.
 */
export default function LoadingSpinner({ text = 'Loading…', height = 200, size = 'default' }) {
  const spinnerStyle = size === 'small' ? { width: 20, height: 20, borderWidth: 2 } : {};

  return (
    <div className="flex-center" style={{ height, flexDirection: 'column', gap: 12 }}>
      <div className="spinner" style={spinnerStyle} />
      {text && (
        <span style={{ fontSize: 13, color: 'var(--text-muted)' }}>
          {text}
        </span>
      )}
    </div>
  );
}
