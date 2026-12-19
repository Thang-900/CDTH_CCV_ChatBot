from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from sqlalchemy.orm import Session

from ai import (
    AppraisalEvaluator,
    DialogueGenerator,
    LLMUnavailableError,
    LieDetector,
)
from repositories import ClueRepository, ConversationRepository, SessionRepository
from schemas.chat import (
    ChatTurnRequest,
    ChatTurnResponse,
    PresentEvidenceRequest,
    PresentEvidenceResponse,
)
from schemas.common import AppraisalEventType, ErrorCode, SessionStatus
from schemas.emotion import AppraisalEvent, LieAnalysisResult
from schemas.npc import NpcConversationSnapshot
from schemas.session import (
    AccuseNpcRequest,
    AccuseNpcResponse,
    CaseSessionResponse,
    ConversationHistoryResponse,
    StartCaseSessionRequest,
)
from services.mappers import (
    to_case_session_response,
    to_conversation_history_response,
    to_npc_conversation_snapshot,
    to_psych_state,
    to_turn_result,
)
from services.occ_engine import (
    OCCEmotionEngine,
    PERSONALITY_PRESETS,
    PersonalityProfile,
)


@dataclass
class ServiceError(Exception):
    """Lỗi nghiệp vụ chuẩn hóa để tầng router map sang HTTP status + ErrorResponse."""

    code: ErrorCode
    message: str
    http_status: int = 400
    details: dict | None = None


# Ánh xạ tùy chọn tính cách theo npc_id (có thể bổ sung từng nghi phạm của vụ án)
NPC_PERSONALITY_OVERRIDES: dict[str, PersonalityProfile] = {}


class InterrogationService:
    def __init__(
        self,
        db: Session,
        *,
        evaluator: AppraisalEvaluator | None = None,
        dialogue_generator: DialogueGenerator | None = None,
        lie_detector: LieDetector | None = None,
        occ_engine: OCCEmotionEngine | None = None,
    ) -> None:
        self.db = db
        self.session_repo = SessionRepository(db)
        self.conv_repo = ConversationRepository(db)
        self.clue_repo = ClueRepository(db)

        self.evaluator = evaluator or AppraisalEvaluator()
        self.dialogue_generator = dialogue_generator or DialogueGenerator()
        self.lie_detector = lie_detector or LieDetector()
        self.occ_engine = occ_engine or OCCEmotionEngine()

    # --------------------------------------------------------
    # Internal Helpers
    # --------------------------------------------------------

    @staticmethod
    def _get_npc_profile(npc_id: str) -> PersonalityProfile:
        return NPC_PERSONALITY_OVERRIDES.get(
            npc_id, PERSONALITY_PRESETS["average"]
        )

    @staticmethod
    def _skill_charges_by_difficulty(difficulty: str) -> tuple[int, int, int]:
        """(psych_scan_left, truth_check_left, present_evidence_left)"""
        if difficulty == "easy":
            return (5, 5, 8)
        if difficulty == "hard":
            return (2, 2, 4)
        return (3, 3, 5)  # medium

    def _require_active_session(self, session_id: str):
        session = self.session_repo.get_session_for_update(session_id)
        if session is None:
            raise ServiceError(
                code=ErrorCode.SESSION_NOT_FOUND,
                message=f"Không tìm thấy phiên chơi '{session_id}'.",
                http_status=404,
            )
        if session.status != SessionStatus.ACTIVE.value:
            raise ServiceError(
                code=ErrorCode.SESSION_NOT_ACTIVE,
                message="Phiên chơi đã kết thúc, không thể tiếp tục thẩm vấn.",
                http_status=409,
            )
        return session

    def _require_case_npc(self, case_id: str, npc_id: str):
        npc = self.session_repo.get_npc(npc_id)
        if npc is None or npc.case_id != case_id:
            raise ServiceError(
                code=ErrorCode.NPC_NOT_FOUND,
                message=f"Không tìm thấy nghi phạm '{npc_id}' trong vụ án này.",
                http_status=404,
            )
        return npc

    @staticmethod
    def _format_history_for_llm(messages) -> tuple[list[str], list[dict[str, str]]]:
        """
        Chuyển danh sách Message ORM thành:
        - recent_context: list chuỗi ngắn cho AppraisalEvaluator
        - chat_history: list dict role/content cho DialogueGenerator
        """
        recent_context: list[str] = []
        chat_history: list[dict[str, str]] = []

        for msg in messages:
            if msg.sender_type == "player":
                recent_context.append(f"Thám tử: {msg.content}")
                chat_history.append({"role": "user", "content": msg.content})
            elif msg.sender_type == "npc":
                recent_context.append(f"Nghi phạm: {msg.content}")
                chat_history.append({"role": "assistant", "content": msg.content})

        return recent_context, chat_history

    # --------------------------------------------------------
    # Use Case 1: Khởi tạo phiên chơi vụ án mới
    # --------------------------------------------------------

    def start_session(
        self,
        req: StartCaseSessionRequest,
        *,
        user_id: str,
    ) -> CaseSessionResponse:
        try:
            case = self.session_repo.get_case(req.case_id)
            if case is None:
                raise ServiceError(
                    code=ErrorCode.CASE_NOT_FOUND,
                    message=f"Không tìm thấy vụ án '{req.case_id}'.",
                    http_status=404,
                )

            scan_charges, truth_charges, ev_charges = (
                self._skill_charges_by_difficulty(case.difficulty)
            )

            session = self.session_repo.create_session(
                user_id=user_id,
                case_id=case.id,
                psych_scan_left=scan_charges,
                truth_check_left=truth_charges,
                present_evidence_left=ev_charges,
            )

            # Khởi tạo sẵn Conversation cho toàn bộ nghi phạm của vụ án
            npcs = self.session_repo.list_npcs_by_case(case.id)
            snapshots: list[NpcConversationSnapshot] = []
            for npc in npcs:
                profile = self._get_npc_profile(npc.id)
                conv = self.conv_repo.get_or_create_conversation(
                    session_id=session.id,
                    npc_id=npc.id,
                    trust_score=profile.baseline_trust,
                    stress_score=profile.baseline_stress,
                    fear_score=profile.baseline_fear,
                    confidence_score=profile.baseline_confidence,
                    defensiveness_score=profile.baseline_defensiveness,
                )
                snapshots.append(
                    to_npc_conversation_snapshot(npc, conv, turn_count=0)
                )

            # Mở khóa các manh mối khởi đầu của vụ án
            unlocked_clues = self.clue_repo.unlock_initial_clues(
                session.id, case.id
            )
            collected_evidences = self.clue_repo.list_collected_evidences(
                session.id
            )

            self.db.commit()
            self.db.refresh(session)

            return to_case_session_response(
                session=session,
                case=case,
                suspect_snapshots=snapshots,
                unlocked_clues=unlocked_clues,
                collected_evidences=collected_evidences,
            )
        except ServiceError:
            self.db.rollback()
            raise
        except Exception:
            self.db.rollback()
            raise

    # --------------------------------------------------------
    # Use Case 2: Khôi phục trạng thái phiên & lịch sử từng NPC
    # --------------------------------------------------------

    def get_session_overview(self, session_id: str) -> CaseSessionResponse:
        session = self.session_repo.get_session(session_id)
        if session is None:
            raise ServiceError(
                code=ErrorCode.SESSION_NOT_FOUND,
                message=f"Không tìm thấy phiên chơi '{session_id}'.",
                http_status=404,
            )

        case = self.session_repo.get_case(session.case_id)
        if case is None:
            raise ServiceError(
                code=ErrorCode.CASE_NOT_FOUND,
                message="Dữ liệu vụ án không tồn tại.",
                http_status=404,
            )

        npcs = self.session_repo.list_npcs_by_case(case.id)
        conv_by_npc = {
            c.npc_id: c for c in self.conv_repo.list_by_session(session.id)
        }

        snapshots: list[NpcConversationSnapshot] = []
        for npc in npcs:
            conv = conv_by_npc.get(npc.id)
            if conv is None:
                profile = self._get_npc_profile(npc.id)
                conv = self.conv_repo.get_or_create_conversation(
                    session_id=session.id,
                    npc_id=npc.id,
                    trust_score=profile.baseline_trust,
                    stress_score=profile.baseline_stress,
                    fear_score=profile.baseline_fear,
                    confidence_score=profile.baseline_confidence,
                    defensiveness_score=profile.baseline_defensiveness,
                )
            turn_count = self.conv_repo.count_messages(conv.id)
            snapshots.append(
                to_npc_conversation_snapshot(npc, conv, turn_count=turn_count)
            )

        self.db.commit()

        return to_case_session_response(
            session=session,
            case=case,
            suspect_snapshots=snapshots,
            unlocked_clues=self.clue_repo.list_unlocked_clues(session.id),
            collected_evidences=self.clue_repo.list_collected_evidences(session.id),
        )

    def get_conversation_history(
        self, session_id: str, npc_id: str
    ) -> ConversationHistoryResponse:
        session = self.session_repo.get_session(session_id)
        if session is None:
            raise ServiceError(
                code=ErrorCode.SESSION_NOT_FOUND,
                message=f"Không tìm thấy phiên chơi '{session_id}'.",
                http_status=404,
            )

        npc = self._require_case_npc(session.case_id, npc_id)
        profile = self._get_npc_profile(npc.id)
        conv = self.conv_repo.get_or_create_conversation(
            session_id=session.id,
            npc_id=npc.id,
            trust_score=profile.baseline_trust,
            stress_score=profile.baseline_stress,
            fear_score=profile.baseline_fear,
            confidence_score=profile.baseline_confidence,
            defensiveness_score=profile.baseline_defensiveness,
        )
        self.db.commit()

        messages = self.conv_repo.list_messages(conv.id)
        return to_conversation_history_response(
            session_id=session.id,
            npc=npc,
            conversation=conv,
            messages=messages,
        )

    # --------------------------------------------------------
    # Use Case 3: Gửi tin nhắn thẩm vấn (kèm đối chất Clue / Skill)
    # --------------------------------------------------------

    def process_chat_turn(
        self,
        req: ChatTurnRequest,
        *,
        language: Literal["vi", "en"] = "vi",
    ) -> ChatTurnResponse:
        try:
            session = self._require_active_session(req.session_id)
            npc = self._require_case_npc(session.case_id, req.npc_id)

            # 1. Kiểm tra manh mối đối chất (nếu người chơi đính kèm)
            presented_clue = None
            if req.presented_clue_id is not None:
                clue = self.clue_repo.get_clue(req.presented_clue_id)
                if clue is None or clue.case_id != session.case_id:
                    raise ServiceError(
                        code=ErrorCode.CLUE_NOT_FOUND,
                        message="Manh mối không tồn tại trong vụ án này.",
                        http_status=404,
                    )
                if not self.clue_repo.is_clue_unlocked(session.id, clue.id):
                    raise ServiceError(
                        code=ErrorCode.CLUE_NOT_UNLOCKED,
                        message="Bạn chưa mở khóa manh mối này.",
                        http_status=400,
                    )
                presented_clue = clue

            # 2. Kiểm tra và trừ lượt kỹ năng (trong transaction, rollback nếu LLM lỗi)
            flags: list[str] = []
            if req.use_psych_scan:
                if not self.session_repo.consume_skill_charge(
                    session, "psych_scan_left"
                ):
                    raise ServiceError(
                        code=ErrorCode.NO_SKILL_CHARGES_LEFT,
                        message="Bạn đã hết lượt sử dụng Máy quét tâm lý.",
                        http_status=400,
                    )
                flags.append("psych_scan_used")

            if req.use_truth_check:
                if not self.session_repo.consume_skill_charge(
                    session, "truth_check_left"
                ):
                    raise ServiceError(
                        code=ErrorCode.NO_SKILL_CHARGES_LEFT,
                        message="Bạn đã hết lượt sử dụng Kiểm tra nói dối.",
                        http_status=400,
                    )
                flags.append("truth_check_used")

            # 3. Khóa & nạp cuộc hội thoại của NPC
            profile = self._get_npc_profile(npc.id)
            conv = self.conv_repo.get_by_session_and_npc(
                session.id, npc.id, for_update=True
            )
            if conv is None:
                conv = self.conv_repo.get_or_create_conversation(
                    session_id=session.id,
                    npc_id=npc.id,
                    trust_score=profile.baseline_trust,
                    stress_score=profile.baseline_stress,
                    fear_score=profile.baseline_fear,
                    confidence_score=profile.baseline_confidence,
                    defensiveness_score=profile.baseline_defensiveness,
                )

            history_orm = self.conv_repo.list_messages(conv.id, limit=12)
            recent_context, chat_history = self._format_history_for_llm(history_orm)

            # 4. Đánh giá sự kiện bằng LLM (AppraisalEvaluator)
            event: AppraisalEvent = self.evaluator.evaluate(
                npc_name=npc.name,
                player_message=req.message,
                recent_context=recent_context,
                presented_clue_title=presented_clue.title if presented_clue else None,
            )

            # Nếu người chơi đính kèm manh mối nhưng evaluator trả neutral -> nâng lên clue_confront
            clue_effective: bool | None = None
            if presented_clue is not None:
                if event.event_type == AppraisalEventType.NEUTRAL:
                    event = AppraisalEvent(
                        event_type=AppraisalEventType.CLUE_CONFRONT,
                        severity=max(0.55, event.severity),
                        directed_at_self=True,
                        intentional=True,
                    )
                clue_effective = event.severity >= 0.45

            # 5. Cập nhật 5 trục cảm xúc bằng OCCEmotionEngine (xác định)
            engine_out = self.occ_engine.apply_turn(
                conv,
                event,
                profile=profile,
                is_culprit=bool(npc.is_culprit),
                clue_or_evidence_effective=clue_effective,
            )
            flags.extend(engine_out.flags)

            self.conv_repo.update_psych_scores(
                conv,
                trust_score=engine_out.trust_score,
                stress_score=engine_out.stress_score,
                fear_score=engine_out.fear_score,
                confidence_score=engine_out.confidence_score,
                defensiveness_score=engine_out.defensiveness_score,
            )

            # 6. Dựng system prompt theo cảm xúc mới & sinh lời thoại NPC
            updated_psych_state = to_psych_state(conv)
            sys_prompt = self.dialogue_generator.build_system_prompt(
                npc_name=npc.name,
                occupation=npc.occupation,
                relation_to_victim=npc.relation_to_victim,
                bio=npc.bio,
                base_system_prompt=npc.system_prompt,
                is_culprit=bool(npc.is_culprit),
                psych_state=updated_psych_state,
                appraisal_event=event,
                language=language,
                presented_clue=(
                    (presented_clue.title, presented_clue.description)
                    if presented_clue is not None
                    else None
                ),
            )

            npc_reply = self.dialogue_generator.generate_reply(
                system_prompt=sys_prompt,
                history_messages=chat_history,
                player_message=req.message,
            )

            # 7. Soi lời nói dối nếu kích hoạt truth_check
            lie_result: LieAnalysisResult | None = None
            raw_lie_conf: float | None = None
            if req.use_truth_check:
                lie_result, raw_lie_conf = self.lie_detector.analyze_reply(
                    npc_name=npc.name,
                    npc_secret_prompt=npc.system_prompt,
                    is_culprit=bool(npc.is_culprit),
                    player_question=req.message,
                    npc_reply=npc_reply,
                )
                if lie_result.lie_detected:
                    flags.append("lie_detected")

            # 8. Lưu cặp tin nhắn (player -> npc) vào PostgreSQL
            next_turn = self.conv_repo.get_next_turn_index(conv.id)
            self.conv_repo.append_message(
                conversation_id=conv.id,
                sender_type="player",
                content=req.message,
                turn_index=next_turn,
                presented_clue_id=presented_clue.id if presented_clue else None,
            )

            npc_msg = self.conv_repo.append_message(
                conversation_id=conv.id,
                sender_type="npc",
                content=npc_reply,
                turn_index=next_turn + 1,
                lie_detected=lie_result.lie_detected if lie_result else None,
                lie_confidence=raw_lie_conf,
                lie_spans=lie_result.lie_spans if lie_result else None,
                lie_explanation=lie_result.lie_explanation if lie_result else None,
            )

            self.db.commit()
            self.db.refresh(session)
            self.db.refresh(conv)
            self.db.refresh(npc_msg)

            turn_result = to_turn_result(
                session=session,
                conversation=conv,
                npc_message=npc_msg,
                delta=engine_out.delta,
                appraisal_event=event,
                clue_effective=clue_effective,
                unlocked_clues=self.clue_repo.list_unlocked_clues(session.id),
                collected_evidences=self.clue_repo.list_collected_evidences(
                    session.id
                ),
                flags=flags,
            )
            return ChatTurnResponse.model_validate(turn_result.model_dump())

        except LLMUnavailableError as exc:
            self.db.rollback()
            raise ServiceError(
                code=ErrorCode.LLM_UNAVAILABLE,
                message=str(exc),
                http_status=503,
            ) from exc
        except ServiceError:
            self.db.rollback()
            raise
        except Exception:
            self.db.rollback()
            raise

    # --------------------------------------------------------
    # Use Case 4: Xuất trình vật chứng đối chất (Present Evidence)
    # --------------------------------------------------------

    def present_evidence(
        self,
        req: PresentEvidenceRequest,
        *,
        language: Literal["vi", "en"] = "vi",
    ) -> PresentEvidenceResponse:
        try:
            session = self._require_active_session(req.session_id)
            npc = self._require_case_npc(session.case_id, req.npc_id)

            evidence = self.clue_repo.get_evidence(req.evidence_id)
            if evidence is None or evidence.case_id != session.case_id:
                raise ServiceError(
                    code=ErrorCode.EVIDENCE_NOT_FOUND,
                    message="Vật chứng không tồn tại trong vụ án này.",
                    http_status=404,
                )

            if not self.clue_repo.is_evidence_collected(session.id, evidence.id):
                raise ServiceError(
                    code=ErrorCode.EVIDENCE_NOT_COLLECTED,
                    message="Bạn chưa thu thập vật chứng này.",
                    http_status=400,
                )

            # Trừ 1 lượt xuất trình vật chứng
            if not self.session_repo.consume_skill_charge(
                session, "present_evidence_left"
            ):
                raise ServiceError(
                    code=ErrorCode.NO_SKILL_CHARGES_LEFT,
                    message="Bạn đã hết lượt xuất trình vật chứng.",
                    http_status=400,
                )

            profile = self._get_npc_profile(npc.id)
            conv = self.conv_repo.get_by_session_and_npc(
                session.id, npc.id, for_update=True
            )
            if conv is None:
                conv = self.conv_repo.get_or_create_conversation(
                    session_id=session.id,
                    npc_id=npc.id,
                    trust_score=profile.baseline_trust,
                    stress_score=profile.baseline_stress,
                    fear_score=profile.baseline_fear,
                    confidence_score=profile.baseline_confidence,
                    defensiveness_score=profile.baseline_defensiveness,
                )

            history_orm = self.conv_repo.list_messages(conv.id, limit=12)
            recent_context, chat_history = self._format_history_for_llm(history_orm)

            player_text = (
                req.message.strip()
                if req.message and req.message.strip()
                else f"Hãy giải thích về vật chứng này: {evidence.title}."
            )

            event = self.evaluator.evaluate(
                npc_name=npc.name,
                player_message=player_text,
                recent_context=recent_context,
                presented_evidence_title=evidence.title,
            )
            # Ép sự kiện tối thiểu là evidence_confront
            if event.event_type == AppraisalEventType.NEUTRAL:
                event = AppraisalEvent(
                    event_type=AppraisalEventType.EVIDENCE_CONFRONT,
                    severity=max(0.65, event.severity),
                    directed_at_self=True,
                    intentional=True,
                )

            evidence_effective = event.severity >= 0.50
            flags: list[str] = ["evidence_presented"]
            if evidence_effective:
                flags.append("evidence_effective")

            engine_out = self.occ_engine.apply_turn(
                conv,
                event,
                profile=profile,
                is_culprit=bool(npc.is_culprit),
                clue_or_evidence_effective=evidence_effective,
            )
            flags.extend(engine_out.flags)

            self.conv_repo.update_psych_scores(
                conv,
                trust_score=engine_out.trust_score,
                stress_score=engine_out.stress_score,
                fear_score=engine_out.fear_score,
                confidence_score=engine_out.confidence_score,
                defensiveness_score=engine_out.defensiveness_score,
            )

            updated_psych_state = to_psych_state(conv)
            sys_prompt = self.dialogue_generator.build_system_prompt(
                npc_name=npc.name,
                occupation=npc.occupation,
                relation_to_victim=npc.relation_to_victim,
                bio=npc.bio,
                base_system_prompt=npc.system_prompt,
                is_culprit=bool(npc.is_culprit),
                psych_state=updated_psych_state,
                appraisal_event=event,
                language=language,
                presented_evidence=(evidence.title, evidence.description),
            )

            npc_reply = self.dialogue_generator.generate_reply(
                system_prompt=sys_prompt,
                history_messages=chat_history,
                player_message=player_text,
            )

            # Tự động phân tích độ chân thực khi đối chất bằng chứng
            lie_result, raw_lie_conf = self.lie_detector.analyze_reply(
                npc_name=npc.name,
                npc_secret_prompt=npc.system_prompt,
                is_culprit=bool(npc.is_culprit),
                player_question=player_text,
                npc_reply=npc_reply,
            )
            if lie_result.lie_detected:
                flags.append("lie_detected")

            next_turn = self.conv_repo.get_next_turn_index(conv.id)
            self.conv_repo.append_message(
                conversation_id=conv.id,
                sender_type="player",
                content=f"[Xuất trình vật chứng: {evidence.title}] {player_text}",
                turn_index=next_turn,
            )

            npc_msg = self.conv_repo.append_message(
                conversation_id=conv.id,
                sender_type="npc",
                content=npc_reply,
                turn_index=next_turn + 1,
                lie_detected=lie_result.lie_detected,
                lie_confidence=raw_lie_conf,
                lie_spans=lie_result.lie_spans,
                lie_explanation=lie_result.lie_explanation,
            )

            self.db.commit()
            self.db.refresh(session)
            self.db.refresh(conv)
            self.db.refresh(npc_msg)

            turn_result = to_turn_result(
                session=session,
                conversation=conv,
                npc_message=npc_msg,
                delta=engine_out.delta,
                appraisal_event=event,
                evidence_effective=evidence_effective,
                unlocked_clues=self.clue_repo.list_unlocked_clues(session.id),
                collected_evidences=self.clue_repo.list_collected_evidences(
                    session.id
                ),
                flags=flags,
            )
            return PresentEvidenceResponse(
                **turn_result.model_dump(),
                evidence_id=evidence.id,
            )

        except LLMUnavailableError as exc:
            self.db.rollback()
            raise ServiceError(
                code=ErrorCode.LLM_UNAVAILABLE,
                message=str(exc),
                http_status=503,
            ) from exc
        except ServiceError:
            self.db.rollback()
            raise
        except Exception:
            self.db.rollback()
            raise

    # --------------------------------------------------------
    # Use Case 5: Buộc tội hung thủ & kết thúc vụ án
    # --------------------------------------------------------

    def accuse_npc(self, req: AccuseNpcRequest) -> AccuseNpcResponse:
        try:
            session = self._require_active_session(req.session_id)
            accused_npc = self._require_case_npc(
                session.case_id, req.accused_npc_id
            )

            culprit = self.session_repo.get_culprit_by_case(session.case_id)
            if culprit is None:
                raise ServiceError(
                    code=ErrorCode.INTERNAL_ERROR,
                    message="Vụ án chưa được cấu hình hung thủ hợp lệ.",
                    http_status=500,
                )

            is_solved = accused_npc.id == culprit.id
            self.session_repo.complete_session_with_accusation(
                session,
                accused_npc_id=accused_npc.id,
                is_solved=is_solved,
                conclusion_note=req.conclusion_note,
            )

            self.db.commit()
            self.db.refresh(session)

            return AccuseNpcResponse(
                session_id=session.id,
                accused_npc_id=accused_npc.id,
                is_solved=is_solved,
                actual_culprit_id=culprit.id,
                conclusion_note=session.conclusion_note,
                status=SessionStatus(session.status),
            )
        except ServiceError:
            self.db.rollback()
            raise
        except Exception:
            self.db.rollback()
            raise