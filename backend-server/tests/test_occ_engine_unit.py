from models.game_models import Conversation
from schemas.common import AppraisalEventType
from schemas.emotion import AppraisalEvent
from services.occ_engine import OCCEmotionEngine


def new_conversation():
    return Conversation(
        id="conversation-1",
        session_id="session-1",
        npc_id="npc-1",
        trust_score=0.5,
        stress_score=0.2,
        fear_score=0.1,
        confidence_score=0.5,
        defensiveness_score=0.3,
    )


def test_culprit_reacts_with_more_stress_to_threat_than_innocent():
    engine = OCCEmotionEngine()
    threat = AppraisalEvent(
        event_type=AppraisalEventType.THREAT,
        severity=0.8,
        directed_at_self=True,
        intentional=True,
    )

    innocent = new_conversation()
    culprit = new_conversation()
    engine.apply_turn(innocent, threat, is_culprit=False)
    engine.apply_turn(culprit, threat, is_culprit=True)

    assert culprit.stress_score > innocent.stress_score
    assert 0.0 <= culprit.stress_score <= 1.0
