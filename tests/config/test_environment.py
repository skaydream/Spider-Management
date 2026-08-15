import importlib
import sys
from pathlib import Path
from types import SimpleNamespace

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BASE_SETTINGS = PROJECT_ROOT / "config" / "settings" / "base.py"
LOCAL_SETTINGS = PROJECT_ROOT / "config" / "settings" / "local.py"
TEST_SETTINGS = PROJECT_ROOT / "config" / "settings" / "test.py"
ENV_EXAMPLE = PROJECT_ROOT / ".env.example"


def test_local_settings_uses_environment_password_without_known_literal():
    source = LOCAL_SETTINGS.read_text(encoding="utf-8")

    assert "1" * 6 not in source
    assert 'env("MYSQL_PASSWORD"' in source


def test_local_settings_trusts_vite_preview_origin():
    source = LOCAL_SETTINGS.read_text(encoding="utf-8")

    assert "http://127.0.0.1:4173" in source


def test_test_settings_keeps_sqlite_database_engine():
    source = TEST_SETTINGS.read_text(encoding="utf-8")

    assert '"ENGINE": "django.db.backends.sqlite3"' in source


def test_base_settings_requires_django_secret_key_without_unsafe_fallback():
    source = BASE_SETTINGS.read_text(encoding="utf-8")

    assert 'env("DJANGO_SECRET_KEY")' in source
    assert "unsafe-local-key" not in source
    assert 'default=' not in source.split("SECRET_KEY", maxsplit=1)[1].splitlines()[0]


def test_env_example_documents_a_non_usable_django_secret_key_placeholder():
    source = ENV_EXAMPLE.read_text(encoding="utf-8")

    assert "DJANGO_SECRET_KEY=replace-with-a-local-secret" in source


def test_test_settings_defines_a_nonempty_test_only_secret_key_before_base_import():
    source = TEST_SETTINGS.read_text(encoding="utf-8")

    assert (
        'TEST_ONLY_DJANGO_SECRET_KEY = "test-only-secret-key-not-for-production"'
        in source
    )
    assert 'os.environ["DJANGO_SECRET_KEY"] = TEST_ONLY_DJANGO_SECRET_KEY' in source
    assert source.index("os.environ[") < source.index("from .base import")


def test_allowed_hosts_parser_trims_whitespace_and_discards_empty_values(monkeypatch):
    class FakeEnv:
        def __call__(self, _name, default=None):
            return default or "test-secret-key"

        @staticmethod
        def read_env(_path):
            return None

    monkeypatch.setitem(sys.modules, "environ", SimpleNamespace(Env=FakeEnv))
    monkeypatch.delitem(sys.modules, "config.settings.base", raising=False)
    monkeypatch.syspath_prepend(str(PROJECT_ROOT))
    base = importlib.import_module("config.settings.base")

    assert base.parse_allowed_hosts("localhost, 127.0.0.1, ,") == [
        "localhost",
        "127.0.0.1",
    ]
