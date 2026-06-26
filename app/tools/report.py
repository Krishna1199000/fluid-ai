"""Mock report generation."""

from datetime import datetime, timezone
from typing import Any

from app.tools import ticket as ticket_tool
from app.utils.logger import get_logger

logger = get_logger(__name__)

VALID_REPORT_TYPES = {"weekly_sales", "support_summary", "ticket_summary"}


def generate_report(report_type: str) -> dict[str, Any]:
    """Generate a formatted mock report."""
    normalized = report_type.lower().replace(" ", "_")

    if normalized not in VALID_REPORT_TYPES:
        return {
            "success": False,
            "error": f"Unknown report type: {report_type}. "
            f"Valid types: weekly_sales, support_summary, ticket_summary.",
        }

    generated_at = datetime.now(timezone.utc).isoformat()

    if normalized == "weekly_sales":
        report = {
            "report_type": "weekly_sales",
            "period": "2026-W25",
            "total_revenue": 125_400.00,
            "units_sold": 842,
            "top_product": "Enterprise Suite",
            "growth_pct": 4.2,
        }
    elif normalized == "support_summary":
        report = {
            "report_type": "support_summary",
            "period": "2026-W25",
            "tickets_opened": 47,
            "tickets_resolved": 41,
            "avg_resolution_hours": 6.3,
            "top_issue": "VPN connectivity",
        }
    else:
        tickets = ticket_tool.list_tickets()
        open_count = sum(1 for t in tickets if t["status"] == "Open")
        report = {
            "report_type": "ticket_summary",
            "total_tickets": len(tickets),
            "open_tickets": open_count,
            "closed_tickets": len(tickets) - open_count,
            "tickets": tickets,
        }

    logger.info("Generated report: %s", normalized)
    return {
        "success": True,
        "generated_at": generated_at,
        "report": report,
    }
