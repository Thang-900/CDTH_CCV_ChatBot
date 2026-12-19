from models.game_models import Case, Role, User, UserCaseSession
from sqlalchemy import select


def register(client, username):
    response = client.post(
        "/api/v1/auth/register",
        json={"username": username, "password": "secure-password"},
    )
    assert response.status_code == 201
    return response.json()


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def test_registration_login_and_admin_permission(client, db_session):
    account = register(client, "detective")
    assert account["user"]["roles"] == ["player"]

    login_response = client.post(
        "/api/v1/auth/login",
        json={"username": "detective", "password": "secure-password"},
    )
    assert login_response.status_code == 200
    assert login_response.json()["user"]["id"] == account["user"]["id"]

    denied = client.get(
        "/api/v1/admin/roles",
        headers=bearer(account["access_token"]),
    )
    assert denied.status_code == 403

    user = db_session.scalar(select(User).where(User.username == "detective"))
    admin = db_session.scalar(select(Role).where(Role.name == "admin"))
    user.roles = [admin]
    db_session.commit()

    admin_login = client.post(
        "/api/v1/auth/login",
        json={"username": "detective", "password": "secure-password"},
    )
    allowed = client.get(
        "/api/v1/admin/roles",
        headers=bearer(admin_login.json()["access_token"]),
    )
    assert allowed.status_code == 200
    assert {role["name"] for role in allowed.json()["data"]} == {"admin", "player"}


def test_gameplay_requires_auth_and_restricts_sessions_to_owner(client, db_session):
    owner = register(client, "owner")
    other_user = register(client, "other")
    assert client.post(
        "/api/v1/sessions",
        json={"case_id": "case-1"},
    ).status_code == 401

    owner_id = owner["user"]["id"]
    db_session.add(Case(id="case-1", title="Test case"))
    db_session.add(
        UserCaseSession(
            id="session-1",
            user_id=owner_id,
            case_id="case-1",
            status="active",
        )
    )
    db_session.commit()

    spoofed_identity = client.post(
        "/api/v1/sessions",
        json={"case_id": "case-1", "user_id": other_user["user"]["id"]},
        headers=bearer(owner["access_token"]),
    )
    assert spoofed_identity.status_code == 403

    created_session = client.post(
        "/api/v1/sessions",
        json={"case_id": "case-1"},
        headers=bearer(owner["access_token"]),
    )
    assert created_session.status_code == 201
    assert created_session.json()["data"]["user_id"] == owner_id

    owner_response = client.get(
        "/api/v1/sessions/session-1",
        headers=bearer(owner["access_token"]),
    )
    assert owner_response.status_code == 200
    assert owner_response.json()["data"]["user_id"] == owner_id

    foreign_response = client.get(
        "/api/v1/sessions/session-1",
        headers=bearer(other_user["access_token"]),
    )
    assert foreign_response.status_code == 404


def test_duplicate_registration_and_invalid_login_are_rejected(client):
    register(client, "detective")

    duplicate = client.post(
        "/api/v1/auth/register",
        json={"username": "detective", "password": "another-password"},
    )
    invalid_login = client.post(
        "/api/v1/auth/login",
        json={"username": "detective", "password": "incorrect-password"},
    )
    assert duplicate.status_code == 409
    assert invalid_login.status_code == 401
