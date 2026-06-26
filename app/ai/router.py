"""Intent routing and tool orchestration."""

from typing import Any

from openai import APITimeoutError

from app.ai.llm import LLMClient
from app.ai.memory import memory
from app.ai.rag import rag
from app.models.response import AskResponse
from app.tools import employee as employee_tool
from app.tools import report as report_tool
from app.tools import ticket as ticket_tool
from app.utils.logger import get_logger

logger = get_logger(__name__)

VALID_INTENTS = {
    "create_ticket",
    "get_employee",
    "generate_report",
    "general_chat",
    "ticket_status",
}

FALLBACK_KEYWORDS = {
    "create_ticket": ["ticket", "not working", "broken", "issue", "problem", "vpn"],
    "get_employee": ["department", "manager", "works in", "who manages"],
    "generate_report": ["report", "summary", "sales"],
}


class IntentRouter:
    """Route detected intents to business tools."""

    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    def process(
        self,
        question: str,
        session_id: str,
    ) -> AskResponse:
        """Execute full AI workflow and return structured response."""
        rag_context = rag.format_context(question)
        history = memory.get_history(session_id)
        last_ticket = ticket_tool.get_last_ticket()

        memory.add(session_id, "user", question)

        try:
            intent_data, token_usage = self.llm.detect_intent(
                question, rag_context, history, last_ticket
            )
        except APITimeoutError:
            raise
        except ValueError:
            raise
        except Exception as exc:
            logger.error("LLM call failed, using fallback: %s", exc)
            intent_data = self._fallback_intent(question, last_ticket)
            token_usage = None

        if intent_data.get("needs_clarification"):
            answer = intent_data.get("clarification_question") or intent_data.get(
                "answer", "Could you provide more details?"
            )
            response = AskResponse(
                answer=answer,
                intent=intent_data.get("intent", "general_chat"),
                tool_used="none",
                success=True,
                metadata={"needs_clarification": True},
            )
            memory.add(session_id, "assistant", answer, intent="clarification")
            return response

        intent = intent_data.get("intent", "general_chat")
        if intent not in VALID_INTENTS:
            logger.warning("Unknown intent: %s, falling back to general_chat", intent)
            intent = "general_chat"

        response = self._execute_tool(intent, intent_data, question, last_ticket)

        metadata = dict(response.metadata)
        if token_usage:
            metadata["token_usage"] = token_usage
        if rag_context:
            metadata["rag_sections"] = [
                s["title"] for s in rag.retrieve(question)
            ]

        response.metadata = metadata
        memory.add(
            session_id,
            "assistant",
            response.answer,
            intent=intent,
            tool_used=response.tool_used,
            **{k: v for k, v in metadata.items() if k in ("ticket_id",)},
        )
        return response

    def _execute_tool(
        self,
        intent: str,
        data: dict[str, Any],
        question: str,
        last_ticket: dict | None,
    ) -> AskResponse:
        """Dispatch to the appropriate business tool."""
        logger.info("Executing tool for intent=%s", intent)

        if intent == "create_ticket":
            return self._handle_create_ticket(data)
        if intent == "get_employee":
            return self._handle_get_employee(data)
        if intent == "generate_report":
            return self._handle_generate_report(data)
        if intent == "ticket_status":
            return self._handle_ticket_status(last_ticket)
        return self._handle_general_chat(data, question)

    def _handle_create_ticket(self, data: dict[str, Any]) -> AskResponse:
        issue = (data.get("issue") or "").strip()
        if not issue:
            return AskResponse(
                answer="What issue should I include in the ticket?",
                intent="create_ticket",
                tool_used="none",
                success=True,
                metadata={"needs_clarification": True},
            )

        ticket = ticket_tool.create_ticket(issue)
        answer = (
            f"Ticket created successfully. ID: {ticket['ticket_id']}, "
            f"Status: {ticket['status']}, Created: {ticket['created_at']}"
        )
        return AskResponse(
            answer=answer,
            intent="create_ticket",
            tool_used="create_ticket",
            success=True,
            metadata={"ticket": ticket, "ticket_id": ticket["ticket_id"]},
        )

    def _handle_get_employee(self, data: dict[str, Any]) -> AskResponse:
        name = (data.get("employee_name") or "").strip()
        query_type = data.get("query_type", "general")

        if not name:
            return AskResponse(
                answer="Which employee would you like me to look up?",
                intent="get_employee",
                tool_used="none",
                success=True,
                metadata={"needs_clarification": True},
            )

        result = employee_tool.get_employee(name, query_type)

        if not result["found"]:
            return AskResponse(
                answer=f"I couldn't find an employee named '{name}' in our records.",
                intent="get_employee",
                tool_used="get_employee",
                success=False,
                metadata={"employee_name": name, "found": False},
            )

        emp = result["employee"]
        if query_type == "department":
            answer = f"{emp['name']} works in the {emp['department']} department."
        elif query_type == "manager":
            answer = f"{emp['name']}'s manager is {emp['manager']}."
        else:
            answer = (
                f"{emp['name']} — {emp['title']}, {emp['department']} department, "
                f"Manager: {emp['manager']}"
            )

        return AskResponse(
            answer=answer,
            intent="get_employee",
            tool_used="get_employee",
            success=True,
            metadata={"employee": emp},
        )

    def _handle_generate_report(self, data: dict[str, Any]) -> AskResponse:
        report_type = (data.get("report_type") or "").strip()
        if not report_type:
            return AskResponse(
                answer="Which report would you like? Options: weekly_sales, support_summary, ticket_summary.",
                intent="generate_report",
                tool_used="none",
                success=True,
                metadata={"needs_clarification": True},
            )

        result = report_tool.generate_report(report_type)
        if not result["success"]:
            return AskResponse(
                answer=result["error"],
                intent="generate_report",
                tool_used="generate_report",
                success=False,
                metadata=result,
            )

        report = result["report"]
        answer = f"Generated {report['report_type']} report as of {result['generated_at']}."
        return AskResponse(
            answer=answer,
            intent="generate_report",
            tool_used="generate_report",
            success=True,
            metadata={"report": report, "generated_at": result["generated_at"]},
        )

    def _handle_ticket_status(self, last_ticket: dict | None) -> AskResponse:
        if not last_ticket:
            return AskResponse(
                answer="No recent ticket found in this session. Please create a ticket first.",
                intent="ticket_status",
                tool_used="ticket_status",
                success=False,
                metadata={},
            )

        answer = (
            f"Your most recent ticket (ID: {last_ticket['ticket_id']}) "
            f"regarding \"{last_ticket['issue']}\" is currently {last_ticket['status']}."
        )
        return AskResponse(
            answer=answer,
            intent="ticket_status",
            tool_used="ticket_status",
            success=True,
            metadata={"ticket": last_ticket},
        )

    def _handle_general_chat(self, data: dict[str, Any], question: str) -> AskResponse:
        answer = data.get("answer") or (
            "I'm your Enterprise Operations Assistant. I can help with employee lookups, "
            "support tickets, company policies, and reports. How can I assist you?"
        )
        return AskResponse(
            answer=answer,
            intent="general_chat",
            tool_used="general_chat",
            success=True,
            metadata={},
        )

    def _fallback_intent(
        self, question: str, last_ticket: dict | None
    ) -> dict[str, Any]:
        """Keyword-based fallback when LLM is unavailable."""
        lowered = question.lower()

        if any(kw in lowered for kw in ["status", "its status", "ticket status"]):
            return {"intent": "ticket_status"}

        if any(kw in lowered for kw in FALLBACK_KEYWORDS["create_ticket"]):
            issue = question
            for prefix in ["create a ticket for", "create ticket for", "ticket for"]:
                if prefix in lowered:
                    issue = question[lowered.index(prefix) + len(prefix) :].strip()
                    break
            return {"intent": "create_ticket", "issue": issue}

        if any(kw in lowered for kw in FALLBACK_KEYWORDS["get_employee"]):
            for name in ["Alice", "Bob", "John", "Sarah", "Carol", "David"]:
                if name.lower() in lowered:
                    query_type = "general"
                    if "department" in lowered:
                        query_type = "department"
                    elif "manager" in lowered:
                        query_type = "manager"
                    return {
                        "intent": "get_employee",
                        "employee_name": name,
                        "query_type": query_type,
                    }

        if any(kw in lowered for kw in FALLBACK_KEYWORDS["generate_report"]):
            report_type = "ticket_summary"
            if "sales" in lowered:
                report_type = "weekly_sales"
            elif "support" in lowered:
                report_type = "support_summary"
            return {"intent": "generate_report", "report_type": report_type}

        if any(
            kw in lowered
            for kw in ["policy", "leave", "remote", "vpn", "holiday", "expense"]
        ):
            return {"intent": "general_chat", "answer": rag.format_context(question)}

        return {"intent": "general_chat", "answer": "I'm here to help with enterprise operations."}
