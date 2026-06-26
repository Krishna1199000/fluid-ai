"""Simple RAG retrieval using TF-IDF cosine similarity."""

from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DOCS_PATH = Path(__file__).resolve().parent.parent / "data" / "company_docs.md"
TOP_K = 2


class SimpleRAG:
    """Retrieve relevant company document sections."""

    def __init__(self) -> None:
        self._sections: list[tuple[str, str]] = []
        self._vectorizer: TfidfVectorizer | None = None
        self._matrix = None
        self._load()

    def _load(self) -> None:
        text = DOCS_PATH.read_text(encoding="utf-8")
        current_title = "General"
        current_lines: list[str] = []

        for line in text.splitlines():
            if line.startswith("## "):
                if current_lines:
                    self._sections.append((current_title, "\n".join(current_lines).strip()))
                current_title = line[3:].strip()
                current_lines = []
            else:
                current_lines.append(line)

        if current_lines:
            self._sections.append((current_title, "\n".join(current_lines).strip()))

        corpus = [f"{title}\n{body}" for title, body in self._sections]
        self._vectorizer = TfidfVectorizer(stop_words="english")
        self._matrix = self._vectorizer.fit_transform(corpus)

    def retrieve(self, query: str, top_k: int = TOP_K) -> list[dict[str, str]]:
        """Return top-k relevant document sections."""
        if not self._sections or self._vectorizer is None or self._matrix is None:
            return []

        query_vec = self._vectorizer.transform([query])
        scores = cosine_similarity(query_vec, self._matrix).flatten()
        ranked = scores.argsort()[::-1][:top_k]

        results = []
        for idx in ranked:
            if scores[idx] > 0:
                title, body = self._sections[idx]
                results.append({"title": title, "content": body, "score": float(scores[idx])})

        return results

    def format_context(self, query: str) -> str:
        """Format retrieved sections for prompt injection."""
        sections = self.retrieve(query)
        if not sections:
            return ""

        parts = ["Relevant company documentation:"]
        for section in sections:
            parts.append(f"\n### {section['title']}\n{section['content']}")
        return "\n".join(parts)


rag = SimpleRAG()
