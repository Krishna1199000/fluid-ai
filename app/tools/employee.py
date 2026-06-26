"""Employee lookup from local JSON data."""

import json
from pathlib import Path
from typing import Any

from app.utils.logger import get_logger

logger = get_logger(__name__)

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "employees.json"


def _load_employees() -> list[dict[str, Any]]:
    with open(DATA_PATH, encoding="utf-8") as f:
        return json.load(f)


def _find_employee(name: str) -> dict[str, Any] | None:
    normalized = name.strip().lower()
    for employee in _load_employees():
        if employee["name"].lower() == normalized:
            return employee
    return None


def get_employee(name: str, query_type: str = "general") -> dict[str, Any]:
    """
    Look up employee information.

    query_type: general | department | manager
    """
    employee = _find_employee(name)
    if not employee:
        logger.warning("Employee not found: %s", name)
        return {"found": False, "name": name}

    result: dict[str, Any] = {"found": True, "employee": employee}

    if query_type == "department":
        result["answer_field"] = employee["department"]
    elif query_type == "manager":
        result["answer_field"] = employee["manager"]
    else:
        result["answer_field"] = employee

    logger.info("Employee lookup: %s (type=%s)", name, query_type)
    return result
