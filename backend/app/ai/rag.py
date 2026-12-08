import json
from functools import lru_cache
from pathlib import Path
from typing import Any

KNOWLEDGE_PATH = Path(__file__).parent / "knowledge" / "services.json"


@lru_cache
def load_services_knowledge() -> list[dict[str, Any]]:
    with KNOWLEDGE_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def retrieve_service_context(query: str, service_type: str | None = None, top_k: int = 2) -> list[dict[str, Any]]:
    """Lightweight keyword + service_type RAG retrieval over company services."""
    services = load_services_knowledge()
    q_lower = query.lower()

    scored: list[tuple[int, dict[str, Any]]] = []
    for svc in services:
        score = 0
        if service_type and svc["service_type"] == service_type:
            score += 10
        for kw in svc.get("keywords", []):
            if kw in q_lower:
                score += 2
        if score > 0:
            scored.append((score, svc))

    if not scored:
        return services[:top_k]

    scored.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in scored[:top_k]]


def format_rag_context(services: list[dict[str, Any]]) -> str:
    """Format retrieved service entries into a concise prompt context block."""
    blocks = []
    for svc in services:
        questions = "\n".join(f"  - {q}" for q in svc["discovery_questions"])
        blocks.append(
            f"Service: {svc['title']} ({svc['service_type']})\n"
            f"Typical Budget: {svc['typical_budget_inr']} | Timeline: {svc['typical_timeline_weeks']}\n"
            f"Recommended Stack: {', '.join(svc['tech_stack'])}\n"
            f"Discovery Questions:\n{questions}"
        )
    return "\n\n".join(blocks)
