"""Password lock for instructor-guide.html (a stopgap until real authentication and authorization).

The site is static and the repository is public, so a password check in JavaScript alone would hide nothing:
the guide would still be readable in the page source. Instead the build encrypts the whole guide
(AES-256-GCM, key from PBKDF2-SHA256) and publishes only a password prompt plus the ciphertext.
The browser decrypts it with the Web Crypto API once the right password is typed.

Several secrets can open it (envelope encryption): the guide is encrypted once with a random content key, and that
key is wrapped once per secret - the master password, plus every active invite code (see admin_db.py and the admin
tool, admin.py). Any one of them unwraps the content key in the browser. A revoked or expired code drops out at the
next build, and every build uses a fresh content key, so a removed code stops working once the rebuilt page is live.

The password is never committed. It comes from, in order:
  * the CSCI391_GUIDE_PASSWORD environment variable, or
  * curriculum/private/guide_password.txt (gitignored; created with a random password on first build).
Change the password by editing that file (or setting the variable) and rebuilding.

With the access service switched on (catalog.ACCESS_API, see worker/README.md), invite codes live in its database
instead: the page also wraps the content key with ACCESS_KEY, a random key that only the build and the service know
(curriculum/private/access_key.txt, gitignored). Typing a code asks the service, which returns ACCESS_KEY only for an
active code - so codes start and stop working at once, without a rebuild, and no code is ever in the page.

Secrets are compared case-insensitively, ignoring spaces, dashes and underscores (normalize()), so an invite code
reads the same however it's typed.
"""
import base64
import html
import os
import random
import re
import secrets

HERE = os.path.dirname(os.path.abspath(__file__))
PRIVATE = os.path.join(HERE, "private")
PW_FILE = os.path.join(PRIVATE, "guide_password.txt")
ACCESS_KEY_FILE = os.path.join(PRIVATE, "access_key.txt")
ITERATIONS = 310_000


def normalize(secret):
    return re.sub(r"[\s_-]+", "", secret).upper()


def password():
    pw = os.environ.get("CSCI391_GUIDE_PASSWORD", "").strip()
    if pw:
        return pw
    if os.path.exists(PW_FILE):
        pw = open(PW_FILE, encoding="utf8").read().strip()
        if pw:
            return pw
    os.makedirs(PRIVATE, exist_ok=True)
    pw = "-".join(secrets.token_hex(3) for _ in range(4))
    with open(PW_FILE, "w", encoding="utf8") as f:
        f.write(pw + "\n")
    print(f"Created a new instructor's guide password in {PW_FILE}")
    return pw


def access_key():
    """The 32-byte key the access service hands out for an active invite code (created on first use)."""
    k = os.environ.get("AIDEATION_ACCESS_KEY", "").strip()
    if not k and os.path.exists(ACCESS_KEY_FILE):
        k = open(ACCESS_KEY_FILE, encoding="utf8").read().strip()
    if not k:
        os.makedirs(PRIVATE, exist_ok=True)
        k = base64.b64encode(secrets.token_bytes(32)).decode("ascii")
        with open(ACCESS_KEY_FILE, "w", encoding="utf8") as f:
            f.write(k + "\n")
        print(f"Created a new access-service key in {ACCESS_KEY_FILE} (store it in the Worker: see worker/README.md)")
    raw = base64.b64decode(k)
    if len(raw) != 32:
        raise ValueError("The access key must be 32 bytes, base64-encoded.")
    return raw


def _kdf(secret, salt, iterations):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=iterations).derive(normalize(secret).encode("utf8"))


def encrypt(plaintext, keys, raw_keys=()):
    """Encrypt once with a random content key; wrap that key for each secret in keys (typed: password, codes) and for
    each 32-byte key in raw_keys (handed out by the access service). Returns the published blob."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    b64 = lambda b: base64.b64encode(b).decode("ascii")  # noqa: E731
    content_key, salt, iv = secrets.token_bytes(32), secrets.token_bytes(16), secrets.token_bytes(12)
    ct = AESGCM(content_key).encrypt(iv, plaintext.encode("utf8"), None)
    wrapped = []
    for secret in {normalize(k) for k in keys if k and k.strip()}:
        wiv = secrets.token_bytes(12)
        wrapped.append({"iv": b64(wiv), "w": b64(AESGCM(_kdf(secret, salt, ITERATIONS)).encrypt(wiv, content_key, None))})
    for raw in raw_keys:
        wiv = secrets.token_bytes(12)
        wrapped.append({"iv": b64(wiv), "w": b64(AESGCM(raw).encrypt(wiv, content_key, None))})
    random.SystemRandom().shuffle(wrapped)   # nothing in the page says which entry is the master password
    return {"salt": b64(salt), "iv": b64(iv), "ct": b64(ct), "iter": ITERATIONS, "keys": wrapped}


def decrypt(blob, secret):
    """The guide's HTML if secret opens it, else None (used by the tests; the browser does the same in GATE's script)."""
    return _open(blob, _kdf(secret, base64.b64decode(blob["salt"]), blob["iter"]))


def decrypt_with_key(blob, raw):
    """The guide's HTML if the 32-byte key raw (what the access service returns) opens it, else None."""
    return _open(blob, raw)


def _open(blob, key):
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    d = base64.b64decode
    wrap_key = AESGCM(key)
    for k in blob["keys"]:
        try:
            content_key = wrap_key.decrypt(d(k["iv"]), d(k["w"]), None)
        except InvalidTag:
            continue
        return AESGCM(content_key).decrypt(d(blob["iv"]), d(blob["ct"]), None).decode("utf8")
    return None


def read_blob(page_html):
    import json
    m = re.search(r"var DATA = (.*?), (?:API|SKEY) = ", page_html, re.S)
    return json.loads(m.group(1)) if m and m.group(1) != "null" else None


def active_invites():
    """Invite codes that may open the guide right now, from the admin database (none if there is no database yet)."""
    try:
        import admin_db
    except ImportError:
        return []
    return admin_db.active_codes() if os.path.exists(admin_db.DB_PATH) else []


def locked_page(guide_html, title, api=None):
    """The published instructor-guide.html: a password prompt and the encrypted guide. Never the plaintext.
    api: the access service's address (default catalog.ACCESS_API); empty means codes come from the local database."""
    import json
    if api is None:
        import catalog
        api = catalog.ACCESS_API
    api = (api or "").rstrip("/")
    invites = active_invites()
    try:
        blob = encrypt(guide_html, [password()] + invites, [access_key()] if api else [])
    except ImportError:
        blob = None  # no crypto library: publish the prompt with nothing behind it rather than the plaintext
    if blob is not None and invites:
        print(f"Instructor's guide: {len(invites)} active invite code(s) can open it, plus the password")
    data = "null" if blob is None else json.dumps(blob, separators=(",", ":"))
    if api:
        print(f"Instructor's guide: invite codes are checked by {api}")
    return GATE.replace("__TITLE__", html.escape(title)).replace("__API__", json.dumps(api)).replace("__DATA__", data)


GATE = r"""<!DOCTYPE html>
<!-- GENERATED FILE: built by curriculum/build_site.py. The guide below is encrypted; see curriculum/guide_lock.py. -->
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="robots" content="noindex, nofollow">
<title>__TITLE__</title>
<link rel="icon" href="favicon.ico" sizes="any">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>
:root{--brand:#1d4f9c;--brand-d:#143a75;--ink:#1b2533;--muted:#566173;--line:#e1e7ef;--soft:#f5f8fc}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:grid;place-items:center;padding:24px 16px;background:var(--soft);color:var(--ink);font-family:Inter,'Segoe UI',system-ui,Arial,sans-serif}
.card{width:100%;max-width:420px;background:#fff;border:1px solid var(--line);border-radius:18px;padding:30px 28px;box-shadow:0 10px 30px rgba(0,0,0,.06)}
.brand{display:inline-block;background:var(--brand);color:#fff;border-radius:6px;padding:5px 8px;font-size:13px;font-weight:800;letter-spacing:.04em}
h1{font-size:24px;margin:14px 0 6px}
p{margin:0 0 18px;color:var(--muted);font-size:15px;line-height:1.5}
label{display:block;font-weight:600;font-size:14px;margin-bottom:6px}
input{width:100%;font:inherit;font-size:16px;padding:11px 12px;border:1.5px solid var(--line);border-radius:8px}
input:focus{outline:none;border-color:var(--brand);box-shadow:0 0 0 3px rgba(29,79,156,.15)}
button{margin-top:14px;width:100%;font:inherit;font-weight:700;font-size:15px;color:#fff;background:var(--brand);border:0;border-radius:8px;padding:12px;cursor:pointer}
button:hover{background:var(--brand-d)}
button[disabled]{opacity:.6;cursor:progress}
.err{color:#b3261e;font-size:14px;margin:10px 0 0;min-height:1.2em}
.padlock{float:right;display:grid;place-items:center;width:46px;height:46px;border-radius:50%;background:linear-gradient(135deg,#1d4f9c,#1fc3c4)}
.padlock svg{width:22px;height:22px;fill:none;stroke:#fff;stroke-width:2.2;stroke-linecap:round}
.tag{display:inline-flex;align-items:center;gap:5px;margin-left:8px;font-size:12px;font-weight:700;color:var(--brand);background:#e8f0fb;border-radius:999px;padding:4px 9px}
.back{display:block;margin-top:18px;font-size:14px;color:var(--brand)}
</style>
</head>
<body>
<form class="card" id="gate" autocomplete="off">
  <span class="padlock" aria-hidden="true"><svg viewBox="0 0 24 24"><rect x="5" y="10.5" width="14" height="10" rx="2.2"/><path d="M8.2 10.5V7.8a3.8 3.8 0 0 1 7.6 0v2.7"/></svg></span>
  <span class="brand">CSCI 391</span><span class="tag">Locked content</span>
  <h1>Instructor's guide</h1>
  <p>This guide holds quiz questions and answer keys, so it's for instructors only. Enter your invite code or the password to open it.</p>
  <label for="pw">Invite code or password</label>
  <input id="pw" type="password" autocomplete="current-password" placeholder="XXXX-XXXX-XXXX" autocapitalize="characters" spellcheck="false" required autofocus>
  <button type="submit" id="go">Open the guide</button>
  <p class="err" id="err" role="alert"></p>
  <a class="back" href="csci391.html">← Back to the course site</a>
</form>
<script>
(function () {
  var DATA = __DATA__, API = __API__, SKEY = 'csci391-guide-key';
  var form = document.getElementById('gate'), err = document.getElementById('err'), go = document.getElementById('go');
  function bytes(b64) { var s = atob(b64), a = new Uint8Array(s.length); for (var i = 0; i < s.length; i++) a[i] = s.charCodeAt(i); return a; }
  function show(text) { document.open(); document.write(text); document.close(); }
  function open(key) {
    return crypto.subtle.decrypt({ name: 'AES-GCM', iv: bytes(DATA.iv) }, key, bytes(DATA.ct))
      .then(function (buf) { return new TextDecoder().decode(buf); });
  }
  if (!DATA || !window.crypto || !crypto.subtle) {
    err.textContent = !DATA ? 'The guide was built without encryption support, so it is not available here.'
                            : 'This browser cannot open the guide (Web Crypto is unavailable).';
    go.disabled = true; return;
  }
  function contentKey(raw) { return crypto.subtle.importKey('raw', raw, 'AES-GCM', false, ['decrypt']); }
  // Stay unlocked for this browser tab's session (the content key changes with every build, so a stale one just fails).
  try {
    var saved = sessionStorage.getItem(SKEY);
    if (saved) contentKey(bytes(saved)).then(open).then(show)
      .catch(function () { try { sessionStorage.removeItem(SKEY); } catch (e) {} });
  } catch (e) {}
  // The typed secret derives one wrapping key; try it on each wrapped copy of the content key (the password, or a code).
  function unwrap(wrapKey, i) {
    if (i >= DATA.keys.length) return Promise.reject(new Error('no match'));
    var k = DATA.keys[i];
    return crypto.subtle.decrypt({ name: 'AES-GCM', iv: bytes(k.iv) }, wrapKey, bytes(k.w))
      .catch(function () { return unwrap(wrapKey, i + 1); });
  }
  // Not the password (or a code built into the page): if it looks like an invite code, ask the access service.
  // It returns a key that opens the guide only for an active code. Nothing else typed here is ever sent.
  function viaService(code) {
    if (!API || !/^[A-HJ-NP-Z2-9]{12}$/.test(code)) return Promise.reject(new Error('no match'));
    return fetch(API + '/unlock', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ code: code }) })
      .then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (j) {
          if (!r.ok || !j.key) { var e = new Error('refused'); if (r.status === 429 || r.status >= 500) e.shown = j.error; throw e; }
          return crypto.subtle.importKey('raw', bytes(j.key), 'AES-GCM', false, ['decrypt']);
        });
      }, function () {
        var e = new Error('offline'); e.shown = "Couldn't reach the sign-in service to check that code. Check your connection and try again."; throw e;
      })
      .then(function (key) { return unwrap(key, 0); });
  }
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    err.textContent = ''; go.disabled = true; go.textContent = 'Checking…';
    var typed = document.getElementById('pw').value.replace(/[\s_-]+/g, '').toUpperCase(), raw;
    crypto.subtle.importKey('raw', new TextEncoder().encode(typed), 'PBKDF2', false, ['deriveKey'])
      .then(function (base) {
        return crypto.subtle.deriveKey({ name: 'PBKDF2', salt: bytes(DATA.salt), iterations: DATA.iter, hash: 'SHA-256' },
                                       base, { name: 'AES-GCM', length: 256 }, false, ['decrypt']);
      })
      .then(function (wrapKey) { return unwrap(wrapKey, 0).catch(function () { return viaService(typed); }); })
      .then(function (r) { raw = new Uint8Array(r); return contentKey(raw).then(open); })
      .then(function (text) {
        try { sessionStorage.setItem(SKEY, btoa(String.fromCharCode.apply(null, raw))); } catch (e) {}
        show(text);
      })
      .catch(function (x) {
        err.textContent = (x && x.shown) || 'That code or password is not right, or the code has expired.'; go.disabled = false; go.textContent = 'Open the guide';
        document.getElementById('pw').select();
      });
  });
})();
</script>
</body>
</html>
"""
