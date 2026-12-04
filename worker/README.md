# Aideation access service

A Cloudflare Worker with a D1 (SQLite) database. It handles:

- admin sign-in, and invite codes for locked content (right now, the instructor's guide);
- learner accounts, signed in with GitHub or Google (`src/accounts.js`), and the progress they save;
- "Book a conversation" notes;
- usage numbers for the admin dashboard (`src/stats.js`).

The site stays on GitHub Pages, and only these calls go to the Worker:

| Call | Who | What |
|---|---|---|
| `GET /status` | anyone | whether an admin exists yet |
| `POST /setup` | anyone holding the setup code | creates the first admin (only while there are none) |
| `POST /login`, `POST /logout` | admins | an 8-hour sign-in token, and ending it |
| `GET/POST /invites`, `POST /invites/revoke` | signed-in admins | list, make and revoke codes |
| `GET/POST /admins`, `GET /audit` | signed-in admins | admins and the activity log |
| `GET /auth/{github,google}/start`, `.../callback`, `POST /auth/exchange` | learners | sign in with GitHub or Google (a one-time code hands the sign-in back to the page) |
| `GET /account`, `POST /account/logout`, `GET /progress`, `PUT /progress/{key}` | signed-in learners | their account, and their saved progress |
| `POST /interest` | anyone | a "Book a conversation" note (5 an hour per visitor) |
| `POST /hit` | the site | counts a page view (see below) |
| `GET /stats`, `GET /users`, `GET /messages` | signed-in admins | the dashboard, members and notes |
| `POST /unlock` | anyone with an active code | the key that opens the guide (10 wrong codes per 15 minutes per visitor, then a pause) |

The guide page holds the guide encrypted, with its key wrapped twice. One copy opens with the master password, right in the browser. The other opens with `ACCESS_KEY`, which only the Worker hands out, and only for an active code. That's why a new code works at once and a revoked one stops at once, with no rebuild. No code is ever written into the page.

## Setup (once)

1. Create a free Cloudflare account, then sign in from this folder: `npx wrangler login`
2. From the repository root: `python curriculum/access_service.py deploy`
   This creates the database and tables, deploys the Worker, stores its two secrets, and writes its address into `catalog.ACCESS_API`. It then rebuilds the site.
3. Commit and push. Open `admin.html` on the live site and create the first admin. The setup code is in `curriculum/private/access_setup_code.txt`.

Run the same deploy command again after changing anything in `worker/`. Every step in it is safe to repeat.

## Signing in with GitHub and Google

Each provider needs a sign-in app, registered once, with this callback address (the Worker's address followed by `/auth/<provider>/callback`):

- **GitHub:** https://github.com/settings/applications/new (an OAuth App).
  - Homepage URL: https://therealaideation.github.io/aideation-platform/
  - Authorization callback URL: `https://aideation-access.aideation-access.workers.dev/auth/github/callback`
  - Then choose "Generate a new client secret".
- **Google:** https://console.cloud.google.com/apis/credentials
  1. Set up the OAuth consent screen: External, app name Aideation, the scopes openid, email and profile, then Publish.
  2. Create credentials, then "OAuth client ID", then "Web application".
  3. Authorized redirect URI: `https://aideation-access.aideation-access.workers.dev/auth/google/callback`

Then store each app's ID and secret in the Worker. You type them at a prompt, and they're never shown:

    python curriculum/access_service.py oauth github
    python curriculum/access_service.py oauth google

Sign-in works straight away, with no rebuild. Until a provider is set up, its button brings visitors back to the page with a note saying so.

## Usage numbers, and privacy

- **Page views** count per page per day.
- **Visitors** count once a day, under a fingerprint: a hash of their address and browser, mixed with a secret that changes daily. Nobody can be followed from one day to the next, and yesterday's fingerprints are deleted.
- **What's not counted:** browsers that send Do Not Track or Global Privacy Control, known bots, and pages not on the real site (the `ALLOWED_ORIGINS` list).
- **Active members:** a member counts as active on a day they use their account. That gives DAU, WAU and MAU (1, 7 and 30 days).
- **What's never stored:** no cookies are used, and no address or browser details are kept.

## Locally

`python curriculum/access_service.py dev` runs the Worker at http://127.0.0.1:8787 with a local database. The tests (`tests/test_access.py`, and the admin page tests in `tests/test_browser.py`) start their own copy with a throwaway database.

## Secrets

- `ACCESS_KEY` lives in `curriculum/private/access_key.txt` (gitignored). The build wraps the guide's key with it, so the Worker and the build must agree. To change it: delete the file, then run `deploy` again, then commit and push.
- `SETUP_CODE` lives in `curriculum/private/access_setup_code.txt`. It's only needed while there are no admins.
- Admin passwords are stored as PBKDF2-SHA256 hashes. Sign-in tokens are stored only as SHA-256 hashes. Wrong-code attempts keep a hash of the visitor's address, never the address itself.
