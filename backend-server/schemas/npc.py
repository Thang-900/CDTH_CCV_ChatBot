from typing import Optional
from .common import ApiModel, IdStr
from .emotion import NpcPsychState


class NpcSummary(ApiModel):
    """Thông tin công khai của NPC (tuyệt đối KHÔNG chứa system_prompt và is_culprit)."""
    id: IdStr
    name: str
    age: Optional[int] = None
    occupation: Optional[str] = None
    relation_to_victim: Optional[str] = None
    bio: Optional[str] = None


class NpcConversationSnapshot(ApiModel):
    """Trạng thái NPC kèm conversation_id trong phiên hiện tại."""
    conversation_id: IdStr
    npc: NpcSummary
    psych_state: NpcPsychState
    turn_count: int = 0