from typing import Optional
from pydantic import Field
from .common import ApiModel, AppraisalEventType, Delta, EmotionType, NormFloat, Score


class AppraisalEvent(ApiModel):
    """Kết quả đánh giá sự kiện của lượt đối thoại (từ AppraisalEvaluator)."""
    event_type: AppraisalEventType = AppraisalEventType.NEUTRAL
    severity: NormFloat = 0.0
    directed_at_self: bool = True
    intentional: bool = False


class EmotionDimension(ApiModel):
    """Từng trục cảm xúc (0–100) cho thanh trạng thái / radar tâm lý trong Unity."""
    name: EmotionType
    intensity: Score


class NpcPsychState(ApiModel):
    """
    Trạng thái tâm lý của NPC trong một Conversation.
    Quy đổi từ 5 cột Float (0.0–1.0) trong DB sang int (0–100) cho Unity.
    """
    trust: Score
    stress: Score
    fear: Score
    confidence: Score
    defensiveness: Score

    dominant_emotion: EmotionType
    dominant_intensity: Score
    is_cooperating: bool
    dimensions: list[EmotionDimension] = Field(default_factory=list)


class PsychDelta(ApiModel):
    """Biến thiên 5 trục tâm lý sau 1 lượt để Unity chạy hiệu ứng tăng/giảm."""
    trust: Delta = 0
    stress: Delta = 0
    fear: Delta = 0
    confidence: Delta = 0
    defensiveness: Delta = 0
    dominant_emotion_changed: bool = False


class LieAnalysisResult(ApiModel):
    """Ánh xạ trực tiếp từ các cột lie_* của bảng messages."""
    lie_detected: Optional[bool] = None
    lie_confidence: Optional[Score] = None  # Quy đổi 0.0–1.0 sang 0–100
    lie_spans: Optional[list[dict]] = None  # Danh sách đoạn text nghi vấn (start, end, text)
    lie_explanation: Optional[str] = None