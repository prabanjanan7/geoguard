from fastapi.testclient import TestClient

from backend.config import Settings, public_config
from backend.main import create_app


def _settings(**overrides: object) -> Settings:
    # model_validate skips env/.env sources, so tests never pick up local secrets.
    return Settings.model_validate(overrides)


def _client(**overrides: object) -> TestClient:
    return TestClient(create_app(_settings(**overrides)), raise_server_exceptions=False)


def test_health_is_ok() -> None:
    res = _client().get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_config_hides_secret() -> None:
    res = _client(gemini_api_key="secret-value").get("/config")
    body = res.json()
    assert res.status_code == 200
    assert body["llm_configured"] is True
    assert "secret-value" not in res.text


def test_public_config_has_no_secret_keys() -> None:
    keys = public_config(_settings(gemini_api_key="x")).keys()
    assert not any("key" in k for k in keys)


def test_cors_allows_only_configured_origin() -> None:
    client = _client(allowed_origins=["https://example.web.app"])
    ok = client.get("/health", headers={"Origin": "https://example.web.app"})
    bad = client.get("/health", headers={"Origin": "https://evil.example"})
    assert ok.headers.get("access-control-allow-origin") == "https://example.web.app"
    assert "access-control-allow-origin" not in bad.headers


def test_docs_disabled_in_production() -> None:
    assert _client(app_env="production").get("/docs").status_code == 404
    assert _client(app_env="development").get("/docs").status_code == 200


def test_unhandled_error_is_generic() -> None:
    app = create_app(_settings())

    @app.get("/boom")
    def boom() -> None:
        raise RuntimeError("internal detail")

    res = TestClient(app, raise_server_exceptions=False).get("/boom")
    assert res.status_code == 500
    assert res.json() == {"detail": "Internal error"}
    assert "internal detail" not in res.text
