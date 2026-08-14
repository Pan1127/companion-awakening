from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol, Sequence

from .engine import CandidateThought, DesireEngine, DesireState
from .storage import JsonStore


class AwakeningAdapter(Protocol):
    """Connect these methods to your chat database, memory system and LLM."""

    def recent_messages(self, limit: int) -> Sequence[dict]: ...
    def relevant_memories(self, messages: Sequence[dict], limit: int) -> Sequence[dict]: ...
    def create_thoughts(
        self, messages: Sequence[dict], memories: Sequence[dict], drives: dict[str, float]
    ) -> Sequence[CandidateThought]: ...
    def user_returned_since(self, started_at: datetime) -> bool: ...
    def send_message(self, text: str, metadata: dict) -> bool: ...
    def append_to_shared_timeline(self, text: str, metadata: dict) -> None: ...


@dataclass
class AwakeningConfig:
    enabled: bool = True
    think_threshold: float = 0.35
    speak_threshold: float = 0.72
    recent_message_limit: int = 16
    memory_limit: int = 8
    minimum_wake_minutes: int = 5
    maximum_wake_minutes: int = 180


class AwakeningService:
    def __init__(
        self,
        adapter: AwakeningAdapter,
        state_dir: str | Path = "state",
        config: AwakeningConfig | None = None,
    ):
        self.adapter = adapter
        self.config = config or AwakeningConfig()
        root = Path(state_dir)
        self.state_store = JsonStore(root / "desire-state.json")
        self.private_store = JsonStore(root / "private-experience.json")
        self.sent_store = JsonStore(root / "proactive-history.json")
        self.engine = DesireEngine(
            DesireState.from_dict(self.state_store.load({}))
        )

    def _record_private(self, entry: dict) -> None:
        entries = self.private_store.load([])
        entries.append(entry)
        self.private_store.save(entries[-200:])

    def _finish(self, outcome: str, next_wake: int, **extra) -> dict:
        self.state_store.save(self.engine.state.to_dict())
        return {"outcome": outcome, "next_wake_minutes": next_wake, **extra}

    def tick(self) -> dict:
        cfg = self.config
        if not cfg.enabled:
            return {"outcome": "disabled", "next_wake_minutes": cfg.maximum_wake_minutes}

        started_at = datetime.now(timezone.utc)
        self.engine.advance(started_at)
        next_wake = self.engine.next_wake_minutes(
            cfg.minimum_wake_minutes, cfg.maximum_wake_minutes
        )
        strength = self.engine.thinking_strength()
        if strength < cfg.think_threshold:
            return self._finish("sleep", next_wake, strength=strength)

        messages = self.adapter.recent_messages(cfg.recent_message_limit)
        memories = self.adapter.relevant_memories(messages, cfg.memory_limit)
        candidates = list(
            self.adapter.create_thoughts(messages, memories, self.engine.state.values())
        )[:4]
        sent = self.sent_store.load([])
        thought, score = self.engine.choose(
            candidates, (item.get("text", "") for item in sent[-20:])
        )
        private_entry = {
            "at": started_at.isoformat(),
            "strength": strength,
            "score": score,
            "thought": asdict(thought) if thought else None,
            "spoken": False,
        }
        self._record_private(private_entry)

        if thought is None or score < cfg.speak_threshold:
            return self._finish("silent", next_wake, strength=strength, score=score)

        # The user may have returned while the model was thinking.
        if self.adapter.user_returned_since(started_at):
            return self._finish("user_returned", next_wake, score=score)

        metadata = {
            "proactive": True,
            "self_initiated": True,
            "intent": thought.intent,
            "score": round(score, 4),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        if not self.adapter.send_message(thought.text, metadata):
            return self._finish("send_failed", next_wake, score=score)

        # Store only messages that were really delivered. This unifies the timeline
        # and prevents failed attempts from poisoning repetition detection.
        self.adapter.append_to_shared_timeline(thought.text, metadata)
        sent.append({"text": thought.text, **metadata})
        self.sent_store.save(sent[-100:])
        self.engine.satisfy()
        private_entry["spoken"] = True
        self._record_private(private_entry)
        return self._finish("sent", next_wake, score=score, text=thought.text)

