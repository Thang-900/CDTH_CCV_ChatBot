from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Path, status

from models.game_models import User
from schemas.common import ApiResponse
from schemas.session import (
    AccuseNpcRequest,
    AccuseNpcResponse,
    CaseSessionResponse,
    ConversationHistoryResponse,
    StartCaseSessionRequest,
)
from services.interrogation_service import InterrogationService
from .dependencies import (
    get_interrogation_service,
    require_permission,
    require_session_owner,
)

router = APIRouter(prefix="/sessions", tags=["Sessions"])


@router.post(
    "",
    response_model=ApiResponse[CaseSessionResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Tạo phiên chơi vụ án mới",
)
def start_case_session(
    payload: StartCaseSessionRequest,
    service: InterrogationService = Depends(get_interrogation_service),
    user: User = Depends(require_permission("sessions:create")),
) -> ApiResponse[CaseSessionResponse]:
    if payload.user_id is not None and payload.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="user_id must match the authenticated account",
        )
    result = service.start_session(payload, user_id=user.id)
    return ApiResponse(data=result)


@router.get(
    "/{session_id}",
    response_model=ApiResponse[CaseSessionResponse],
    summary="Khôi phục toàn bộ trạng thái phiên chơi (nghi phạm, tâm lý, manh mối, vật chứng)",
)
def get_case_session(
    session_id: str = Path(..., min_length=1, max_length=64),
    service: InterrogationService = Depends(get_interrogation_service),
    user: User = Depends(require_permission("sessions:read")),
) -> ApiResponse[CaseSessionResponse]:
    require_session_owner(service.db, session_id, user.id)
    result = service.get_session_overview(session_id)
    return ApiResponse(data=result)


@router.get(
    "/{session_id}/npcs/{npc_id}/history",
    response_model=ApiResponse[ConversationHistoryResponse],
    summary="Lấy lịch sử hội thoại và tâm lý của một nghi phạm cụ thể",
)
def get_npc_conversation_history(
    session_id: str = Path(..., min_length=1, max_length=64),
    npc_id: str = Path(..., min_length=1, max_length=64),
    service: InterrogationService = Depends(get_interrogation_service),
    user: User = Depends(require_permission("sessions:read")),
) -> ApiResponse[ConversationHistoryResponse]:
    require_session_owner(service.db, session_id, user.id)
    result = service.get_conversation_history(session_id, npc_id)
    return ApiResponse(data=result)


@router.post(
    "/{session_id}/accuse",
    response_model=ApiResponse[AccuseNpcResponse],
    summary="Buộc tội hung thủ và kết thúc phiên chơi",
)
def accuse_suspect(
    payload: AccuseNpcRequest,
    session_id: str = Path(..., min_length=1, max_length=64),
    service: InterrogationService = Depends(get_interrogation_service),
    user: User = Depends(require_permission("sessions:accuse")),
) -> ApiResponse[AccuseNpcResponse]:
    # Đồng bộ session_id từ path nếu client truyền khớp
    if payload.session_id != session_id:
        payload = payload.model_copy(update={"session_id": session_id})
    require_session_owner(service.db, session_id, user.id)
    result = service.accuse_npc(payload)
    return ApiResponse(data=result)