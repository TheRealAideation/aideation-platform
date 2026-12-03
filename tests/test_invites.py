"""Invite codes: admin-only management (SQLite) and a guide that any active code - or the password - opens."""
import datetime as dt
import secrets

import pytest

pytest.importorskip("cryptography")

import admin_db as A  # noqa: E402
import guide_lock as GL  # noqa: E402


@pytest.fixture
def db(tmp_path):
    return A.connect(str(tmp_path / "admin-test.db"))


def make_pw():
    return "test-" + secrets.token_hex(8)     # generated per run; never a real password


def test_first_admin_needs_no_sign_in_but_later_ones_do(db):
    pw = make_pw()
    assert not A.has_admins(db)
    A.create_admin("Ada", pw, db=db)
    assert A.has_admins(db)
    with pytest.raises(A.AuthError):
        A.create_admin("mallory", make_pw(), db=db)            # nobody signed in
    assert A.create_admin("grace", make_pw(), by=A.sign_in("ada", pw, db), db=db) == "grace"


def test_passwords_are_hashed_and_checked(db):
    pw = make_pw()
    A.create_admin("ada", pw, db=db)
    row = db.execute("SELECT * FROM admins").fetchone()
    assert pw.encode() not in row["pw_hash"] and len(row["pw_salt"]) == 16
    with pytest.raises(A.AuthError):
        A.sign_in("ada", "wrong-" + pw, db)
    with pytest.raises(ValueError):
        A.create_admin("short", "x" * (A.MIN_PASSWORD - 1), by="ada", db=db)


def test_repeated_misses_lock_the_account(db):
    pw = make_pw()
    A.create_admin("ada", pw, db=db)
    for _ in range(A.MAX_MISSES):
        with pytest.raises(A.AuthError):
            A.sign_in("ada", "nope", db)
    with pytest.raises(A.AuthError, match="Too many"):
        A.sign_in("ada", pw, db)                               # even the right password waits out the lock


def test_invites_need_an_admin(db):
    with pytest.raises(A.AuthError):
        A.create_invites(None, "UM", 1, db=db)
    with pytest.raises(A.AuthError):
        A.create_invites("not-an-admin", "UM", 1, db=db)


def test_codes_are_readable_unique_and_tracked(db):
    A.create_admin("ada", make_pw(), db=db)
    codes = A.create_invites("ada", "UM Spring 2027", 25, db=db)
    assert len(set(codes)) == 25
    for c in codes:
        assert len(c) == 14 and c.count("-") == 2 and not set(c.replace("-", "")) - set(A.ALPHABET)
    assert sorted(A.active_codes(db)) == sorted(codes)
    assert {r["label"] for r in A.list_invites("ada", db)} == {"UM Spring 2027"}
    assert any(r["action"] == "create-invites" for r in A.audit("ada", db=db))


def test_revoked_and_expired_codes_stop_counting(db):
    A.create_admin("ada", make_pw(), db=db)
    keep, drop = A.create_invites("ada", "UM", 2, db=db)
    old = A.create_invites("ada", "Last year", 1, expires=(dt.date.today() - dt.timedelta(days=1)).isoformat(), db=db)[0]
    assert A.revoke_invite("ada", drop.lower().replace("-", " "), db=db)    # typed any which way
    status = {r["code"]: r["status"] for r in A.list_invites("ada", db)}
    assert status == {keep: "active", drop: "revoked", old: "expired"}
    assert A.active_codes(db) == [keep]


def test_any_active_code_or_the_password_opens_the_page_and_nothing_else_does(db):
    A.create_admin("ada", make_pw(), db=db)
    one, two = A.create_invites("ada", "UM", 2, db=db)
    master = make_pw()
    blob = GL.encrypt("<p>guide</p>", [master, one, two])
    assert len(blob["keys"]) == 3
    for secret in (master, one, two.lower().replace("-", "")):
        assert GL.decrypt(blob, secret) == "<p>guide</p>"
    assert GL.decrypt(blob, A.new_code()) is None
    # revoke, rebuild: that code no longer opens it, the others still do
    A.revoke_invite("ada", two, db=db)
    blob = GL.encrypt("<p>guide</p>", [master] + A.active_codes(db))
    assert GL.decrypt(blob, two) is None and GL.decrypt(blob, one) == "<p>guide</p>"


def test_published_page_names_no_codes(db):
    A.create_admin("ada", make_pw(), db=db)
    codes = A.create_invites("ada", "UM", 3, db=db)
    page = GL.GATE.replace("__DATA__", __import__("json").dumps(GL.encrypt("<p>guide</p>", [make_pw()] + codes)))
    for c in codes:
        assert c not in page and GL.normalize(c) not in page
