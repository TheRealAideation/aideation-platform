"""The learner-progress store: one interface for everything a learner does on the site.

Pages never touch localStorage directly. They call

    Aideation.progress.get(key, fallback)      -> the stored value (or fallback)
    Aideation.progress.set(key, value)         -> save it, then tell every listener
    Aideation.progress.update(key, fn, fallback)
    Aideation.progress.on(fn)                  -> fn(key) after any change, from this tab or another
    Aideation.progress.source                  -> 'browser' today, 'account' once accounts are on

Where the records live is an *adapter*:

  * LocalAdapter   - this browser (localStorage). The default, and the offline cache for the remote one.
  * RemoteAdapter  - the Aideation accounts API. Switched on by setting catalog.API_BASE (the
                     <meta name="aideation-api"> tag). It reads and writes the local cache immediately, then
                     syncs with the API in the background:
                         GET  {API}/progress            -> {key: value, ...} for the signed-in learner
                         PUT  {API}/progress/{key}      body: JSON value
                     (cookies carry the session; a failed call just leaves the local copy as it is).

To plug in another data source, add an adapter with the same two methods - load(key) and save(key, value) -
plus an optional pull(emit) that fetches remote records and calls emit(key) for each one it changes.

Keys in use (values are JSON):
  csci391-checks     {moduleId: bestScore}                      practice checks
  csci391-watched    {trackId: {t: secondsReached, d: duration, at: epochMs}}
  csci391-last       trackId                                    last track played
  aideation-liked, aideation-favorites, aideation-liked-courses {id: true}
"""

JS = r"""
(function () {
  var meta = function (n) { var m = document.querySelector('meta[name="' + n + '"]'); return m ? m.content : ''; };
  function LocalAdapter() {
    return {
      load: function (k) { try { var v = localStorage.getItem(k); return v == null ? null : JSON.parse(v); } catch (e) { return null; } },
      save: function (k, v) { try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
    };
  }
  function RemoteAdapter(base, cache) {
    var timers = {};
    return {
      load: cache.load,
      save: function (k, v) {
        cache.save(k, v);
        clearTimeout(timers[k]);
        timers[k] = setTimeout(function () {
          fetch(base + '/progress/' + encodeURIComponent(k), { method: 'PUT', credentials: 'include',
            headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(v) }).catch(function () {});
        }, 800);
      },
      pull: function (emit) {
        fetch(base + '/progress', { credentials: 'include' })
          .then(function (r) { return r.ok ? r.json() : {}; })
          .then(function (all) { Object.keys(all || {}).forEach(function (k) { cache.save(k, all[k]); emit(k); }); })
          .catch(function () {});
      }
    };
  }
  var api = meta('aideation-api').replace(/\/$/, '');
  var adapter = api ? RemoteAdapter(api, LocalAdapter()) : LocalAdapter(), subs = [];
  function emit(k) { subs.forEach(function (f) { try { f(k); } catch (e) {} }); }
  var store = {
    source: api ? 'account' : 'browser',
    get: function (k, fallback) { var v = adapter.load(k); return v == null ? fallback : v; },
    set: function (k, v) { adapter.save(k, v); emit(k); },
    update: function (k, fn, fallback) { var v = fn(store.get(k, fallback)); store.set(k, v); return v; },
    on: function (fn) { subs.push(fn); }
  };
  window.addEventListener('storage', function (e) { if (e.key) emit(e.key); });   // another tab changed something
  if (adapter.pull) adapter.pull(emit);
  window.Aideation = window.Aideation || {};
  window.Aideation.progress = store;
})();
"""
