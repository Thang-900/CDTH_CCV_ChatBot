from __future__ import annotations

from typing import Any
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models.game_models import Conversation, Message


def _new_id(prefix: str = "") -> str:
    raw = uuid4().hex
    return f"{prefix}_{raw}" if prefix else raw


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, round(float(value), 4)))


class ConversationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # --------------------------------------------------------
    # Conversation lookups & creation
    # --------------------------------------------------------

    def get_conversation(self, conversation_id: str) -> Conversation | None:
        return self.db.get(Conversation, conversation_id)

    def get_by_session_and_npc(
        self,
        session_id: str,
        npc_id: str,
        *,
        for_update: bool = False,
    ) -> Conversation | None:
        stmt = select(Conversation).where(
            Conversation.session_id == session_id,
            Conversation.npc_id == npc_id,
        )
        if for_update:
            stmt = stmt.with_for_update()
        return self.db.scalar(stmt)

    def list_by_session(self, session_id: str) -> list[Conversation]:
        stmt = select(Conversation).where(Conversation.session_id == session_id)
        return list(self.db.scalars(stmt).all())

    def get_or_create_conversation(
        self,
        *,
        session_id: str,
        npc_id: str,
        trust_score: float = 0.5,
        stress_score: float = 0.2,
        fear_score: float = 0.1,
        confidence_score: float = 0.5,
        defensiveness_score: float = 0.3,
    ) -> Conversation:
        conv = self.get_by_session_and_npc(session_id, npc_id)
        if conv is not None:
            return conv

        conv = Conversation(
            id=_new_id("conv"),
            session_id=session_id,
            npc_id=npc_id,
            trust_score=_clamp01(trust_score),
            stress_score=_clamp01(stress_score),
            fear_score=_clamp01(fear_score),
            confidence_score=_clamp01(confidence_score),
            defensiveness_score=_clamp01(defensiveness_score),
        )
        self.db.add(conv)
        self.db.flush()
        return conv

    def update_psych_scores(
        self,
        conversation: Conversation,
        *,
        trust_score: float,
        stress_score: float,
        fear_score: float,
        confidence_score: float,
        defensiveness_score: float,
    ) -> Conversation:
        """Cập nhật 5 trục tâm lý (đã kẹp biên 0.0–1.0 để khớp CheckConstraint)."""
        conversation.trust_score = _clamp01(trust_score)
        conversation.stress_score = _clamp01(stress_score)
        conversation.fear_score = _clamp01(fear_score)
        conversation.confidence_score = _clamp01(confidence_score)
        conversation.defensiveness_score = _clamp01(defensiveness_score)
        self.db.flush()
        return conversation

    # --------------------------------------------------------
    # Message queries & insertion
    # --------------------------------------------------------

    def list_messages(
        self,
        conversation_id: str,
        *,
        limit: int | None = None,
    ) -> list[Message]:
        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.turn_index.asc())
        )
        if limit is not None:
            # Lấy N tin nhắn gần nhất nhưng vẫn trả theo thứ tự tăng dần
            subq = (
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.turn_index.desc())
                .limit(limit)
                .subquery()
            )
            stmt = select(Message).from_statement(
                select(subq).order_by(subq.c.turn_index.asc())
            )
        return list(self.db.scalars(stmt).all())

    def count_messages(self, conversation_id: str) -> int:
        stmt = select(func.count(Message.id)).where(
            Message.conversation_id == conversation_id
        )
        return int(self.db.scalar(stmt) or 0)

    def get_next_turn_index(self, conversation_id: str) -> int:
        stmt = select(func.max(Message.turn_index)).where(
            Message.conversation_id == conversation_id
        )
        max_turn = self.db.scalar(stmt)
        return 0 if max_turn is None else int(max_turn) + 1

    def append_message(
        self,
        *,
        conversation_id: str,
        sender_type: str,
        content: str,
        turn_index: int | None = None,
        presented_clue_id: str | None = None,
        lie_detected: bool | None = None,
        lie_confidence: float | None = None,
        lie_spans: list[dict[str, Any]] | None = None,
        lie_explanation: str | None = None,
    ) -> Message:
        if turn_index is None:
            turn_index = self.get_next_turn_index(conversation_id)

        msg = Message(
            id=_new_id("msg"),
            conversation_id=conversation_id,
            turn_index=turn_index,
            sender_type=sender_type,
            content=content,
            presented_clue_id=presented_clue_id,
            lie_detected=lie_detected,
            lie_confidence=(
                _clamp01(lie_confidence) if lie_confidence is not None else None
            ),
            lie_spans=lie_spans,
            lie_explanation=lie_explanation,
        )
        self.db.add(msg)
        self.db.flush()
        return msg