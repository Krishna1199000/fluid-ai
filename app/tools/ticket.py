"""In-memory ticket store and creation logic."""

import uuid
from datetime import datetime, timezone
from typing import Any

from app.utils.logger import get_logger

logger = get_logger(__name__)

DEFAULT_PRIORITY = "Medium"
DEFAULT_STATUS = "Open"

_tickets: dict[str, dict[str, Any]] = {}
_last_ticket_id: str | None = None


def create_ticket(issue: str, priority: str = DEFAULT_PRIORITY) -> dict[str, Any]:
    """Create a mock support ticket and store it in memory."""
    ticket_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()

    ticket = {
        "ticket_id": ticket_id,
        "issue": issue,
        "status": DEFAULT_STATUS,
        "priority": priority,
        "created_at": created_at,
    }
    _tickets[ticket_id] = ticket

    global _last_ticket_id
    _last_ticket_id = ticket_id

    logger.info("Created ticket %s: %s", ticket_id, issue[:80])
    return ticket


def get_ticket(ticket_id: str) -> dict[str, Any] | None:
    """Retrieve a ticket by ID."""
    return _tickets.get(ticket_id)


def get_last_ticket() -> dict[str, Any] | None:
    """Return the most recently created ticket for conversation memory."""
    if _last_ticket_id:
        return _tickets.get(_last_ticket_id)
    return None


def list_tickets() -> list[dict[str, Any]]:
    """Return all tickets."""
    return list(_tickets.values())
