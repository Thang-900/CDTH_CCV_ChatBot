from datetime import datetime
from typing import Literal, Optional
from pydantic import Field
from .common import ApiModel, CaseDifficulty, IdStr, SessionStatus
from .chat import MessageItem, SkillCharges
from .clue import ClueItem, EvidenceItem
from .npc import NpcConversationSnapshot


class StartCaseSessionRequest(ApiModel):
    user_id: Optional[IdStr] = None
    case_id: IdStr
    language: Literal["vi", "en"] = "vi"


class CaseInfo(ApiModel):
    id: IdStr
    title: str
    summary: Optional[str] = None
    difficulty: CaseDifficulty


class CaseSessionResponse(ApiModel):
    """Trả về khi khởi tạo hoặc lấy tổng quan phiên chơi vụ án."""
    session_id: IdStr
    user_id: IdStr
    case: CaseInfo
    status: SessionStatus
    is_solved: bool = False
    skill_charges: SkillCharges

    # Toàn bộ danh sách NPC trong vụ án kèm conversation & tâm lý hiện tại
    suspects: list[NpcConversationSnapshot] = Field(default_factory=list)

    # Manh mối đã mở khóa & bằng chứng đã thu thập
    unlocked_clues: list[ClueItem] = Field(default_factory=list)
    collected_evidences: list[EvidenceItem] = Field(default_factory=list)

    created_at: datetime
    updated_at: datetime
    api_version: str = "1.0"


class ConversationHistoryResponse(ApiModel):
    """Trả về khi người chơi chuyển tab sang một NPC cụ thể để load lịch sử chat."""
    session_id: IdStr
    snapshot: NpcConversationSnapshot
    messages: list[MessageItem] = Field(default_factory=list)


class AccuseNpcRequest(ApiModel):
    """Người chơi chốt hung thủ và kết thúc phiên chơi (cập nhật user_case_sessions)."""
    session_id: IdStr
    accused_npc_id: IdStr
    conclusion_note: Optional[str] = Field(default=None, max_length=2000)


class AccuseNpcResponse(ApiModel):
    session_id: IdStr
    accused_npc_id: IdStr
    is_solved: bool
    actual_culprit_id: IdStr  # Chỉ tiết lộ sau khi phiên chuyển sang 'completed'
    conclusion_note: Optional[str] = None
    status: SessionStatus