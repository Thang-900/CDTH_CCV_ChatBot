# Backend quality and access control

## Local checks

From `backend-server`, install development dependencies and run the test suite:

```powershell
python -m pip install -r requirements-dev.txt
$env:DATABASE_URL = "sqlite://"
$secretBytes = New-Object byte[] 32
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$rng.GetBytes($secretBytes)
$env:JWT_SECRET_KEY = [Convert]::ToBase64String($secretBytes)
$rng.Dispose()
python -m pytest -q
```

CI runs the same tests on pushes and pull requests to `main`, then builds the
Docker image. Pushing a version tag such as `v1.0.0` publishes the tested image
to GitHub Container Registry. The repository must allow GitHub Actions to write
packages.

## Authentication and RBAC

Apply migrations before starting the API:

```powershell
# Ensure DATABASE_URL points to your PostgreSQL database, not the SQLite test URL.
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
python -m alembic upgrade head
```

`POST /api/v1/auth/register` creates a `player` account and returns a bearer
token. `POST /api/v1/auth/login` issues another token. Send it as
`Authorization: Bearer <access_token>` to the gameplay APIs. The server derives
the player ID from the token; a supplied `user_id` must match it. Players may
only access their own sessions. Role and permission relationships are stored
in `roles`, `permissions`, `user_roles`, and `role_permissions`.

New accounts cannot grant themselves administrative rights. Assign the
administrator role to an existing account from `backend-server`:

```powershell
python -m scripts.set_user_role <username> admin
```

Configure `JWT_SECRET_KEY` as a private environment variable in production;
do not commit it. The admin-only `GET /api/v1/admin/roles` endpoint can be used
to verify the RBAC assignment.

## API testing

The tests use an isolated in-memory SQLite database and cover registration,
login, permission denial, authentication requirements, session ownership, and
the API health endpoint. Interactive requests can also be sent through
`/docs` using a token obtained from the authentication endpoints.
