# MediSlot API

Python 3.13, FastAPI, SQLAlchemy 2, PyMySQL, Pydantic Settings and Alembic. Authentication is available; appointment booking endpoints are not included.

## Local setup (Windows PowerShell)

From the project root:

```powershell
py -3.13 -m venv backend\.venv
backend\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
Copy-Item .env.example .env
```

Set `DB_PASSWORD` in the root `.env` to the local MySQL password for `medislot_user`. Set `JWT_SECRET` to a cryptographically random value of at least 32 bytes (for example, generate one with `python -c "import secrets; print(secrets.token_urlsafe(48))"`). Keep `.env` private. The configured database is `medislot_db` on `localhost:3306`. Ensure the database and user have been provisioned; migrations only create or update MediSlot tables and do not drop existing tables.

## Run and migrate

From `backend` with the virtual environment active:

```powershell
alembic upgrade head
uvicorn app.main:app --reload
```

- `GET /api/health` checks that the API is running.
- `GET /api/health/db` checks connectivity with `SELECT 1`; it returns HTTP 503 when database configuration or connectivity is unavailable.
- `POST /api/auth/register` creates a Patient account; registration cannot select a role.
- `POST /api/auth/login` accepts an email and password and returns a short-lived bearer token.
- `GET /api/auth/me` returns the authenticated user's public profile.
- Interactive API documentation is at `/docs`.

The React development origins `http://localhost:5173` and `http://127.0.0.1:5173` are allowed by default. Override `CORS_ORIGINS` with a JSON array in `.env` for another frontend origin.

Appointment `starts_at` values are naive MySQL `DATETIME` values representing UTC. The unique active-slot constraint is database-enforced; cancelled appointments release their slot through a nullable generated column.

## Secure admin creation

From `backend` with the virtual environment active, create an admin without putting a password in shell history:

```powershell
python -m app.cli create-admin --email admin@example.com --full-name "MediSlot Admin"
```

The command prompts for the password without echoing it and refuses to promote an existing account.

## Authentication tests

```powershell
python -m pip install -r requirements-dev.txt
pytest
```
