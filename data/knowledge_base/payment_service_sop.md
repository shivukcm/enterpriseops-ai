# Payment Processing Service (SVC-PAY) — Standard Operating Procedure

## 1. System Overview
The Payment Processing Service handles all financial transactions across the enterprise platform.
It integrates with three external payment gateways:
- **Stripe** (Primary gateway, handles 70% of credit/debit card traffic)
- **Razorpay** (Secondary gateway, handles UPI and domestic payments)
- **PayPal** (Tertiary gateway, handles international wallets)

## 2. Architecture & Critical Dependencies
- **Authentication Service (SVC-AUTH)**:
  Every payment request requires a valid bearer token verified by SVC-AUTH.
  - Circuit breaker timeout: 5000ms.
  - If SVC-AUTH error rate exceeds 1%, transactions fail with `E1004: NETWORK_ERROR` or `UNAUTHORIZED`.
- **Fraud Detection Service (SVC-FRAUD)**:
  All transactions with value > $100 USD are synchronously screened.
  - SVC-FRAUD evaluates risk on a 0.0–1.0 score scale.
  - Transactions with risk score > 0.85 are automatically blocked with `E1002: FRAUD_DETECTION_BLOCK`.
  - Latency SLA: 300ms p95. Latency > 2000ms triggers cascading queue timeouts in SVC-PAY.

## 3. Failure Codes
- `E1001`: Insufficient funds in customer account.
- `E1002`: FRAUD_DETECTION_BLOCK — transaction blocked by ML risk screening.
- `E1003`: GATEWAY_TIMEOUT — external gateway did not respond within 10 seconds.
- `E1004`: NETWORK_ERROR — internal service mesh or network partition.
- `E1005`: CARD_DECLINED — customer issuing bank declined card.

## 4. Runbook for Payment Failure Spikes
1. Query payments database for breakdown of `failure_code` over the last 1-4 hours.
2. If failure code is predominantly `E1002`:
   - Check SVC-FRAUD health metrics and average latency.
   - If SVC-FRAUD latency > 2000ms or false positive rate > 15%, escalate to Risk Engineering.
   - Evaluate activating `FRAUD_BYPASS_MODE` with P1 approval.
3. If failure code is predominantly `E1003`:
   - Inspect gateway outbound health metrics.
   - Shift traffic percentage from primary to secondary gateway.
