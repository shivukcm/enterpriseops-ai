import React from 'react';

/**
 * Reusable MetricCard component with trend and unit display.
 */
export default function MetricCard({ label, value, trend, trendDir, unit = '', subtitle }) {
  return (
    <div className="metric-card">
      <div className="metric-label">{label}</div>
      <div className="metric-value">
        {value}{unit}
      </div>
      {trend && (
        <div className={`metric-trend ${trendDir || ''}`}>
          {trend}
        </div>
      )}
      {subtitle && (
        <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>
          {subtitle}
        </div>
      )}
    </div>
  );
}
