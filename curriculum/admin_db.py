"""The admin database: admin accounts, invite codes, and an audit log (SQLite, for now).

The file lives at curriculum/private/aideation.db - gitignored, so it never reaches GitHub. Override the location
with the AIDEATION_DB environment variable (the tests use a throwaway file).

Everything else talks to this module only through the functions below, so the store can move to the Aideation
accounts service (Postgres behind an API) later without changing the admin tool or the build:

    has_admins()                         -> bool
    create_admin(username, password, by=None)   the first admin needs no sign-in; later ones need `by` (a signed-in admin)
    sign_in(username, password)          -> username, or raises AuthError (locks for 15 minutes after 5 misses)
    create_invites(by, label, count=1, expires=None)  -> [code, ...]
    list_invites(by)                     -> [dict, ...]
    revoke_invite(by, code)              -> bool
    active_codes()                       -> [code, ...]   what the build wraps the guide's key for
    audit(by=None, limit=50)             -> recent actions

Passwords are stored only as salted scrypt hashes. Invite codes are stored as typed: an admin has to be able to
read them back to share them. Anyone who can read this file can read the codes, so it stays on the admin's machine.
"""
import datetime as dt
import hashlib
import hmac
import os
import secrets
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("AIDEATION_DB") or os.path.join(HERE, "private", "aideation.db")

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # no 0/O or 1/I: easy to read aloud and type
MAX_MISSES, LOCK_MINUTES, MIN_PASSWORD = 5, 15, 12
SCRYPT = {"n": 2 ** 15, "r": 8, "p": 1, "maxmem": 64 * 1024 * 1024}

SCHEMA = """
CREATE TABLE IF NOT EXISTS admins (
  username TEXT PRIMARY KEY, pw_hash BLOB NOT NULL, pw_salt BLOB NOT NULL,
  created_at TEXT NOT NULL, created_by TEXT, misses INTEGER NOT NULL DEFAULT 0, locked_until TEXT);
CREATE TABLE IF NOT EXISTS invites (
  code TEXT PRIMARY KEY, label TEXT NOT NULL, unlocks TEXT NOT NULL DEFAULT 'instructor-guide',
  created_at TEXT NOT NULL, created_by TEXT NOT NULL, expires_on TEXT, revoked_at TEXT, revoked_by TEXT);
CREATE TABLE IF NOT EXISTS audit (
  id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL, who TEXT, action TEXT NOT NULL, detail TEXT);
"""


class AuthError(Exception):
    pass


def now():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def connect(path=None):
    path = path or os.environ.get("AIDEATION_DB") or DB_PATH
    os.makedirs(os.path.dirname(path), exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def _log(db, who, action, detail=""):
    db.execute("INSERT INTO audit (at, who, action, detail) VALUES (?, ?, ?, ?)", (now(), who, action, detail))


def _hash(password, salt):
    return hashlib.scrypt(password.encode("utf8"), salt=salt, dklen=32, **SCRYPT)


def _require_admin(db, by):
    if not by or not db.execute("SELECT 1 FROM admins WHERE username = ?", (by,)).fetchone():
        raise AuthError("Sign in as an admin first.")


# ── admins ──
def has_admins(db=None):
    db = db or connect()
    return db.execute("SELECT COUNT(*) FROM admins").fetchone()[0] > 0


def create_admin(username, password, by=None, db=None):
    db = db or connect()
    username = username.strip().lower()
    if not username or len(password) < MIN_PASSWORD:
        raise ValueError(f"Choose a username and a password of at least {MIN_PASSWORD} characters.")
    if has_admins(db):
        _require_admin(db, by)                 # only the very first admin can be created without signing in
    if db.execute("SELECT 1 FROM admins WHERE username = ?", (username,)).fetchone():
        raise ValueError(f"There is already an admin called {username}.")
    salt = secrets.token_bytes(16)
    with db:
        db.execute("INSERT INTO admins (username, pw_hash, pw_salt, created_at, created_by) VALUES (?, ?, ?, ?, ?)",
                   (username, _hash(password, salt), salt, now(), by))
        _log(db, by or username, "create-admin", username)
    return username


def sign_in(username, password, db=None):
    db = db or connect()
    username = (username or "").strip().lower()
    row = db.execute("SELECT * FROM admins WHERE username = ?", (username,)).fetchone()
    if row and row["locked_until"] and row["locked_until"] > now():
        with db:
            _log(db, username, "sign-in-locked")
        raise AuthError(f"Too many wrong passwords. Try again after {row['locked_until'][11:16]} UTC.")
    ok = bool(row) and hmac.compare_digest(_hash(password, row["pw_salt"]), row["pw_hash"])
    with db:
        if ok:
            db.execute("UPDATE admins SET misses = 0, locked_until = NULL WHERE username = ?", (username,))
            _log(db, username, "sign-in")
        else:
            if row:
                misses = row["misses"] + 1
                until = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=LOCK_MINUTES)).replace(microsecond=0).isoformat() \
                    if misses >= MAX_MISSES else None
                db.execute("UPDATE admins SET misses = ?, locked_until = ? WHERE username = ?",
                           (0 if until else misses, until, username))
            _log(db, username or None, "sign-in-failed")
    if not ok:
        raise AuthError("That username or password is not right.")
    return username


# ── invite codes ──
def new_code(groups=3, size=4):
    return "-".join("".join(secrets.choice(ALPHABET) for _ in range(size)) for _ in range(groups))


def create_invites(by, label, count=1, expires=None, db=None):
    """count new codes for `label` (who they're for), optionally valid through `expires` (YYYY-MM-DD)."""
    db = db or connect()
    _require_admin(db, by)
    if not label.strip():
        raise ValueError("Give the codes a label: who or what they're for.")
    if expires:
        dt.date.fromisoformat(expires)          # raises on a bad date
    codes = []
    with db:
        while len(codes) < count:
            code = new_code()
            if db.execute("SELECT 1 FROM invites WHERE code = ?", (code,)).fetchone():
                continue
            db.execute("INSERT INTO invites (code, label, created_at, created_by, expires_on) VALUES (?, ?, ?, ?, ?)",
                       (code, label.strip(), now(), by, expires))
            codes.append(code)
        _log(db, by, "create-invites", f"{count} for {label.strip()}" + (f", until {expires}" if expires else ""))
    return codes


def _status(row, today):
    if row["revoked_at"]:
        return "revoked"
    if row["expires_on"] and row["expires_on"] < today:
        return "expired"
    return "active"


def list_invites(by, db=None):
    db = db or connect()
    _require_admin(db, by)
    today = dt.date.today().isoformat()
    rows = db.execute("SELECT * FROM invites ORDER BY created_at DESC, code").fetchall()
    return [{**dict(r), "status": _status(r, today)} for r in rows]


def revoke_invite(by, code, db=None):
    import guide_lock
    db = db or connect()
    _require_admin(db, by)
    want = guide_lock.normalize(code)
    for r in db.execute("SELECT code FROM invites WHERE revoked_at IS NULL").fetchall():
        if guide_lock.normalize(r["code"]) == want:
            with db:
                db.execute("UPDATE invites SET revoked_at = ?, revoked_by = ? WHERE code = ?", (now(), by, r["code"]))
                _log(db, by, "revoke-invite", r["code"])
            return True
    return False


def active_codes(db=None):
    """No sign-in: the build reads this to decide which codes can open the guide."""
    db = db or connect()
    today = dt.date.today().isoformat()
    return [r["code"] for r in db.execute("SELECT * FROM invites").fetchall() if _status(r, today) == "active"]


def audit(by=None, limit=50, db=None):
    db = db or connect()
    _require_admin(db, by)
    return [dict(r) for r in db.execute("SELECT * FROM audit ORDER BY id DESC LIMIT ?", (limit,)).fetchall()]
