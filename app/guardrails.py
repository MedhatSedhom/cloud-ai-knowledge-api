"""Simple input guardrails: length limits and PII redaction before logging.

Responsible-AI practice: personal data should not end up in logs or prompts.
"""

import re

MAX_QUESTION_CHARS = 500

_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE_RE = re.compile(r"\+?\d[\d\s/-]{7,}\d")
_IBAN_RE = re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b")


def redact_pii(text: str) -> str:
    text = _EMAIL_RE.sub("[EMAIL]", text)
    text = _IBAN_RE.sub("[IBAN]", text)
    text = _PHONE_RE.sub("[PHONE]", text)
    return text
