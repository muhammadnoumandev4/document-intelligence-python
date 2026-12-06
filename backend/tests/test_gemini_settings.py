def test_gemini_key_is_optional(monkeypatch):
    from app.core.config import Settings

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    settings = Settings(
        _env_file=None,
        postgres_db="test_db",
        postgres_user="test_user",
        postgres_password="test_password",
    )

    assert settings.gemini_api_key is None