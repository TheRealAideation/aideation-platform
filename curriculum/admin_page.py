"""admin.html: where admins sign in and manage invite codes, on the live site.

Invite codes can be emailed from here: the Email buttons open the admin's own mail app with the invitation written
(a mailto: link), so nothing is sent by the server and no sending service is needed.

Everything it shows comes from the access service (worker/, address in catalog.ACCESS_API). The page itself holds no
secrets: it's a sign-in form and a script. Signing in returns a short-lived token, kept in this browser tab only
(sessionStorage), and sent with each request.
"""
import html
import json


def page(api, brand, course=None):
    api = (api or "").rstrip("/")
    what = f"{course['code']} · {course['title']}" if course else "the course"
    return (PAGE.replace("__API__", json.dumps(api)).replace("__COURSE__", json.dumps(what))
                .replace("__MARK__", html.escape(brand["mark"]))
                .replace("__NAME__", html.escape(brand["name"])))


PAGE = r"""<!DOCTYPE html>
<!-- GENERATED FILE: built by curriculum/build_site.py from curriculum/admin_page.py. -->
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="robots" content="noindex, nofollow">
<title>Admin · __NAME__</title>
<link rel="icon" href="favicon.ico" sizes="any">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>
:root{--brand:#1d4f9c;--brand-d:#143a75;--teal:#1fc3c4;--ink:#1b2533;--muted:#566173;--line:#e1e7ef;--soft:#f5f8fc;--ok:#1b7a3d;--okbg:#e5f5ea;--bad:#b3261e;--badbg:#fbe9e7;--warn:#8a5a00;--warnbg:#fff3d6}
*{box-sizing:border-box}
body{margin:0;background:var(--soft);color:var(--ink);font-family:Inter,'Segoe UI',system-ui,Arial,sans-serif;font-size:15px;line-height:1.5}
header{background:#fff;border-bottom:1px solid var(--line)}
.bar{max-width:1040px;margin:0 auto;padding:12px 16px;display:flex;align-items:center;gap:12px}
.bar img{width:34px;height:34px;border-radius:8px}
.bar b{font-size:17px}
.bar .tag{font-size:12px;font-weight:700;color:var(--brand);background:#e8f0fb;border-radius:999px;padding:3px 9px}
.bar .me{margin-left:auto;display:flex;align-items:center;gap:10px;color:var(--muted);font-size:14px}
main{max-width:1040px;margin:0 auto;padding:24px 16px 60px}
.card{background:#fff;border:1px solid var(--line);border-radius:16px;padding:22px;margin-bottom:18px;box-shadow:0 6px 20px rgba(0,0,0,.04)}
.narrow{max-width:420px;margin:30px auto}
h1{font-size:24px;margin:0 0 6px}
h2{font-size:18px;margin:0 0 12px}
p{margin:0 0 14px;color:var(--muted)}
label{display:block;font-weight:600;font-size:14px;margin:12px 0 5px}
input{width:100%;font:inherit;font-size:16px;padding:10px 12px;border:1.5px solid var(--line);border-radius:8px;background:#fff;color:var(--ink)}
input:focus{outline:none;border-color:var(--brand);box-shadow:0 0 0 3px rgba(29,79,156,.15)}
button{font:inherit;font-weight:700;font-size:14px;color:#fff;background:var(--brand);border:0;border-radius:8px;padding:10px 16px;cursor:pointer}
button:hover{background:var(--brand-d)}
button[disabled]{opacity:.6;cursor:progress}
button.ghost{background:#fff;color:var(--brand);border:1.5px solid var(--line)}
button.ghost:hover{border-color:var(--brand)}
button.danger{background:#fff;color:var(--bad);border:1.5px solid #f0c9c5;padding:6px 10px;font-size:13px}
button.danger:hover{background:var(--badbg)}
form.wide button[type=submit]{margin-top:16px}
.narrow button[type=submit]{width:100%;margin-top:16px}
.row{display:grid;grid-template-columns:2fr 1fr 1.2fr;gap:12px}
.err{color:var(--bad);font-size:14px;margin:10px 0 0;min-height:1.2em}
.note{font-size:13px;color:var(--muted)}
.new{margin-top:16px;background:var(--okbg);border-radius:12px;padding:14px 16px}
.new ul{list-style:none;margin:8px 0 10px;padding:0;display:flex;flex-wrap:wrap;gap:8px}
.new li,.code{font-family:ui-monospace,'Cascadia Mono',Consolas,monospace;font-weight:700;letter-spacing:.04em}
.new li{background:#fff;border-radius:6px;padding:5px 6px 5px 9px;display:flex;align-items:center;gap:8px}
.new li span{font-family:Inter,'Segoe UI',system-ui,sans-serif;font-weight:400;letter-spacing:0;color:var(--muted);font-size:13px}
a.mail{display:inline-block;font-family:Inter,'Segoe UI',system-ui,sans-serif;font-size:13px;font-weight:700;letter-spacing:0;color:var(--brand);border:1.5px solid var(--line);border-radius:8px;padding:5px 10px;text-decoration:none;background:#fff}
a.mail:hover{border-color:var(--brand)}
td.acts{display:flex;gap:6px}
.msg{border-bottom:1px solid var(--line);padding:10px 0}
.msg p{margin:4px 0 0;color:var(--ink);white-space:pre-wrap}
.msg small{color:var(--muted)}
.pill.pending{color:var(--warn);background:var(--warnbg)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:4px 0 18px}
.tile{border:1px solid var(--line);border-radius:12px;padding:14px 16px}
.tile small{display:block;font-size:12.5px;font-weight:600;color:var(--muted)}
.tile b{display:block;font-size:30px;line-height:1.15;margin:4px 0 2px;font-variant-numeric:tabular-nums}
.tile span{font-size:12.5px;color:var(--muted)}
.charts{display:grid;grid-template-columns:1fr 1fr;gap:18px}
figure{margin:0;position:relative;min-width:0}
figure h3{font-size:14px;margin:0 0 2px}
figure p{font-size:12.5px;margin:0 0 8px}
.chart svg{display:block;width:100%;height:auto;overflow:visible}
.chart .grid{stroke:#e9edf3;stroke-width:1}
.chart .axis{fill:#7a8597;font-size:11px;font-family:Inter,'Segoe UI',system-ui,sans-serif}
.chart .bar{fill:var(--brand)}
.chart .hit{fill:transparent;cursor:default}
.chart .hit:hover+.bar,.chart g.on .bar{fill:var(--brand-d)}
.tip{position:absolute;pointer-events:none;background:#1b2533;color:#fff;font-size:12.5px;border-radius:6px;padding:6px 9px;white-space:nowrap;transform:translate(-50%,-100%);margin-top:-8px;z-index:5}
.tip[hidden]{display:none}
.pages{list-style:none;margin:0;padding:0;font-size:14px}
.pages li{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 10px;padding:5px 0}
.pages .track{grid-column:1/-1;height:8px;border-radius:4px;background:#eef2f7;overflow:hidden}
.pages .fill{height:100%;border-radius:4px;background:var(--brand)}
.pages b{font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.pages span{color:var(--muted);font-variant-numeric:tabular-nums}
details.table{margin-top:14px;font-size:14px}
details.table summary{cursor:pointer;color:var(--brand);font-weight:600}
select{font:inherit;font-size:14px;padding:6px 8px;border:1.5px solid var(--line);border-radius:8px;background:#fff;color:var(--ink)}
@media (max-width:720px){.charts{grid-template-columns:1fr}}
.tablewrap{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:14px}
th,td{text-align:left;padding:9px 8px;border-bottom:1px solid var(--line);vertical-align:middle;white-space:nowrap}
td.wrap{white-space:normal;min-width:140px}
th{font-size:12px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted)}
.pill{display:inline-block;border-radius:999px;padding:2px 9px;font-size:12px;font-weight:700}
.pill.active{color:var(--ok);background:var(--okbg)}
.pill.revoked{color:var(--bad);background:var(--badbg)}
.pill.expired{color:var(--warn);background:var(--warnbg)}
.tools{display:flex;align-items:center;gap:12px;margin-bottom:8px;flex-wrap:wrap}
.tools h2{margin:0;margin-right:auto}
.tools label{margin:0;font-weight:400;display:flex;gap:6px;align-items:center}
.tools input{width:auto}
.log{list-style:none;margin:0;padding:0;font-size:14px}
.log li{padding:7px 0;border-bottom:1px solid var(--line);display:flex;gap:12px;flex-wrap:wrap}
.log time{color:var(--muted);min-width:150px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.admins{list-style:none;margin:0 0 6px;padding:0}
.admins li{padding:6px 0;border-bottom:1px solid var(--line)}
[hidden]{display:none!important}
@media (max-width:720px){.row,.two{grid-template-columns:1fr}.log time{min-width:0}}
</style>
</head>
<body>
<header><div class="bar">
  <img src="__MARK__" alt=""><b>__NAME__</b><span class="tag">Admin</span>
  <span class="me" id="me" hidden><span id="who"></span><button class="ghost" id="out" type="button">Sign out</button></span>
</div></header>
<main>
  <div class="card narrow" id="v-off" hidden>
    <h1>Admin</h1>
    <p id="off-msg">The admin service isn't connected to this site yet.</p>
    <a href="index.html">← Back to the site</a>
  </div>

  <form class="card narrow" id="v-setup" hidden autocomplete="off">
    <h1>Create the first admin</h1>
    <p>There are no admins yet. Enter the setup code (from <code>curriculum/private/access_setup_code.txt</code>) and choose your username and password.</p>
    <label for="s-code">Setup code</label><input id="s-code" required autocomplete="off" spellcheck="false">
    <label for="s-user">Username</label><input id="s-user" required autocomplete="username" spellcheck="false">
    <label for="s-pw">Password (at least 12 characters)</label><input id="s-pw" type="password" required minlength="12" autocomplete="new-password">
    <label for="s-pw2">Same password again</label><input id="s-pw2" type="password" required minlength="12" autocomplete="new-password">
    <button type="submit">Create admin and sign in</button>
    <p class="err" role="alert"></p>
  </form>

  <form class="card narrow" id="v-login" hidden>
    <h1>Admin sign-in</h1>
    <p>Sign in to make and manage invite codes.</p>
    <label for="l-user">Username</label><input id="l-user" required autocomplete="username" spellcheck="false">
    <label for="l-pw">Password</label><input id="l-pw" type="password" required autocomplete="current-password">
    <button type="submit">Sign in</button>
    <p class="err" role="alert"></p>
  </form>

  <div id="v-app" hidden>
    <section class="card" id="overview">
      <div class="tools">
        <h2>Overview</h2>
        <label for="range">Range</label>
        <select id="range"><option value="7">Last 7 days</option><option value="30" selected>Last 30 days</option><option value="90">Last 90 days</option><option value="365">Last 12 months</option></select>
      </div>
      <div class="tiles" id="tiles"></div>
      <div class="charts">
        <figure class="chart" id="c-visitors"><h3>Visitors per day</h3><p>Unique visitors each day (counted without cookies)</p></figure>
        <figure class="chart" id="c-active"><h3>Active members per day</h3><p>Members who used their account that day</p></figure>
        <figure class="chart" id="c-joined"><h3>New members per day</h3><p>Joined with GitHub or Google</p></figure>
        <figure><h3>Top pages</h3><p>Page views in this range</p><ul class="pages" id="pages"></ul><p class="note" id="pages-empty" hidden>No visits counted yet.</p></figure>
      </div>
      <details class="table"><summary>Show the numbers as a table</summary>
        <div class="tablewrap"><table><thead><tr><th>Day</th><th>Visitors</th><th>Page views</th><th>Active members</th><th>New members</th><th>Guide unlocks</th><th>Messages</th></tr></thead><tbody id="stats-rows"></tbody></table></div>
      </details>
      <p class="err" id="stats-err" role="alert"></p>
    </section>

    <form class="card wide" id="f-make">
      <h2>Make invite codes</h2>
      <p>Each code opens the instructor's guide as soon as it's made. Email it with the button beside it: your mail app opens with the invitation written.</p>
      <label for="m-to">Email to (optional: one address per code, separated by commas)</label>
      <input id="m-to" type="text" inputmode="email" placeholder="ada@example.edu, grace@example.edu" autocomplete="off" spellcheck="false">
      <div class="row">
        <div><label for="m-label">Who it's for</label><input id="m-label" required maxlength="120" placeholder="e.g. UM Spring 2027"></div>
        <div><label for="m-count">How many</label><input id="m-count" type="number" min="1" max="50" value="1" required></div>
        <div><label for="m-exp">Last day it works (optional)</label><input id="m-exp" type="date"></div>
      </div>
      <button type="submit">Make codes</button>
      <p class="err" role="alert"></p>
      <div class="new" id="made" hidden>
        <b id="made-title"></b>
        <ul id="made-list"></ul>
        <button class="ghost" type="button" id="copy">Copy codes</button>
        <a class="mail" id="mail-all" href="#">Email all to one person</a>
      </div>
    </form>

    <section class="card">
      <div class="tools">
        <h2>Invite codes</h2>
        <label><input type="checkbox" id="only-active" checked> Active only</label>
      </div>
      <div class="tablewrap"><table>
        <thead><tr><th>Code</th><th>For</th><th>Status</th><th>Last day</th><th>Uses</th><th>Made</th><th></th></tr></thead>
        <tbody id="codes"></tbody>
      </table></div>
      <p class="note" id="codes-empty" hidden>No codes to show.</p>
      <p class="err" id="codes-err" role="alert"></p>
    </section>

    <section class="card">
      <div class="tools"><h2>Members</h2><span class="note" id="users-count"></span></div>
      <p class="note">People who joined with GitHub or Google. Instructors start as pending: an invite code still opens the guide for them.</p>
      <div class="tablewrap"><table>
        <thead><tr><th>Name</th><th>Email</th><th>Joined as</th><th>Signs in with</th><th>Saved</th><th>Joined</th><th>Last seen</th></tr></thead>
        <tbody id="users"></tbody>
      </table></div>
      <p class="note" id="users-empty" hidden>Nobody has joined yet.</p>
    </section>

    <section class="card">
      <div class="tools"><h2>Messages</h2><span class="note" id="msgs-count"></span></div>
      <p class="note">Notes sent with "Book a conversation" on the site.</p>
      <div id="msgs"></div>
      <p class="note" id="msgs-empty" hidden>No messages yet.</p>
    </section>

    <div class="two">
      <section class="card">
        <h2>Admins</h2>
        <ul class="admins" id="admins"></ul>
        <form id="f-admin" autocomplete="off">
          <label for="a-user">New admin's username</label><input id="a-user" required spellcheck="false" autocomplete="off">
          <label for="a-pw">Their password (at least 12 characters)</label><input id="a-pw" type="password" required minlength="12" autocomplete="new-password">
          <button type="submit" style="margin-top:12px">Add admin</button>
          <p class="err" role="alert"></p>
        </form>
      </section>
      <section class="card">
        <h2>Recent activity</h2>
        <ul class="log" id="log"></ul>
      </section>
    </div>
  </div>
</main>
<script>
(function () {
  var API = __API__, COURSE = __COURSE__, SKEY = 'aideation-admin';
  var GUIDE = new URL('instructor-guide.html', location.href).href;
  var $ = function (id) { return document.getElementById(id); };
  var views = ['v-off', 'v-setup', 'v-login', 'v-app'];
  var session = null, allCodes = [];

  function show(id) { views.forEach(function (v) { $(v).hidden = v !== id; }); $('me').hidden = id !== 'v-app'; }
  function el(tag, props, kids) {
    var n = document.createElement(tag);
    Object.keys(props || {}).forEach(function (k) { if (k === 'text') n.textContent = props[k]; else n.setAttribute(k, props[k]); });
    (kids || []).forEach(function (c) { n.appendChild(c); });
    return n;
  }
  // An invitation in the admin's own mail app (mailto:), for one code or several.
  function mailto(to, codes, expires) {
    var many = codes.length > 1;
    var body = 'Hello,\n\n' +
      (many ? 'Here are invite codes' : 'Here is your invite code') + " for the instructor's guide to " + COURSE + ' on Aideation:\n\n' +
      codes.map(function (c) { return '    ' + c; }).join('\n') + '\n\n' +
      'Open ' + GUIDE + ' and enter ' + (many ? 'a code' : 'the code') + ' (capitals and dashes are optional).' +
      (expires ? ' ' + (many ? 'They work' : 'It works') + ' through ' + expires + '.' : '') + '\n\n' +
      "The guide holds quiz questions and answer keys, so please keep " + (many ? 'these codes' : 'the code') + ' to yourself.\n\n' +
      'Aideation';
    return 'mailto:' + encodeURIComponent(to || '').replace(/%40/g, '@').replace(/%2C/g, ',') +
      '?subject=' + encodeURIComponent("Your invite to the " + COURSE + " instructor's guide") + '&body=' + encodeURIComponent(body);
  }
  function mailLink(to, codes, expires, text) {
    return el('a', { class: 'mail', href: mailto(to, codes, expires), text: text || 'Email' });
  }
  function when(isoTime) { return isoTime ? isoTime.replace('T', ' ').replace(/:\d\dZ$/, ' UTC') : ''; }

  function call(method, path, body) {
    var headers = { 'Content-Type': 'application/json' };
    if (session) headers.Authorization = 'Bearer ' + session.token;
    return fetch(API + path, { method: method, headers: headers, body: body ? JSON.stringify(body) : undefined })
      .then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (j) {
          if (r.status === 401 && session && path !== '/login') { signOutLocally(); throw new Error(j.error || 'Sign in again.'); }
          if (!r.ok) throw new Error(j.error || 'Something went wrong (' + r.status + ').');
          return j;
        });
      }, function () { throw new Error("Couldn't reach the admin service. Check your connection and try again."); });
  }

  function save(s) { session = s; try { sessionStorage.setItem(SKEY, JSON.stringify(s)); } catch (e) {} }
  function signOutLocally() { session = null; try { sessionStorage.removeItem(SKEY); } catch (e) {} show('v-login'); }

  // A form's submit button and error line, wired to a promise-returning action.
  function wire(form, action) {
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var btn = form.querySelector('button[type=submit]'), err = form.querySelector('.err');
      err.textContent = ''; btn.disabled = true;
      Promise.resolve().then(action).catch(function (x) { err.textContent = x.message; })
        .then(function () { btn.disabled = false; });
    });
  }

  function enter(s) {
    save(s);
    $('who').textContent = 'Signed in as ' + s.username;
    show('v-app');
    return refresh();
  }

  function refresh() {
    return Promise.all([loadStats(), loadCodes(), loadUsers(), loadMessages(), loadAdmins(), loadLog()]);
  }

  // ── overview ──
  var NS = 'http://www.w3.org/2000/svg';
  function svg(tag, attrs) { var n = document.createElementNS(NS, tag); Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); }); return n; }
  function fmt(n) { return Number(n || 0).toLocaleString(); }
  function dayLabel(d) { return new Date(d + 'T00:00:00Z').toLocaleDateString(undefined, { month: 'short', day: 'numeric', timeZone: 'UTC' }); }
  function niceMax(v) { if (v <= 4) return 4; var p = Math.pow(10, Math.floor(Math.log10(v))), m = v / p; return (m <= 2 ? 2 : m <= 5 ? 5 : 10) * p; }

  // One series per chart, one axis, bars anchored to the baseline with rounded tops and a 2px gap; hover for the value.
  function barChart(fig, rows, key, noun) {
    Array.prototype.forEach.call(fig.querySelectorAll('svg,.tip'), function (n) { n.remove(); });
    var W = 560, H = 180, L = 34, B = 22, T = 8, plotW = W - L - 4, plotH = H - B - T;
    var max = niceMax(Math.max.apply(null, rows.map(function (r) { return r[key]; }).concat([1])));
    var s = svg('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img', 'aria-label': fig.querySelector('h3').textContent });
    [0, 0.5, 1].forEach(function (f) {
      var y = T + plotH - f * plotH;
      s.appendChild(svg('line', { class: 'grid', x1: L, x2: W - 4, y1: y, y2: y }));
      var t = svg('text', { class: 'axis', x: L - 6, y: y + 4, 'text-anchor': 'end' }); t.textContent = fmt(max * f); s.appendChild(t);
    });
    var step = plotW / rows.length, bw = Math.max(1, step - 2);
    var tip = el('div', { class: 'tip', hidden: '' });
    rows.forEach(function (r, i) {
      var v = r[key], h = v ? Math.max(2, v / max * plotH) : 0, x = L + i * step + 1, y = T + plotH - h, rad = Math.min(4, bw / 2, h);
      var g = svg('g', {});
      var hit = svg('rect', { class: 'hit', x: L + i * step, y: T, width: step, height: plotH });
      g.appendChild(hit);
      if (h) g.appendChild(svg('path', { class: 'bar', d: 'M' + x + ',' + (y + h) + 'V' + (y + rad) + 'Q' + x + ',' + y + ' ' + (x + rad) + ',' + y +
        'H' + (x + bw - rad) + 'Q' + (x + bw) + ',' + y + ' ' + (x + bw) + ',' + (y + rad) + 'V' + (y + h) + 'Z' }));
      hit.addEventListener('mouseenter', function () {
        g.classList.add('on');
        tip.textContent = dayLabel(r.day) + ' · ' + fmt(v) + ' ' + noun + (v === 1 ? '' : 's');
        var box = s.getBoundingClientRect(), k = box.width / W;
        tip.style.left = (s.offsetLeft + (L + (i + 0.5) * step) * k) + 'px';
        tip.style.top = (s.offsetTop + Math.min(y, T + plotH - 2) * k) + 'px';
        tip.hidden = false;
      });
      hit.addEventListener('mouseleave', function () { g.classList.remove('on'); tip.hidden = true; });
      s.appendChild(g);
    });
    [0, Math.floor((rows.length - 1) / 2), rows.length - 1].forEach(function (i, n, all) {
      if (n && i === all[n - 1]) return;
      var t = svg('text', { class: 'axis', x: L + (i + 0.5) * step, y: H - 6, 'text-anchor': n === 0 ? 'start' : n === 2 ? 'end' : 'middle' });
      if (n === 0) t.setAttribute('x', L); if (n === 2) t.setAttribute('x', W - 4);
      t.textContent = dayLabel(rows[i].day); s.appendChild(t);
    });
    fig.appendChild(s); fig.appendChild(tip);
  }

  function tile(label, value, sub) {
    return el('div', { class: 'tile' }, [el('small', { text: label }), el('b', { text: fmt(value) }), el('span', { text: sub || '' })]);
  }

  function loadStats() {
    $('stats-err').textContent = '';
    return call('GET', '/stats?days=' + $('range').value).then(function (j) {
      var m = j.members, range = $('range').options[$('range').selectedIndex].text.toLowerCase();
      var tiles = $('tiles'); tiles.textContent = '';
      tiles.appendChild(tile('Monthly active members (MAU)', m.mau, 'Weekly ' + fmt(m.wau) + ' · today ' + fmt(m.dau)));
      tiles.appendChild(tile('Members', m.total, '+' + fmt(m.newInRange) + ' ' + range + (m.pending ? ' · ' + m.pending + ' instructor' + (m.pending === 1 ? '' : 's') + ' pending' : '')));
      tiles.appendChild(tile('Visitors today', j.visits.today, fmt(j.visits.viewsToday) + ' page views today'));
      tiles.appendChild(tile('Page views', j.visits.views, range));
      tiles.appendChild(tile('Guide unlocks', j.guide.unlocks, range + ' · ' + fmt(j.guide.activeCodes) + ' active codes'));
      tiles.appendChild(tile('Messages', j.messages, range));
      barChart($('c-visitors'), j.series, 'visitors', 'visitor');
      barChart($('c-active'), j.series, 'active', 'active member');
      barChart($('c-joined'), j.series, 'joined', 'new member');
      var ul = $('pages'), top = j.topPages[0] ? j.topPages[0].views : 1; ul.textContent = '';
      j.topPages.forEach(function (p) {
        var fill = el('div', { class: 'fill' }); fill.style.width = Math.max(2, p.views / top * 100) + '%';
        ul.appendChild(el('li', {}, [el('b', { text: p.page }), el('span', { text: fmt(p.views) }), el('div', { class: 'track' }, [fill])]));
      });
      $('pages-empty').hidden = j.topPages.length > 0;
      var rows = $('stats-rows'); rows.textContent = '';
      j.series.slice().reverse().forEach(function (r) {
        rows.appendChild(el('tr', {}, ['day', 'visitors', 'views', 'active', 'joined', 'unlocks', 'messages'].map(function (k) {
          return el('td', { text: k === 'day' ? r.day : fmt(r[k]) });
        })));
      });
    }).catch(function (x) { $('stats-err').textContent = x.message; });
  }
  $('range').addEventListener('change', loadStats);

  function loadUsers() {
    return call('GET', '/users').then(function (j) {
      var body = $('users'); body.textContent = '';
      j.users.forEach(function (u) {
        body.appendChild(el('tr', {}, [
          el('td', { class: 'wrap', text: u.name || '' }), el('td', { text: u.email || '' }),
          el('td', {}, [document.createTextNode(u.role + ' '), u.status !== 'active' ? el('span', { class: 'pill pending', text: u.status }) : document.createTextNode('')]),
          el('td', { text: u.providers || '' }), el('td', { text: u.saved ? u.saved + ' kinds' : 'nothing yet' }),
          el('td', { text: (u.created_at || '').slice(0, 10) }), el('td', { text: (u.last_login_at || '').slice(0, 10) })
        ]));
      });
      $('users-empty').hidden = j.users.length > 0;
      $('users-count').textContent = j.users.length ? j.users.length + (j.users.length === 1 ? ' member' : ' members') : '';
    }).catch(function () {});
  }

  function loadMessages() {
    return call('GET', '/messages').then(function (j) {
      var box = $('msgs'); box.textContent = '';
      j.messages.forEach(function (m) {
        var reply = el('a', { class: 'mail', href: 'mailto:' + m.email + '?subject=' + encodeURIComponent('Re: ' + (m.about || 'Aideation')), text: 'Reply' });
        box.appendChild(el('div', { class: 'msg' }, [
          el('b', { text: m.name + (m.org ? ', ' + m.org : '') }), document.createTextNode(' '),
          el('small', { text: '<' + m.email + '> · ' + when(m.at) + (m.about ? ' · ' + m.about : '') }),
          el('p', { text: m.message || '' }), reply
        ]));
      });
      $('msgs-empty').hidden = j.messages.length > 0;
      $('msgs-count').textContent = j.messages.length ? j.messages.length + (j.messages.length === 1 ? ' message' : ' messages') : '';
    }).catch(function () {});
  }

  function loadCodes() {
    return call('GET', '/invites').then(function (j) { allCodes = j.invites; drawCodes(); })
      .catch(function (x) { $('codes-err').textContent = x.message; });
  }

  function drawCodes() {
    var only = $('only-active').checked, body = $('codes');
    body.textContent = ''; $('codes-err').textContent = '';
    var rows = allCodes.filter(function (r) { return !only || r.status === 'active'; });
    rows.forEach(function (r) {
      var revoke = el('td', { class: 'acts' });
      if (r.status === 'active') {
        revoke.appendChild(mailLink('', [r.code], r.expires_on));
        var b = el('button', { type: 'button', class: 'danger', text: 'Revoke' });
        b.addEventListener('click', function () {
          if (!confirm('Revoke ' + r.code + ' (' + r.label + ')? It stops working right away.')) return;
          b.disabled = true;
          call('POST', '/invites/revoke', { code: r.code }).then(refresh)
            .catch(function (x) { $('codes-err').textContent = x.message; b.disabled = false; });
        });
        revoke.appendChild(b);
      }
      body.appendChild(el('tr', {}, [
        el('td', { class: 'code', text: r.code }),
        el('td', { class: 'wrap', text: r.label }),
        el('td', {}, [el('span', { class: 'pill ' + r.status, text: r.status })]),
        el('td', { text: r.expires_on || 'none' }),
        el('td', { text: String(r.uses) }),
        el('td', { text: r.created_at.slice(0, 10) + ' by ' + r.created_by }),
        revoke
      ]));
    });
    $('codes-empty').hidden = rows.length > 0;
  }

  function loadAdmins() {
    return call('GET', '/admins').then(function (j) {
      var ul = $('admins'); ul.textContent = '';
      j.admins.forEach(function (a) {
        ul.appendChild(el('li', { text: a.username + ' (since ' + a.created_at.slice(0, 10) + (a.created_by ? ', added by ' + a.created_by : '') + ')' }));
      });
    });
  }

  function loadLog() {
    return call('GET', '/audit?limit=30').then(function (j) {
      var ul = $('log'); ul.textContent = '';
      j.audit.forEach(function (a) {
        ul.appendChild(el('li', {}, [el('time', { text: when(a.at) }), el('b', { text: a.who || 'someone' }),
                                      el('span', { text: a.action.replace(/-/g, ' ') + (a.detail ? ': ' + a.detail : '') })]));
      });
    });
  }

  // ── forms ──
  wire($('v-setup'), function () {
    if ($('s-pw').value !== $('s-pw2').value) throw new Error("The passwords don't match.");
    return call('POST', '/setup', { setupCode: $('s-code').value, username: $('s-user').value, password: $('s-pw').value }).then(enter);
  });
  wire($('v-login'), function () {
    return call('POST', '/login', { username: $('l-user').value, password: $('l-pw').value })
      .then(function (s) { $('l-pw').value = ''; return enter(s); });
  });
  function addresses() {
    return $('m-to').value.split(/[\s,;]+/).map(function (a) { return a.trim(); }).filter(Boolean);
  }
  $('m-to').addEventListener('input', function () { var n = addresses().length; if (n) $('m-count').value = n; });
  wire($('f-make'), function () {
    var label = $('m-label').value.trim(), to = addresses();
    var bad = to.filter(function (a) { return !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(a); });
    if (bad.length) throw new Error("These don't look like email addresses: " + bad.join(', '));
    return call('POST', '/invites', { label: label, count: to.length || Number($('m-count').value), expires: $('m-exp').value || null })
      .then(function (j) {
        var ul = $('made-list'); ul.textContent = '';
        j.codes.forEach(function (c, i) {
          ul.appendChild(el('li', {}, [document.createTextNode(c), to[i] ? el('span', { text: to[i] }) : document.createTextNode(''),
                                       mailLink(to[i] || '', [c], j.expires, to[i] ? 'Email' : 'Email…')]));
        });
        $('mail-all').href = mailto('', j.codes, j.expires);
        $('mail-all').hidden = j.codes.length < 2;
        $('made-title').textContent = j.codes.length + (j.codes.length === 1 ? ' code' : ' codes') + ' for ' + j.label +
          (j.expires ? ', working through ' + j.expires : '') + ':';
        $('made').hidden = false; $('copy').textContent = 'Copy codes';
        return refresh();
      });
  });
  wire($('f-admin'), function () {
    return call('POST', '/admins', { username: $('a-user').value, password: $('a-pw').value })
      .then(function () { $('a-user').value = ''; $('a-pw').value = ''; return refresh(); });
  });
  $('copy').addEventListener('click', function () {
    var text = Array.prototype.map.call($('made-list').children, function (li) { return li.firstChild.textContent; }).join('\n');
    (navigator.clipboard ? navigator.clipboard.writeText(text) : Promise.reject())
      .then(function () { $('copy').textContent = 'Copied'; }, function () { $('copy').textContent = 'Select the codes to copy them'; });
  });
  $('only-active').addEventListener('change', drawCodes);
  $('out').addEventListener('click', function () {
    var done = function () { signOutLocally(); };
    call('POST', '/logout').then(done, done);
  });

  // ── start ──
  if (!API) { show('v-off'); return; }
  try { session = JSON.parse(sessionStorage.getItem(SKEY) || 'null'); } catch (e) { session = null; }
  if (session && session.expires && session.expires < new Date().toISOString()) session = null;
  call('GET', '/status').then(function (st) {
    if (!st.hasAdmins) { session = null; show('v-setup'); return; }
    if (session) return enter(session).catch(function () { signOutLocally(); });
    show('v-login');
  }).catch(function (x) { $('off-msg').textContent = x.message; show('v-off'); });
})();
</script>
</body>
</html>
"""
