// Usage numbers for the admin dashboard.
//
// Visits are counted without cookies and without storing anything that identifies a person: each page view adds 1
// to that page's count for the day, and the visitor counts once a day under a fingerprint - a hash of their address
// and browser with a secret that changes every day - so the same person can't be followed from one day to the next.
// Yesterday's fingerprints are deleted; only the daily totals stay. Browsers asking not to be tracked (Do Not Track,
// Global Privacy Control) aren't counted at all (the site doesn't send the ping).
//
// Members (signed in with GitHub or Google) are counted as active on each day they use their account, which gives
// daily, weekly and monthly active members (DAU / WAU / MAU, over the last 1, 7 and 30 days).

import { one, all, run, today, dayOffset, sha256 } from "./util.js";

const BOTS = /bot|crawl|spider|slurp|preview|facebookexternalhit|embedly|monitor/i;

export async function hit(env, req, body) {
  const ua = req.headers.get("User-Agent") || "";
  // only the real site counts (not local copies or test runs): the origins listed in ALLOWED_ORIGINS
  const sites = String(env.ALLOWED_ORIGINS || "").split(",").map((x) => x.trim()).filter(Boolean);
  if (!sites.includes(req.headers.get("Origin")) || BOTS.test(ua)) return;
  let page = String(body.path ?? "").replace(/[?#].*$/, "").split("/").pop() || "index.html";
  if (!/^[\w.-]{1,80}\.html$/.test(page)) page = "other";
  const day = today();
  const salt = await sha256(`visits:${env.ACCESS_KEY || "aideation"}:${day}`);
  const print = await sha256(`${salt}:${req.headers.get("CF-Connecting-IP") || "local"}:${ua}`);
  const added = (await run(env, "INSERT OR IGNORE INTO visitors_today (day, hash) VALUES (?, ?)", day, print)).meta.changes > 0;
  await run(env, `INSERT INTO visit_days (day, visitors, views) VALUES (?, ?, 1)
                  ON CONFLICT (day) DO UPDATE SET visitors = visitors + excluded.visitors, views = views + 1`, day, added ? 1 : 0);
  await run(env, `INSERT INTO visit_pages (day, page, views) VALUES (?, ?, 1)
                  ON CONFLICT (day, page) DO UPDATE SET views = views + 1`, day, page);
  if (added) await run(env, "DELETE FROM visitors_today WHERE day < ?", day);
}

export const memberActive = (env, userId) =>
  run(env, "INSERT OR IGNORE INTO member_days (user_id, day) VALUES (?, ?)", userId, today());

export const guideUnlocked = (env) =>
  run(env, "INSERT INTO unlock_days (day, unlocks) VALUES (?, 1) ON CONFLICT (day) DO UPDATE SET unlocks = unlocks + 1", today());

export async function stats(env, url) {
  const n = Math.min(Math.max(Number(url.searchParams.get("days")) || 30, 7), 365);
  const day = today(), since = dayOffset(-(n - 1)), d7 = dayOffset(-6), d30 = dayOffset(-29);
  const count = async (sql, ...p) => (await one(env, sql, ...p)).n || 0;
  const byDay = async (sql, ...p) => Object.fromEntries((await all(env, sql, ...p)).map((r) => [r.day, r.n]));

  const [visits, active, joined, unlocks, messages] = await Promise.all([
    all(env, "SELECT day, visitors, views FROM visit_days WHERE day >= ?", since),
    byDay("SELECT day, COUNT(*) AS n FROM member_days WHERE day >= ? GROUP BY day", since),
    byDay("SELECT substr(created_at, 1, 10) AS day, COUNT(*) AS n FROM users WHERE created_at >= ? GROUP BY day", since),
    byDay("SELECT day, unlocks AS n FROM unlock_days WHERE day >= ?", since),
    byDay("SELECT substr(at, 1, 10) AS day, COUNT(*) AS n FROM interest WHERE at >= ? GROUP BY day", since),
  ]);
  const v = Object.fromEntries(visits.map((r) => [r.day, r]));
  const series = [];
  for (let k = n - 1; k >= 0; k--) {
    const d = dayOffset(-k);
    series.push({ day: d, visitors: v[d]?.visitors || 0, views: v[d]?.views || 0, active: active[d] || 0,
                  joined: joined[d] || 0, unlocks: unlocks[d] || 0, messages: messages[d] || 0 });
  }
  const sum = (k) => series.reduce((t, r) => t + r[k], 0);
  return {
    days: n, today: day, series,
    members: {
      total: await count("SELECT COUNT(*) AS n FROM users"),
      dau: await count("SELECT COUNT(DISTINCT user_id) AS n FROM member_days WHERE day = ?", day),
      wau: await count("SELECT COUNT(DISTINCT user_id) AS n FROM member_days WHERE day >= ?", d7),
      mau: await count("SELECT COUNT(DISTINCT user_id) AS n FROM member_days WHERE day >= ?", d30),
      newInRange: sum("joined"),
      pending: await count("SELECT COUNT(*) AS n FROM users WHERE status = 'pending'"),
    },
    visits: { today: v[day]?.visitors || 0, viewsToday: v[day]?.views || 0, views: sum("views"), visitorDays: sum("visitors") },
    guide: {
      unlocks: sum("unlocks"),
      activeCodes: await count("SELECT COUNT(*) AS n FROM invites WHERE revoked_at IS NULL AND (expires_on IS NULL OR expires_on >= ?)", day),
    },
    messages: sum("messages"),
    topPages: await all(env, "SELECT page, SUM(views) AS views FROM visit_pages WHERE day >= ? GROUP BY page ORDER BY views DESC, page LIMIT 10", since),
  };
}
