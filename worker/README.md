# Aideation access service

A Cloudflare Worker with a D1 (SQLite) database. It signs in admins and manages invite codes for locked content. Right now that's the instructor's guide. The site stays on GitHub Pages, and only these calls go to the Worker:

| Call | Who | What |
|---|---|---|
| `GET /status` | anyone | whether an admin exists yet |
| `POST /setup` | anyone holding the setup code | creates the first admin (only while there are none) |
| `POST /login`, `POST /logout` | admins | an 8-hour sign-in token, and ending it |
| `GET/POST /invites`, `POST /invites/revoke` | signed-in admins | list, make and revoke codes |
| `GET/POST /admins`, `GET /audit` | signed-in admins | admins and the activity log |
| `POST /unlock` | anyone with an active code | the key that opens the guide (10 wrong codes per 15 minutes per visitor, then a pause) |

The guide page holds the guide encrypted, with its key wrapped twice. One copy opens with the master password, right in the browser. The other opens with `ACCESS_KEY`, which only the Worker hands out, and only for an active code. That's why a new code works at once and a revoked one stops at once, with no rebuild. No code is ever written into the page.

## Setup (once)

1. Create a free Cloudflare account, then sign in from this folder: `npx wrangler login`
2. From the repository root: `python curriculum/access_service.py deploy`
   This creates the database and tables, deploys the Worker, stores its two secrets, and writes its address into `catalog.ACCESS_API`. It then rebuilds the site.
3. Commit and push. Open `admin.html` on the live site and create the first admin. The setup code is in `curriculum/private/access_setup_code.txt`.

Run the same deploy command again after changing anything in `worker/`. Every step in it is safe to repeat.

## Locally

`python curriculum/access_service.py dev` runs the Worker at http://127.0.0.1:8787 with a local database. The tests (`tests/test_access.py`, and the admin page tests in `tests/test_browser.py`) start their own copy with a throwaway database.

## Secrets

- `ACCESS_KEY` lives in `curriculum/private/access_key.txt` (gitignored). The build wraps the guide's key with it, so the Worker and the build must agree. To change it: delete the file, then run `deploy` again, then commit and push.
- `SETUP_CODE` lives in `curriculum/private/access_setup_code.txt`. It's only needed while there are no admins.
- Admin passwords are stored as PBKDF2-SHA256 hashes. Sign-in tokens are stored only as SHA-256 hashes. Wrong-code attempts keep a hash of the visitor's address, never the address itself.
