// Learner accounts: sign in with GitHub or Google, saved progress, and "Book a conversation" notes.
//
// Signing in (OAuth 2.0 authorization code flow; Google also uses PKCE):
//   1. The site sends the visitor to GET /auth/{github|google}/start?return_to=<page>&intent&role&course
//   2. The provider asks them to approve, then sends them to GET /auth/{provider}/callback
//   3. The Worker reads their verified name, email and picture, finds or creates their account, and sends them back
//      to the page with a one-time code in the address fragment (#aideation_signin=...), which never reaches a server
//   4. The page trades that code for a 30-day session token (POST /auth/exchange) and removes it from the address
// The site and this service are on different domains, so the token travels in an Authorization header, not a
// cookie (browsers increasingly block cross-site cookies). Accounts with the same verified email are one account.
//
// Secrets: GITHUB_CLIENT_ID, GITHUB_CLIENT_SECRET, GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET
// (a provider without both is reported as not set up). OAUTH_TEST_BASE points both at a fake provider, for tests only.

import { memberActive } from "./stats.js";
import { HttpError, one, all, run, log, now, inMinutes, sha256, newToken, bearer, allowedOrigin, b64url, enc, visitor } from "./util.js";

const SESSION_DAYS = 30, STATE_MINUTES = 10, HANDOFF_MINUTES = 2;
const ROLES = ["student", "explorer", "instructor"];
const SYNC_KEY = /^[a-z0-9][a-z0-9-]{0,63}$/;
const MAX_VALUE = 64 * 1024, MAX_KEYS = 100, NOTES_PER_HOUR = 5;

function providers(env) {
  const t = env.OAUTH_TEST_BASE ? String(env.OAUTH_TEST_BASE).replace(/\/$/, "") : "";
  return {
    github: {
      name: "GitHub", id: env.GITHUB_CLIENT_ID, secret: env.GITHUB_CLIENT_SECRET, scope: "read:user user:email",
      authorize: t ? `${t}/github/authorize` : "https://github.com/login/oauth/authorize",
      token: t ? `${t}/github/token` : "https://github.com/login/oauth/access_token",
      user: t ? `${t}/github/user` : "https://api.github.com/user",
      emails: t ? `${t}/github/emails` : "https://api.github.com/user/emails",
    },
    google: {
      name: "Google", id: env.GOOGLE_CLIENT_ID, secret: env.GOOGLE_CLIENT_SECRET, scope: "openid email profile",
      authorize: t ? `${t}/google/authorize` : "https://accounts.google.com/o/oauth2/v2/auth",
      token: t ? `${t}/google/token` : "https://oauth2.googleapis.com/token",
      userinfo: t ? `${t}/google/userinfo` : "https://openidconnect.googleapis.com/v1/userinfo",
    },
  };
}

export const providerStatus = (env) =>
  Object.fromEntries(Object.entries(providers(env)).map(([k, p]) => [k, !!(p.id && p.secret)]));

function provider(env, name) {
  const p = Object.prototype.hasOwnProperty.call(providers(env), name) ? providers(env)[name] : null;
  if (!p) throw new HttpError(404, "Not found.");
  return p;
}

// Back to the page the visitor came from, with a note in the address fragment.
function back(returnTo, params) {
  const u = new URL(returnTo);
  u.hash = new URLSearchParams(params).toString();
  return new Response(null, { status: 302, headers: { Location: u.toString(), "Cache-Control": "no-store" } });
}

const callbackUrl = (req, name) => `${new URL(req.url).origin}/auth/${name}/callback`;

export async function start(env, req, name) {
  const p = provider(env, name), q = new URL(req.url).searchParams;
  const returnTo = q.get("return_to") || "";
  let origin = "";
  try { origin = new URL(returnTo).origin; } catch (e) { /* not an address */ }
  if (!allowedOrigin(env, origin)) throw new HttpError(400, "Sign-in has to start from the Aideation site.");
  if (!p.id || !p.secret) return back(returnTo, { aideation_error: `Signing in with ${p.name} isn't set up yet.` });

  const state = newToken(), verifier = newToken();
  const role = ROLES.includes(q.get("role")) ? q.get("role") : null;
  const course = (q.get("course") || "").replace(/[^a-z0-9-]/gi, "").slice(0, 40) || null;
  const intent = q.get("intent") === "signup" ? "signup" : "login";
  await run(env, "DELETE FROM oauth_states WHERE created_at < ?", inMinutes(-STATE_MINUTES));
  await run(env, "INSERT INTO oauth_states (state, provider, verifier, return_to, intent, role, course, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
    state, name, verifier, returnTo, intent, role, course, now());

  const auth = new URLSearchParams({ client_id: p.id, redirect_uri: callbackUrl(req, name), scope: p.scope, state, response_type: "code" });
  if (name === "google") {
    auth.set("code_challenge", b64url(await crypto.subtle.digest("SHA-256", enc.encode(verifier))));
    auth.set("code_challenge_method", "S256");
    auth.set("prompt", "select_account");
  }
  return new Response(null, { status: 302, headers: { Location: `${p.authorize}?${auth}`, "Cache-Control": "no-store" } });
}

async function form(url, fields, headers = {}) {
  const r = await fetch(url, { method: "POST", body: new URLSearchParams(fields),
    headers: { Accept: "application/json", "Content-Type": "application/x-www-form-urlencoded", ...headers } });
  return r.json().catch(() => ({}));
}

async function githubProfile(p, code, redirectUri) {
  const t = await form(p.token, { client_id: p.id, client_secret: p.secret, code, redirect_uri: redirectUri });
  if (!t.access_token) throw new Error("GitHub token exchange failed: " + (t.error || "no token"));
  const h = { Authorization: `Bearer ${t.access_token}`, Accept: "application/vnd.github+json", "User-Agent": "aideation-access" };
  const u = await (await fetch(p.user, { headers: h })).json();
  if (!u || !u.id) throw new Error("GitHub returned no profile");
  let email = null;
  const r = await fetch(p.emails, { headers: h });
  if (r.ok) {
    const list = await r.json();
    const e = Array.isArray(list) && (list.find((x) => x.primary && x.verified) || list.find((x) => x.verified));
    if (e) email = e.email;
  }
  return { subject: String(u.id), email, name: u.name || u.login || null, avatar: u.avatar_url || null };
}

async function googleProfile(p, code, redirectUri, verifier) {
  const t = await form(p.token, { client_id: p.id, client_secret: p.secret, code, redirect_uri: redirectUri,
                                  grant_type: "authorization_code", code_verifier: verifier });
  if (!t.access_token) throw new Error("Google token exchange failed: " + (t.error || "no token"));
  const u = await (await fetch(p.userinfo, { headers: { Authorization: `Bearer ${t.access_token}` } })).json();
  if (!u || !u.sub) throw new Error("Google returned no profile");
  return { subject: String(u.sub), email: u.email_verified ? u.email : null, name: u.name || null, avatar: u.picture || null };
}

async function upsertUser(env, providerName, prof, st) {
  const at = now(), email = prof.email ? String(prof.email).toLowerCase() : null;
  const link = await one(env, "SELECT user_id FROM identities WHERE provider = ? AND subject = ?", providerName, prof.subject);
  let user = link && await one(env, "SELECT id FROM users WHERE id = ?", link.user_id);
  if (!user && email) user = await one(env, "SELECT id FROM users WHERE email = ?", email);   // same person, other provider
  if (!user) {
    const id = crypto.randomUUID(), role = st.role || "explorer";
    await run(env, "INSERT INTO users (id, email, name, avatar, role, status, course, created_at, last_login_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
      id, email, prof.name, prof.avatar, role, role === "instructor" ? "pending" : "active", st.course, at, at);
    await log(env, null, "user-joined", `${prof.name || "someone"} with ${providerName}, as ${role}`);
    user = { id };
  } else {
    await run(env, `UPDATE users SET name = COALESCE(?, name), avatar = COALESCE(?, avatar), last_login_at = ?,
                    email = CASE WHEN email IS NULL AND NOT EXISTS (SELECT 1 FROM users WHERE email = ?) THEN ? ELSE email END
                    WHERE id = ?`, prof.name, prof.avatar, at, email, email, user.id);
  }
  if (!link) await run(env, "INSERT OR IGNORE INTO identities (provider, subject, user_id, created_at) VALUES (?, ?, ?, ?)",
    providerName, prof.subject, user.id, at);
  return user;
}

export async function callback(env, req, name) {
  const p = provider(env, name), q = new URL(req.url).searchParams;
  const st = await one(env, "SELECT * FROM oauth_states WHERE state = ? AND provider = ?", q.get("state") || "", name);
  if (!st || st.created_at < inMinutes(-STATE_MINUTES))
    throw new HttpError(400, "That sign-in link has expired or was already used. Go back to the site and try again.");
  await run(env, "DELETE FROM oauth_states WHERE state = ?", st.state);
  if (q.get("error") || !q.get("code")) return back(st.return_to, { aideation_error: `Signing in with ${p.name} was cancelled.` });
  let prof;
  try {
    prof = name === "github" ? await githubProfile(p, q.get("code"), callbackUrl(req, name))
                             : await googleProfile(p, q.get("code"), callbackUrl(req, name), st.verifier);
  } catch (e) {
    console.error(e && e.stack || e);
    return back(st.return_to, { aideation_error: `Signing in with ${p.name} didn't work. Please try again.` });
  }
  const user = await upsertUser(env, name, prof, st);
  const handoff = newToken();
  await run(env, "DELETE FROM handoffs WHERE expires_at < ?", now());
  await run(env, "INSERT INTO handoffs (code_hash, user_id, expires_at) VALUES (?, ?, ?)", await sha256(handoff), user.id, inMinutes(HANDOFF_MINUTES));
  return back(st.return_to, { aideation_signin: handoff });
}

const account = (env, id) =>
  one(env, "SELECT id, email, name, avatar, role, status, course, created_at FROM users WHERE id = ?", id);

export async function exchange(env, body) {
  const h = await one(env, "SELECT * FROM handoffs WHERE code_hash = ?", await sha256(String(body.code ?? "")));
  if (h) await run(env, "DELETE FROM handoffs WHERE code_hash = ?", h.code_hash);   // one use only
  if (!h || h.expires_at < now()) throw new HttpError(401, "That sign-in has expired. Please sign in again.");
  const token = newToken(), expires = inMinutes(SESSION_DAYS * 24 * 60);
  await run(env, "DELETE FROM user_sessions WHERE expires_at < ?", now());
  await run(env, "INSERT INTO user_sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)", await sha256(token), h.user_id, expires);
  return { token, expires, account: await account(env, h.user_id) };
}

async function signedInUser(env, req) {
  const t = bearer(req);
  if (!t) throw new HttpError(401, "Sign in first.");
  const r = await one(env, "SELECT user_id FROM user_sessions WHERE token_hash = ? AND expires_at > ?", await sha256(t), now());
  if (!r) throw new HttpError(401, "Your sign-in has expired. Please sign in again.");
  await memberActive(env, r.user_id);
  return r.user_id;
}

export async function me(env, req) {
  const id = await signedInUser(env, req);
  const providersUsed = (await all(env, "SELECT provider FROM identities WHERE user_id = ? ORDER BY provider", id)).map((r) => r.provider);
  return { account: { ...(await account(env, id)), providers: providersUsed } };
}

export async function signOut(env, req) {
  const t = bearer(req);
  if (t) await run(env, "DELETE FROM user_sessions WHERE token_hash = ?", await sha256(t));
  return { ok: true };
}

export async function getProgress(env, req) {
  const id = await signedInUser(env, req);
  const rows = await all(env, "SELECT key, value FROM progress WHERE user_id = ?", id);
  return Object.fromEntries(rows.map((r) => [r.key, JSON.parse(r.value)]));
}

export async function putProgress(env, req, key) {
  const id = await signedInUser(env, req);
  if (!SYNC_KEY.test(key)) throw new HttpError(400, "That isn't a progress key.");
  const text = await req.text();
  if (text.length > MAX_VALUE) throw new HttpError(413, "That's too much to save in one place.");
  let value;
  try { value = JSON.parse(text); } catch (e) { throw new HttpError(400, "Progress must be JSON."); }
  if (value === null) {
    await run(env, "DELETE FROM progress WHERE user_id = ? AND key = ?", id, key);
    return { ok: true };
  }
  const n = await one(env, "SELECT COUNT(*) AS n FROM progress WHERE user_id = ? AND key != ?", id, key);
  if (n.n >= MAX_KEYS) throw new HttpError(413, "Too many kinds of progress saved.");
  await run(env, `INSERT INTO progress (user_id, key, value, updated_at) VALUES (?, ?, ?, ?)
                  ON CONFLICT (user_id, key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at`,
    id, key, JSON.stringify(value), now());
  return { ok: true };
}

// "Book a conversation" notes from the site.
export async function interest(env, req, body) {
  const who = await visitor(req);
  const recent = await one(env, "SELECT COUNT(*) AS n FROM interest WHERE visitor = ? AND at > ?", who, inMinutes(-60));
  if (recent.n >= NOTES_PER_HOUR) throw new HttpError(429, "We have your notes, thanks. Please try again later.");
  const f = (k, max) => String(body[k] ?? "").trim().slice(0, max);
  const note = [f("audience", 40), f("about", 200), f("name", 120), f("email", 200), f("org", 200), f("message", 4000)];
  if (!note[2] || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(note[3])) throw new HttpError(400, "Please give your name and a valid email.");
  await run(env, "INSERT INTO interest (at, visitor, audience, about, name, email, org, message) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
    now(), who, ...note);
  return { ok: true };
}

// For the admin page.
export async function listUsers(env) {
  const users = await all(env, `SELECT u.id, u.email, u.name, u.role, u.status, u.course, u.created_at, u.last_login_at,
                                       (SELECT group_concat(provider, ', ') FROM identities i WHERE i.user_id = u.id) AS providers,
                                       (SELECT COUNT(*) FROM progress p WHERE p.user_id = u.id) AS saved
                                FROM users u ORDER BY u.created_at DESC LIMIT 500`);
  return { users };
}

export async function listInterest(env) {
  return { messages: await all(env, "SELECT id, at, audience, about, name, email, org, message FROM interest ORDER BY id DESC LIMIT 200") };
}
