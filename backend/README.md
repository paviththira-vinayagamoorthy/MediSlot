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

## Railway deployment settings

Deploy the backend as a separate Railway service from this monorepo:

- **Root Directory:** `/backend`
- **Builder:** Railpack
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `python -m app.server`
- **Pre-deploy Command:** `alembic upgrade head`
- **Healthcheck Path:** `/api/health/db`
- **Healthcheck Timeout:** `300` seconds

Railway supplies `PORT`; `app.server` binds Uvicorn to `0.0.0.0` and that port (with `8000` as a local fallback). The database healthcheck runs `SELECT 1` and returns `503` until the configured database is reachable.

Set these service variables in Railway; never copy the local root `.env` or its backup into the deployment:

| Variable | Value |
| --- | --- |
| `DB_HOST` | TiDB Cloud endpoint hostname |
| `DB_PORT` | TiDB Cloud port, usually `4000` |
| `DB_NAME` | `medislot_db` |
| `DB_USER` | TiDB Cloud database username, including its required cluster prefix |
| `DB_PASSWORD` | TiDB Cloud database password; store as a sealed Railway variable |
| `DB_SSL_CA_PEM` | Full CA PEM certificate text as a multiline Railway variable |
| `JWT_SECRET` | Random secret of at least 32 bytes; store as a sealed Railway variable |
| `CORS_ORIGINS` | JSON array containing the deployed frontend origin, for example `["https://your-frontend.example"]` |

`DB_SSL_CA_PEM` is parsed into a client TLS context with certificate-chain and hostname verification required. Do not set `DB_SSL_CA` on Railway: it is the local file-path option and may contain a machine-specific path. Do not commit the CA certificate or any service variable values. Railway supports multiline variables; paste the CA PEM there without adding quotes.

## TiDB Cloud

To use TiDB Cloud without changing the existing local MySQL setup, set these values only in the ignored root `.env`: `DB_HOST` (the instance endpoint), `DB_PORT` (the TiDB Cloud port, usually `4000`), `DB_NAME` (`medislot_db`), `DB_USER`, `DB_PASSWORD`, and `DB_SSL_CA` (the absolute path to the CA certificate downloaded from TiDB Cloud). Do not commit the endpoint credentials or CA file. Remote database connections require the CA file and verify both the certificate chain and hostname; localhost connections continue to use the current local settings without TLS overrides.

Create `medislot_db` through the TiDB Cloud SQL editor or a TLS-verified administrative connection before applying migrations. Then, from `backend` with the virtual environment active, run `alembic upgrade head`. The initial migration creates the schema but not the database itself.

The appointment migration uses a stored generated column, `active_slot_at`, with a unique index on `(doctor_id, active_slot_at)`. TiDB supports stored generated columns and indexes on generated columns, which allows cancelled appointments (whose generated value is `NULL`) to release slots while the unique index rejects duplicate active slots. Confirm the applied schema and constraint on the target cluster after migration; no local database records are copied.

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
