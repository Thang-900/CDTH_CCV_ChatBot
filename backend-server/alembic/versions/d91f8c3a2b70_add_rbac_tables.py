"""add RBAC tables and default roles

Revision ID: d91f8c3a2b70
Revises: b248a9671a55
Create Date: 2026-12-13 00:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d91f8c3a2b70"
down_revision: Union[str, Sequence[str], None] = "b248a9671a55"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_roles_name"), "roles", ["name"], unique=True)

    op.create_table(
        "permissions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("code", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_permissions_code"), "permissions", ["code"], unique=True
    )

    op.create_table(
        "user_roles",
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "role_id"),
    )
    op.create_table(
        "role_permissions",
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.Column("permission_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["permission_id"], ["permissions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("role_id", "permission_id"),
    )

    roles = sa.table(
        "roles",
        sa.column("id", sa.Integer()),
        sa.column("name", sa.String()),
        sa.column("description", sa.String()),
    )
    permissions = sa.table(
        "permissions",
        sa.column("id", sa.Integer()),
        sa.column("code", sa.String()),
        sa.column("description", sa.String()),
    )
    role_permissions = sa.table(
        "role_permissions",
        sa.column("role_id", sa.Integer()),
        sa.column("permission_id", sa.Integer()),
    )

    op.bulk_insert(
        roles,
        [
            {"id": 1, "name": "player", "description": "Play cases and manage owned sessions"},
            {"id": 2, "name": "admin", "description": "Manage RBAC configuration"},
        ],
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "SELECT setval(pg_get_serial_sequence('roles', 'id'), "
            "(SELECT MAX(id) FROM roles))"
        )
    permission_rows = [
        {"id": 1, "code": "sessions:create", "description": "Create a game session"},
        {"id": 2, "code": "sessions:read", "description": "Read an owned game session"},
        {"id": 3, "code": "sessions:chat", "description": "Send interrogation messages"},
        {"id": 4, "code": "sessions:evidence", "description": "Present evidence"},
        {"id": 5, "code": "sessions:accuse", "description": "Accuse a suspect"},
        {"id": 6, "code": "rbac:manage", "description": "View and manage RBAC roles"},
    ]
    op.bulk_insert(permissions, permission_rows)
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "SELECT setval(pg_get_serial_sequence('permissions', 'id'), "
            "(SELECT MAX(id) FROM permissions))"
        )
    op.bulk_insert(
        role_permissions,
        [
            {"role_id": 1, "permission_id": permission_id}
            for permission_id in range(1, 6)
        ]
        + [
            {"role_id": 2, "permission_id": permission_id}
            for permission_id in range(1, 7)
        ],
    )


def downgrade() -> None:
    op.drop_table("role_permissions")
    op.drop_table("user_roles")
    op.drop_index(op.f("ix_permissions_code"), table_name="permissions")
    op.drop_table("permissions")
    op.drop_index(op.f("ix_roles_name"), table_name="roles")
    op.drop_table("roles")
