from datetime import datetime
from typing import Optional
from .common import ApiModel, IdStr


class ClueItem(ApiModel):
    """Ánh xạ từ bảng clues + user_clues."""
    id: IdStr
    title: str
    description: Optional[str] = None
    is_initial: bool = False
    unlocked_at: Optional[datetime] = None


class EvidenceItem(ApiModel):
    """Ánh xạ từ bảng evidences + user_evidences."""
    id: IdStr
    title: str
    description: Optional[str] = None
    evidence_type: Optional[str] = None
    image_url: Optional[str] = None
    collected_at: Optional[datetime] = None