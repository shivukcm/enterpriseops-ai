# Enterprise Incident Management Standard Operating Procedure (v3.2)

## 1. Severity Classifications
- **P1 (Critical)**:
  - Definition: Core revenue-generating service completely unavailable or data loss detected.
  - Revenue impact: > $10,000 / hour.
  - SLA Response Time: 15 minutes.
  - Escalation: On-call lead, VP of Engineering, CTO.
- **P2 (High)**:
  - Definition: Degraded user experience affecting > 20% of active sessions or critical service failing intermittently.
  - Revenue impact: > $1,000 / hour.
  - SLA Response Time: 30 minutes.
  - Escalation: Engineering Director, Service Owner.
- **P3 (Medium)**:
  - Definition: Non-critical feature degradation, workaround available.
  - SLA Response Time: 2 hours.
- **P4 (Low)**:
  - Definition: Minor glitch, cosmetic issue, or low-priority edge case.
  - SLA Response Time: 24 hours.

## 2. Standard Incident Lifecycle
1. **Detection**: Monitoring alert fired (Prometheus, Datadog, PagerDuty, or AI Supervisor).
2. **Triage & Classification**: Verify symptoms, assign severity (P1-P4), declare incident commander.
3. **Investigation**: Query operational telemetry, database error codes, and service logs.
4. **Mitigation**: Apply immediate circuit breaker, traffic rerouting, or rollback.
5. **Resolution & Post-Mortem**: Publish root cause analysis (RCA) and preventive action items within 48 hours.
