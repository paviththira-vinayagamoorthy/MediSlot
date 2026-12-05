from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    db_host: str = "localhost"
    db_port: int = 3306
    db_name: str = "medislot_db"
    db_user: str = "medislot_user"
    db_password: SecretStr = SecretStr("")
    jwt_secret: SecretStr = SecretStr("")
    jwt_access_token_minutes: int = Field(default=30, gt=0, le=1440)
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
         "http://localhost:5174",
"http://127.0.0.1:5174",
    ]

    @property
    def database_url(self) -> URL:
        password = self.db_password.get_secret_value()
        if not password:
            raise ValueError("DB_PASSWORD must be configured in the project .env file.")
        return URL.create(
            drivername="mysql+pymysql",
            username=self.db_user,
            password=password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
            query={"charset": "utf8mb4"},
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
