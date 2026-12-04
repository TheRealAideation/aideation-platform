"""The learner-progress store: one interface for everything a learner does on the site.

Pages never touch localStorage directly. They call

    Aideation.progress.get(key, fallback)      -> the stored value (or fallback)
    Aideation.progress.set(key, value)         -> save it, then tell every listener
    Aideation.progress.update(key, fn, fallback)
    Aideation.progress.on(fn)                  -> fn(key) after any change, from this tab or another
    Aideation.progress.source                  -> 'browser' today, 'account' once accounts are on

Where the records live is an *adapter*:

  * LocalAdapter   - this browser (localStorage). The default, and the offline cache for the remote one.
  * RemoteAdapter  - the learner's Aideation account (the access service in worker/, at catalog.API_BASE). Used
                     while someone is signed in (with GitHub or Google). It reads and writes the local cache at
                     once, then syncs in the background:
                         GET  {API}/progress            -> {key: value, ...} for the signed-in learner
                         PUT  {API}/progress/{key}      body: JSON value
                     with the session token in an Authorization header. On sign-in, what's in the browser is merged
                     with what's in the account (best scores, furthest positions), so nothing done before signing
                     in is lost. A failed call just leaves the local copy as it is.

Signing in (Aideation.auth):
    Aideation.auth.account()      -> {name, email, avatar, role, ...} or null
    Aideation.auth.signOut()
    Aideation.auth.on(fn)         -> fn() whenever someone signs in or out, or sign-in fails (auth.error())
The service sends the visitor back with #aideation_signin=<one-time code>; this trades it for a session token
(POST {API}/auth/exchange), keeps that in localStorage (aideation-session), and removes it from the address.

To plug in another data source, add an adapter with the same two methods - load(key) and save(key, value) -
plus an optional pull(emit) that fetches remote records and calls emit(key) for each one it changes.

Keys in use (values are JSON):
  csci391-checks     {moduleId: bestScore}                      practice checks
  csci391-watched    {trackId: {t: secondsReached, d: duration, at: epochMs}}
  csci391-last       trackId                                    last track played
  aideation-liked, aideation-favorites, aideation-liked-courses {id: true}
"""

# What syncs to an account: the progress keys above (never sign-in state, language or other settings).
SYNC_KEYS = ["csci391-checks", "csci391-watched", "csci391-last", "aideation-liked", "aideation-favorites",
             "aideation-liked-courses"]

JS = r"""
(function () {
  var meta = function (n) { var m = document.querySelector('meta[name="' + n + '"]'); return m ? m.content : ''; };
  var api = meta('aideation-api').replace(/\/$/, ''), SKEY = 'aideation-session';
  var SYNC = __SYNC__;
  function LocalAdapter() {
    return {
      load: function (k) { try { var v = localStorage.getItem(k); return v == null ? null : JSON.parse(v); } catch (e) { return null; } },
      save: function (k, v) { try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
    };
  }
  var local = LocalAdapter(), adapter = local, subs = [], authSubs = [], session = null, signinError = '';
  function emit(k) { subs.forEach(function (f) { try { f(k); } catch (e) {} }); }
  function announce() {
    authSubs.forEach(function (f) { try { f(); } catch (e) {} });
    try { document.dispatchEvent(new CustomEvent('aideation-auth')); } catch (e) {}
  }
  function call(method, path, body) {
    var h = { 'Content-Type': 'application/json' };
    if (session) h.Authorization = 'Bearer ' + session.token;
    return fetch(api + path, { method: method, headers: h, body: body === undefined ? undefined : JSON.stringify(body) })
      .then(function (r) {
        if (r.status === 401 && session && path.indexOf('/auth/') !== 0) { dropSession(); throw new Error('signed out'); }
        return r.json().catch(function () { return {}; }).then(function (j) { if (!r.ok) throw new Error(j.error || 'failed'); return j; });
      });
  }

  // Merge what's in this browser with what's in the account: best scores, furthest/latest positions, every like.
  function merge(a, b) {
    if (a == null) return b;
    if (b == null) return a;
    if (typeof a === 'number' && typeof b === 'number') return Math.max(a, b);
    if (typeof a !== 'object' || typeof b !== 'object' || Array.isArray(a) || Array.isArray(b)) return b;
    if ('at' in a && 'at' in b) return (a.at || 0) > (b.at || 0) ? a : b;
    var out = {};
    Object.keys(a).forEach(function (k) { out[k] = a[k]; });
    Object.keys(b).forEach(function (k) { out[k] = k in a ? merge(a[k], b[k]) : b[k]; });
    return out;
  }
  var same = function (x, y) { return JSON.stringify(x) === JSON.stringify(y); };

  function RemoteAdapter(cache) {
    var timers = {};
    function push(k, v) { return call('PUT', '/progress/' + encodeURIComponent(k), v == null ? null : v).catch(function () {}); }
    return {
      load: cache.load,
      save: function (k, v) {
        cache.save(k, v);
        if (SYNC.indexOf(k) < 0) return;
        clearTimeout(timers[k]);
        timers[k] = setTimeout(function () { push(k, v); }, 800);
      },
      pull: function () {
        return call('GET', '/progress').then(function (server) {
          SYNC.forEach(function (k) {
            var l = cache.load(k), s = server[k], m = merge(l, s);
            if (m == null) return;
            if (!same(m, s)) push(k, m);
            if (!same(m, l)) { cache.save(k, m); emit(k); }
          });
        }).catch(function () {});
      }
    };
  }

  function useAccount() { adapter = RemoteAdapter(local); return adapter.pull(); }
  function dropSession() {
    session = null; adapter = local;
    try { localStorage.removeItem(SKEY); } catch (e) {}
    announce();
  }
  function keep(s) { session = s; try { localStorage.setItem(SKEY, JSON.stringify(s)); } catch (e) {} }

  if (api) {
    try {
      var saved = JSON.parse(localStorage.getItem(SKEY) || 'null');
      if (saved && saved.token && saved.expires > new Date().toISOString()) session = saved;
    } catch (e) {}
    // Coming back from GitHub or Google: take the one-time code (or the problem) out of the address.
    var frag = new URLSearchParams(location.hash.replace(/^#/, ''));
    var handoff = frag.get('aideation_signin');
    if (handoff || frag.has('aideation_error')) {
      signinError = frag.get('aideation_error') || '';
      history.replaceState(null, '', location.pathname + location.search);
    }
    if (handoff) {
      fetch(api + '/auth/exchange', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ code: handoff }) })
        .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || 'failed'); return j; }); })
        .then(function (j) { keep(j); return useAccount(); })
        .catch(function (e) { signinError = (e && e.message && e.message !== 'failed' && e.message !== 'Failed to fetch') ? e.message : "Signing in didn't work. Please try again."; })
        .then(announce);
    } else if (session) {
      useAccount();
      call('GET', '/account').then(function (j) { session.account = j.account; keep(session); announce(); }).catch(function () {});
    }
    if (signinError) setTimeout(announce, 0);
  }

  var store = {
    get source() { return session ? 'account' : 'browser'; },
    get: function (k, fallback) { var v = adapter.load(k); return v == null ? fallback : v; },
    set: function (k, v) { adapter.save(k, v); emit(k); },
    update: function (k, fn, fallback) { var v = fn(store.get(k, fallback)); store.set(k, v); return v; },
    on: function (fn) { subs.push(fn); }
  };
  var auth = {
    available: !!api,
    account: function () { return session ? (session.account || {}) : null; },
    error: function () { return signinError; },
    clearError: function () { signinError = ''; },
    signOut: function () {
      var t = session && session.token;
      dropSession();
      if (t) fetch(api + '/account/logout', { method: 'POST', headers: { Authorization: 'Bearer ' + t } }).catch(function () {});
    },
    on: function (fn) { authSubs.push(fn); }
  };
  window.addEventListener('storage', function (e) {
    if (e.key === SKEY) { location.reload(); return; }            // signed in or out in another tab
    if (e.key) emit(e.key);                                       // another tab changed something
  });
  window.Aideation = window.Aideation || {};
  window.Aideation.progress = store;
  window.Aideation.auth = auth;
})();
""".replace("__SYNC__", __import__("json").dumps(SYNC_KEYS))
