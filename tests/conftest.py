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
        req = urllib.request.Request(self.url + path, method=method, headers=headers,
                                     data=json.dumps(body).encode() if body is not None else None)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, json.loads(r.read() or b"{}"), dict(r.headers)
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}"), dict(e.headers)


@pytest.fixture(scope="session")
def access_service(tmp_path_factory):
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
                             "--var", f"ACCESS_KEY:{key}", "--var", f"SETUP_CODE:{setup}"],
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
