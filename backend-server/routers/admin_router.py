from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from database.session import get_db
from models.game_models import Role
from routers.dependencies import require_permission
from schemas.auth import RoleItem, RolePermissionItem
from schemas.common import ApiResponse

router = APIRouter(prefix="/admin", tags=["Administration"])


@router.get(
    "/roles",
    response_model=ApiResponse[list[RoleItem]],
    summary="Xem danh sách vai trò và quyền (chỉ quản trị viên)",
)
def list_roles(
    _: object = Depends(require_permission("rbac:manage")),
    db: Session = Depends(get_db),
) -> ApiResponse[list[RoleItem]]:
    roles = db.scalars(select(Role).order_by(Role.name)).all()
    result = [
        RoleItem(
            name=role.name,
            description=role.description,
            permissions=[
                RolePermissionItem(
                    code=permission.code,
                    description=permission.description,
                )
                for permission in sorted(role.permissions, key=lambda item: item.code)
            ],
        )
        for role in roles
    ]
    return ApiResponse(data=result)
