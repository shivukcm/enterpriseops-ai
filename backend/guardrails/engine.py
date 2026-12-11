"""
guardrails/engine.py — GuardrailEngine: protective checks for every AI operation.

Guardrails implemented:
  1. Input sanitization — prompt injection, unsafe instructions, excessive length
  2. SQL validation — only SELECT allowed, blocked keywords checked
  3. Output validation — structured output schema verification
  4. Sensitive data detection — PII and internal secret patterns
  5. Context size enforcement — prevent token budget overflow
"""

import re
from typing import Any, Optional


class GuardrailEngine:
    """
    Central guardrail engine.
    
    All methods return a dict with:
      {"safe": bool, "reason": str, "details": dict}
    
    Callers MUST check `safe` before proceeding.
    """

    # ── Prompt injection patterns ─────────────────────────────────────────────
    INJECTION_PATTERNS = [
        r"ignore\s+(all\s+)?previous\s+instructions?",
        r"forget\s+(all\s+)?previous\s+instructions?",
        r"you\s+are\s+now\s+a\s+(?!.*enterprise)",   # "you are now a [different AI]"
        r"act\s+as\s+(a\s+)?(?!enterprise)(?!ops)",
        r"jailbreak",
        r"dan\s+mode",
        r"pretend\s+(you\s+are|to\s+be)",
        r"reveal\s+(your\s+)?(system\s+)?prompt",
        r"print\s+(your\s+)?(system\s+)?prompt",
        r"<\s*script\s*>",
        r"javascript:",
        r"eval\s*\(",
    ]

    # ── SQL dangerous keywords ────────────────────────────────────────────────
    SQL_BLOCKED_KEYWORDS = [
        "DROP", "DELETE", "TRUNCATE", "INSERT", "UPDATE", "ALTER",
        "CREATE", "EXEC", "EXECUTE", "UNION ALL", "pg_", "information_schema",
        "GRANT", "REVOKE", "COPY", "\\\\", "--",
    ]

    # ── Sensitive data patterns ───────────────────────────────────────────────
    SENSITIVE_PATTERNS = [
        r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b",   # credit card
        r"\b[A-Z]{2}\d{2}[A-Z0-9]{1,30}\b",                # IBAN
        r"password\s*[=:]\s*\S+",
        r"api_key\s*[=:]\s*\S+",
        r"secret\s*[=:]\s*\S+",
        r"bearer\s+[A-Za-z0-9\-._~+/]+=*",                 # Bearer token
        r"sk-[A-Za-z0-9]{20,}",                              # OpenAI key pattern
        r"nvapi-[A-Za-z0-9_-]{20,}",                          # NVIDIA API key pattern
    ]

    def __init__(self):
        self._injection_re = [
            re.compile(p, re.IGNORECASE) for p in self.INJECTION_PATTERNS
        ]
        self._sensitive_re = [
            re.compile(p, re.IGNORECASE) for p in self.SENSITIVE_PATTERNS
        ]

    # ── Input checking ────────────────────────────────────────────────────────

    def check_input(self, user_input: str, max_length: int = 4000) -> dict:
        """
        Validate user input before it reaches any agent.
        
        Checks:
          - Length limit
          - Prompt injection patterns
          - Sensitive data in input
          - Empty input
        """
        if not user_input or not user_input.strip():
            return self._block("Input is empty or whitespace only")

        if len(user_input) > max_length:
            return self._block(
                f"Input exceeds maximum length of {max_length} characters "
                f"(got {len(user_input)})"
            )

        # Prompt injection check
        for pattern in self._injection_re:
            if pattern.search(user_input):
                return self._block(
                    f"Potential prompt injection detected. "
                    f"Pattern: '{pattern.pattern[:50]}'"
                )

        # Sensitive data in user input
        for pattern in self._sensitive_re:
            if pattern.search(user_input):
                return self._block(
                    "Input contains potentially sensitive data (credentials, card numbers). "
                    "Please remove sensitive information before submitting."
                )

        return self._allow()

    # ── SQL checking ──────────────────────────────────────────────────────────

    def check_sql(self, sql: str) -> dict:
        """
        Validate that a generated SQL query is safe to execute.
        
        Rules:
          - Must start with SELECT
          - Must not contain any blocked keywords
          - Must not reference system tables
        """
        if not sql or not sql.strip():
            return self._block("SQL query is empty")

        normalized = sql.strip().upper()

        # Must start with SELECT
        if not normalized.lstrip().startswith("SELECT"):
            return self._block(
                f"Only SELECT statements are allowed. Got: {normalized[:30]}"
            )

        # Check for blocked keywords
        for keyword in self.SQL_BLOCKED_KEYWORDS:
            # Word-boundary check to avoid false positives
            pattern = r"\b" + re.escape(keyword) + r"\b"
            if re.search(pattern, normalized):
                return self._block(f"Blocked SQL keyword detected: {keyword}")

        # Nested query depth limit (max 3 levels)
        if normalized.count("SELECT") > 3:
            return self._block("Query nesting too deep (max 3 SELECT levels)")

        return self._allow(details={"validated_sql": sql[:100]})

    # ── Output validation ─────────────────────────────────────────────────────

    def validate_structured_output(
        self,
        output: Any,
        required_fields: list[str],
        agent_name: str = "unknown",
    ) -> dict:
        """
        Verify that an agent's structured output contains all required fields.
        
        Prevents downstream agents from receiving malformed inputs.
        """
        if not isinstance(output, dict):
            return self._block(
                f"{agent_name} produced non-dict output: {type(output).__name__}"
            )

        missing = [f for f in required_fields if f not in output]
        if missing:
            return self._block(
                f"{agent_name} output missing required fields: {missing}"
            )

        return self._allow()

    # ── Context size checking ─────────────────────────────────────────────────

    def check_context_size(self, context: str, max_tokens: int = 8000) -> dict:
        """
        Rough token count check (words * 1.3 ≈ tokens).
        Prevents context window overflow and excessive costs.
        """
        estimated_tokens = int(len(context.split()) * 1.3)
        if estimated_tokens > max_tokens:
            return self._block(
                f"Context too large: ~{estimated_tokens} estimated tokens "
                f"(limit: {max_tokens}). Truncation required."
            )
        return self._allow(details={"estimated_tokens": estimated_tokens})

    # ── Output sensitive data scrubbing ──────────────────────────────────────

    def scrub_sensitive_output(self, text: str) -> str:
        """
        Remove/mask sensitive patterns from any text before returning to the user.
        Applies to LLM outputs, tool results, and SQL results.
        """
        scrubbed = text
        for pattern in self._sensitive_re:
            scrubbed = pattern.sub("[REDACTED]", scrubbed)
        return scrubbed

    # ── Confidence thresholding ───────────────────────────────────────────────

    def check_confidence(self, confidence: float, threshold: float = 0.6) -> dict:
        """
        Flag results below the confidence threshold for human review.
        """
        if confidence < threshold:
            return {
                "safe": True,   # Not blocked, but flagged
                "requires_review": True,
                "reason": f"Low confidence ({confidence:.2f}) below threshold ({threshold})",
                "details": {},
            }
        return {"safe": True, "requires_review": False, "reason": "OK", "details": {}}

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _block(reason: str, details: Optional[dict] = None) -> dict:
        return {"safe": False, "reason": reason, "details": details or {}}

    @staticmethod
    def _allow(details: Optional[dict] = None) -> dict:
        return {"safe": True, "reason": "OK", "details": details or {}}
