"""
backend/mcp/audit.py
Structured audit logging for MCP operations.
Per ADR-0011:
  - JSONL-compatible structured records.
  - Automatic sensitive data redaction.
  - Standardized fields: timestamp, event_type, server, tool, status.
"""
from __future__ import annotations

import json
import re
import time
from datetime import datetime, timezone
from typing import Any

from backend.utils.logger import get_logger

logger = get_logger(__name__)

# Patterns that indicate sensitive data (ADR-0011)
_SENSITIVE_PATTERNS = re.compile(
    r"(password|secret|token|api_key|apikey|access_key|private_key|credential|auth)",
    re.IGNORECASE,
)


def redact_sensitive(data: Any) -> Any:
    """
    Recursively redact sensitive values in a data structure.
    Keys matching sensitive patterns have their values replaced
    with '[REDACTED]'.
    """
    if isinstance(data, dict):
        return {
            k: "[REDACTED]" if _SENSITIVE_PATTERNS.search(k) else redact_sensitive(v)
            for k, v in data.items()
        }
    if isinstance(data, list):
        return [redact_sensitive(item) for item in data]
    return data


def audit_event(
    event_type: str,
    server_name: str = "",
    tool_name: str = "",
    status: str = "SUCCESS",
    parameters: dict[str, Any] | None = None,
    error_message: str = "",
    duration_ms: float = 0.0,
    risk_level: str = "",
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Emit a structured audit record for an MCP operation.
    Returns the record dict (also logged).
    """
    record: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_type": event_type,
        "server_name": server_name,
        "tool_name": tool_name,
        "risk_level": risk_level,
        "status": status,
        "duration_ms": round(duration_ms, 2),
    }

    if parameters:
        record["parameters"] = redact_sensitive(parameters)
    if error_message:
        record["error_message"] = error_message
    if extra:
        record.update(redact_sensitive(extra))

    # Log as structured JSON line
    logger.info("[MCP-AUDIT] %s", json.dumps(record, default=str))
    return record
