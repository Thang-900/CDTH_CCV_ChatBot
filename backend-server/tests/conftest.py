import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["JWT_SECRET_KEY"] = "test-only-signing-key-that-is-at-least-thirty-two-bytes"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from database.base import Base
from database.session import get_db
from main import app
from models.game_models import Permission, Role


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    db = Session(engine)

    player = Role(name="player", description="Player")
    admin = Role(name="admin", description="Administrator")
    permissions = [
        Permission(code="sessions:create", description="Create sessions"),
        Permission(code="sessions:read", description="Read sessions"),
        Permission(code="sessions:chat", description="Chat"),
        Permission(code="sessions:evidence", description="Present evidence"),
        Permission(code="sessions:accuse", description="Accuse"),
        Permission(code="rbac:manage", description="Manage RBAC"),
    ]
    player.permissions = permissions[:5]
    admin.permissions = permissions
    db.add_all([player, admin, *permissions])
    db.commit()

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
