from app import server


def test_server_uses_railway_port(monkeypatch) -> None:
    calls: dict[str, object] = {}

    def run(app: str, **kwargs: object) -> None:
        calls["app"] = app
        calls.update(kwargs)

    monkeypatch.setenv("PORT", "48123")
    monkeypatch.setattr(server.uvicorn, "run", run)

    server.run_server()

    assert calls == {
        "app": "app.main:app",
        "host": "0.0.0.0",
        "port": 48123,
    }
