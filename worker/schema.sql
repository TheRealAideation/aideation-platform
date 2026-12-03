-- Aideation access service (Cloudflare D1, which is SQLite). Apply with:
--   npx wrangler d1 execute aideation-access --remote --file schema.sql
-- Safe to run again: every statement is IF NOT EXISTS.

CREATE TABLE IF NOT EXISTS admins (
  username     TEXT PRIMARY KEY,
  pw_hash      TEXT NOT NULL,            -- PBKDF2-SHA256, base64
  pw_salt      TEXT NOT NULL,            -- base64
  pw_iter      INTEGER NOT NULL,
  created_at   TEXT NOT NULL,
  created_by   TEXT,
  misses       INTEGER NOT NULL DEFAULT 0,
  locked_until TEXT
);

-- Admin sign-ins. Only a SHA-256 of each token is kept, so a copy of the database can't be used to sign in.
CREATE TABLE IF NOT EXISTS sessions (
  token_hash TEXT PRIMARY KEY,
  username   TEXT NOT NULL,
  expires_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS invites (
  code         TEXT PRIMARY KEY,         -- as shown, e.g. ABCD-EFGH-JKLM
  label        TEXT NOT NULL,            -- who or what it's for
  unlocks      TEXT NOT NULL DEFAULT 'instructor-guide',
  created_at   TEXT NOT NULL,
  created_by   TEXT NOT NULL,
  expires_on   TEXT,                     -- last day it works, YYYY-MM-DD (UTC)
  revoked_at   TEXT,
  revoked_by   TEXT,
  uses         INTEGER NOT NULL DEFAULT 0,
  last_used_at TEXT
);

CREATE TABLE IF NOT EXISTS audit (
  id     INTEGER PRIMARY KEY AUTOINCREMENT,
  at     TEXT NOT NULL,
  who    TEXT,
  action TEXT NOT NULL,
  detail TEXT
);

-- Wrong invite codes, for rate limiting. Keeps a hash of the visitor's address, never the address itself.
CREATE TABLE IF NOT EXISTS attempts (
  ip_hash TEXT NOT NULL,
  at      TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS attempts_by_ip ON attempts (ip_hash, at);
