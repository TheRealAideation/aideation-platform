// Shared helpers for the access service.

export const enc = new TextEncoder();
export const b64 = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf)));
export const unb64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
export const b64url = (buf) => b64(buf).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const iso = (ms) => new Date(ms).toISOString().replace(/\.\d+Z$/, "Z");
export const now = () => iso(Date.now());
export const inMinutes = (m) => iso(Date.now() + m * 60000);
export const today = () => now().slice(0, 10);
export const normalize = (s) => String(s ?? "").replace(/[\s_-]+/g, "").toUpperCase();

export class HttpError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

export const one = (env, sql, ...p) => env.DB.prepare(sql).bind(...p).first();
export const all = async (env, sql, ...p) => (await env.DB.prepare(sql).bind(...p).all()).results;
export const run = (env, sql, ...p) => env.DB.prepare(sql).bind(...p).run();
export const log = (env, who, action, detail = "") =>
  run(env, "INSERT INTO audit (at, who, action, detail) VALUES (?, ?, ?, ?)", now(), who, action, detail);

export function same(a, b) { // compare without leaking where they differ
  a = String(a); b = String(b);
  let d = a.length ^ b.length;
  for (let i = 0; i < Math.max(a.length, b.length); i++) d |= (a.charCodeAt(i) || 0) ^ (b.charCodeAt(i) || 0);
  return d === 0;
}

export const sha256 = async (s) => b64(await crypto.subtle.digest("SHA-256", enc.encode(s)));
export const newToken = () => b64url(crypto.getRandomValues(new Uint8Array(32)));
export const bearer = (req) => (/^Bearer\s+(\S+)$/.exec(req.headers.get("Authorization") || "") || [])[1];

// Sites allowed to call this from a browser, and to be sent back to after signing in.
export function allowedOrigin(env, origin) {
  const allowed = String(env.ALLOWED_ORIGINS || "").split(",").map((s) => s.trim()).filter(Boolean);
  return !!origin && (allowed.includes(origin) || /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(origin));
}

// A hash of the visitor's address, for rate limits (the address itself is never stored).
export const visitor = (req) => sha256("aideation:" + (req.headers.get("CF-Connecting-IP") || "local"));

// The UTC date k days from today, YYYY-MM-DD.
export const dayOffset = (k) => new Date(Date.now() + k * 86400000).toISOString().slice(0, 10);
