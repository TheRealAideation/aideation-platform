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

-- ── learner accounts (accounts.js) ──
CREATE TABLE IF NOT EXISTS users (
  id            TEXT PRIMARY KEY,          -- random UUID
  email         TEXT UNIQUE,               -- verified by GitHub or Google; links the two
  name          TEXT,
  avatar        TEXT,
  role          TEXT NOT NULL DEFAULT 'explorer',   -- student, explorer or instructor (as they joined)
  status        TEXT NOT NULL DEFAULT 'active',     -- instructors start 'pending' (approved by hand)
  course        TEXT,
  created_at    TEXT NOT NULL,
  last_login_at TEXT
);

-- Which GitHub or Google account signs in as which user.
CREATE TABLE IF NOT EXISTS identities (
  provider   TEXT NOT NULL,
  subject    TEXT NOT NULL,               -- the provider's id for them
  user_id    TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (provider, subject)
);

CREATE TABLE IF NOT EXISTS user_sessions (
  token_hash TEXT PRIMARY KEY,            -- SHA-256 of the token
  user_id    TEXT NOT NULL,
  expires_at TEXT NOT NULL
);

-- A sign-in in progress (10 minutes), and the one-time code that hands the finished sign-in to the page (2 minutes).
CREATE TABLE IF NOT EXISTS oauth_states (
  state TEXT PRIMARY KEY, provider TEXT NOT NULL, verifier TEXT, return_to TEXT NOT NULL,
  intent TEXT, role TEXT, course TEXT, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS handoffs (
  code_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL, expires_at TEXT NOT NULL
);

-- Saved progress: the same keys the site keeps in the browser (see curriculum/progress_store.py).
CREATE TABLE IF NOT EXISTS progress (
  user_id    TEXT NOT NULL,
  key        TEXT NOT NULL,
  value      TEXT NOT NULL,               -- JSON
  updated_at TEXT NOT NULL,
  PRIMARY KEY (user_id, key)
);

-- "Book a conversation" notes.
CREATE TABLE IF NOT EXISTS interest (
  id       INTEGER PRIMARY KEY AUTOINCREMENT,
  at       TEXT NOT NULL,
  visitor  TEXT NOT NULL,                 -- hash of the sender's address, for the hourly limit
  audience TEXT, about TEXT, name TEXT NOT NULL, email TEXT NOT NULL, org TEXT, message TEXT
);

-- ── usage numbers for the admin dashboard (stats.js) ──
CREATE TABLE IF NOT EXISTS visit_days (day TEXT PRIMARY KEY, visitors INTEGER NOT NULL DEFAULT 0, views INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS visit_pages (day TEXT NOT NULL, page TEXT NOT NULL, views INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (day, page));
-- today's visitor fingerprints only (daily-salted hashes; yesterday's are deleted)
CREATE TABLE IF NOT EXISTS visitors_today (day TEXT NOT NULL, hash TEXT NOT NULL, PRIMARY KEY (day, hash));
CREATE TABLE IF NOT EXISTS member_days (user_id TEXT NOT NULL, day TEXT NOT NULL, PRIMARY KEY (user_id, day));
CREATE TABLE IF NOT EXISTS unlock_days (day TEXT PRIMARY KEY, unlocks INTEGER NOT NULL DEFAULT 0);
