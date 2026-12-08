"""
Lightweight Runtime Session Memory Store for Generated Agents (Domain 09).
Provides working/session memory with TTL expiry and JSONL persistence.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional
import json
import time


class SessionMemoryStore:
    """Bounded session memory with TTL expiration and optional JSONL persistence."""

    def __init__(self, persist_path: Optional[Path] = None, ttl_seconds: int = 3600, max_entries: int = 200):
        self.persist_path = Path(persist_path) if persist_path else None
        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries
        self._entries: List[Dict[str, Any]] = []
        if self.persist_path and self.persist_path.exists():
            for line in self.persist_path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    try:
                        self._entries.append(json.loads(line))
                    except Exception:
                        pass

    def _prune(self) -> None:
        cutoff = time.time() - self.ttl_seconds
        self._entries = [e for e in self._entries if e.get("ts", 0) >= cutoff][-self.max_entries:]

    def save_turn(self, session_id: str, role: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        self._prune()
        rec = {
            "session_id": session_id,
            "role": role,
            "content": content,
            "metadata": metadata or {},
            "ts": time.time(),
        }
        self._entries.append(rec)
        if self.persist_path:
            self.persist_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.persist_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")
        return rec

    def recall(self, session_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        self._prune()
        return [e for e in self._entries if e.get("session_id") == session_id][-limit:]

    def clear(self, session_id: Optional[str] = None) -> None:
        if session_id is None:
            self._entries = []
        else:
            self._entries = [e for e in self._entries if e.get("session_id") != session_id]
