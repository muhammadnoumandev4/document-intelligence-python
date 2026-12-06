from app.core.config import Settings


def test_upload_limit_defaults_to_five_mib():
    settings = Settings(
        _env_file=None,
        postgres_db="test",
        postgres_user="test",
        postgres_password="test",
    )

    assert settings.max_upload_mib == 5


def test_upload_limit_can_be_configured(monkeypatch):
    monkeypatch.setenv("MAX_UPLOAD_MIB", "12")

    settings = Settings(
        _env_file=None,
        postgres_db="test",
        postgres_user="test",
        postgres_password="test",
    )

    assert settings.max_upload_mib == 12