from enum import Enum
from typing import Annotated, Generic, Optional, TypeVar
from pydantic import BaseModel, ConfigDict, Field

IdStr = Annotated[str, Field(min_length=1, max_length=64)]
Score = Annotated[int, Field(ge=0, le=100, description="Chỉ số chuẩn hóa 0–100 cho Unity")]
Delta = Annotated[int, Field(ge=-100, le=100, description="Biến thiên chỉ số 0–100 trong một lượt")]
NormFloat = Annotated[float, Field(ge=0.0, le=1.0, description="Giá trị thực 0.0–1.0 trong DB/OCC")]


def to_score(val: float | int) -> int:
    """Quy đổi giá trị 0.0–1.0 từ PostgreSQL sang int 0–100 cho Unity."""
    if isinstance(val, int) and val > 1:
        return max(0, min(100, val))
    return max(0, min(100, round(float(val) * 100)))


class ApiModel(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        use_enum_values=True,
        extra="forbid",
    )


class CaseDifficulty(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class SessionStatus(str, Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class SenderType(str, Enum):
    PLAYER = "player"
    NPC = "npc"
    SYSTEM = "system"


class EmotionType(str, Enum):
    CALM = "calm"
    TRUSTING = "trusting"
    NERVOUS = "nervous"
    STRESSED = "stressed"
    FEARFUL = "fearful"
    DEFENSIVE = "defensive"
    CONFIDENT = "confident"
    ANGRY = "angry"
    GUILTY = "guilty"
    BREAKING = "breaking"
    UNKNOWN = "unknown"  # Fallback cho Unity C#


class AppraisalEventType(str, Enum):
    NEUTRAL = "neutral"
    GREETING = "greeting"
    EMPATHY = "empathy"
    REASSURANCE = "reassurance"
    AGREEMENT = "agreement"
    QUESTION = "question"
    ACCUSATION = "accusation"
    INSULT = "insult"
    THREAT = "threat"
    CONTRADICTION = "contradiction"
    CLUE_CONFRONT = "clue_confront"
    EVIDENCE_CONFRONT = "evidence_confront"
    UNKNOWN = "unknown"


class ErrorCode(str, Enum):
    SESSION_NOT_FOUND = "session_not_found"
    SESSION_NOT_ACTIVE = "session_not_active"
    CASE_NOT_FOUND = "case_not_found"
    NPC_NOT_FOUND = "npc_not_found"
    CONVERSATION_NOT_FOUND = "conversation_not_found"
    CLUE_NOT_FOUND = "clue_not_found"
    CLUE_NOT_UNLOCKED = "clue_not_unlocked"
    EVIDENCE_NOT_FOUND = "evidence_not_found"
    EVIDENCE_NOT_COLLECTED = "evidence_not_collected"
    NO_SKILL_CHARGES_LEFT = "no_skill_charges_left"
    VALIDATION_ERROR = "validation_error"
    RATE_LIMITED = "rate_limited"
    LLM_UNAVAILABLE = "llm_unavailable"
    INTERNAL_ERROR = "internal_error"


class ErrorBody(ApiModel):
    code: ErrorCode
    message: str
    details: Optional[dict] = None


class ErrorResponse(ApiModel):
    ok: bool = False
    error: ErrorBody


T = TypeVar("T")


class ApiResponse(ApiModel, Generic[T]):
    ok: bool = True
    data: T