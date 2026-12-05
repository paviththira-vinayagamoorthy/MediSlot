import ssl

import pytest

from app.core.config import Settings


def _client_tls_context() -> ssl.SSLContext:
    return ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)


def test_local_database_does_not_require_tls_ca() -> None:
    settings = Settings(_env_file=None, db_host="localhost")

    assert settings.database_connect_args == {}


def test_remote_database_requires_ca_certificate() -> None:
    settings = Settings(_env_file=None, db_host="gateway.tidbcloud.com")

    with pytest.raises(ValueError, match="DB_SSL_CA"):
        settings.database_connect_args


def test_remote_database_file_ca_enables_certificate_and_hostname_verification(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ca_file = tmp_path / "tidb-ca.pem"
    ca_file.write_text("test certificate path", encoding="utf-8")
    settings = Settings(
        _env_file=None,
        db_host="gateway.tidbcloud.com",
        db_ssl_ca=ca_file,
    )
    context = _client_tls_context()
    calls: dict[str, object] = {}

    def create_context(**kwargs: object) -> ssl.SSLContext:
        calls.update(kwargs)
        return context

    monkeypatch.setattr(ssl, "create_default_context", create_context)
    connect_args = settings.database_connect_args

    assert calls == {"cafile": str(ca_file)}
    assert connect_args == {"ssl": context}
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname


def test_remote_database_requires_existing_ca_file(tmp_path) -> None:
    settings = Settings(
        _env_file=None,
        db_host="gateway.tidbcloud.com",
        db_ssl_ca=tmp_path / "missing-ca.pem",
    )

    with pytest.raises(ValueError, match="existing CA certificate"):
        settings.database_connect_args


def test_remote_database_accepts_portable_ca_pem_and_verifies_hostname(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ca_pem = "-----BEGIN CERTIFICATE-----\nexample\n-----END CERTIFICATE-----"
    settings = Settings(
        _env_file=None,
        db_host="gateway.tidbcloud.com",
        db_ssl_ca_pem=ca_pem,
    )
    context = _client_tls_context()
    calls: dict[str, object] = {}

    def create_context(**kwargs: object) -> ssl.SSLContext:
        calls.update(kwargs)
        return context

    monkeypatch.setattr(ssl, "create_default_context", create_context)
    connect_args = settings.database_connect_args

    assert calls == {"cadata": ca_pem}
    assert connect_args == {"ssl": context}
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname


def test_remote_database_rejects_invalid_ca_pem() -> None:
    settings = Settings(
        _env_file=None,
        db_host="gateway.tidbcloud.com",
        db_ssl_ca_pem="not a PEM certificate",
    )

    with pytest.raises(ValueError, match="valid CA PEM"):
        settings.database_connect_args


def test_remote_database_rejects_multiple_ca_sources(tmp_path) -> None:
    ca_file = tmp_path / "tidb-ca.pem"
    ca_file.write_text("test certificate path", encoding="utf-8")
    settings = Settings(
        _env_file=None,
        db_host="gateway.tidbcloud.com",
        db_ssl_ca=ca_file,
        db_ssl_ca_pem="some PEM data",
    )

    with pytest.raises(ValueError, match="only one"):
        settings.database_connect_args
