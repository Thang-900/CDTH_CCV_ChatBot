from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.game_models import Clue, Evidence, UserClue, UserEvidence


def _new_id(prefix: str = "") -> str:
    raw = uuid4().hex
    return f"{prefix}_{raw}" if prefix else raw


class ClueRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # --------------------------------------------------------
    # Clues & UserClues
    # --------------------------------------------------------

    def get_clue(self, clue_id: str) -> Clue | None:
        return self.db.get(Clue, clue_id)

    def list_initial_clues_by_case(self, case_id: str) -> list[Clue]:
        stmt = (
            select(Clue)
            .where(Clue.case_id == case_id, Clue.is_initial.is_(True))
            .order_by(Clue.created_at.asc(), Clue.id.asc())
        )
        return list(self.db.scalars(stmt).all())

    def is_clue_unlocked(self, session_id: str, clue_id: str) -> bool:
        stmt = select(UserClue.id).where(
            UserClue.session_id == session_id,
            UserClue.clue_id == clue_id,
        )
        return self.db.scalar(stmt) is not None

    def list_unlocked_clues(
        self, session_id: str
    ) -> list[tuple[Clue, datetime]]:
        """Trả về list (Clue, unlocked_at) khớp trực tiếp với to_case_session_response."""
        stmt = (
            select(Clue, UserClue.unlocked_at)
            .join(UserClue, UserClue.clue_id == Clue.id)
            .where(UserClue.session_id == session_id)
            .order_by(UserClue.unlocked_at.asc(), Clue.id.asc())
        )
        return [(row[0], row[1]) for row in self.db.execute(stmt).all()]

    def unlock_clue(
        self, session_id: str, clue_id: str
    ) -> tuple[UserClue, bool]:
        """
        Mở khóa manh mối cho phiên chơi (idempotent).
        Trả về (UserClue, created_new: bool).
        """
        stmt = select(UserClue).where(
            UserClue.session_id == session_id,
            UserClue.clue_id == clue_id,
        )
        existing = self.db.scalar(stmt)
        if existing is not None:
            return existing, False

        record = UserClue(
            id=_new_id("uclue"),
            session_id=session_id,
            clue_id=clue_id,
        )
        self.db.add(record)
        self.db.flush()
        return record, True

    def unlock_initial_clues(
        self, session_id: str, case_id: str
    ) -> list[tuple[Clue, datetime]]:
        initial_clues = self.list_initial_clues_by_case(case_id)
        unlocked: list[tuple[Clue, datetime]] = []
        for clue in initial_clues:
            record, _ = self.unlock_clue(session_id, clue.id)
            unlocked.append((clue, record.unlocked_at))
        return unlocked

    # --------------------------------------------------------
    # Evidences & UserEvidences
    # --------------------------------------------------------

    def get_evidence(self, evidence_id: str) -> Evidence | None:
        return self.db.get(Evidence, evidence_id)

    def is_evidence_collected(self, session_id: str, evidence_id: str) -> bool:
        stmt = select(UserEvidence.id).where(
            UserEvidence.session_id == session_id,
            UserEvidence.evidence_id == evidence_id,
        )
        return self.db.scalar(stmt) is not None

    def list_collected_evidences(
        self, session_id: str
    ) -> list[tuple[Evidence, datetime]]:
        """Trả về list (Evidence, collected_at) khớp trực tiếp với to_case_session_response."""
        stmt = (
            select(Evidence, UserEvidence.collected_at)
            .join(UserEvidence, UserEvidence.evidence_id == Evidence.id)
            .where(UserEvidence.session_id == session_id)
            .order_by(UserEvidence.collected_at.asc(), Evidence.id.asc())
        )
        return [(row[0], row[1]) for row in self.db.execute(stmt).all()]

    def collect_evidence(
        self, session_id: str, evidence_id: str
    ) -> tuple[UserEvidence, bool]:
        """Thu thập bằng chứng vào kho của phiên chơi (idempotent)."""
        stmt = select(UserEvidence).where(
            UserEvidence.session_id == session_id,
            UserEvidence.evidence_id == evidence_id,
        )
        existing = self.db.scalar(stmt)
        if existing is not None:
            return existing, False

        record = UserEvidence(
            id=_new_id("uev"),
            session_id=session_id,
            evidence_id=evidence_id,
        )
        self.db.add(record)
        self.db.flush()
        return record, True