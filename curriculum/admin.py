"""Aideation admin tool: invite codes that unlock the instructor's guide. Every action needs an admin sign-in.

    python curriculum/admin.py setup                         create the first admin (only while there are none)
    python curriculum/admin.py add-admin                     add another admin (sign in first)
    python curriculum/admin.py invite "UM Spring 2027" --count 5 --expires 2027-06-30
    python curriculum/admin.py list                          every code, who it's for, and whether it still works
    python curriculum/admin.py revoke ABCD-EFGH-JKLM
    python curriculum/admin.py log                           recent admin actions

Passwords are always typed at a hidden prompt (never as arguments, so they stay out of shell history).
Set AIDEATION_ADMIN to skip typing your username.

A new or revoked code takes effect on the site once the guide is rebuilt and pushed: add --build to rebuild now,
then commit instructor-guide.html and push.
"""
import argparse
import getpass
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import admin_db as A  # noqa: E402


def ask_user():
    return os.environ.get("AIDEATION_ADMIN") or input("Admin username: ").strip()


def sign_in(db):
    if not A.has_admins(db):
        sys.exit("There's no admin yet. Create one with:  python curriculum/admin.py setup")
    try:
        return A.sign_in(ask_user(), getpass.getpass("Password: "), db)
    except A.AuthError as e:
        sys.exit(str(e))


def new_password():
    pw = getpass.getpass(f"New password (at least {A.MIN_PASSWORD} characters): ")
    if pw != getpass.getpass("Same password again: "):
        sys.exit("The passwords don't match.")
    return pw


def rebuild():
    here = os.path.dirname(os.path.abspath(__file__))
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(here, "build_site.py")], check=True)
    print("\nRebuilt. To publish: commit instructor-guide.html and push.")


def main(argv=None):
    p = argparse.ArgumentParser(description="Aideation admin: invite codes for the instructor's guide.")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("setup", help="create the first admin")
    sub.add_parser("add-admin", help="add another admin")
    inv = sub.add_parser("invite", help="create invite codes")
    inv.add_argument("label", help="who or what the codes are for, e.g. 'UM Spring 2027'")
    inv.add_argument("--count", type=int, default=1)
    inv.add_argument("--expires", help="last day the codes work, YYYY-MM-DD")
    inv.add_argument("--build", action="store_true", help="rebuild the guide afterwards")
    sub.add_parser("list", help="list invite codes")
    rev = sub.add_parser("revoke", help="stop a code from working")
    rev.add_argument("code")
    rev.add_argument("--build", action="store_true", help="rebuild the guide afterwards")
    lg = sub.add_parser("log", help="recent admin actions")
    lg.add_argument("--limit", type=int, default=30)
    a = p.parse_args(argv)
    db = A.connect()

    try:
        if a.cmd == "setup":
            if A.has_admins(db):
                sys.exit("An admin already exists. Sign in and use:  python curriculum/admin.py add-admin")
            name = A.create_admin(input("Choose an admin username: "), new_password(), db=db)
            print(f"Admin '{name}' created in {A.DB_PATH}")
        elif a.cmd == "add-admin":
            me = sign_in(db)
            name = A.create_admin(input("New admin's username: "), new_password(), by=me, db=db)
            print(f"Admin '{name}' added by {me}.")
        elif a.cmd == "invite":
            me = sign_in(db)
            codes = A.create_invites(me, a.label, a.count, a.expires, db=db)
            print(f"{len(codes)} invite code(s) for {a.label}" + (f", valid through {a.expires}" if a.expires else "") + ":")
            for c in codes:
                print("  " + c)
            if a.build:
                rebuild()
            else:
                print("They work once the guide is rebuilt and pushed (add --build to rebuild now).")
        elif a.cmd == "list":
            me = sign_in(db)
            rows = A.list_invites(me, db=db)
            if not rows:
                print("No invite codes yet.")
            for r in rows:
                until = f"through {r['expires_on']}" if r["expires_on"] else "no expiry"
                print(f"  {r['code']}  {r['status']:<8} {until:<20} {r['label']}  (by {r['created_by']}, {r['created_at'][:10]})")
        elif a.cmd == "revoke":
            me = sign_in(db)
            if not A.revoke_invite(me, a.code, db=db):
                sys.exit("No active code matches that.")
            print("Revoked. It stops working once the guide is rebuilt and pushed.")
            if a.build:
                rebuild()
        elif a.cmd == "log":
            me = sign_in(db)
            for r in A.audit(me, a.limit, db=db):
                print(f"  {r['at']}  {r['who'] or '-':<12} {r['action']:<16} {r['detail'] or ''}")
    except (A.AuthError, ValueError) as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
