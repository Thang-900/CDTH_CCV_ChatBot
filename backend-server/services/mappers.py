from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Iterable, Optional

from schemas.chat import MessageItem, SkillCharges, TurnResult
from schemas.clue import ClueItem, EvidenceItem
from schemas.common import EmotionType, IdStr, SenderType, SessionStatus, to_score
from schemas.emotion import (
    AppraisalEvent,
    EmotionDimension,
    LieAnalysisResult,
    NpcPsychState,
    PsychDelta,
)
from schemas.npc import NpcConversationSnapshot, NpcSummary
from schemas.session import CaseInfo, CaseSessionResponse, ConversationHistoryResponse

if TYPE_CHECKING:
    from models.game_models import (
        Case,
        Clue,
        Conversation,
        Evidence,
        Message,
        Npc,
        UserCaseSession,
    )


def _build_dimensions(
    trust: int,
    stress: int,
    fear: int,
    confidence: int,
    defensiveness: int,
) -> list[EmotionDimension]:
    return [
        EmotionDimension(name=EmotionType.TRUSTING, intensity=trust),
        EmotionDimension(name=EmotionType.STRESSED, intensity=stress),
        EmotionDimension(name=EmotionType.FEARFUL, intensity=fear),
        EmotionDimension(name=EmotionType.CONFIDENT, intensity=confidence),
        EmotionDimension(name=EmotionType.DEFENSIVE, intensity=defensiveness),
    ]


def _resolve_dominant_emotion(
    trust: int,
    stress: int,
    fear: int,
    confidence: int,
    defensiveness: int,
) -> tuple[EmotionType, int]:
    """Suy ra cảm xúc chủ đạo và cường độ một cách xác định từ 5 trục tâm lý."""
    if stress >= 85 and trust < 30:
        return EmotionType.BREAKING, stress

    candidates: list[tuple[EmotionType, int]] = [
        (EmotionType.STRESSED, stress),
        (EmotionType.FEARFUL, fear),
        (EmotionType.DEFENSIVE, defensiveness),
        (EmotionType.TRUSTING, trust),
        (EmotionType.CONFIDENT, confidence),
    ]
    top_emotion, top_score = max(candidates, key=lambda item: item[1])
    if top_score < 35:
        return EmotionType.CALM, 100 - top_score
    return top_emotion, top_score


def _resolve_is_cooperating(trust: int, stress: int, defensiveness: int) -> bool:
    return trust >= 45 and defensiveness < 65 and stress < 85


def to_psych_state(conversation: Conversation | None) -> NpcPsychState:
    """Chuyển Conversation (ORM Float 0.0–1.0) sang NpcPsychState (0–100)."""
    if conversation is None:
        trust, stress, fear, confidence, defensiveness = 50, 20, 10, 50, 30
    else:
        trust = to_score(conversation.trust_score)
        stress = to_score(conversation.stress_score)
        fear = to_score(conversation.fear_score)
        confidence = to_score(conversation.confidence_score)
        defensiveness = to_score(conversation.defensiveness_score)

    dominant_emotion, dominant_intensity = _resolve_dominant_emotion(
        trust, stress, fear, confidence, defensiveness
    )

    return NpcPsychState(
        trust=trust,
        stress=stress,
        fear=fear,
        confidence=confidence,
        defensiveness=defensiveness,
        dominant_emotion=dominant_emotion,
        dominant_intensity=dominant_intensity,
        is_cooperating=_resolve_is_cooperating(trust, stress, defensiveness),
        dimensions=_build_dimensions(trust, stress, fear, confidence, defensiveness),
    )


def to_npc_summary(npc: Npc) -> NpcSummary:
    """Chỉ map thông tin công khai; tuyệt đối bỏ qua system_prompt và is_culprit."""
    return NpcSummary(
        id=str(npc.id),
        name=npc.name,
        age=npc.age,
        occupation=npc.occupation,
        relation_to_victim=npc.relation_to_victim,
        bio=npc.bio,
    )


def to_clue_item(clue: Clue, *, unlocked_at: Optional[datetime] = None) -> ClueItem:
    return ClueItem(
        id=str(clue.id),
        title=clue.title,
        description=clue.description,
        is_initial=bool(clue.is_initial),
        unlocked_at=unlocked_at,
    )


def to_evidence_item(
    evidence: Evidence, *, collected_at: Optional[datetime] = None
) -> EvidenceItem:
    return EvidenceItem(
        id=str(evidence.id),
        title=evidence.title,
        description=evidence.description,
        evidence_type=evidence.evidence_type,
        image_url=evidence.image_url,
        collected_at=collected_at,
    )


def to_lie_analysis(message: Message) -> Optional[LieAnalysisResult]:
    if (
        message.lie_detected is None
        and message.lie_confidence is None
        and message.lie_spans is None
        and message.lie_explanation is None
    ):
        return None

    spans: Optional[list[dict]] = None
    if isinstance(message.lie_spans, list):
        spans = [
            item if isinstance(item, dict) else {"text": str(item)}
            for item in message.lie_spans
        ]

    return LieAnalysisResult(
        lie_detected=message.lie_detected,
        lie_confidence=(
            to_score(message.lie_confidence)
            if message.lie_confidence is not None
            else None
        ),
        lie_spans=spans,
        lie_explanation=message.lie_explanation,
    )


def to_message_item(
    message: Message,
    *,
    appraisal_event: Optional[AppraisalEvent] = None,
) -> MessageItem:
    return MessageItem(
        id=str(message.id),
        turn_index=message.turn_index,
        sender_type=SenderType(message.sender_type),
        content=message.content,
        presented_clue_id=(
            str(message.presented_clue_id)
            if message.presented_clue_id is not None
            else None
        ),
        lie_analysis=to_lie_analysis(message),
        appraisal_event=appraisal_event,
        created_at=message.created_at,
    )


def to_npc_conversation_snapshot(
    npc: Npc,
    conversation: Conversation,
    turn_count: int = 0,
) -> NpcConversationSnapshot:
    return NpcConversationSnapshot(
        conversation_id=str(conversation.id),
        npc=to_npc_summary(npc),
        psych_state=to_psych_state(conversation),
        turn_count=turn_count,
    )


def to_conversation_history_response(
    session_id: IdStr,
    npc: Npc,
    conversation: Conversation,
    messages: Iterable[Message] = (),
) -> ConversationHistoryResponse:
    sorted_msgs = sorted(messages, key=lambda m: m.turn_index)
    return ConversationHistoryResponse(
        session_id=str(session_id),
        snapshot=to_npc_conversation_snapshot(
            npc=npc,
            conversation=conversation,
            turn_count=len(sorted_msgs),
        ),
        messages=[to_message_item(m) for m in sorted_msgs],
    )


def to_case_info(case: Case) -> CaseInfo:
    return CaseInfo(
        id=str(case.id),
        title=case.title,
        summary=case.summary,
        difficulty=case.difficulty,
    )


def to_skill_charges(session: UserCaseSession) -> SkillCharges:
    return SkillCharges(
        psych_scan_left=session.psych_scan_left,
        truth_check_left=session.truth_check_left,
        present_evidence_left=session.present_evidence_left,
    )


def to_case_session_response(
    session: UserCaseSession,
    case: Case,
    suspect_snapshots: Iterable[NpcConversationSnapshot] = (),
    unlocked_clues: Iterable[tuple[Clue, Optional[datetime]]] = (),
    collected_evidences: Iterable[tuple[Evidence, Optional[datetime]]] = (),
) -> CaseSessionResponse:
    return CaseSessionResponse(
        session_id=str(session.id),
        user_id=str(session.user_id),
        case=to_case_info(case),
        status=SessionStatus(session.status),
        is_solved=bool(session.is_solved),
        skill_charges=to_skill_charges(session),
        suspects=list(suspect_snapshots),
        unlocked_clues=[
            to_clue_item(clue, unlocked_at=unlocked_at)
            for clue, unlocked_at in unlocked_clues
        ],
        collected_evidences=[
            to_evidence_item(ev, collected_at=collected_at)
            for ev, collected_at in collected_evidences
        ],
        created_at=session.created_at,
        updated_at=session.updated_at,
    )


def to_turn_result(
    session: UserCaseSession,
    conversation: Conversation,
    npc_message: Message,
    delta: PsychDelta,
    appraisal_event: AppraisalEvent,
    *,
    clue_effective: Optional[bool] = None,
    evidence_effective: Optional[bool] = None,
    unlocked_clues: Iterable[tuple[Clue, Optional[datetime]]] = (),
    collected_evidences: Iterable[tuple[Evidence, Optional[datetime]]] = (),
    flags: Optional[list[str]] = None,
) -> TurnResult:
    return TurnResult(
        session_id=str(session.id),
        conversation_id=str(conversation.id),
        npc_id=str(conversation.npc_id),
        turn_index=npc_message.turn_index,
        reply=npc_message.content,
        psych_state=to_psych_state(conversation),
        delta=delta,
        appraisal_event=appraisal_event,
        lie_analysis=to_lie_analysis(npc_message),
        clue_effective=clue_effective,
        evidence_effective=evidence_effective,
        unlocked_clues=[
            to_clue_item(clue, unlocked_at=unlocked_at)
            for clue, unlocked_at in unlocked_clues
        ],
        collected_evidences=[
            to_evidence_item(ev, collected_at=collected_at)
            for ev, collected_at in collected_evidences
        ],
        skill_charges=to_skill_charges(session),
        flags=flags or [],
        session_status=SessionStatus(session.status),
    )