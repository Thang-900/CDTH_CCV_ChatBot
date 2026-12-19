
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
    JSON,
    Index,
    func,
)
from sqlalchemy.orm import relationship

from database.base import Base


user_roles = Table(
    "user_roles",
    Base.metadata,
    Column("user_id", String(64), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", Integer, ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
)

role_permissions = Table(
    "role_permissions",
    Base.metadata,
    Column("role_id", Integer, ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    Column(
        "permission_id",
        Integer,
        ForeignKey("permissions.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


# ============================================================
# 1. USERS - QUẢN LÝ NGƯỜI DÙNG
# ============================================================

class User(Base):
    __tablename__ = "users"

    id = Column(String(64), primary_key=True)
    display_name = Column(String(255), nullable=True)
    username = Column(String(100), unique=True, nullable=True, index=True)
    email = Column(String(255), unique=True, nullable=True, index=True)
    password_hash = Column(Text, nullable=True)
    avatar_url = Column(Text, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    sessions = relationship(
        "UserCaseSession",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    roles = relationship("Role", secondary=user_roles, back_populates="users")


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(64), nullable=False, unique=True, index=True)
    description = Column(String(255), nullable=False)

    users = relationship("User", secondary=user_roles, back_populates="roles")
    permissions = relationship(
        "Permission", secondary=role_permissions, back_populates="roles"
    )


class Permission(Base):
    __tablename__ = "permissions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(100), nullable=False, unique=True, index=True)
    description = Column(String(255), nullable=False)

    roles = relationship(
        "Role", secondary=role_permissions, back_populates="permissions"
    )


# ============================================================
# 2. CASES - QUẢN LÝ VỤ ÁN
# ============================================================

class Case(Base):
    __tablename__ = "cases"

    id = Column(String(64), primary_key=True)
    title = Column(String(255), nullable=False)
    summary = Column(Text, nullable=True)

    difficulty = Column(
        String(32),
        default="medium",
        server_default="medium",
        nullable=False
    )

    status = Column(
        String(32),
        default="published",
        server_default="published",
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "difficulty IN ('easy', 'medium', 'hard')",
            name="ck_cases_difficulty"
        ),
        CheckConstraint(
            "status IN ('draft', 'published', 'archived')",
            name="ck_cases_status"
        ),
    )

    npcs = relationship(
        "Npc",
        back_populates="case",
        cascade="all, delete-orphan"
    )

    clues = relationship(
        "Clue",
        back_populates="case",
        cascade="all, delete-orphan"
    )

    evidences = relationship(
        "Evidence",
        back_populates="case",
        cascade="all, delete-orphan"
    )

    sessions = relationship(
        "UserCaseSession",
        back_populates="case"
    )


# ============================================================
# 3. NPCS - QUẢN LÝ NGHI PHẠM / NPC
# ============================================================

class Npc(Base):
    __tablename__ = "npcs"

    id = Column(String(64), primary_key=True)

    case_id = Column(
        String(64),
        ForeignKey("cases.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    name = Column(String(255), nullable=False)
    age = Column(Integer, nullable=True)
    occupation = Column(String(150), nullable=True)
    relation_to_victim = Column(String(150), nullable=True)

    bio = Column(Text, nullable=True)

    # Prompt nội bộ dành cho AI.
    # Không trả trực tiếp trường này về Unity.
    system_prompt = Column(Text, nullable=True)

    is_culprit = Column(
        Boolean,
        default=False,
        server_default="false",
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "age IS NULL OR age >= 0",
            name="ck_npcs_age_non_negative"
        ),

        # Mỗi vụ án chỉ có tối đa một hung thủ.
        Index(
            "uq_one_culprit_per_case",
            "case_id",
            unique=True,
            postgresql_where=(is_culprit.is_(True))
        ),
    )

    case = relationship("Case", back_populates="npcs")

    conversations = relationship(
        "Conversation",
        back_populates="npc"
    )


# ============================================================
# 4. CLUES - QUẢN LÝ MANH MỐI
# ============================================================

class Clue(Base):
    __tablename__ = "clues"

    id = Column(String(64), primary_key=True)

    case_id = Column(
        String(64),
        ForeignKey("cases.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)

    # Manh mối người chơi được cung cấp từ đầu.
    is_initial = Column(
        Boolean,
        default=False,
        server_default="false",
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    case = relationship("Case", back_populates="clues")

    user_clues = relationship(
        "UserClue",
        back_populates="clue",
        cascade="all, delete-orphan"
    )


# ============================================================
# 5. EVIDENCES - QUẢN LÝ BẰNG CHỨNG
# ============================================================

class Evidence(Base):
    __tablename__ = "evidences"

    id = Column(String(64), primary_key=True)

    case_id = Column(
        String(64),
        ForeignKey("cases.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)

    evidence_type = Column(String(64), nullable=True)
    image_url = Column(Text, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    case = relationship("Case", back_populates="evidences")

    user_evidences = relationship(
        "UserEvidence",
        back_populates="evidence",
        cascade="all, delete-orphan"
    )


# ============================================================
# 6. USER_CASE_SESSIONS - TIẾN TRÌNH NGƯỜI CHƠI
# ============================================================

class UserCaseSession(Base):
    __tablename__ = "user_case_sessions"

    id = Column(String(64), primary_key=True)

    user_id = Column(
        String(64),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    case_id = Column(
        String(64),
        ForeignKey("cases.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    status = Column(
        String(32),
        default="active",
        server_default="active",
        nullable=False
    )

    psych_scan_left = Column(
        Integer,
        default=0,
        server_default="0",
        nullable=False
    )

    truth_check_left = Column(
        Integer,
        default=0,
        server_default="0",
        nullable=False
    )

    present_evidence_left = Column(
        Integer,
        default=0,
        server_default="0",
        nullable=False
    )

    accused_npc_id = Column(
        String(64),
        ForeignKey("npcs.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    conclusion_note = Column(Text, nullable=True)

    is_solved = Column(
        Boolean,
        default=False,
        server_default="false",
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    ended_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'completed', 'abandoned')",
            name="ck_user_case_sessions_status"
        ),
        CheckConstraint(
            "psych_scan_left >= 0",
            name="ck_sessions_psych_scan"
        ),
        CheckConstraint(
            "truth_check_left >= 0",
            name="ck_sessions_truth_check"
        ),
        CheckConstraint(
            "present_evidence_left >= 0",
            name="ck_sessions_present_evidence"
        ),
        UniqueConstraint(
            "id", "case_id",
            name="uq_session_id_case"
        ),
    )

    user = relationship("User", back_populates="sessions")
    case = relationship("Case", back_populates="sessions")

    accused_npc = relationship("Npc", foreign_keys=[accused_npc_id])

    unlocked_clues = relationship(
        "UserClue",
        back_populates="session",
        cascade="all, delete-orphan"
    )

    collected_evidences = relationship(
        "UserEvidence",
        back_populates="session",
        cascade="all, delete-orphan"
    )

    conversations = relationship(
        "Conversation",
        back_populates="session",
        cascade="all, delete-orphan"
    )


# ============================================================
# 7. USER_CLUES - MANH MỐI ĐÃ MỞ KHÓA
# ============================================================

class UserClue(Base):
    __tablename__ = "user_clues"

    id = Column(String(64), primary_key=True)

    session_id = Column(
        String(64),
        ForeignKey("user_case_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    clue_id = Column(
        String(64),
        ForeignKey("clues.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    unlocked_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "session_id",
            "clue_id",
            name="uq_user_clues_session_clue"
        ),
    )

    session = relationship(
        "UserCaseSession",
        back_populates="unlocked_clues"
    )

    clue = relationship(
        "Clue",
        back_populates="user_clues"
    )


# ============================================================
# 8. USER_EVIDENCES - BẰNG CHỨNG ĐÃ THU THẬP
# ============================================================

class UserEvidence(Base):
    __tablename__ = "user_evidences"

    id = Column(String(64), primary_key=True)

    session_id = Column(
        String(64),
        ForeignKey("user_case_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    evidence_id = Column(
        String(64),
        ForeignKey("evidences.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    collected_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "session_id",
            "evidence_id",
            name="uq_user_evidences_session_evidence"
        ),
    )

    session = relationship(
        "UserCaseSession",
        back_populates="collected_evidences"
    )

    evidence = relationship(
        "Evidence",
        back_populates="user_evidences"
    )


# ============================================================
# 9. CONVERSATIONS - CUỘC HỘI THOẠI VỚI NPC
# ============================================================

class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String(64), primary_key=True)

    session_id = Column(
        String(64),
        ForeignKey("user_case_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    npc_id = Column(
        String(64),
        ForeignKey("npcs.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    # Trạng thái tâm lý NPC theo từng phiên chơi.
    trust_score = Column(
        Float, default=0.5, server_default="0.5", nullable=False
    )

    stress_score = Column(
        Float, default=0.2, server_default="0.2", nullable=False
    )

    fear_score = Column(
        Float, default=0.1, server_default="0.1", nullable=False
    )

    confidence_score = Column(
        Float, default=0.5, server_default="0.5", nullable=False
    )

    defensiveness_score = Column(
        Float, default=0.3, server_default="0.3", nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "session_id",
            "npc_id",
            name="uq_conversations_session_npc"
        ),

        CheckConstraint(
            """
            trust_score BETWEEN 0 AND 1
            AND stress_score BETWEEN 0 AND 1
            AND fear_score BETWEEN 0 AND 1
            AND confidence_score BETWEEN 0 AND 1
            AND defensiveness_score BETWEEN 0 AND 1
            """,
            name="ck_conversation_emotions"
        ),

        # Hỗ trợ khóa ngoại ghép từ Message.
        UniqueConstraint(
            "id", "session_id",
            name="uq_conversation_id_session"
        ),
    )

    session = relationship(
        "UserCaseSession",
        back_populates="conversations"
    )

    npc = relationship(
        "Npc",
        back_populates="conversations"
    )

    messages = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.turn_index"
    )


# ============================================================
# 10. MESSAGES - LỊCH SỬ HỘI THOẠI
# ============================================================

class Message(Base):
    __tablename__ = "messages"

    id = Column(String(64), primary_key=True)

    conversation_id = Column(
        String(64),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    turn_index = Column(Integer, nullable=False)

    sender_type = Column(String(32), nullable=False)

    content = Column(Text, nullable=False)

    # Manh mối được sử dụng khi đối chất NPC.
    presented_clue_id = Column(
        String(64),
        ForeignKey("clues.id", ondelete="SET NULL"),
        nullable=True
    )

    # Kết quả kiểm tra lời nói dối.
    lie_detected = Column(Boolean, nullable=True)

    lie_confidence = Column(Float, nullable=True)

    # Lưu danh sách các đoạn văn bản bị đánh dấu.
    lie_spans = Column(JSON, nullable=True)

    lie_explanation = Column(Text, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "conversation_id",
            "turn_index",
            name="uq_messages_conversation_turn"
        ),

        CheckConstraint(
            "sender_type IN ('player', 'npc', 'system')",
            name="ck_messages_sender_type"
        ),

        CheckConstraint(
            "turn_index >= 0",
            name="ck_messages_turn_index"
        ),

        CheckConstraint(
            "lie_confidence IS NULL OR "
            "lie_confidence BETWEEN 0 AND 1",
            name="ck_messages_lie_confidence"
        ),
    )

    conversation = relationship(
        "Conversation",
        back_populates="messages"
    )

    presented_clue = relationship("Clue")
