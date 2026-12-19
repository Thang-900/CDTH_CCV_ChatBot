from datetime import datetime
from typing import Optional
from pydantic import Field
from .common import ApiModel, IdStr, SenderType, SessionStatus
from .clue import ClueItem, EvidenceItem
from .emotion import AppraisalEvent, LieAnalysisResult, NpcPsychState, PsychDelta


class SkillCharges(ApiModel):
    """Số lượt kỹ năng còn lại trong bảng user_case_sessions."""
    psych_scan_left: int = Field(ge=0)
    truth_check_left: int = Field(ge=0)
    present_evidence_left: int = Field(ge=0)


class MessageItem(ApiModel):
    """Ánh xạ từ bảng messages để trả về lịch sử hội thoại."""
    id: IdStr
    turn_index: int
    sender_type: SenderType
    content: str
    presented_clue_id: Optional[IdStr] = None
    lie_analysis: Optional[LieAnalysisResult] = None
    appraisal_event: Optional[AppraisalEvent] = None
    created_at: datetime


class ChatTurnRequest(ApiModel):
    """Request gửi tin nhắn thẩm vấn (có thể kèm manh mối đối chất hoặc kỹ năng)."""
    session_id: IdStr
    npc_id: IdStr
    message: str = Field(min_length=1, max_length=1000)
    presented_clue_id: Optional[IdStr] = None
    use_psych_scan: bool = False
    use_truth_check: bool = False
    client_turn_id: Optional[str] = Field(default=None, max_length=64)


class PresentEvidenceRequest(ApiModel):
    """Request xuất trình vật chứng (trừ 1 lượt present_evidence_left)."""
    session_id: IdStr
    npc_id: IdStr
    evidence_id: IdStr
    message: Optional[str] = Field(default=None, max_length=1000)
    client_turn_id: Optional[str] = Field(default=None, max_length=64)


class TurnResult(ApiModel):
    """Kết quả thống nhất sau mỗi lượt tương tác trả về cho Unity."""
    session_id: IdStr
    conversation_id: IdStr
    npc_id: IdStr
    turn_index: int

    reply: str
    psych_state: NpcPsychState
    delta: PsychDelta
    appraisal_event: AppraisalEvent

    # Dữ liệu điều tra & phân tích (tùy chọn theo hành động/kỹ năng)
    lie_analysis: Optional[LieAnalysisResult] = None
    clue_effective: Optional[bool] = None
    evidence_effective: Optional[bool] = None
    unlocked_clues: list[ClueItem] = Field(default_factory=list)
    collected_evidences: list[EvidenceItem] = Field(default_factory=list)

    skill_charges: SkillCharges
    flags: list[str] = Field(default_factory=list)  # vd: "contradiction_found", "lie_detected", "emotional_break"
    session_status: SessionStatus
    api_version: str = "1.0"


class ChatTurnResponse(TurnResult):
    pass


class PresentEvidenceResponse(TurnResult):
    evidence_id: IdStr