"""auth_problems(): explains exactly why Google sign-in isn't working (inputs injected, so no global state)."""
import pytest

from frontend import auth

GOOD = {"redirect_uri": "http://localhost:8501/oauth2callback", "cookie_secret": "k3Jx9fLq2mN8vB5tZ7wR1yU4pA6sD0hG",
        "client_id": "123-abc.apps.googleusercontent.com", "client_secret": "GOCSPX-real",
        "server_metadata_url": "https://accounts.google.com/.well-known/openid-configuration"}


def test_complete_config_is_ready(tmp_path):
    assert auth.auth_problems({"auth": GOOD}, tmp_path) == []


def test_missing_file_names_the_folder_it_looked_in(tmp_path):
    problems = auth.auth_problems({}, tmp_path)
    assert len(problems) == 1 and str(tmp_path / ".streamlit" / "secrets.toml") in problems[0] and "(with the dot)" in problems[0]


def test_file_without_auth_section(tmp_path):
    (tmp_path / ".streamlit").mkdir()
    (tmp_path / ".streamlit" / "secrets.toml").write_text('DATABASE_URL = "x"\n')
    assert "no [auth] section" in auth.auth_problems({}, tmp_path)[0]


@pytest.mark.parametrize("key", auth.AUTH_KEYS)
def test_each_missing_key_is_named(tmp_path, key):
    cfg = {k: v for k, v in GOOD.items() if k != key}
    assert auth.auth_problems({"auth": cfg}, tmp_path) == [f"[auth] is missing `{key}`."]


@pytest.mark.parametrize("placeholder", ["xxx", "replace-with-a-long-random-string", "your-client-id"])
def test_placeholders_are_rejected(tmp_path, placeholder):
    assert auth.auth_problems({"auth": {**GOOD, "client_secret": placeholder}}, tmp_path) == \
        ["`client_secret` still contains a placeholder value."]
