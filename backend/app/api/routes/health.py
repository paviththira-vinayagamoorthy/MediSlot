import logging

from fastapi import APIRouter, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.database import get_engine

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/health", tags=["health"])


@router.get("")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/db")
def database_health_check() -> dict[str, str]:
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
    except (SQLAlchemyError, ValueError) as exc:
        original = getattr(exc, "orig", exc)
        args = getattr(original, "args", ())
        error_code = args[0] if args and isinstance(args[0], int) else "unknown"

        logger.warning(
            "Database health check failed (%s), error code: %s",
            type(exc).__name__,
            error_code,
        )
        raise HTTPException(
            status_code=503,
            detail="Database connectivity is unavailable.",
        ) from exc
    return {"status": "ok", "database": "connected"}
