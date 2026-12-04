// Aideation access service: admin accounts, invite codes, unlocking the instructor's guide, and learner accounts
// (sign in with GitHub or Google, saved progress, contact notes: see accounts.js).
// A Cloudflare Worker with a D1 (SQLite) database. See ../README.md for setup.
//
// The guide on GitHub Pages is encrypted. Its page holds the guide's key wrapped several ways: once for the master
// password (opened in the browser, no server needed) and once for ACCESS_KEY, a secret only this Worker knows.
// When someone types an invite code, the page asks POST /unlock; if the code is active this returns ACCESS_KEY, and
// the page opens the guide with it. So a new code works the moment it's created, and a revoked one stops at once.
//
// Bindings: DB (D1). Secrets: ACCESS_KEY (base64, 32 bytes), SETUP_CODE (needed once, to create the first admin).
// Vars: ALLOWED_ORIGINS (comma-separated sites allowed to call this), PBKDF2_ITERATIONS (optional).
// Learner sign-in adds GITHUB_/GOOGLE_CLIENT_ID and _SECRET (accounts.js).

import { HttpError, one, all, run, log, now, inMinutes, today, normalize, same, sha256, newToken, bearer, b64, unb64,
         enc, allowedOrigin, visitor } from "./util.js";
import * as accounts from "./accounts.js";
import * as usage from "./stats.js";

export { normalize, HttpError };

const ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"; // no 0/O or 1/I
const SESSION_HOURS = 8;
const MAX_MISSES = 5, LOCK_MINUTES = 15, MIN_PASSWORD = 12;
const UNLOCK_TRIES = 10, UNLOCK_WINDOW_MINUTES = 15;
const MAX_CODES = 50;

function iterations(env) {
  const n = Number(env.PBKDF2_ITERATIONS || 100000);   // 100,000 is the most Workers allows
  return Math.min(Math.max(n, 10000), 100000);
}

async function hashPassword(password, salt, iter) {
  const base = await crypto.subtle.importKey("raw", enc.encode(password), "PBKDF2", false, ["deriveBits"]);
  return b64(await crypto.subtle.deriveBits({ name: "PBKDF2", salt, iterations: iter, hash: "SHA-256" }, base, 256));
}

export function newCode() {
  const r = crypto.getRandomValues(new Uint8Array(12));
  let s = "";
  for (let i = 0; i < 12; i++) s += (i && i % 4 === 0 ? "-" : "") + ALPHABET[r[i] & 31];   // 32 letters: no bias
  return s;
}

function status(row, day) {
  if (row.revoked_at) return "revoked";
  if (row.expires_on && row.expires_on < day) return "expired";
  return "active";
}

// ── admins and sign-in ──
const hasAdmins = async (env) => (await one(env, "SELECT COUNT(*) AS n FROM admins")).n > 0;

async function createAdmin(env, username, password, by) {
  username = String(username ?? "").trim().toLowerCase();
  if (!/^[a-z0-9._-]{2,40}$/.test(username))
    throw new HttpError(400, "Choose a username of 2 to 40 letters, digits, dots, dashes or underscores.");
  if (String(password ?? "").length < MIN_PASSWORD)
    throw new HttpError(400, `Choose a password of at least ${MIN_PASSWORD} characters.`);
  if (await one(env, "SELECT 1 AS x FROM admins WHERE username = ?", username))
    throw new HttpError(409, `There is already an admin called ${username}.`);
  const salt = crypto.getRandomValues(new Uint8Array(16)), iter = iterations(env);
  await run(env, "INSERT INTO admins (username, pw_hash, pw_salt, pw_iter, created_at, created_by) VALUES (?, ?, ?, ?, ?, ?)",
    username, await hashPassword(String(password), salt, iter), b64(salt), iter, now(), by);
  await log(env, by || username, "create-admin", username);
  return username;
}

async function newSession(env, username) {
  const token = newToken(), expires = inMinutes(SESSION_HOURS * 60);
  await run(env, "DELETE FROM sessions WHERE expires_at < ?", now());
  await run(env, "INSERT INTO sessions (token_hash, username, expires_at) VALUES (?, ?, ?)", await sha256(token), username, expires);
  return { username, token, expires };
}

async function setup(env, body) {
  if (!env.SETUP_CODE) throw new HttpError(503, "Setup isn't configured on the server.");
  if (await hasAdmins(env)) throw new HttpError(409, "An admin already exists. Sign in instead.");
  if (!same(normalize(body.setupCode), normalize(env.SETUP_CODE))) {
    await log(env, null, "setup-failed");
    throw new HttpError(403, "That setup code is not right.");
  }
  return newSession(env, await createAdmin(env, body.username, body.password, null));
}

async function signIn(env, body) {
  const username = String(body.username ?? "").trim().toLowerCase();
  const row = username && await one(env, "SELECT * FROM admins WHERE username = ?", username);
  if (row && row.locked_until && row.locked_until > now()) {
    await log(env, username, "sign-in-locked");
    throw new HttpError(429, `Too many wrong passwords. Try again after ${row.locked_until.slice(11, 16)} UTC.`);
  }
  const password = String(body.password ?? "");
  const ok = row
    ? same(await hashPassword(password, unb64(row.pw_salt), row.pw_iter), row.pw_hash)
    : (await hashPassword(password, new Uint8Array(16), iterations(env)), false);   // same work either way
  if (!ok) {
    if (row) {
      const misses = row.misses + 1, until = misses >= MAX_MISSES ? inMinutes(LOCK_MINUTES) : null;
      await run(env, "UPDATE admins SET misses = ?, locked_until = ? WHERE username = ?", until ? 0 : misses, until, username);
    }
    await log(env, username || null, "sign-in-failed");
    throw new HttpError(401, "That username or password is not right.");
  }
  await run(env, "UPDATE admins SET misses = 0, locked_until = NULL WHERE username = ?", username);
  await log(env, username, "sign-in");
  return newSession(env, username);
}

async function signedIn(env, req) {
  const t = bearer(req);
  if (!t) throw new HttpError(401, "Sign in as an admin first.");
  const row = await one(env,
    "SELECT s.username FROM sessions s JOIN admins a ON a.username = s.username WHERE s.token_hash = ? AND s.expires_at > ?",
    await sha256(t), now());
  if (!row) throw new HttpError(401, "Your sign-in has expired. Sign in again.");
  return row.username;
}

async function signOut(env, req) {
  const t = bearer(req);
  if (t) await run(env, "DELETE FROM sessions WHERE token_hash = ?", await sha256(t));
  return { ok: true };
}

// ── invite codes ──
async function listInvites(env) {
  const day = today();
  return { invites: (await all(env, "SELECT * FROM invites ORDER BY created_at DESC, code")).map((r) => ({ ...r, status: status(r, day) })) };
}

async function createInvites(env, by, body) {
  const label = String(body.label ?? "").trim();
  const count = Number(body.count ?? 1);
  const expires = body.expires ? String(body.expires) : null;
  if (!label || label.length > 120) throw new HttpError(400, "Give the codes a label (who or what they're for), up to 120 characters.");
  if (!Number.isInteger(count) || count < 1 || count > MAX_CODES) throw new HttpError(400, `Make between 1 and ${MAX_CODES} codes at a time.`);
  if (expires && (!/^\d{4}-\d{2}-\d{2}$/.test(expires) || Number.isNaN(Date.parse(expires + "T00:00:00Z"))))
    throw new HttpError(400, "Give the last day as YYYY-MM-DD.");
  if (expires && expires < today()) throw new HttpError(400, "That last day has already passed.");
  const codes = [], at = now();
  while (codes.length < count) {
    const code = newCode();
    if (await one(env, "SELECT 1 AS x FROM invites WHERE code = ?", code)) continue;
    await run(env, "INSERT INTO invites (code, label, created_at, created_by, expires_on) VALUES (?, ?, ?, ?, ?)", code, label, at, by, expires);
    codes.push(code);
  }
  await log(env, by, "create-invites", `${count} for ${label}` + (expires ? `, until ${expires}` : ""));
  return { codes, label, expires };
}

async function revokeInvite(env, by, body) {
  const row = await one(env, "SELECT code FROM invites WHERE revoked_at IS NULL AND replace(code, '-', '') = ?", normalize(body.code));
  if (!row) throw new HttpError(404, "No active code matches that.");
  await run(env, "UPDATE invites SET revoked_at = ?, revoked_by = ? WHERE code = ?", now(), by, row.code);
  await log(env, by, "revoke-invite", row.code);
  return { revoked: row.code };
}

async function unlock(env, req, body) {
  if (!env.ACCESS_KEY) throw new HttpError(503, "The guide can't be unlocked with codes right now.");
  const ipHash = await visitor(req);
  const tries = await one(env, "SELECT COUNT(*) AS n FROM attempts WHERE ip_hash = ? AND at > ?", ipHash, inMinutes(-UNLOCK_WINDOW_MINUTES));
  if (tries.n >= UNLOCK_TRIES) throw new HttpError(429, `Too many wrong codes. Try again in ${UNLOCK_WINDOW_MINUTES} minutes.`);
  const want = normalize(body.code);
  const row = /^[A-Z2-9]{12}$/.test(want) ? await one(env, "SELECT * FROM invites WHERE replace(code, '-', '') = ?", want) : null;
  if (!row || status(row, today()) !== "active") {
    await run(env, "INSERT INTO attempts (ip_hash, at) VALUES (?, ?)", ipHash, now());
    await run(env, "DELETE FROM attempts WHERE at < ?", inMinutes(-24 * 60));
    throw new HttpError(401, "That code is not right, or it has expired.");
  }
  await run(env, "UPDATE invites SET uses = uses + 1, last_used_at = ? WHERE code = ?", now(), row.code);
  await usage.guideUnlocked(env);
  return { key: env.ACCESS_KEY };
}

// ── HTTP ──
function corsHeaders(env, origin) {
  return {
    ...(allowedOrigin(env, origin) ? { "Access-Control-Allow-Origin": origin } : {}),
    "Vary": "Origin",
    "Access-Control-Allow-Methods": "GET, POST, PUT, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Authorization",
    "Access-Control-Max-Age": "86400",
  };
}

// Sign-in pages are opened by the browser, not called by a script: explain problems in a page.
function page(err, raw) {
  if (!err) console.error(raw && raw.stack || raw);
  const msg = (err ? err.message : "Something went wrong while signing in.").replace(/[<>&"]/g, "");
  return new Response(`<!DOCTYPE html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sign-in problem</title><body style="font-family:system-ui,sans-serif;max-width:520px;margin:15vh auto;padding:0 16px;color:#1b2533">
<h1 style="font-size:22px">Sign-in didn't work</h1><p>${msg}</p>
<p><a href="https://therealaideation.github.io/aideation-platform/">Back to Aideation</a></p></body>`,
    { status: err ? err.status : 500, headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" } });
}

const json = (data, statusCode, headers) => new Response(JSON.stringify(data), {
  status: statusCode,
  headers: { ...headers, "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" },
});

export default {
  async fetch(req, env) {
    const cors = corsHeaders(env, req.headers.get("Origin"));
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });
    try {
      const path = new URL(req.url).pathname.replace(/\/+$/, "") || "/";
      const auth = /^\/auth\/([a-z]+)\/(start|callback)$/.exec(path);
      if (req.method === "GET" && auth) {
        try {
          return await (auth[2] === "start" ? accounts.start(env, req, auth[1]) : accounts.callback(env, req, auth[1]));
        } catch (e) {
          return page(e instanceof HttpError ? e : null, e);
        }
      }
      const progressKey = /^\/progress\/([^/]+)$/.exec(path);
      if (req.method === "PUT" && progressKey) return json(await accounts.putProgress(env, req, decodeURIComponent(progressKey[1])), 200, cors);
      const body = req.method === "POST" ? await req.json().catch(() => ({})) : {};
      const route = `${req.method} ${path}`;
      let out;
      switch (route) {
        case "GET /status":
          out = { ok: true, hasAdmins: await hasAdmins(env), codes: !!env.ACCESS_KEY, signIn: accounts.providerStatus(env) };
          break;
        case "POST /auth/exchange": out = await accounts.exchange(env, body); break;
        case "GET /account": out = await accounts.me(env, req); break;
        case "POST /account/logout": out = await accounts.signOut(env, req); break;
        case "GET /progress": out = await accounts.getProgress(env, req); break;
        case "POST /interest": out = await accounts.interest(env, req, body); break;
        case "POST /hit": await usage.hit(env, req, body); return new Response(null, { status: 204, headers: cors });
        case "GET /stats": await signedIn(env, req); out = await usage.stats(env, new URL(req.url)); break;
        case "GET /users": await signedIn(env, req); out = await accounts.listUsers(env); break;
        case "GET /messages": await signedIn(env, req); out = await accounts.listInterest(env); break;
        case "POST /setup": out = await setup(env, body); break;
        case "POST /login": out = await signIn(env, body); break;
        case "POST /logout": out = await signOut(env, req); break;
        case "POST /unlock": out = await unlock(env, req, body); break;
        case "GET /me": out = { username: await signedIn(env, req) }; break;
        case "GET /invites": await signedIn(env, req); out = await listInvites(env); break;
        case "POST /invites": out = await createInvites(env, await signedIn(env, req), body); break;
        case "POST /invites/revoke": out = await revokeInvite(env, await signedIn(env, req), body); break;
        case "GET /admins":
          await signedIn(env, req);
          out = { admins: await all(env, "SELECT username, created_at, created_by FROM admins ORDER BY created_at, username") };
          break;
        case "POST /admins": {
          const me = await signedIn(env, req);
          out = { username: await createAdmin(env, body.username, body.password, me) };
          break;
        }
        case "GET /audit": {
          await signedIn(env, req);
          const limit = Math.min(Math.max(Number(new URL(req.url).searchParams.get("limit")) || 50, 1), 200);
          out = { audit: await all(env, "SELECT at, who, action, detail FROM audit ORDER BY id DESC LIMIT ?", limit) };
          break;
        }
        default: throw new HttpError(404, "Not found.");
      }
      return json(out, 200, cors);
    } catch (e) {
      if (e instanceof HttpError) return json({ error: e.message }, e.status, cors);
      console.error(e && e.stack || e);
      return json({ error: "Something went wrong on the server." }, 500, cors);
    }
  },
};
