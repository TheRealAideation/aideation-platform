"""'Your learning': the learner dashboard on a course page.

Everything it shows comes from Aideation.progress (see progress_store.py), so the same cards work unchanged when
progress moves from this browser to an account. The course's own facts (tracks, parts, durations, practice checks)
are read from the page: the playlist rows and the practice-check sections.
"""
import html

E = lambda s: html.escape(str(s), quote=True)  # noqa: E731

ICON = {
    "path": '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="6" cy="6" r="2.4"/><circle cx="18" cy="18" r="2.4"/><path d="M6 8.4v3.1a3 3 0 0 0 3 3h6a3 3 0 0 1 3 3"/></svg>',
    "up": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 19V5m0 0-5 5m5-5 5 5"/></svg>',
    "play": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l11-6.5z" fill="currentColor" stroke="none"/></svg>',
    "clock": '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="5" width="16" height="15" rx="2.5"/><path d="M8 3v4M16 3v4M4 10h16M12 13v3l2 1"/></svg>',
    "done": '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="5" width="16" height="15" rx="2.5"/><path d="M8 3v4M16 3v4M8.5 14l2.5 2.5 4.5-5"/></svg>',
    "check": '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="m8 12.5 2.8 2.8L16.5 9.5"/></svg>',
    "try": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 19h16M7 15l3-3 3 2 5-6"/></svg>',
}


def section(course_code, mark):
    return f'''<section id="learning" class="lrn" aria-labelledby="lrn-h">
  <div class="lrn-top"><h2 id="lrn-h">Your learning</h2><span class="lrn-src" id="lrn-src">Saved in this browser · it moves to your account when accounts open</span></div>
  <div class="lrn-grid">
    <div class="lc lc-hi">
      <div class="hi-text">
        <h3 id="lrn-hello">Hi there <span aria-hidden="true">👋</span></h3>
        <p class="hi-q">What do you want to learn today?</p>
        <p class="hi-sub" id="lrn-where">Start with the whole course in one track, then go module by module.</p>
        <div class="hi-btns"><button type="button" class="lbtn solid" id="lrn-go">{ICON["play"]}<span>Start the course</span></button><a class="lbtn" href="#modules">Browse modules</a></div>
      </div>
      <div class="hi-art" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i><img src="{mark}" alt=""></div>
    </div>
    <div class="lc">
      <div class="lc-h"><h3>Learning path</h3><span class="lc-ic">{ICON["path"]}</span></div>
      <div class="lp-item"><b>Lessons</b><span class="lbar"><i id="lrn-bar-t" style="background:var(--green)"></i></span><small><span id="lrn-t">0</span> of <span id="lrn-tn">0</span> tracks watched</small></div>
      <div class="lp-item"><b>Practice checks</b><span class="lbar"><i id="lrn-bar-c" style="background:var(--accent)"></i></span><small><span id="lrn-c">0</span> of <span id="lrn-cn">0</span> checks passed</small></div>
    </div>
    <div class="lc">
      <div class="lc-h"><h3>Up next</h3><a class="lc-more" href="#playlist" aria-label="Open the playlist">›</a></div>
      <ol class="nx" id="lrn-next"></ol>
    </div>

    <div class="lc">
      <div class="lc-h"><h3>Practice success rate</h3></div>
      <div class="big-row"><b class="big" id="lrn-rate">–</b><span class="delta" id="lrn-delta" hidden>{ICON["up"]}<span></span></span></div>
      <span class="lbar thick"><i id="lrn-bar-r" style="background:var(--ink)"></i></span>
      <div class="split"><span>Pass mark: <span id="lrn-pass">–</span></span><span>Target: 100%</span></div>
      <div class="kv"><span>{ICON["try"]}Checks attempted</span><b id="lrn-att">0</b></div>
      <div class="kv"><span class="ok">{ICON["check"]}Checks passed</span><b id="lrn-pas">0</b></div>
      <span class="lbar thick"><i id="lrn-bar-p" style="background:var(--ink)"></i></span>
      <small class="muted"><span id="lrn-pas-pct">0</span>% of all checks</small>
    </div>
    <div class="lc">
      <div class="lc-h"><h3>Progress statistics</h3></div>
      <p class="center muted">Total activity</p>
      <b class="big center" id="lrn-total">0%</b>
      <div class="duo"><span class="lbar"><i id="lrn-bar-a" style="background:var(--accent)"></i></span><small id="lrn-pt">0%</small>
        <span class="lbar"><i id="lrn-bar-b" style="background:var(--green)"></i></span><small id="lrn-pc">0%</small>
        <small class="k">Lessons</small><span></span><small class="k">Checks</small><span></span></div>
      <div class="tile"><span class="t-ic">{ICON["clock"]}</span><b id="lrn-ip">0</b><span class="pill orange">In progress</span></div>
      <div class="tile"><span class="t-ic">{ICON["done"]}</span><b id="lrn-done">0</b><span class="pill green">Completed</span></div>
    </div>
    <div class="lc">
      <div class="lc-h"><h3>Where your time goes</h3></div>
      <div class="donut" id="lrn-donut" role="img" aria-label="Minutes watched by part of the course"><span id="lrn-min">0</span><small>minutes</small></div>
      <ul class="legend" id="lrn-legend"><li class="muted">Watch a track and it shows up here.</li></ul>
    </div>
  </div>
</section>'''


CSS = r"""
/* ── Your learning (dashboard) ── */
.lrn{padding:34px 0 8px}
.lrn-top{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap;margin-bottom:16px}
.lrn-top h2{margin:0;font-size:clamp(24px,2.6vw,30px)}
.lrn-src{font-size:12.5px;color:var(--muted)}
.lrn-grid{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:16px}
.lc{grid-column:span 2;background:#fff;border:1px solid var(--line);border-radius:14px;padding:20px 22px;display:flex;flex-direction:column;gap:10px;min-width:0;box-shadow:0 1px 2px rgba(13,27,51,.04)}
.lc-hi{grid-column:span 2;flex-direction:row;align-items:center;gap:12px;overflow:hidden;position:relative}
.lrn-grid>.lc:nth-child(1){grid-column:span 6}.lrn-grid>.lc:nth-child(2),.lrn-grid>.lc:nth-child(3){grid-column:span 3}
@media (min-width:1100px){.lrn-grid{grid-template-columns:repeat(12,minmax(0,1fr))}.lrn-grid>.lc{grid-column:span 4}.lrn-grid>.lc:nth-child(1){grid-column:span 6}.lrn-grid>.lc:nth-child(2),.lrn-grid>.lc:nth-child(3){grid-column:span 3}}
.lc h3{margin:0;font-size:16px;font-weight:700}
.lc-h{display:flex;justify-content:space-between;align-items:center;gap:8px}
.lc-ic svg,.lc .kv svg,.t-ic svg,.delta svg,.lbtn svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}
.lc-ic{color:var(--muted)}
.lc-more{display:grid;place-items:center;width:32px;height:32px;border:1px solid var(--line);border-radius:9px;text-decoration:none;color:var(--ink);font-size:20px;line-height:1}
.lc-more:hover{border-color:var(--brand)}
.hi-text{flex:1;min-width:0;display:flex;flex-direction:column;gap:6px;z-index:1}
.lc-hi h3{font-size:clamp(24px,2.4vw,30px);font-weight:800}
.hi-q{margin:0;font-size:clamp(17px,1.6vw,20px);line-height:1.35}
.hi-sub{margin:4px 0 8px;color:var(--muted);font-size:14.5px}
.hi-sub b{color:var(--ink)}
.hi-btns{display:flex;gap:8px;flex-wrap:wrap}
.lbtn{white-space:nowrap;display:inline-flex;align-items:center;gap:7px;border:1px solid var(--line);background:#fff;color:var(--ink);border-radius:9px;padding:9px 14px;font:inherit;font-size:14px;font-weight:600;cursor:pointer;text-decoration:none}
.lbtn.solid{background:var(--ink);border-color:var(--ink);color:#fff}
.lbtn:hover{border-color:var(--brand)}
.hi-art{position:relative;flex:none;width:150px;height:150px}
.hi-art img{position:absolute;inset:18px;width:114px;height:114px;object-fit:contain}
.hi-art i{position:absolute;width:6px;height:6px;border-radius:50%;background:var(--c)}
.hi-art i:nth-child(1){--c:#1e8fd6;left:6px;top:20px}.hi-art i:nth-child(2){--c:#ff8a1f;right:10px;top:8px}
.hi-art i:nth-child(3){--c:#7cc242;right:0;top:70px}.hi-art i:nth-child(4){--c:#e0306a;left:16px;bottom:16px}
.hi-art i:nth-child(5){--c:#ffd21f;right:22px;bottom:4px}.hi-art i:nth-child(6){--c:#1fc3c4;left:62px;top:0}
.lp-item{border:1px solid var(--line);border-radius:11px;padding:12px 14px;display:flex;flex-direction:column;gap:7px}
.lp-item b{font-size:16px}
.lp-item small,.muted{color:var(--muted);font-size:12.5px}
.lbar{display:block;height:7px;border-radius:999px;background:#e5e9ef;overflow:hidden}
.lbar.thick{height:9px}
.lbar i{display:block;height:100%;width:0;border-radius:inherit;transition:width .5s}
.nx{list-style:none;margin:0;padding:0;display:grid;gap:4px}
.nx li{display:grid;grid-template-columns:22px minmax(0,1fr) auto;gap:10px;align-items:center;padding:6px 0}
.nx .n{font-weight:700;color:var(--muted);font-size:14px}
.nx b{display:block;font-size:14.5px;line-height:1.25;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.nx small{color:var(--muted);font-size:12px}
.nx button{border:1px solid var(--line);background:#fff;border-radius:999px;padding:4px 10px;font:inherit;font-size:12px;font-weight:600;cursor:pointer;color:var(--ink);display:inline-flex;align-items:center;gap:4px}
.nx button svg{width:11px;height:11px}
.nx button:hover{border-color:var(--brand)}
.big-row{display:flex;justify-content:space-between;align-items:center}
.big{font-family:Poppins,Inter,sans-serif;font-size:40px;font-weight:700;line-height:1.1;color:var(--ink)}
.center{text-align:center;margin:0}
.delta{display:inline-flex;align-items:center;gap:2px;color:var(--green);font-weight:700;font-size:13px}
.split{display:flex;justify-content:space-between;font-size:13px;color:var(--muted)}
.kv{display:flex;justify-content:space-between;align-items:center;font-size:15px;margin-top:4px}
.kv span{display:inline-flex;align-items:center;gap:8px}
.kv svg{color:var(--brand)}.kv .ok svg{color:var(--green)}
.duo{display:grid;grid-template-columns:1fr auto 1fr auto;gap:8px;align-items:center;margin-top:6px}
.duo small{font-size:12.5px;color:var(--muted)}
.duo .k{margin-top:-4px}
.tile{display:flex;align-items:center;gap:12px;border:1px solid var(--line);border-radius:11px;padding:12px 14px}
.tile b{font-family:Poppins,Inter,sans-serif;font-size:22px;flex:1}
.t-ic{display:grid;place-items:center;width:38px;height:38px;border-radius:9px;background:var(--ink);color:#fff}
.pill{border-radius:999px;padding:6px 14px;font-size:13px;font-weight:600;color:#fff}
.pill.orange{background:#e86a17}.pill.green{background:#3f9a3a}
.donut{--g:conic-gradient(#e5e9ef 0 100%);position:relative;width:min(170px,100%);aspect-ratio:1;margin:8px auto;border-radius:50%;background:var(--g);display:grid;place-content:center;text-align:center}
.donut::before{content:"";position:absolute;inset:22%;border-radius:50%;background:#fff}
.donut span,.donut small{position:relative}
.donut span{font-family:Poppins,Inter,sans-serif;font-size:24px;font-weight:700}
.donut small{color:var(--muted);font-size:12px;margin-top:-4px}
.legend{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;justify-content:center;gap:8px 18px}
.legend li{display:flex;flex-direction:column;align-items:center;font-size:13px}
.legend li span{display:inline-flex;align-items:center;gap:6px}
.legend li span::before{content:"";width:8px;height:8px;border-radius:50%;background:var(--c)}
.legend li b{font-family:Poppins,Inter,sans-serif;font-size:17px}
@media (max-width:820px){.lrn-grid{grid-template-columns:minmax(0,1fr)}.lrn-grid>.lc,.lrn-grid>.lc:nth-child(n){grid-column:auto}.hi-art{width:110px;height:110px}.hi-art img{inset:14px;width:82px;height:82px}}
@media (max-width:480px){.hi-art{display:none}}
"""

JS = r"""
(function () {
  var P = window.Aideation && window.Aideation.progress, root = document.getElementById('learning');
  if (!P || !root) return;
  var COURSE = 'csci391', WKEY = COURSE + '-watched', LAST = COURSE + '-last', CKEY = COURSE + '-checks';
  var COLORS = ['#1d4f9c', '#ff8a1f', '#1fc3c4', '#7cc242', '#e0306a', '#ffd21f'];
  var rows = Array.prototype.slice.call(document.querySelectorAll('.pl-row'));
  var checks = Array.prototype.slice.call(document.querySelectorAll('section.check'));
  var $ = function (id) { return document.getElementById(id); };
  var pct = function (a, b) { return b ? Math.round(100 * a / b) : 0; };
  function dur(r) { var t = (r.querySelector('.pl-dur') || {}).textContent || '0:00', p = t.split(':'); return (+p[0]) * 60 + (+p[1] || 0); }
  function part(r) { return ((r.querySelector('.pl-album') || {}).textContent || 'Course').trim(); }
  if (P.source === 'account') $('lrn-src').textContent = 'Synced with your account';

  // watching: any course video (the playlist dock or a module's own player) records how far it got
  function vidOf(v) { var m = (v.currentSrc || '').match(/([\w-]+?)(?:-zira|-david)?\.mp4/); return m ? m[1] : ''; }
  var lastSave = 0;
  function record(v, force) {
    var id = vidOf(v); if (!id || !isFinite(v.duration)) return;
    var now = Date.now(); if (!force && now - lastSave < 4000) return; lastSave = now;
    P.update(WKEY, function (w) {
      var o = w[id] || { t: 0, d: v.duration }; o.t = Math.max(o.t, force === 'end' ? v.duration : v.currentTime); o.d = v.duration; o.at = now; w[id] = o; return w;
    }, {});
    if (P.get(LAST) !== id) P.set(LAST, id);
  }
  document.addEventListener('timeupdate', function (e) { if (e.target.tagName === 'VIDEO') record(e.target); }, true);
  document.addEventListener('pause', function (e) { if (e.target.tagName === 'VIDEO') record(e.target, true); }, true);
  document.addEventListener('ended', function (e) { if (e.target.tagName === 'VIDEO') record(e.target, 'end'); }, true);

  function playRow(r) { var b = r && r.querySelector('.pl-num'); if (b) b.click(); }
  function render() {
    var w = P.get(WKEY, {}) || {}, best = P.get(CKEY, {}) || {}, last = P.get(LAST, '');
    var done = 0, started = 0, secs = {}, total = 0;
    rows.forEach(function (r) {
      var o = w[r.dataset.vid]; if (!o) return;
      var f = o.d ? o.t / o.d : 0;
      if (f >= 0.9) done++; else if (o.t > 5) started++;
      var p = part(r); secs[p] = (secs[p] || 0) + o.t; total += o.t;
    });
    var passed = 0, attempted = 0, rateSum = 0, passSum = 0;
    checks.forEach(function (c) {
      var n = c.querySelectorAll('.q').length, b = best[c.dataset.mod];
      passSum += n ? +c.dataset.pass / n : 0;
      if (b == null) return;
      attempted++; rateSum += n ? b / n : 0; if (b >= +c.dataset.pass) passed++;
    });
    var T = rows.length, C = checks.length;
    // hello card
    var lastRow = rows.filter(function (r) { return r.dataset.vid === last; })[0];
    var nextRow = rows.filter(function (r) { var o = w[r.dataset.vid]; return !o || o.t / o.d < 0.9; })[0];
    var go = $('lrn-go').querySelector('span'), any = done + started > 0;
    $('lrn-hello').firstChild.nodeValue = any ? 'Welcome back ' : 'Hi there ';
    if (lastRow && (w[last] || {}).t / ((w[last] || {}).d || 1) < 0.9) {
      $('lrn-where').innerHTML = 'Pick up where you left off: <b></b>'; $('lrn-where').querySelector('b').textContent = lastRow.dataset.title; go.textContent = 'Continue';
    } else if (any && nextRow) {
      $('lrn-where').innerHTML = 'Next up: <b></b>'; $('lrn-where').querySelector('b').textContent = nextRow.dataset.title; go.textContent = 'Play next';
    } else if (any) { $('lrn-where').textContent = 'You have watched every track. Try the practice checks, or rewatch a favorite.'; go.textContent = 'Play again'; }
    $('lrn-go').onclick = function () { playRow(lastRow && go.textContent === 'Continue' ? lastRow : nextRow || rows[0]); };
    // learning path
    $('lrn-t').textContent = done; $('lrn-tn').textContent = T; $('lrn-bar-t').style.width = pct(done, T) + '%';
    $('lrn-c').textContent = passed; $('lrn-cn').textContent = C; $('lrn-bar-c').style.width = pct(passed, C) + '%';
    // up next
    var list = rows.filter(function (r) { var o = w[r.dataset.vid]; return !o || o.t / o.d < 0.9; }).slice(0, 4);
    $('lrn-next').innerHTML = '';
    list.forEach(function (r) {
      var li = document.createElement('li'), m = Math.round(dur(r) / 60);
      li.innerHTML = '<span class="n"></span><span><b></b><small></small></span><button type="button"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l11-6.5z" fill="currentColor"/></svg>Play</button>';
      li.querySelector('.n').textContent = (rows.indexOf(r) + 1) + '.';
      li.querySelector('b').textContent = r.dataset.title;
      li.querySelector('small').textContent = (r.dataset.sub || '').split(' · ')[0] + ' · ' + (m || 1) + ' min';
      li.querySelector('button').setAttribute('aria-label', 'Play ' + r.dataset.title);
      li.querySelector('button').onclick = function () { playRow(r); };
      $('lrn-next').appendChild(li);
    });
    if (!list.length) $('lrn-next').innerHTML = '<li class="muted">Every track watched. Nice work.</li>';
    // success rate
    var rate = attempted ? Math.round(100 * rateSum / attempted) : null;
    $('lrn-rate').textContent = rate == null ? '–' : rate + '%';
    $('lrn-bar-r').style.width = (rate || 0) + '%';
    $('lrn-pass').textContent = C ? Math.round(100 * passSum / C) + '%' : '–';
    $('lrn-att').textContent = attempted; $('lrn-pas').textContent = passed;
    $('lrn-bar-p').style.width = pct(passed, C) + '%'; $('lrn-pas-pct').textContent = pct(passed, C);
    // progress statistics
    $('lrn-total').textContent = pct(done + passed, T + C) + '%';
    $('lrn-bar-a').style.width = pct(done, T) + '%'; $('lrn-pt').textContent = pct(done, T) + '%';
    $('lrn-bar-b').style.width = pct(passed, C) + '%'; $('lrn-pc').textContent = pct(passed, C) + '%';
    $('lrn-ip').textContent = started; $('lrn-done').textContent = done;
    // where the time goes
    var parts = Object.keys(secs).sort(function (a, b) { return secs[b] - secs[a]; }), at = 0, stops = [];
    $('lrn-min').textContent = Math.round(total / 60);
    var leg = $('lrn-legend'); leg.innerHTML = '';
    parts.forEach(function (p, i) {
      var share = total ? 100 * secs[p] / total : 0, c = COLORS[i % COLORS.length];
      stops.push(c + ' ' + at + '% ' + (at + share) + '%'); at += share;
      var li = document.createElement('li'); li.style.setProperty('--c', c);
      li.innerHTML = '<span></span><b></b>'; li.querySelector('span').textContent = p; li.querySelector('b').textContent = share.toFixed(1) + '%';
      leg.appendChild(li);
    });
    if (!parts.length) leg.innerHTML = '<li class="muted">Watch a track and it shows up here.</li>';
    $('lrn-donut').style.setProperty('--g', stops.length ? 'conic-gradient(' + stops.join(',') + ')' : 'conic-gradient(#e5e9ef 0 100%)');
  }
  var queued = 0;
  P.on(function (k) { if (k === WKEY || k === CKEY || k === LAST) { cancelAnimationFrame(queued); queued = requestAnimationFrame(render); } });
  render();
})();
"""
