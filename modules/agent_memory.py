# modules/agent_memory.py
from __future__ import annotations

from typing import Any

from firebase_admin import firestore

from .firestore_storage import init_firestore

MEMORY_MAX_ENTRIES = 50
MEMORY_MAX_ENTRY_CHARS = 500
MEMORY_INJECT_MAX_CHARS = 4000
INSTRUCTIONS_MAX_CHARS = 2000

_MEMORIES = "aiMemories"


def _user_doc(user_id: str):
    return init_firestore().collection("users").document(user_id)


def _memories_ref(user_id: str):
    return _user_doc(user_id).collection(_MEMORIES)


def _clean_text(text: Any, limit: int) -> str:
    cleaned = str(text or "").strip()
    return cleaned[:limit] if len(cleaned) > limit else cleaned


def _entry_to_dict(doc) -> dict[str, Any]:
    data = doc.to_dict() or {}
    created = data.get("createdAt")
    if hasattr(created, "isoformat"):
        created = created.isoformat()
    elif created is not None:
        created = str(created)
    return {
        "id": doc.id,
        "text": str(data.get("text") or ""),
        "source": str(data.get("source") or "user"),
        "createdAt": created,
    }


def load_memory_context(user_id: str) -> dict[str, Any]:
    try:
        snapshot = _user_doc(user_id).get()
        data = snapshot.to_dict() if snapshot.exists else {}
        data = data or {}
        instructions = _clean_text(data.get("aiInstructions"), INSTRUCTIONS_MAX_CHARS)
        memories: list[str] = []
        total = 0
        docs = list(
            _memories_ref(user_id)
            .order_by("createdAt", direction=firestore.Query.DESCENDING)
            .limit(MEMORY_MAX_ENTRIES)
            .stream()
        )
        for doc in docs:
            text = _clean_text((doc.to_dict() or {}).get("text"), MEMORY_MAX_ENTRY_CHARS)
            if not text or text in memories:
                continue
            if total + len(text) > MEMORY_INJECT_MAX_CHARS:
                break
            memories.append(text)
            total += len(text)
        out: dict[str, Any] = {}
        if instructions:
            out["ai_instructions"] = instructions
        if memories:
            out["ai_memory"] = memories
        return out
    except Exception:
        return {}


def get_all(user_id: str) -> dict[str, Any]:
    snapshot = _user_doc(user_id).get()
    data = snapshot.to_dict() if snapshot.exists else {}
    data = data or {}
    instructions = _clean_text(data.get("aiInstructions"), INSTRUCTIONS_MAX_CHARS)
    memories = [
        _entry_to_dict(doc)
        for doc in _memories_ref(user_id)
        .order_by("createdAt", direction=firestore.Query.DESCENDING)
        .limit(MEMORY_MAX_ENTRIES)
        .stream()
    ]
    return {"instructions": instructions, "memories": memories}


def save_instructions(user_id: str, text: Any) -> str:
    cleaned = _clean_text(text, INSTRUCTIONS_MAX_CHARS)
    _user_doc(user_id).set({"aiInstructions": cleaned}, merge=True)
    return cleaned


def save_memory(user_id: str, text: Any, source: str = "ai") -> dict[str, Any] | None:
    cleaned = _clean_text(text, MEMORY_MAX_ENTRY_CHARS)
    if not cleaned:
        return None
    ref = _memories_ref(user_id)
    existing = list(
        ref.order_by("createdAt", direction=firestore.Query.ASCENDING)
        .limit(MEMORY_MAX_ENTRIES)
        .stream()
    )
    if len(existing) >= MEMORY_MAX_ENTRIES:
        for old in existing[: len(existing) - MEMORY_MAX_ENTRIES + 1]:
            old.reference.delete()
    doc_ref = ref.document()
    doc_ref.set(
        {"text": cleaned, "source": source, "createdAt": firestore.SERVER_TIMESTAMP}
    )
    return {"id": doc_ref.id, "text": cleaned, "source": source, "createdAt": None}


def delete_memory(user_id: str, memory_id: str) -> bool:
    doc_ref = _memories_ref(user_id).document(memory_id)
    if not doc_ref.get().exists:
        return False
    doc_ref.delete()
    return True
