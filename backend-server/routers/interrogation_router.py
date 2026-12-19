from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Header

from models.game_models import User
from schemas.chat import (
    ChatTurnRequest,
    ChatTurnResponse,
    PresentEvidenceRequest,
    PresentEvidenceResponse,
)
from schemas.common import ApiResponse
from services.interrogation_service import InterrogationService
from .dependencies import (
    get_interrogation_service,
    require_permission,
    require_session_owner,
)

router = APIRouter(prefix="/interrogation", tags=["Interrogation"])


def _resolve_language(accept_language: str | None) -> Literal["vi", "en"]:
    if accept_language and accept_language.lower().startswith("en"):
        return "en"
    return "vi"


@router.post(
    "/chat",
    response_model=ApiResponse[ChatTurnResponse],
    summary="Gửi câu hỏi thẩm vấn (có thể kèm manh mối đối chất hoặc kỹ năng)",
)
def chat_with_suspect(
    payload: ChatTurnRequest,
    accept_language: str | None = Header(default="vi", alias="Accept-Language"),
    service: InterrogationService = Depends(get_interrogation_service),
    user: User = Depends(require_permission("sessions:chat")),
) -> ApiResponse[ChatTurnResponse]:
    require_session_owner(service.db, payload.session_id, user.id)
    lang = _resolve_language(accept_language)
    result = service.process_chat_turn(payload, language=lang)
    return ApiResponse(data=result)


@router.post(
    "/evidence",
    response_model=ApiResponse[PresentEvidenceResponse],
    summary="Xuất trình vật chứng trước mặt nghi phạm",
)
def present_evidence_to_suspect(
    payload: PresentEvidenceRequest,
    accept_language: str | None = Header(default="vi", alias="Accept-Language"),
    service: InterrogationService = Depends(get_interrogation_service),
    user: User = Depends(require_permission("sessions:evidence")),
) -> ApiResponse[PresentEvidenceResponse]:
    require_session_owner(service.db, payload.session_id, user.id)
    lang = _resolve_language(accept_language)
    result = service.present_evidence(payload, language=lang)
    return ApiResponse(data=result)