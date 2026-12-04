"""Shared fixtures for the course-site test suite.

Run everything:      python -m pytest
Skip browser tests:  python -m pytest -m "not browser"
"""
import functools
import http.server
import os
import socket
import subprocess
import sys
import threading
from html.parser import HTMLParser

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUR = os.path.join(ROOT, "curriculum")
sys.path.insert(0, CUR)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf8") as f:
        return f.read()


class Page(HTMLParser):
    """Collects what the tests check: ids, links, images, headings, scripts."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.links, self.imgs, self.tags, self.scripts = [], [], [], [], []
        self._in_script = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.append((tag, a))
        if "id" in a:
            self.ids.append(a["id"])
        for k in ("href", "src"):
            if a.get(k):
                self.links.append((tag, k, a[k]))
        if tag == "img":
            self.imgs.append(a)
        if tag == "script" and "src" not in a:
            self._in_script = True
            self.scripts.append("")

    def handle_endtag(self, tag):
        if tag == "script":
            self._in_script = False

    def handle_data(self, data):
        if self._in_script:
            self.scripts[-1] += data


def parse(text):
    p = Page()
    p.feed(text)
    return p


@pytest.fixture(scope="session")
def tracked():
    """Files committed to git: what GitHub Pages will actually serve."""
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return set(out.splitlines())


@pytest.fixture(scope="session")
def course_html():
    return read("csci391.html")


@pytest.fixture(scope="session")
def guide_html():
    return read("instructor-guide.html")


@pytest.fixture(scope="session")
def site():
    import build_site
    return build_site


@pytest.fixture(scope="session")
def server():
    """Serve the repository over HTTP, the way GitHub Pages does."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{port}"
    httpd.shutdown()


@pytest.fixture(scope="session")
def catalog_html():
    return read("index.html")


# ── the access service (worker/), run locally by wrangler with a throwaway database ──
WORKER = os.path.join(ROOT, "worker")


class Service:
    """A running local access service, and a tiny JSON client for it."""

    def __init__(self, url, access_key, setup_code):
        self.url, self.access_key, self.setup_code = url, access_key, setup_code

    def follow(self, url):
        """GET without following redirects: (status, Location or page text)."""
        import urllib.error
        import urllib.request

        class Stop(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k):
                return None
        try:
            with urllib.request.build_opener(Stop).open(url, timeout=30) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.headers.get("Location") or e.read().decode()

    def sign_in(self, provider, return_to="http://127.0.0.1:9/csci391.html", **params):
        """The whole browser dance, by hand: start -> provider -> callback -> page. Returns the page address."""
        import urllib.parse
        q = urllib.parse.urlencode({"return_to": return_to, **params})
        status, to_provider = self.follow(f"{self.url}/auth/{provider}/start?{q}")
        assert status == 302, to_provider
        status, to_callback = self.follow(to_provider)
        assert status == 302, to_callback
        status, to_page = self.follow(to_callback)
        assert status == 302, to_page
        return to_page

    def call(self, method, path, body=None, token=None, origin=None, ip=None):
        import json
        import urllib.error
        import urllib.request
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        if origin:
            headers["Origin"] = origin
        if ip:
            headers["CF-Connecting-IP"] = ip
        data = body if isinstance(body, bytes) else (json.dumps(body).encode() if body is not None else None)
        req = urllib.request.Request(self.url + path, method=method, headers=headers, data=data)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read()
                return r.status, json.loads(raw) if raw else {}, dict(r.headers)
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}"), dict(e.headers)


class FakeOAuth:
    """Stands in for GitHub and Google: approves at once, checks the client secret (and Google's PKCE), and returns
    one person - the same verified email on both, so the two sign-ins should land in one account."""
    SECRET = {"github": "gh-test-secret", "google": "g-test-secret"}
    PEOPLE = {"github": {"id": 4242, "login": "octo", "name": "Octo Cat", "avatar_url": "https://avatars.example/octo.png",
                         "email": "octo@example.edu"},
              "google": {"sub": "g-777", "name": "Octo Cat", "picture": "https://avatars.example/octo-g.png",
                         "email": "Octo@Example.edu", "email_verified": True}}

    def __init__(self):
        self.codes = {}   # code -> (provider, code_challenge)
        self.seen = []    # token requests, for the tests to look at


@pytest.fixture(scope="session")
def fake_oauth():
    import base64
    import hashlib
    import json
    import urllib.parse
    fake = FakeOAuth()

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, status, body=None, headers=()):
            self.send_response(status)
            for k, v in headers:
                self.send_header(k, v)
            data = json.dumps(body).encode() if body is not None else b""
            if body is not None:
                self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            q = dict(urllib.parse.parse_qsl(u.query))
            name, what = u.path.strip("/").split("/", 1)
            if what == "authorize":
                code = "code-" + os.urandom(6).hex()
                fake.codes[code] = (name, q.get("code_challenge"))
                back = q["redirect_uri"] + "?" + urllib.parse.urlencode({"code": code, "state": q["state"]})
                return self.send(302, headers=[("Location", back)])
            if self.headers.get("Authorization") != f"Bearer token-{name}":
                return self.send(401, {"error": "bad token"})
            person = FakeOAuth.PEOPLE[name]
            if what == "user":
                return self.send(200, {k: person[k] for k in ("id", "login", "name", "avatar_url")})
            if what == "emails":
                return self.send(200, [{"email": "old@example.edu", "primary": False, "verified": False},
                                       {"email": person["email"], "primary": True, "verified": True}])
            if what == "userinfo":
                return self.send(200, person)
            self.send(404, {"error": "unknown"})

        def do_POST(self):
            name = self.path.strip("/").split("/")[0]
            form = dict(urllib.parse.parse_qsl(self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()))
            fake.seen.append((name, form))
            provider, challenge = fake.codes.pop(form.get("code"), (None, None))
            ok = provider == name and form.get("client_secret") == FakeOAuth.SECRET[name]
            if name == "google":
                v = form.get("code_verifier", "")
                ok = ok and challenge == base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).decode().rstrip("=")
            self.send(200, {"access_token": f"token-{name}"} if ok else {"error": "bad_verification_code"})

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    fake.url = f"http://127.0.0.1:{port}"
    yield fake
    httpd.shutdown()


@pytest.fixture(scope="session")
def access_service(tmp_path_factory, fake_oauth):
    """The Worker under `wrangler dev`, with a fresh local D1 database and throwaway secrets.
    Skipped when wrangler isn't installed (cd worker; npm install)."""
    import base64
    import shutil
    import time
    import urllib.request
    npx = shutil.which("npx") or shutil.which("npx.cmd")
    if not npx or not os.path.isdir(os.path.join(WORKER, "node_modules", "wrangler")):
        pytest.skip("the access service needs wrangler: cd worker; npm install")
    state = str(tmp_path_factory.mktemp("d1"))
    env = {**os.environ, "WRANGLER_SEND_METRICS": "false", "CI": "1"}
    subprocess.run([npx, "wrangler", "d1", "execute", "aideation-access", "--local", "--persist-to", state,
                    "--file", "schema.sql"], cwd=WORKER, check=True, capture_output=True, env=env)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    key = base64.b64encode(os.urandom(32)).decode()
    setup = "TEST-" + os.urandom(6).hex().upper()
    proc = subprocess.Popen([npx, "wrangler", "dev", "--ip", "127.0.0.1", "--port", str(port), "--persist-to", state,
                             "--var", f"ACCESS_KEY:{key}", "--var", f"SETUP_CODE:{setup}",
                             "--var", f"OAUTH_TEST_BASE:{fake_oauth.url}",
                             "--var", "ALLOWED_ORIGINS:https://therealaideation.github.io,http://127.0.0.1:8000",
                             "--var", "GITHUB_CLIENT_ID:gh-test-id", "--var", f"GITHUB_CLIENT_SECRET:{FakeOAuth.SECRET['github']}",
                             "--var", "GOOGLE_CLIENT_ID:g-test-id", "--var", f"GOOGLE_CLIENT_SECRET:{FakeOAuth.SECRET['google']}"],
                            cwd=WORKER, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0), start_new_session=os.name != "nt")
    url = f"http://127.0.0.1:{port}"
    try:
        for _ in range(120):
            try:
                urllib.request.urlopen(url + "/status", timeout=2).read()
                break
            except Exception:
                if proc.poll() is not None:
                    pytest.fail("wrangler dev exited early")
                time.sleep(0.5)
        else:
            pytest.fail("the access service didn't start within 60 seconds")
        yield Service(url, key, setup)
    finally:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
        else:
            import signal
            os.killpg(proc.pid, signal.SIGTERM)
        proc.wait(timeout=30)


@pytest.fixture(scope="session")
def service_admin(access_service):
    """The first admin, created through /setup. Returns (username, password, token)."""
    pw = "test-" + os.urandom(8).hex()
    status, body, _ = access_service.call("POST", "/setup", {"setupCode": access_service.setup_code,
                                                             "username": "Ada", "password": pw})
    assert status == 200, body
    return "ada", pw, body["token"]


@pytest.fixture(scope="session")
def site_with_service(access_service):
    """The site served like the real one, but with every page pointed at the local access service (its
    <meta name="aideation-api">). Pages are rewritten as they're served, so redirects back from sign-in get them too."""
    import re
    api = access_service.url.encode()

    class Pointed(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send_head(self):
            path = self.translate_path(self.path)
            if not path.endswith(".html") or not os.path.isfile(path):
                return super().send_head()
            with open(path, "rb") as f:
                body = re.sub(rb'<meta name="aideation-api" content="[^"]*">', b'<meta name="aideation-api" content="' + api + b'">', f.read())
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            import io
            return io.BytesIO(body)

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Pointed, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{port}"
    httpd.shutdown()
