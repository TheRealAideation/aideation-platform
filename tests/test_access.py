"""The access service (worker/) and the pages that use it: admin.html and the instructor's guide gate."""
import base64
import json
import os
import re

import pytest

from conftest import ROOT, read

ORIGIN = "https://therealaideation.github.io"


# ── the pages ──
def test_admin_page_is_built_and_holds_no_secrets():
    import catalog
    page = read("admin.html")
    assert '<meta name="robots" content="noindex, nofollow">' in page
    assert f"var API = {json.dumps(catalog.ACCESS_API.rstrip('/'))}," in page
    for name in ("access_key.txt", "access_setup_code.txt", "guide_password.txt"):
        path = os.path.join(ROOT, "curriculum", "private", name)
        if os.path.exists(path):
            secret = open(path, encoding="utf8").read().strip()
            assert secret not in page and secret not in read("instructor-guide.html")


def test_published_gate_matches_the_configured_service():
    import catalog
    assert f"API = {json.dumps(catalog.ACCESS_API.rstrip('/'))}," in read("instructor-guide.html")


def test_the_service_key_opens_the_guide_only_when_a_service_is_configured(monkeypatch):
    pytest.importorskip("cryptography")
    import guide_lock as GL
    raw = os.urandom(32)
    monkeypatch.setenv("AIDEATION_ACCESS_KEY", base64.b64encode(raw).decode())
    monkeypatch.setenv("CSCI391_GUIDE_PASSWORD", "test-master-" + os.urandom(4).hex())
    monkeypatch.setattr(GL, "active_invites", lambda: [])
    secret_html = "<h1>Answer key " + os.urandom(4).hex() + "</h1>"

    page = GL.locked_page(secret_html, "Guide", api="https://aideation-access.example.workers.dev/")
    assert 'API = "https://aideation-access.example.workers.dev",' in page
    assert secret_html not in page
    blob = GL.read_blob(page)
    assert GL.decrypt_with_key(blob, raw) == secret_html
    assert GL.decrypt(blob, os.environ["CSCI391_GUIDE_PASSWORD"]) == secret_html
    assert GL.decrypt_with_key(blob, os.urandom(32)) is None

    off = GL.locked_page(secret_html, "Guide", api="")
    assert 'API = "",' in off
    assert GL.decrypt_with_key(GL.read_blob(off), raw) is None


def test_worker_and_python_agree_on_the_code_alphabet():
    import admin_db
    js = open(os.path.join(ROOT, "worker", "src", "index.js"), encoding="utf8").read()
    assert f'const ALPHABET = "{admin_db.ALPHABET}"' in js
    gate = open(os.path.join(ROOT, "curriculum", "guide_lock.py"), encoding="utf8").read()
    allowed = set(re.search(r"\^\[([^\]]+)\]\{12\}\$", gate).group(1).replace("A-H", "ABCDEFGH")
                  .replace("J-N", "JKLMN").replace("P-Z", "PQRSTUVWXYZ").replace("2-9", "23456789"))
    assert allowed == set(admin_db.ALPHABET)


# ── the service itself (runs it with wrangler) ──
def test_setup_needs_the_setup_code_and_happens_once(access_service):
    s = access_service
    assert s.call("GET", "/status")[1]["hasAdmins"] is False
    status, body, _ = s.call("POST", "/setup", {"setupCode": "WRONG", "username": "eve", "password": "x" * 20})
    assert status == 403
    assert s.call("GET", "/status")[1]["hasAdmins"] is False


def test_admin_endpoints_need_a_sign_in(access_service, service_admin):
    s = access_service
    for method, path in (("GET", "/invites"), ("POST", "/invites"), ("POST", "/invites/revoke"), ("GET", "/admins"),
                         ("POST", "/admins"), ("GET", "/audit"), ("GET", "/me")):
        assert s.call(method, path, {} if method == "POST" else None)[0] == 401, path
        assert s.call(method, path, {} if method == "POST" else None, token="made-up")[0] == 401, path
    assert s.call("POST", "/setup", {"setupCode": s.setup_code, "username": "eve", "password": "x" * 20})[0] == 409
    assert s.call("GET", "/me", token=service_admin[2])[1] == {"username": "ada"}


def test_codes_unlock_until_revoked_and_count_their_uses(access_service, service_admin):
    s, (_, _, token) = access_service, service_admin
    status, made, _ = s.call("POST", "/invites", {"label": "UM test", "count": 3, "expires": "2099-12-31"}, token=token)
    assert status == 200 and len(made["codes"]) == 3 and len(set(made["codes"])) == 3
    assert all(re.fullmatch(r"[A-HJ-NP-Z2-9]{4}(-[A-HJ-NP-Z2-9]{4}){2}", c) for c in made["codes"])
    code = made["codes"][0]

    status, body, _ = s.call("POST", "/unlock", {"code": code.lower().replace("-", " ")}, ip="10.0.0.1")
    assert status == 200 and body["key"] == s.access_key
    assert s.call("POST", "/unlock", {"code": "AAAA-BBBB-CCCC"}, ip="10.0.0.1")[0] == 401

    listed = {r["code"]: r for r in s.call("GET", "/invites", token=token)[1]["invites"]}
    assert listed[code]["uses"] == 1 and listed[code]["status"] == "active" and listed[code]["created_by"] == "ada"

    assert s.call("POST", "/invites/revoke", {"code": code.replace("-", "")}, token=token)[1] == {"revoked": code}
    assert s.call("POST", "/unlock", {"code": code}, ip="10.0.0.1")[0] == 401
    assert s.call("POST", "/invites/revoke", {"code": code}, token=token)[0] == 404
    assert {r["code"]: r for r in s.call("GET", "/invites", token=token)[1]["invites"]}[code]["status"] == "revoked"
    assert s.call("POST", "/unlock", {"code": made["codes"][1]}, ip="10.0.0.1")[0] == 200   # the others still work

    actions = [a["action"] for a in s.call("GET", "/audit", token=token)[1]["audit"]]
    assert "create-invites" in actions and "revoke-invite" in actions


def test_invite_requests_are_checked(access_service, service_admin):
    s, token = access_service, service_admin[2]
    for bad in ({"label": "", "count": 1}, {"label": "x", "count": 0}, {"label": "x", "count": 51},
                {"label": "x", "count": 1, "expires": "next week"}, {"label": "x", "count": 1, "expires": "2001-01-01"}):
        assert s.call("POST", "/invites", bad, token=token)[0] == 400, bad


def test_admins_can_add_admins_and_wrong_passwords_lock_an_account(access_service, service_admin):
    s, token = access_service, service_admin[2]
    pw = "test-" + os.urandom(8).hex()
    assert s.call("POST", "/admins", {"username": "grace", "password": "short"}, token=token)[0] == 400
    assert s.call("POST", "/admins", {"username": "grace", "password": pw}, token=token)[1] == {"username": "grace"}
    assert s.call("POST", "/admins", {"username": "grace", "password": pw}, token=token)[0] == 409
    assert [a["username"] for a in s.call("GET", "/admins", token=token)[1]["admins"]] == ["ada", "grace"]

    status, body, _ = s.call("POST", "/login", {"username": "Grace", "password": pw})
    assert status == 200 and body["username"] == "grace"
    assert s.call("POST", "/logout", {}, token=body["token"])[0] == 200
    assert s.call("GET", "/me", token=body["token"])[0] == 401          # signing out ends the session

    for _ in range(5):
        assert s.call("POST", "/login", {"username": "grace", "password": "wrong-" + pw})[0] == 401
    assert s.call("POST", "/login", {"username": "grace", "password": pw})[0] == 429   # locked, even with the right one
    assert s.call("POST", "/login", {"username": "nobody", "password": pw})[0] == 401


def test_cors_allows_the_site_and_not_strangers(access_service):
    s = access_service
    assert s.call("GET", "/status", origin=ORIGIN)[2].get("Access-Control-Allow-Origin") == ORIGIN
    assert "Access-Control-Allow-Origin" not in s.call("GET", "/status", origin="https://evil.example")[2]


def test_too_many_wrong_codes_are_refused_for_a_while(access_service):
    s, ip = access_service, "10.9.9.9"
    statuses = [s.call("POST", "/unlock", {"code": "ZZZZ-ZZZZ-ZZZ" + str(i % 8 + 2)}, ip=ip)[0] for i in range(11)]
    assert statuses[:10] == [401] * 10 and statuses[10] == 429
    assert s.call("POST", "/unlock", {"code": "ZZZZ-ZZZZ-ZZZZ"}, ip="10.9.9.10")[0] == 401   # someone else isn't blocked
