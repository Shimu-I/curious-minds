import json
import time

import pytest

from backend import auth
from backend.config import get_settings

PASSWORD = "correct horse battery"


@pytest.fixture(autouse=True)
def fresh_throttle():
    auth._failures.clear()
    yield
    auth._failures.clear()


@pytest.fixture()
def locked_app(client):
    auth.set_password(PASSWORD)
    return client


def test_everything_is_open_until_a_password_is_set(client):
    assert client.get("/auth/status").json() == {"enabled": False, "signed_in": True}
    assert client.get("/papers").status_code == 200
    assert client.get("/summary").status_code == 200


def test_password_is_stored_only_as_a_hash(client):
    auth.set_password(PASSWORD)
    raw = (get_settings().data_dir / "auth.json").read_text()
    assert PASSWORD not in raw
    assert set(json.loads(raw)) == {"salt", "hash", "secret"}
    assert oct((get_settings().data_dir / "auth.json").stat().st_mode & 0o777) == "0o600"


def test_short_passwords_are_refused(client):
    with pytest.raises(ValueError, match="at least 8"):
        auth.set_password("short")
    assert not auth.is_enabled()


def test_data_routes_need_sign_in_but_the_page_and_health_do_not(locked_app):
    for path in ("/papers", "/summary", "/backups", "/export", "/docs", "/openapi.json"):
        res = locked_app.get(path)
        assert res.status_code == 401, path
        assert res.json()["detail"]["code"] == "login_required"
    upload = {"file": ("a.pdf", b"x", "application/pdf")}
    assert locked_app.post("/papers", files=upload).status_code == 401
    assert locked_app.get("/health").status_code == 200
    assert locked_app.get("/auth/status").json() == {"enabled": True, "signed_in": False}


def test_wrong_password_is_refused_and_right_one_opens_the_app(locked_app):
    wrong = locked_app.post("/auth/login", json={"password": "nope nope nope"})
    assert wrong.status_code == 401 and wrong.json()["detail"]["code"] == "wrong_password"
    assert locked_app.get("/papers").status_code == 401

    ok = locked_app.post("/auth/login", json={"password": PASSWORD})
    assert ok.status_code == 200
    cookie = ok.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
    assert locked_app.get("/papers").status_code == 200
    assert locked_app.get("/auth/status").json()["signed_in"] is True


def test_logout_closes_the_app_again(locked_app):
    locked_app.post("/auth/login", json={"password": PASSWORD})
    locked_app.post("/auth/logout")
    assert locked_app.get("/papers").status_code == 401


def test_cookie_is_marked_secure_over_https(locked_app):
    res = locked_app.post(
        "/auth/login", json={"password": PASSWORD}, headers={"x-forwarded-proto": "https"}
    )
    assert "secure" in res.headers["set-cookie"].lower()


def test_five_wrong_guesses_lock_out_even_the_right_password(locked_app):
    for _ in range(auth.MAX_FAILS):
        locked_app.post("/auth/login", json={"password": "wrong wrong wrong"})
    locked = locked_app.post("/auth/login", json={"password": PASSWORD})
    assert locked.status_code == 429 and locked.json()["detail"]["code"] == "too_many_attempts"
    for key in auth._failures:
        auth._failures[key] = [time.time() - auth.LOCK_SECONDS - 1]
    assert locked_app.post("/auth/login", json={"password": PASSWORD}).status_code == 200


def test_forged_expired_and_old_cookies_are_rejected(locked_app):
    locked_app.cookies.set(auth.COOKIE, "9999999999.deadbeef")
    assert locked_app.get("/papers").status_code == 401
    past = int(time.time()) - 10
    data = json.loads((get_settings().data_dir / "auth.json").read_text())
    locked_app.cookies.set(auth.COOKIE, f"{past}.{auth._sign(data['secret'], past)}")
    assert locked_app.get("/papers").status_code == 401
    locked_app.cookies.set(auth.COOKIE, "garbage")
    assert locked_app.get("/papers").status_code == 401


def test_changing_the_password_signs_everyone_out(locked_app):
    locked_app.post("/auth/login", json={"password": PASSWORD})
    assert locked_app.get("/papers").status_code == 200
    auth.set_password("a brand new password")
    assert locked_app.get("/papers").status_code == 401
    assert locked_app.post("/auth/login", json={"password": PASSWORD}).status_code == 401
    new = {"password": "a brand new password"}
    assert locked_app.post("/auth/login", json=new).status_code == 200


def test_removing_the_password_opens_the_app_again(locked_app):
    auth.remove_password()
    assert locked_app.get("/papers").status_code == 200
