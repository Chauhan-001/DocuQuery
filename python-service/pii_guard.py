import os
import re
import hashlib
from dataclasses import dataclass
from typing import Optional


@dataclass
class PIIFinding:
    pii_type: str
    value_hash: str  # SHA-256 truncated, never raw PII
    replacement: str


class PIIGuard:
    """Regex-based PII detection and redaction.

    Designed for free-tier deployment: no ML models, no external API calls.
    Redacts high-confidence PII patterns from document text before chunking
    and embedding, and from generated answers before returning to the user.
    """

    # Regex patterns: name -> compiled regex. Order matters; longer/more
    # specific patterns should be checked first to avoid partial matches.
    _PATTERNS = {
        "email": re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}"),
        "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
        "credit_card": re.compile(r"\b(?:\d[ -]*){13,19}\b"),
        "phone": re.compile(
            r"\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b"
        ),
        "api_key": re.compile(
            r"\b(?:sk|pk|ghp|gho|xoxb|xoxp|xoxz)-[A-Za-z0-9]{16,64}\b"
        ),
        "bearer_token": re.compile(
            r"\b[A-Za-z0-9\-_]{35,}\.[A-Za-z0-9\-_]{35,}\.[A-Za-z0-9\-_]{20,}\b"
        ),
    }

    # Default patterns enabled in production.
    DEFAULT_ENABLED = ["email", "ssn", "credit_card", "phone", "api_key"]

    def __init__(self, enabled: bool = True, patterns: Optional[list[str]] = None):
        self.enabled = enabled
        if patterns is None:
            self.patterns = list(self.DEFAULT_ENABLED)
        else:
            self.patterns = [p for p in patterns if p in self._PATTERNS]

    @classmethod
    def from_env(cls) -> "PIIGuard":
        enabled = os.getenv("PII_REDACTION_ENABLED", "true").lower() == "true"
        raw_patterns = os.getenv("PII_PATTERNS")
        patterns = [p.strip() for p in raw_patterns.split(",")] if raw_patterns else None
        return cls(enabled=enabled, patterns=patterns)

    def is_enabled(self) -> bool:
        return self.enabled and len(self.patterns) > 0

    def _hash_value(self, value: str) -> str:
        """Hash a PII value for audit trails — never store raw PII."""
        return hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]

    def _luhn_valid(self, digits: str) -> bool:
        """Validate a credit card number using the Luhn algorithm."""
        total = 0
        reverse_digits = digits[::-1]
        for i, ch in enumerate(reverse_digits):
            n = int(ch)
            if i % 2 == 1:
                n *= 2
                if n > 9:
                    n -= 9
            total += n
        return total % 10 == 0

    def redact(self, text: str) -> tuple[str, list[PIIFinding]]:
        """Redact PII from text. Returns (redacted_text, findings)."""
        if not self.is_enabled() or not text:
            return text, []

        findings: list[PIIFinding] = []
        redacted = text

        for pii_type in self.patterns:
            pattern = self._PATTERNS[pii_type]
            replacement = f"[REDACTED:{pii_type.upper()}]"

            def make_replacer(ptype: str, repl: str):
                def replacer(match):
                    raw = match.group(0)

                    # For credit cards, validate with Luhn before redacting.
                    if ptype == "credit_card":
                        digits = re.sub(r"\D", "", raw)
                        if len(digits) < 13 or not self._luhn_valid(digits):
                            return raw

                    findings.append(
                        PIIFinding(
                            pii_type=ptype,
                            value_hash=self._hash_value(raw),
                            replacement=repl,
                        )
                    )
                    return repl

                return replacer

            redacted = pattern.sub(make_replacer(pii_type, replacement), redacted)

        return redacted, findings

    def redact_and_hash(self, text: str) -> tuple[str, list[str]]:
        """Redact PII and return (redacted_text, list_of_pii_types_found)."""
        redacted, findings = self.redact(text)
        types_found = sorted({f.pii_type for f in findings})
        return redacted, types_found
