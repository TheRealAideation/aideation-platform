"""Set up, deploy and run the access service (worker/: a Cloudflare Worker with a D1 database).

    python curriculum/access_service.py deploy    first time, and after any change to worker/
    python curriculum/access_service.py dev       run it on this machine (http://127.0.0.1:8787) with a local database
    python curriculum/access_service.py oauth github   store a GitHub sign-in app's id and secret (you type them)
    python curriculum/access_service.py oauth google   the same for Google

Before the first deploy, sign in to Cloudflare once:  cd worker; npx wrangler login

deploy does, in order (each step is safe to repeat):
  1. installs wrangler into worker/ if needed
  2. creates the D1 database "aideation-access" if wrangler.toml doesn't name one yet, and records its id there
  3. creates the tables (worker/schema.sql)
  4. deploys the Worker
  5. stores two secrets in it: ACCESS_KEY (curriculum/private/access_key.txt, also built into the guide page) and
     SETUP_CODE (curriculum/private/access_setup_code.txt, typed once on admin.html to create the first admin)
  6. writes the Worker's address into catalog.ACCESS_API and API_BASE, and rebuilds the site
Then commit and push, and open admin.html on the live site.

Secrets are passed to wrangler on standard input, never on the command line, and are never printed.
"""
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORKER = os.path.join(ROOT, "worker")
TOML = os.path.join(WORKER, "wrangler.toml")
CATALOG = os.path.join(HERE, "catalog.py")
SETUP_FILE = os.path.join(HERE, "private", "access_setup_code.txt")
DB_NAME = "aideation-access"
PLACEHOLDER = "00000000-0000-0000-0000-000000000000"
sys.path.insert(0, HERE)


def npx():
    exe = shutil.which("npx") or shutil.which("npx.cmd")
    if not exe:
        sys.exit("Node.js isn't installed (npx not found). Install Node.js 20 or newer, then try again.")
    return exe


def wrangler(*args, stdin=None, check=True):
    """Run wrangler in worker/; returns its combined output (also echoed, minus anything sent on stdin)."""
    p = subprocess.run([npx(), "wrangler", *args], cwd=WORKER, input=stdin, capture_output=True, text=True,
                       encoding="utf8", errors="replace", env={**os.environ, "WRANGLER_SEND_METRICS": "false"})
    out = (p.stdout or "") + (p.stderr or "")
    if check and p.returncode:
        print(out)
        sys.exit(f"wrangler {' '.join(args[:2])} failed (exit {p.returncode}).")
    return out


def setup_code():
    if os.path.exists(SETUP_FILE):
        code = open(SETUP_FILE, encoding="utf8").read().strip()
        if code:
            return code
    import admin_db
    code = admin_db.new_code(4, 4)
    os.makedirs(os.path.dirname(SETUP_FILE), exist_ok=True)
    with open(SETUP_FILE, "w", encoding="utf8") as f:
        f.write(code + "\n")
    print(f"Created a setup code in {SETUP_FILE}")
    return code


def secrets_for_worker():
    import base64
    import guide_lock
    return {"ACCESS_KEY": base64.b64encode(guide_lock.access_key()).decode("ascii"), "SETUP_CODE": setup_code()}


def ensure_installed():
    if not os.path.isdir(os.path.join(WORKER, "node_modules", "wrangler")):
        print("Installing wrangler into worker/ ...")
        npm = shutil.which("npm") or shutil.which("npm.cmd")
        subprocess.run([npm, "install", "--no-audit", "--no-fund"], cwd=WORKER, check=True)


def database_id():
    toml = open(TOML, encoding="utf8").read()
    current = re.search(r'database_id\s*=\s*"([^"]+)"', toml).group(1)
    if current != PLACEHOLDER:
        return current
    out = wrangler("d1", "create", DB_NAME, check=False)
    m = re.search(r'"?database_id"?\s*[=:]\s*"([0-9a-f-]{36})"', out)
    if not m:   # it may exist already: look it up
        import json
        listing = wrangler("d1", "list", "--json")
        found = [d for d in json.loads(listing[listing.index("["):]) if d.get("name") == DB_NAME]
        if not found:
            print(out)
            sys.exit("Couldn't create or find the D1 database.")
        new = found[0]["uuid"]
    else:
        new = m.group(1)
    with open(TOML, "w", encoding="utf8", newline="\n") as f:
        f.write(toml.replace(PLACEHOLDER, new))
    print(f"D1 database {DB_NAME}: {new} (recorded in worker/wrangler.toml)")
    return new


def set_access_api(url):
    s = open(CATALOG, encoding="utf8").read()
    new = re.sub(r'^ACCESS_API = ".*"$', f'ACCESS_API = "{url}"', s, count=1, flags=re.M)
    new = re.sub(r'^API_BASE = ".*"$', f'API_BASE = "{url}"', new, count=1, flags=re.M)
    if new != s:
        with open(CATALOG, "w", encoding="utf8", newline="\n") as f:
            f.write(new)
        print(f"catalog.ACCESS_API and API_BASE = {url}")


def deploy():
    ensure_installed()
    who = wrangler("whoami", check=False)
    if "not authenticated" in who.lower() or "You are not" in who:
        sys.exit("Sign in to Cloudflare first:  cd worker; npx wrangler login")
    database_id()
    wrangler("d1", "execute", DB_NAME, "--remote", "--file", "schema.sql", "--yes")
    print("Tables are in place.")
    out = wrangler("deploy")
    m = re.search(r"https://[\w.-]+\.workers\.dev", out)
    if not m:
        print(out)
        sys.exit("Deployed, but couldn't find the Worker's address in wrangler's output.")
    url = m.group(0)
    print(f"Deployed: {url}")
    for name, value in secrets_for_worker().items():
        wrangler("secret", "put", name, stdin=value)
        print(f"Stored the {name} secret.")
    set_access_api(url)
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_site.py")], check=True)
    print("\nDone. Commit and push (catalog.py, admin.html, instructor-guide.html, worker/wrangler.toml), then open "
          "admin.html on the live site and create the first admin with the setup code in " + SETUP_FILE)


PROVIDERS = {
    "github": ("GitHub", "https://github.com/settings/applications/new"),
    "google": ("Google", "https://console.cloud.google.com/apis/credentials"),
}


def oauth(name):
    """Store a GitHub or Google sign-in app's client id and secret in the Worker. You type them; they're not shown."""
    import getpass
    if name not in PROVIDERS:
        sys.exit("Say which: github or google")
    label, where = PROVIDERS[name]
    ensure_installed()
    url = re.search(r'^ACCESS_API = "(.*)"$', open(CATALOG, encoding="utf8").read(), re.M).group(1)
    if not url:
        sys.exit("Deploy the service first:  python curriculum/access_service.py deploy")
    print(f"{label} sign-in app ({where})")
    print(f"  callback / redirect URL:  {url}/auth/{name}/callback")
    cid = input(f"{label} client ID: ").strip()
    secret = getpass.getpass(f"{label} client secret (hidden): ").strip()
    if not cid or not secret:
        sys.exit("Both are needed; nothing was changed.")
    wrangler("secret", "put", f"{name.upper()}_CLIENT_ID", stdin=cid)
    wrangler("secret", "put", f"{name.upper()}_CLIENT_SECRET", stdin=secret)
    print(f"Stored. Signing in with {label} works now (no rebuild needed).")


def dev(port=8787):
    ensure_installed()
    wrangler("d1", "execute", DB_NAME, "--local", "--file", "schema.sql")
    with open(os.path.join(WORKER, ".dev.vars"), "w", encoding="utf8", newline="\n") as f:   # gitignored
        f.writelines(f'{name}="{value}"\n' for name, value in secrets_for_worker().items())
    print(f"Access service on http://127.0.0.1:{port}  (Ctrl+C to stop)")
    subprocess.run([npx(), "wrangler", "dev", "--ip", "127.0.0.1", "--port", str(port)], cwd=WORKER)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "deploy":
        deploy()
    elif cmd == "dev":
        dev()
    elif cmd == "oauth":
        oauth(sys.argv[2] if len(sys.argv) > 2 else "")
    else:
        sys.exit(__doc__)
