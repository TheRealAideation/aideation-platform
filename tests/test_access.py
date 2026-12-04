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


# ── learner accounts: GitHub and Google sign-in, progress, contact notes, usage numbers ──
def _code(page_address):
    import urllib.parse
    frag = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(page_address).fragment))
    return frag


def test_sign_in_with_github_then_google_is_one_account_with_progress(access_service, fake_oauth):
    s = access_service
    assert s.call("GET", "/status")[1]["signIn"] == {"github": True, "google": True}

    page = s.sign_in("github", intent="signup", role="student", course="csci391")
    assert page.startswith("http://127.0.0.1:9/csci391.html#aideation_signin=")
    code = _code(page)["aideation_signin"]
    status, j, _ = s.call("POST", "/auth/exchange", {"code": code})
    assert status == 200 and j["account"]["email"] == "octo@example.edu"     # the verified primary, not the old one
    assert j["account"]["role"] == "student" and j["account"]["name"] == "Octo Cat"
    assert s.call("POST", "/auth/exchange", {"code": code})[0] == 401          # the hand-off code works once
    token = j["token"]

    assert s.call("PUT", "/progress/csci391-checks", {"m1": 3}, token=token)[0] == 200
    assert s.call("PUT", "/progress/Bad%20Key", {"x": 1}, token=token)[0] == 400
    assert s.call("PUT", "/progress/csci391-last", b"not json", token=token)[0] == 400
    assert s.call("PUT", "/progress/csci391-last", "a" * (70 * 1024), token=token)[0] == 413
    assert s.call("GET", "/progress", token=token)[1] == {"csci391-checks": {"m1": 3}}
    assert s.call("GET", "/progress")[0] == 401

    # Google with the same verified email (different case) signs in to the same account, and PKCE was checked
    g = s.call("POST", "/auth/exchange", {"code": _code(s.sign_in("google"))["aideation_signin"]})[1]
    assert g["account"]["id"] == j["account"]["id"]
    assert s.call("GET", "/account", token=g["token"])[1]["account"]["providers"] == ["github", "google"]
    assert s.call("GET", "/progress", token=g["token"])[1] == {"csci391-checks": {"m1": 3}}
    assert any(n == "google" and f.get("code_verifier") for n, f in fake_oauth.seen)

    assert s.call("POST", "/account/logout", {}, token=token)[0] == 200
    assert s.call("GET", "/account", token=token)[0] == 401


def test_sign_in_refuses_strange_return_pages_and_explains_problems(access_service):
    s = access_service
    status, page = s.follow(f"{s.url}/auth/github/start?return_to=https%3A%2F%2Fevil.example%2Fsteal")
    assert status == 400 and "has to start from the Aideation site" in page
    assert s.follow(f"{s.url}/auth/gitlab/start?return_to=http%3A%2F%2F127.0.0.1%3A9%2F")[0] == 404
    status, page = s.follow(f"{s.url}/auth/github/callback?code=x&state=made-up")
    assert status == 400 and "expired" in page
    # cancelling at the provider comes back to the page with a reason
    import urllib.parse
    status, to_provider = s.follow(f"{s.url}/auth/github/start?return_to=http%3A%2F%2F127.0.0.1%3A9%2Fx.html")
    state = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(to_provider).query))["state"]
    status, back = s.follow(f"{s.url}/auth/github/callback?error=access_denied&state={state}")
    assert status == 302 and _code(back)["aideation_error"] == "Signing in with GitHub was cancelled."


def test_contact_notes_reach_the_admins(access_service, service_admin):
    s, token = access_service, service_admin[2]
    note = {"audience": "university", "about": "Piloting a course", "name": "Dr. Test", "email": "test@example.edu",
            "org": "Example U", "message": "Hello " + os.urandom(3).hex()}
    assert s.call("POST", "/interest", {**note, "email": "nope"}, ip="10.1.1.1")[0] == 400
    assert s.call("POST", "/interest", note, ip="10.1.1.1")[1] == {"ok": True}
    assert s.call("GET", "/messages")[0] == 401
    assert s.call("GET", "/messages", token=token)[1]["messages"][0]["message"] == note["message"]
    for _ in range(4):
        s.call("POST", "/interest", note, ip="10.1.1.2")
    assert s.call("POST", "/interest", note, ip="10.1.1.2")[0] == 200
    assert s.call("POST", "/interest", note, ip="10.1.1.2")[0] == 429      # five an hour from one place


def test_usage_numbers_count_visits_without_cookies_and_active_members(access_service, service_admin):
    s, token = access_service, service_admin[2]
    before = s.call("GET", "/stats?days=7", token=token)[1]
    site = "http://127.0.0.1:8000"
    for path in ("/aideation-platform/index.html", "/aideation-platform/csci391.html", "/aideation-platform/csci391.html"):
        assert s.call("POST", "/hit", {"path": path}, origin=site, ip="10.2.2.2")[0] == 204
    s.call("POST", "/hit", {"path": "/index.html"}, origin=site, ip="10.2.2.3")
    s.call("POST", "/hit", {"path": "/index.html"}, origin="https://evil.example", ip="10.2.2.4")   # not our site: ignored
    after = s.call("GET", "/stats?days=7", token=token)[1]
    assert after["visits"]["today"] - before["visits"]["today"] == 2
    assert after["visits"]["viewsToday"] - before["visits"]["viewsToday"] == 4
    pages = {p["page"]: p["views"] for p in after["topPages"]}
    assert pages["csci391.html"] >= 2 and pages["index.html"] >= 2
    assert len(after["series"]) == 7 and after["series"][-1]["day"] == after["today"]
    assert after["members"]["mau"] >= 1 and after["members"]["total"] >= 1        # Octo used their account today
    assert after["guide"]["unlocks"] >= 2
    assert s.call("GET", "/stats")[0] == 401
    users = s.call("GET", "/users", token=token)[1]["users"]
    assert any(u["email"] == "octo@example.edu" and u["providers"] == "github, google" for u in users)
