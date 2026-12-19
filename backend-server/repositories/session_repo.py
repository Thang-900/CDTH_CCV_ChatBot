from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.game_models import Case, Npc, User, UserCaseSession


def _new_id(prefix: str = "") -> str:
    raw = uuid4().hex
    return f"{prefix}_{raw}" if prefix else raw


class SessionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # --------------------------------------------------------
    # User & Case & Npc lookups
    # --------------------------------------------------------

    def get_user(self, user_id: str) -> User | None:
        return self.db.get(User, user_id)

    def get_case(self, case_id: str) -> Case | None:
        return self.db.get(Case, case_id)

    def list_npcs_by_case(self, case_id: str) -> list[Npc]:
        stmt = (
            select(Npc)
            .where(Npc.case_id == case_id)
            .order_by(Npc.created_at.asc(), Npc.id.asc())
        )
        return list(self.db.scalars(stmt).all())

    def get_npc(self, npc_id: str) -> Npc | None:
        return self.db.get(Npc, npc_id)

    def get_culprit_by_case(self, case_id: str) -> Npc | None:
        stmt = select(Npc).where(
            Npc.case_id == case_id,
            Npc.is_culprit.is_(True),
        )
        return self.db.scalar(stmt)

    # --------------------------------------------------------
    # UserCaseSession CRUD & State updates
    # --------------------------------------------------------

    def get_session(self, session_id: str) -> UserCaseSession | None:
        return self.db.get(UserCaseSession, session_id)

    def get_session_for_update(self, session_id: str) -> UserCaseSession | None:
        """Khóa hàng phiên chơi khi trừ lượt kỹ năng hoặc kết thúc vụ án."""
        stmt = (
            select(UserCaseSession)
            .where(UserCaseSession.id == session_id)
            .with_for_update()
        )
        return self.db.scalar(stmt)

    def create_session(
        self,
        *,
        user_id: str,
        case_id: str,
        psych_scan_left: int = 3,
        truth_check_left: int = 3,
        present_evidence_left: int = 5,
    ) -> UserCaseSession:
        session = UserCaseSession(
            id=_new_id("sess"),
            user_id=user_id,
            case_id=case_id,
            status="active",
            psych_scan_left=psych_scan_left,
            truth_check_left=truth_check_left,
            present_evidence_left=present_evidence_left,
            is_solved=False,
        )
        self.db.add(session)
        self.db.flush()
        return session

    def consume_skill_charge(
        self,
        session: UserCaseSession,
        skill_field: str,
    ) -> bool:
        """
        Trừ 1 lượt kỹ năng ('psych_scan_left', 'truth_check_left', 'present_evidence_left').
        Trả về False nếu đã hết lượt.
        """
        current = getattr(session, skill_field, 0)
        if current <= 0:
            return False
        setattr(session, skill_field, current - 1)
        self.db.flush()
        return True

    def complete_session_with_accusation(
        self,
        session: UserCaseSession,
        *,
        accused_npc_id: str,
        is_solved: bool,
        conclusion_note: str | None = None,
    ) -> UserCaseSession:
        session.accused_npc_id = accused_npc_id
        session.is_solved = is_solved
        session.conclusion_note = conclusion_note
        session.status = "completed"
        session.ended_at = datetime.now(timezone.utc)
        self.db.flush()
        return session

    def abandon_session(self, session: UserCaseSession) -> UserCaseSession:
        session.status = "abandoned"
        session.ended_at = datetime.now(timezone.utc)
        self.db.flush()
        return session