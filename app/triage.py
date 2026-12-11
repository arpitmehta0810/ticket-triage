import os
from datetime import datetime, timedelta, timezone

from .llm import triage_with_llm
from .rules import rule_based_triage
from .schemas import ROUTING, SLA_HOURS
from .security import detect_injection, mask_pii

MAX_CHARS = int(os.getenv("MAX_INPUT_CHARS", "2000"))
REVIEW_THRESHOLD = 0.6


def triage_ticket(text):
    text = (text or "").strip()
    if not text:
        raise ValueError("empty ticket")
    truncated = len(text) > MAX_CHARS
    text = text[:MAX_CHARS]
    injection = detect_injection(text)
    masked, pii = mask_pii(text)

    try:
        result, source = triage_with_llm(masked), "llm"
    except Exception:
        result, source = rule_based_triage(masked), "fallback"

    reasons = []
    if result.confidence < REVIEW_THRESHOLD:
        reasons.append("low confidence")
    if injection:
        reasons.append("possible prompt injection")
    if source == "fallback":
        reasons.append("AI unavailable, rule-based result")

    now = datetime.now(timezone.utc)
    return {
        "text": masked,
        "category": result.category,
        "priority": result.priority,
        "sentiment": result.sentiment,
        "team": ROUTING[result.category],
        "reply": result.reply,
        "confidence": round(result.confidence, 2),
        "source": source,
        "needs_review": bool(reasons),
        "review_reasons": ", ".join(reasons),
        "pii_masked": ", ".join(pii),
        "injection": injection,
        "truncated": truncated,
        "created_at": now.isoformat(timespec="seconds"),
        "due_at": (now + timedelta(hours=SLA_HOURS[result.priority])).isoformat(timespec="seconds"),
    }
