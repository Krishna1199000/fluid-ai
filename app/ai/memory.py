"""Conversation memory for multi-turn context."""

from collections import deque
from dataclasses import dataclass, field
from typing import Any

MAX_HISTORY_TURNS = 10


@dataclass
class ConversationTurn:
    """Single conversation exchange."""

    role: str
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)


class ConversationMemory:
    """In-memory session store for conversation history."""

    def __init__(self) -> None:
        self._sessions: dict[str, deque[ConversationTurn]] = {}

    def add(self, session_id: str, role: str, content: str, **metadata: Any) -> None:
        if session_id not in self._sessions:
            self._sessions[session_id] = deque(maxlen=MAX_HISTORY_TURNS * 2)

        self._sessions[session_id].append(
            ConversationTurn(role=role, content=content, metadata=metadata)
        )

    def get_history(self, session_id: str) -> list[dict[str, str]]:
        """Return conversation history formatted for LLM context."""
        turns = self._sessions.get(session_id, deque())
        return [{"role": t.role, "content": t.content} for t in turns]

    def get_last_metadata(self, session_id: str, key: str) -> Any:
        """Retrieve metadata from the most recent turn containing a key."""
        turns = self._sessions.get(session_id, deque())
        for turn in reversed(turns):
            if key in turn.metadata:
                return turn.metadata[key]
        return None

    def clear(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)


memory = ConversationMemory()
