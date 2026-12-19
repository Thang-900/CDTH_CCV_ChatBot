from __future__ import annotations

import math
from dataclasses import dataclass

from models.game_models import Conversation
from schemas.common import AppraisalEventType, to_score
from schemas.emotion import AppraisalEvent, PsychDelta
from services.mappers import to_psych_state


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, round(float(value), 4)))


@dataclass(frozen=True)
class PersonalityProfile:
    """Tham số tính cách điều khiển biên độ bật cảm xúc và tốc độ nguội."""
    name: str
    reactivity: float = 1.0       # Hệ số khuếch đại delta (0.6 = lì lợm, 1.5 = nhạy cảm)
    decay_rate: float = 0.12      # Hằng số suy giảm hàm mũ mỗi lượt (lambda)
    baseline_trust: float = 0.5
    baseline_stress: float = 0.2
    baseline_fear: float = 0.1
    baseline_confidence: float = 0.5
    baseline_defensiveness: float = 0.3


# Bộ preset tính cách có thể gán theo npc.id ở tầng service mà chưa cần sửa DB
PERSONALITY_PRESETS: dict[str, PersonalityProfile] = {
    "average": PersonalityProfile(name="average", reactivity=1.0, decay_rate=0.12),
    "neurotic": PersonalityProfile(
        name="neurotic",
        reactivity=1.4,
        decay_rate=0.06,  # Lo âu dai dẳng, nguội chậm
        baseline_stress=0.30,
        baseline_fear=0.20,
        baseline_confidence=0.40,
    ),
    "resilient": PersonalityProfile(
        name="resilient",
        reactivity=0.75,
        decay_rate=0.20,  # Bình tĩnh, hồi phục nhanh
        baseline_stress=0.15,
        baseline_confidence=0.65,
    ),
    "guarded": PersonalityProfile(
        name="guarded",
        reactivity=1.1,
        decay_rate=0.08,
        baseline_trust=0.35,
        baseline_defensiveness=0.45,
    ),
}


@dataclass(frozen=True)
class AxisDeltas:
    trust: float = 0.0
    stress: float = 0.0
    fear: float = 0.0
    confidence: float = 0.0
    defensiveness: float = 0.0


# Ma trận tác động gốc khi severity = 1.0, directed_at_self = True
_EVENT_DELTA_MATRIX: dict[AppraisalEventType, AxisDeltas] = {
    AppraisalEventType.NEUTRAL: AxisDeltas(
        trust=0.01, stress=-0.01, fear=0.0, confidence=0.01, defensiveness=-0.01
    ),
    AppraisalEventType.GREETING: AxisDeltas(
        trust=0.06, stress=-0.03, fear=-0.02, confidence=0.03, defensiveness=-0.05
    ),
    AppraisalEventType.EMPATHY: AxisDeltas(
        trust=0.16, stress=-0.12, fear=-0.08, confidence=0.04, defensiveness=-0.14
    ),
    AppraisalEventType.REASSURANCE: AxisDeltas(
        trust=0.14, stress=-0.15, fear=-0.14, confidence=0.06, defensiveness=-0.10
    ),
    AppraisalEventType.AGREEMENT: AxisDeltas(
        trust=0.10, stress=-0.06, fear=-0.04, confidence=0.08, defensiveness=-0.08
    ),
    AppraisalEventType.QUESTION: AxisDeltas(
        trust=-0.01, stress=0.06, fear=0.03, confidence=-0.02, defensiveness=0.05
    ),
    AppraisalEventType.ACCUSATION: AxisDeltas(
        trust=-0.20, stress=0.24, fear=0.16, confidence=-0.12, defensiveness=0.25
    ),
    AppraisalEventType.INSULT: AxisDeltas(
        trust=-0.28, stress=0.22, fear=0.04, confidence=-0.06, defensiveness=0.30
    ),
    AppraisalEventType.THREAT: AxisDeltas(
        trust=-0.26, stress=0.30, fear=0.28, confidence=-0.18, defensiveness=0.22
    ),
    AppraisalEventType.CONTRADICTION: AxisDeltas(
        trust=-0.12, stress=0.28, fear=0.22, confidence=-0.24, defensiveness=0.20
    ),
    AppraisalEventType.CLUE_CONFRONT: AxisDeltas(
        trust=-0.10, stress=0.26, fear=0.20, confidence=-0.20, defensiveness=0.18
    ),
    AppraisalEventType.EVIDENCE_CONFRONT: AxisDeltas(
        trust=-0.14, stress=0.36, fear=0.30, confidence=-0.30, defensiveness=0.24
    ),
    AppraisalEventType.UNKNOWN: AxisDeltas(),
}

_CONFRONTATIONAL_EVENTS = {
    AppraisalEventType.ACCUSATION,
    AppraisalEventType.THREAT,
    AppraisalEventType.CONTRADICTION,
    AppraisalEventType.CLUE_CONFRONT,
    AppraisalEventType.EVIDENCE_CONFRONT,
}


@dataclass
class EngineTurnOutput:
    trust_score: float
    stress_score: float
    fear_score: float
    confidence_score: float
    defensiveness_score: float
    delta: PsychDelta
    flags: list[str]


class OCCEmotionEngine:
    """
    Bộ máy cập nhật trạng thái tâm lý 5 trục cho NPC theo mô hình OCC:
    1. Compute base deltas từ AppraisalEvent
    2. Nhân reactivity + hệ số tâm lý tội phạm (nếu is_culprit)
    3. Áp dụng hiệu ứng chéo (cross-axis transitions)
    4. Suy giảm theo hàm mũ hướng về baseline
    """

    def compute_raw_deltas(
        self,
        event: AppraisalEvent,
        *,
        profile: PersonalityProfile,
        is_culprit: bool = False,
        clue_or_evidence_effective: bool | None = None,
    ) -> AxisDeltas:
        base = _EVENT_DELTA_MATRIX.get(event.event_type, AxisDeltas())

        # Hiệu chỉnh theo độ nghiêm trọng, đối tượng hướng tới và tính cố ý
        eff_severity = max(0.15, float(event.severity))
        target_mult = 1.0 if event.directed_at_self else 0.45
        intent_mult = 1.20 if event.intentional else 0.90

        # Nếu đưa vật chứng/manh mối nhưng không liên quan tới nghi phạm này -> giảm tác động, tăng tự tin của NPC
        evidence_mult = 1.0
        bonus_confidence = 0.0
        if clue_or_evidence_effective is False:
            evidence_mult = 0.35
            bonus_confidence = 0.08
        elif clue_or_evidence_effective is True:
            evidence_mult = 1.25

        scale = eff_severity * target_mult * intent_mult * evidence_mult

        # Hung thủ khi bị dồn ép/đối chất sẽ nhảy vọt stress & fear hơn người vô tội
        culprit_stress_mult = (
            1.25
            if (is_culprit and event.event_type in _CONFRONTATIONAL_EVENTS)
            else 1.0
        )

        def _scale_axis(raw: float, *, negative_axis: bool = False, extra: float = 1.0) -> float:
            val = raw * scale * extra
            # Reactivity khuếch đại mạnh khi tăng cảm xúc tiêu cực hoặc giảm trust
            if (negative_axis and val > 0) or (not negative_axis and val < 0):
                val *= profile.reactivity
            else:
                # Khi xoa dịu, độ nhạy vừa phải để không "tẩy trắng" cơn giận quá nhanh
                val *= (0.7 + 0.3 * profile.reactivity)
            return val

        return AxisDeltas(
            trust=_scale_axis(base.trust, negative_axis=False),
            stress=_scale_axis(base.stress, negative_axis=True, extra=culprit_stress_mult),
            fear=_scale_axis(base.fear, negative_axis=True, extra=culprit_stress_mult),
            confidence=_scale_axis(base.confidence, negative_axis=False) + bonus_confidence,
            defensiveness=_scale_axis(base.defensiveness, negative_axis=True),
        )

    def _apply_cross_transitions(
        self,
        *,
        trust: float,
        stress: float,
        fear: float,
        confidence: float,
        defensiveness: float,
    ) -> tuple[float, float, float, float, float]:
        """Hiệu ứng tương tác chéo giữa 5 trục cảm xúc sau khi cộng delta."""
        # 1. Căng thẳng hoặc sợ hãi cao -> làm xói mòn sự tự tin
        if stress > 0.70:
            confidence -= (stress - 0.70) * 0.35
        if fear > 0.65:
            confidence -= (fear - 0.65) * 0.30
            stress += (fear - 0.65) * 0.15

        # 2. Phòng thủ quá cao -> kéo tụt niềm tin
        if defensiveness > 0.70:
            trust -= (defensiveness - 0.70) * 0.25

        # 3. Tin tưởng cao và ít căng thẳng -> tự động hạ bớt hàng rào phòng thủ
        if trust > 0.70 and stress < 0.40:
            defensiveness -= (trust - 0.70) * 0.25

        return (
            _clamp01(trust),
            _clamp01(stress),
            _clamp01(fear),
            _clamp01(confidence),
            _clamp01(defensiveness),
        )

    def _apply_decay(
        self,
        *,
        trust: float,
        stress: float,
        fear: float,
        confidence: float,
        defensiveness: float,
        profile: PersonalityProfile,
    ) -> tuple[float, float, float, float, float]:
        """Suy giảm theo hàm mũ e^(-lambda) hướng về baseline của tính cách."""
        keep = math.exp(-max(0.0, profile.decay_rate))

        def _decay_toward(current: float, baseline: float, decay_factor: float) -> float:
            return _clamp01(baseline + (current - baseline) * decay_factor)

        # Trust thường bền hơn (suy giảm chậm một nửa so với stress/fear)
        trust_keep = math.exp(-max(0.0, profile.decay_rate * 0.5))

        return (
            _decay_toward(trust, profile.baseline_trust, trust_keep),
            _decay_toward(stress, profile.baseline_stress, keep),
            _decay_toward(fear, profile.baseline_fear, keep),
            _decay_toward(confidence, profile.baseline_confidence, keep),
            _decay_toward(defensiveness, profile.baseline_defensiveness, keep),
        )

    def apply_turn(
        self,
        conversation: Conversation,
        event: AppraisalEvent,
        *,
        profile: PersonalityProfile | None = None,
        is_culprit: bool = False,
        clue_or_evidence_effective: bool | None = None,
    ) -> EngineTurnOutput:
        active_profile = profile or PERSONALITY_PRESETS["average"]

        # Snapshot trạng thái trước lượt để tính PsychDelta (thang 0-100) cho Unity
        prev_state = to_psych_state(conversation)

        # Bước 1: Tính delta sau reactivity
        deltas = self.compute_raw_deltas(
            event,
            profile=active_profile,
            is_culprit=is_culprit,
            clue_or_evidence_effective=clue_or_evidence_effective,
        )

        trust = _clamp01(conversation.trust_score + deltas.trust)
        stress = _clamp01(conversation.stress_score + deltas.stress)
        fear = _clamp01(conversation.fear_score + deltas.fear)
        confidence = _clamp01(conversation.confidence_score + deltas.confidence)
        defensiveness = _clamp01(conversation.defensiveness_score + deltas.defensiveness)

        # Bước 2: Chuyển tiếp / hiệu ứng chéo giữa các trục
        trust, stress, fear, confidence, defensiveness = self._apply_cross_transitions(
            trust=trust,
            stress=stress,
            fear=fear,
            confidence=confidence,
            defensiveness=defensiveness,
        )

        # Bước 3: Suy giảm một nhịp trước khi dựng prompt (giống pipeline project tham khảo)
        trust, stress, fear, confidence, defensiveness = self._apply_decay(
            trust=trust,
            stress=stress,
            fear=fear,
            confidence=confidence,
            defensiveness=defensiveness,
            profile=active_profile,
        )

        # Cập nhật tạm trên object ORM để mappers suy ra dominant_emotion mới
        conversation.trust_score = trust
        conversation.stress_score = stress
        conversation.fear_score = fear
        conversation.confidence_score = confidence
        conversation.defensiveness_score = defensiveness
        next_state = to_psych_state(conversation)

        # Gắn cờ gameplay khi vượt ngưỡng tâm lý
        flags: list[str] = []
        if next_state.stress >= 85 and next_state.trust < 30:
            flags.append("emotional_break")
        elif next_state.defensiveness >= 75:
            flags.append("high_defensiveness")
        if next_state.is_cooperating and not prev_state.is_cooperating:
            flags.append("started_cooperating")
        elif not next_state.is_cooperating and prev_state.is_cooperating:
            flags.append("stopped_cooperating")

        psych_delta = PsychDelta(
            trust=to_score(trust) - prev_state.trust,
            stress=to_score(stress) - prev_state.stress,
            fear=to_score(fear) - prev_state.fear,
            confidence=to_score(confidence) - prev_state.confidence,
            defensiveness=to_score(defensiveness) - prev_state.defensiveness,
            dominant_emotion_changed=(
                next_state.dominant_emotion != prev_state.dominant_emotion
            ),
        )

        return EngineTurnOutput(
            trust_score=trust,
            stress_score=stress,
            fear_score=fear,
            confidence_score=confidence,
            defensiveness_score=defensiveness,
            delta=psych_delta,
            flags=flags,
        )