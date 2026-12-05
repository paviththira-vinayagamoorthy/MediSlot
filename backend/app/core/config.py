from functools import lru_cache
from pathlib import Path
import ssl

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
    db_ssl_ca: Path | None = None
    db_ssl_ca_pem: SecretStr = SecretStr("")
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

    @property
    def database_connect_args(self) -> dict[str, object]:
        ca_pem = self.db_ssl_ca_pem.get_secret_value()
        if self.db_ssl_ca is not None and ca_pem:
            raise ValueError("Configure only one of DB_SSL_CA and DB_SSL_CA_PEM.")

        if ca_pem:
            try:
                context = ssl.create_default_context(cadata=ca_pem)
            except (OSError, ssl.SSLError, ValueError) as exc:
                raise ValueError("DB_SSL_CA_PEM must contain valid CA PEM certificate data.") from exc
        elif self.db_ssl_ca is not None:
            if not self.db_ssl_ca.is_file():
                raise ValueError("DB_SSL_CA must point to an existing CA certificate file.")
            try:
                context = ssl.create_default_context(cafile=str(self.db_ssl_ca))
            except (OSError, ssl.SSLError, ValueError) as exc:
                raise ValueError("DB_SSL_CA must point to a valid CA certificate file.") from exc
        elif self.db_host.lower().rstrip(".") in {"localhost", "127.0.0.1", "::1"}:
            return {}
        else:
            raise ValueError("Remote databases require DB_SSL_CA or DB_SSL_CA_PEM.")

        if context.verify_mode != ssl.CERT_REQUIRED or not context.check_hostname:
            raise ValueError("Database TLS must verify the CA certificate and server hostname.")
        return {"ssl": context}


@lru_cache
def get_settings() -> Settings:
    return Settings()
