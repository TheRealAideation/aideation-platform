"""The site in a real browser: scripts run without errors and the interactive pieces work.

Needs Playwright with a browser:  python -m playwright install chromium
Skipped automatically when no browser is available; skip on purpose with  -m "not browser".
"""
import os
import re

import pytest

from conftest import ROOT

pytestmark = pytest.mark.browser
sync_api = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as p:
        b = None
        for kw in ({}, {"channel": "msedge"}, {"channel": "chrome"}):
            try:
                b = p.chromium.launch(**kw)
                break
            except Exception:
                continue
        if b is None:
            pytest.skip("no Chromium-family browser installed")
        yield b
        b.close()


@pytest.fixture
def open_page(browser, server):
    pages = []

    import catalog
    live = (catalog.API_BASE or "").rstrip("/")

    def go(path="csci391.html", **ctx):
        context = browser.new_context(**ctx)
        if live:   # tests never reach the live service (no visits counted, no notes sent, no sign-ins started)
            context.route(live + "/**", lambda r: r.fulfill(status=204, headers={"Access-Control-Allow-Origin": "*"}))
        page = context.new_page()
        page.errors = []
        page.on("pageerror", lambda e: page.errors.append(str(e)))
        page.on("console", lambda m: m.type == "error" and page.errors.append(m.text))
        page.on("requestfailed", lambda r: "ERR_ABORTED" not in (r.failure or "") and page.errors.append(f"request failed: {r.url} ({r.failure})"))
        page.goto(f"{server}/{path}")
        pages.append(context)
        return page

    yield go
    for c in pages:
        c.close()


def test_home_loads_without_script_errors(open_page):
    page = open_page()
    page.wait_for_timeout(500)
    real = [e for e in page.errors if "favicon" not in e]
    assert not real, f"errors on load: {real}"


def test_practice_quiz_scores_and_remembers(open_page):
    page = open_page()
    sec = page.locator("section.check").first
    mod = sec.get_attribute("data-mod")
    sec.evaluate("s => s.closest('details') && (s.closest('details').open = true)")
    for q in sec.locator(".q").all():
        ans = q.get_attribute("data-answer")
        q.locator(f'input[value="{ans}"]').check()
    sec.locator(".submit").click()
    assert "Passed" in sec.locator(".score").inner_text()
    assert page.locator("#prog-n").inner_text() == "1"
    page.reload()
    assert page.locator("#prog-n").inner_text() == "1", "a passed check should persist across reloads"
    page.locator("#prog-reset").click()
    assert page.locator("#prog-n").inner_text() == "0"


def test_voice_picker_swaps_and_remembers(open_page):
    page = open_page()
    fig = page.locator("figure.player").first
    fig.evaluate("f => f.closest('details') && (f.closest('details').open = true)")
    fig.locator(".vp-btn").click()
    assert fig.locator(".vp-soon").is_visible(), "the narrator menu promises more personas"
    fig.locator('.voices button[data-voice="zira"]').click()
    fig.locator(".vp-menu").wait_for(state="hidden", timeout=2000)   # choosing a voice closes the menu (on the next tick)
    assert fig.locator("source").get_attribute("src").endswith("-zira.mp4")
    page.reload()
    assert page.locator("figure.player").nth(3).locator('button[data-voice="zira"]').get_attribute("aria-pressed") == "true"


def test_every_video_and_caption_file_is_served(open_page, server):
    page = open_page()
    urls = page.evaluate("""() => [...document.querySelectorAll('figure.player source, figure.player track, .voices button')]
        .map(e => e.getAttribute('src') || (e.dataset.stem && e.dataset.stem + '.vtt')).filter(Boolean)""")
    bad = [u for u in set(urls) if page.request.head(f"{server}/{u}").status != 200]
    assert not bad, f"not served: {bad[:10]}"


def test_contents_groups_collapse(open_page):
    page = open_page(viewport={"width": 1280, "height": 900})
    grp = page.locator(".contents details.grp").first
    summary = grp.locator("summary")
    was = grp.evaluate("d => d.open")
    summary.click()
    assert grp.evaluate("d => d.open") != was


@pytest.mark.parametrize("width", [375, 768])
def test_no_horizontal_scroll_on_small_screens(open_page, width):
    page = open_page(viewport={"width": width, "height": 800})
    page.wait_for_timeout(300)
    sw = page.evaluate("document.documentElement.scrollWidth")
    assert sw <= width, f"page is {sw}px wide on a {width}px screen"


def test_guide_rejects_a_wrong_password(open_page):
    page = open_page("instructor-guide.html")
    page.fill("#pw", "definitely-not-the-password")
    page.click("#go")
    page.wait_for_function("document.getElementById('err').textContent.length > 0", timeout=20000)
    assert page.locator("#gate").is_visible()


def test_guide_opens_with_the_right_password(open_page):
    pw = os.environ.get("GUIDE_PASSWORD")
    local = os.path.join(ROOT, "curriculum", "private", "guide_password.txt")
    if not pw and os.path.exists(local):
        pw = open(local, encoding="utf8").read().strip()
    if not pw:
        pytest.skip("no guide password available")
    page = open_page("instructor-guide.html")
    page.fill("#pw", pw)
    page.click("#go")
    page.wait_for_selector("article.module", timeout=30000)
    assert page.locator("article.module").count() == 14
    assert re.search(r"Instructor", page.title())


def test_nothing_marked_hidden_is_shown(open_page):
    """A fresh visitor has passed no checks: no "Check passed" badge, best score, or reset button may show."""
    page = open_page()
    shown = page.evaluate("""() => [...document.querySelectorAll('[hidden]')]
        .filter(e => getComputedStyle(e).display !== 'none').map(e => e.className || e.id || e.tagName)""")
    assert not shown, f"elements with the hidden attribute are visible: {shown[:10]}"
    assert page.locator('[data-done]:visible').count() == 0


# ───────────── the Aideation catalog ─────────────
def test_catalog_loads_without_errors(open_page):
    page = open_page("index.html")
    page.wait_for_timeout(400)
    assert not [e for e in page.errors if "favicon" not in e], page.errors


def test_course_card_opens_its_preview_and_enroll_starts_sign_up(open_page):
    page = open_page("index.html")
    page.locator('.card[data-course-open="csci391"]').click()
    dlg = page.locator("#course-csci391")
    assert dlg.is_visible() and dlg.locator("video").count() == 1
    dlg.locator('[data-join="join"]').click()
    join = page.locator("#join")
    assert join.is_visible() and not dlg.is_visible(), "enrolling should swap the preview for the join dialog"
    join.locator('input[value="instructor"]').check()
    join.locator("[data-next]").click()
    assert "as Instructor" in page.locator("#join-summary").inner_text()
    join.locator('[data-provider="google"]').click()
    if not page.evaluate("document.querySelector('meta[name=aideation-api]').content"):
        assert page.locator("#join-soon").is_visible(), "with no API yet, say accounts open soon"


def test_log_in_goes_straight_to_providers(open_page):
    page = open_page("csci391.html")
    page.locator('.atop [data-join="login"]').click()
    assert page.locator("#join-title").inner_text() == "Log in"
    assert page.locator('#join [data-step="sign"]').is_visible() and not page.locator('#join [data-step="role"]').is_visible()


def test_old_course_links_land_on_the_course_page(open_page):
    page = open_page("index.html#m03")
    page.wait_for_url("**/csci391.html#m03")


def test_catalog_search_filters(open_page):
    page = open_page("index.html")
    page.fill("#asearch", "zzzz-nothing")
    assert page.locator("#empty").is_visible()
    page.fill("#asearch", "mcp")
    assert page.locator('.card[data-course-open="csci391"]').is_visible() and not page.locator("#empty").is_visible()


@pytest.mark.parametrize("width", [375, 768])
def test_catalog_fits_small_screens(open_page, width):
    page = open_page("index.html", viewport={"width": width, "height": 800})
    page.wait_for_timeout(300)
    assert page.evaluate("document.documentElement.scrollWidth") <= width


def test_progress_bar_stays_in_the_modules_section(open_page):
    """The stage's track timer and the progress bar both use .bar; the timer's absolute positioning must not leak."""
    page = open_page()
    box = page.locator("#progress .bar").bounding_box()
    prog = page.locator("#progress").bounding_box()
    assert prog["y"] <= box["y"] <= prog["y"] + prog["height"], "the progress bar escaped its row"


# ───────────── the playlist ─────────────
def test_playlist_plays_a_track_in_the_dock(open_page):
    page = open_page()
    row = page.locator(".pl-row").nth(1)
    row.hover()
    row.locator(".pl-num").click()
    dock = page.locator("#dock")
    assert dock.is_visible()
    assert page.locator("#dk-title").inner_text() == row.get_attribute("data-title")
    assert page.evaluate("document.querySelector('#dock video').currentSrc").endswith(row.get_attribute("data-vid") + ".mp4")
    assert "on" in row.get_attribute("class")
    page.locator('[data-dk="next"]').click()
    assert page.locator("#dk-title").inner_text() == page.locator(".pl-row").nth(2).get_attribute("data-title")


def test_play_starts_at_the_top_and_shuffle_toggles(open_page):
    page = open_page()
    page.locator('[data-pl="play"]').click()
    assert page.locator("#dk-title").inner_text() == page.locator(".pl-row").first.get_attribute("data-title")
    page.locator('[data-pl="shuffle"]').click()
    assert page.locator('[data-pl="shuffle"]').get_attribute("aria-pressed") == "true"


def test_likes_and_favorites_persist_and_filter(open_page):
    page = open_page()
    row = page.locator(".pl-row").nth(4)
    row.hover()
    row.locator(".like").click()
    row.hover()
    row.locator(".fav").click()
    page.reload()
    row = page.locator(".pl-row").nth(4)
    assert row.locator(".like").get_attribute("aria-pressed") == "true"
    assert row.locator(".fav").get_attribute("aria-pressed") == "true"
    page.locator('[data-show="fav"]').click()
    assert page.locator(".pl-row:visible").count() == 1
    page.locator('[data-show="like"]').click()
    assert page.locator(".pl-row:visible").count() == 1
    page.locator('[data-show="all"]').click()
    assert page.locator(".pl-row:visible").count() == page.locator(".pl-row").count()


def test_track_menu_offers_its_map(open_page, server):
    page = open_page()
    row = page.locator(".pl-row").nth(3)
    row.hover()
    row.locator(".pl-more > button").click()
    menu = row.locator(".pl-menu")
    assert menu.is_visible()
    href = menu.locator("a[download]").get_attribute("href")
    assert page.request.get(f"{server}/{href}").status == 200
    page.keyboard.press("Escape")
    assert not menu.is_visible()


def test_dock_switches_voice_and_expands(open_page):
    page = open_page()
    page.locator('[data-pl="play"]').click()
    page.locator(".dk-voices .vp-btn").click()
    page.locator('.dk-voices [data-voice="zira"]').click()
    page.wait_for_function("document.querySelector('#dock video').currentSrc.endsWith('-zira.mp4')")
    page.locator('[data-dk="expand"]').click()
    assert "big" in page.locator("#dock").get_attribute("class")
    page.locator('[data-dk="close"]').click()
    assert not page.locator("#dock").is_visible()


@pytest.mark.parametrize("path", ["index.html", "csci391.html"])
def test_book_a_conversation_from_any_page(open_page, path):
    """The footer's Book a conversation opens the partner form; with no API, booking page or inbox set, it says so honestly."""
    page = open_page(path)
    page.locator('.afoot [data-talk]').click()
    dlg = page.locator("#talk")
    assert dlg.is_visible()
    form = page.locator("#talk-form")
    form.locator('input[name="name"]').fill("Test Person")
    form.locator('input[name="email"]').fill("test@example.test")
    meta = page.evaluate("['aideation-api','aideation-booking','aideation-contact'].map(n => document.querySelector('meta[name='+n+']').content)")
    if not any(meta):
        form.locator('button[type="submit"]').click()
        assert page.locator("#talk-done").is_visible() and "opens soon" in page.locator("#talk-done").inner_text()


def test_partner_cards_preselect_who_is_asking(open_page):
    page = open_page("index.html")
    page.locator('#partners [data-talk="author"]').click()
    assert page.locator('#talk input[name="aud"][value="author"]').is_checked()


def test_home_player_opens_the_company_video(open_page):
    page = open_page("index.html")
    peek = page.locator(".peek")
    if not peek.count():
        pytest.skip("company track not rendered")
    peek.click()
    about = page.locator("#about")
    assert about.is_visible() and about.locator("video").count() == 1
    about.locator(".cm-ctas [data-talk]").click()
    assert page.locator("#talk").is_visible() and not about.is_visible()


def test_about_link_opens_the_company_video_not_the_old_course_section(open_page):
    page = open_page("index.html#about")
    page.wait_for_timeout(300)
    assert page.url.endswith("index.html#about")
    if page.locator("#about").count():
        assert page.locator("#about").is_visible()


def test_audience_flywheel_shows_each_audiences_details(open_page):
    page = open_page("index.html#about")
    if not page.locator("#about .awheel").count():
        pytest.skip("company track not rendered")
    page.locator('#about .aw-node[data-aw="industry"]').click()
    assert page.locator("#aw-industry").is_visible() and not page.locator("#aw-university").is_visible()
    assert page.locator('#about .aw-node[data-aw="industry"]').get_attribute("aria-pressed") == "true"
    page.locator("#aw-industry [data-talk]").click()
    assert page.locator('#talk input[name="aud"][value="industry"]').is_checked()


def test_language_choice_loads_the_translator_and_is_remembered(open_page):
    asked = []

    def block(route):
        asked.append(route.request.url)
        route.abort()

    page = open_page("index.html")
    page.context.route("**/translate.google.com/**", block)
    page.wait_for_timeout(300)
    assert not asked, "the translator must not load before someone picks a language"
    page.click(".lp-btn")
    page.click('.lp-menu [data-lang="es"]')
    page.wait_for_timeout(300)
    assert asked and "cb=aideationTranslate" in asked[0]
    assert page.evaluate("localStorage.getItem('aideation-lang')") == "es"
    assert "googtrans=/en/es" in page.evaluate("document.cookie")
    assert page.inner_text(".lp-code") == "ES"
    # another page picks the choice up by itself
    n = len(asked)
    page.goto(page.url.replace("index.html", "csci391.html"))
    page.wait_for_timeout(300)
    assert len(asked) > n and page.inner_text(".lp-code") == "ES"
    # back to English clears it
    page.click(".lp-btn")
    with page.expect_navigation():
        page.click('.lp-menu [data-lang="en"]')
    assert page.evaluate("localStorage.getItem('aideation-lang')") == "en"
    assert "googtrans=/en/" not in page.evaluate("document.cookie")


def _inside(page, sel):
    r = page.evaluate(f"(() => {{ const b = document.querySelector('{sel}').getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom, innerWidth, innerHeight]; }})()")
    l, t, rt, bt, w, h = r
    assert l >= 0 and t >= 0 and rt <= w and bt <= h, f"{sel} off screen: {r}"


@pytest.mark.parametrize("width", [320, 375])
def test_menus_stay_on_screen_on_phones(open_page, width):
    page = open_page(viewport={"width": width, "height": 640})
    page.locator(".atop .lp-btn").click()
    _inside(page, ".atop .lp-menu")
    page.keyboard.press("Escape")
    page.locator('[data-pl="play"]').click()
    page.evaluate("document.querySelector('#dock video').pause()")
    page.locator('[data-dk="expand"]').click()
    page.locator(".dk-voices .vp-btn").click()
    _inside(page, ".dk-voices .vp-menu")


def test_expanded_player_fills_a_phone_screen_and_goes_full_screen(open_page):
    page = open_page(viewport={"width": 375, "height": 740})
    page.locator('[data-pl="play"]').click()
    page.evaluate("document.querySelector('#dock video').pause()")
    page.locator('[data-dk="expand"]').click()
    box = page.locator("#dock").bounding_box()
    assert box["x"] == 0 and box["y"] == 0 and box["width"] == 375 and box["height"] == 740
    video = page.locator(".dk-video").bounding_box()
    title = page.locator(".dk-info").bounding_box()
    assert video["height"] > 300 and video["y"] + video["height"] <= title["y"]
    page.locator('[data-dk="full"]').click()
    page.wait_for_timeout(300)
    if page.evaluate("document.fullscreenElement && document.fullscreenElement.id") == "dock":
        assert "full" in page.locator("#dock").get_attribute("class")
        assert page.locator('[data-dk="full"]').get_attribute("aria-pressed") == "true"
        page.evaluate("document.exitFullscreen()")
        # the class follows the browser's fullscreenchange event, which can land a moment after the exit
        page.wait_for_function("!document.fullscreenElement && !document.getElementById('dock').classList.contains('full')")


def test_phone_on_its_side_plays_like_a_music_video(open_page):
    page = open_page(viewport={"width": 740, "height": 360})
    page.locator('[data-pl="play"]').click()
    page.locator('[data-dk="expand"]').click()
    video = page.locator(".dk-video").bounding_box()
    assert video["width"] >= 738 and video["height"] >= 358, video      # edge to edge
    page.evaluate("document.querySelector('#dock video').play().catch(() => {})")
    page.wait_for_function("document.getElementById('dock').classList.contains('idle')", timeout=6000)
    page.mouse.click(370, 120)                                            # one tap: controls back, still playing
    assert "idle" not in page.locator("#dock").get_attribute("class")


def test_watching_a_track_fills_the_learning_dashboard(open_page):
    page = open_page()
    assert page.inner_text("#lrn-t") == "0"
    page.locator('[data-pl="play"]').click()
    page.wait_for_function("document.querySelector('#dock video').readyState >= 1")
    page.evaluate("""() => { const v = document.querySelector('#dock video'); v.pause();
                          v.currentTime = v.duration - 0.2; v.dispatchEvent(new Event('ended')); }""")
    page.wait_for_function("document.getElementById('lrn-t').textContent === '1'")
    assert page.inner_text("#lrn-min") != "0"
    assert "Welcome back" in page.inner_text("#lrn-hello")
    saved = page.evaluate("JSON.parse(localStorage.getItem('csci391-watched'))")
    assert list(saved) == ["overview"]


def test_an_invite_code_opens_the_gate_in_a_browser(open_page, tmp_path):
    """The gate page's own script unwraps the guide with an invite code, typed loosely; a made-up code fails."""
    pytest.importorskip("cryptography")
    import json
    import admin_db as A
    import guide_lock as GL
    db = A.connect(str(tmp_path / "admin-test.db"))
    A.create_admin("ada", "test-" + os.urandom(8).hex(), db=db)
    code = A.create_invites("ada", "browser test", 1, db=db)[0]
    page_html = GL.GATE.replace("__TITLE__", "Invite test").replace("__API__", '""').replace(
        "__DATA__", json.dumps(GL.encrypt("<html><body><h1 id='inside'>Guide</h1></body></html>", ["test-master-" + os.urandom(4).hex(), code])))
    page = open_page("index.html")
    page.route("**/invite-gate-test.html", lambda r: r.fulfill(status=200, content_type="text/html", body=page_html))
    page.goto(page.url.replace("index.html", "invite-gate-test.html"))
    page.fill("#pw", A.new_code())
    page.click("#go")
    page.wait_for_function("document.getElementById('err').textContent.length > 0", timeout=20000)
    page.fill("#pw", code.lower().replace("-", " "))
    page.click("#go")
    page.wait_for_selector("#inside", timeout=20000)


def _gate_page(api, raw_key, password):
    """A guide gate wired to the access service at api, whose key raw_key opens it."""
    import json
    import guide_lock as GL
    blob = GL.encrypt("<html><body><h1 id='inside'>Guide</h1></body></html>", [password], [raw_key])
    return GL.GATE.replace("__TITLE__", "Gate test").replace("__API__", json.dumps(api)).replace("__DATA__", json.dumps(blob))


def _serve(page, name, body):
    page.route(f"**/{name}", lambda r: r.fulfill(status=200, content_type="text/html", body=body))
    page.goto(page.url.rsplit("/", 1)[0] + "/" + name)


def test_the_gate_asks_the_service_only_for_code_shaped_input(open_page):
    """Codes go to the service; its key opens the guide. Anything else typed is never sent, and its errors show."""
    pytest.importorskip("cryptography")
    import base64
    raw = os.urandom(32)
    page = open_page("index.html")
    import json
    sent, answer = [], {"status": 401, "body": {"error": "nope"}}

    def unlock(route):
        sent.append(route.request.post_data_json)
        route.fulfill(status=answer["status"], content_type="application/json", body=json.dumps(answer["body"]),
                      headers={"Access-Control-Allow-Origin": "*"})
    page.route("https://access.test/unlock", unlock)
    _serve(page, "gate-service-test.html", _gate_page("https://access.test", raw, "test-master-" + os.urandom(4).hex()))

    page.fill("#pw", "my secret password")
    page.click("#go")
    page.wait_for_function("document.getElementById('err').textContent.length > 0", timeout=20000)
    assert sent == []                                       # not code-shaped: never leaves the page

    page.fill("#pw", "abcd efgh jkmn")
    page.click("#go")
    page.wait_for_function("document.getElementById('go').disabled === false", timeout=20000)
    assert sent == [{"code": "ABCDEFGHJKMN"}] and "not right" in page.inner_text("#err")

    answer.update(status=429, body={"error": "Too many wrong codes. Try again in 15 minutes."})
    page.click("#go")
    page.wait_for_function("document.getElementById('err').textContent.indexOf('Too many') >= 0", timeout=20000)

    answer.update(status=200, body={"key": base64.b64encode(raw).decode()})
    page.click("#go")
    page.wait_for_selector("#inside", timeout=20000)


def test_an_admin_makes_a_code_on_the_admin_page_and_it_opens_the_guide(open_page, access_service, service_admin):
    """End to end with the real Worker: sign in on admin.html, make a code, open the guide with it, revoke it."""
    pytest.importorskip("cryptography")
    import base64
    import admin_page
    import catalog
    user, pw, _ = service_admin
    lna = {"permissions": ["local-network-access"]}   # test pages are routed, so Chrome treats them as public sites
    page = open_page("index.html", **lna)
    _serve(page, "admin-test.html", admin_page.page(access_service.url, catalog.BRAND))
    page.wait_for_selector("#v-login:not([hidden])", timeout=20000)
    page.fill("#l-user", user)
    page.fill("#l-pw", "wrong-" + pw)
    page.click("#v-login button[type=submit]")
    page.wait_for_function("document.querySelector('#v-login .err').textContent.length > 0", timeout=20000)
    page.fill("#l-pw", pw)
    page.click("#v-login button[type=submit]")
    page.wait_for_selector("#v-app:not([hidden])", timeout=20000)
    assert user in page.inner_text("#who")

    page.fill("#m-label", "Browser test")
    page.fill("#m-count", "2")
    page.click("#f-make button[type=submit]")
    page.wait_for_selector("#made:not([hidden])", timeout=20000)
    codes = page.eval_on_selector_all("#made-list li", "els => els.map(e => e.firstChild.textContent)")
    assert len(codes) == 2
    page.wait_for_function(f"document.getElementById('codes').textContent.indexOf('{codes[0]}') >= 0", timeout=20000)
    assert "create invites" in page.inner_text("#log")
    mail = page.get_attribute("#made-list li:first-child a.mail", "href")
    assert mail.startswith("mailto:?subject=") and codes[0] in mail and "instructor-guide.html" in mail
    assert page.locator("#tiles .tile").count() == 6 and "MAU" in page.inner_text("#tiles")
    assert page.locator("#c-visitors svg rect.hit").count() == 30

    gate = open_page("index.html", **lna)
    _serve(gate, "gate-e2e-test.html", _gate_page(access_service.url, base64.b64decode(access_service.access_key), "test-master-" + os.urandom(4).hex()))
    gate.fill("#pw", codes[0])
    gate.click("#go")
    gate.wait_for_selector("#inside", timeout=20000)

    page.once("dialog", lambda d: d.accept())
    page.click(f"#codes tr:has-text('{codes[0]}') button.danger")
    page.wait_for_function(f"!document.getElementById('codes').textContent.includes('{codes[0]}')", timeout=20000)
    page.uncheck("#only-active")
    assert "revoked" in page.inner_text(f"#codes tr:has-text('{codes[0]}')")
    assert page.errors == [] or all("401" in e or "Failed to load" in e for e in page.errors)

    page.click("#out")
    page.wait_for_selector("#v-login:not([hidden])", timeout=20000)


def test_a_learner_signs_in_with_github_and_their_progress_follows(browser, access_service, site_with_service):
    """On the real course page, pointed at the local service: Log in -> GitHub -> back signed in, progress merged up."""
    context = browser.new_context()
    try:
        page = context.new_page()
        page.set_default_timeout(20000)
        page.goto(f"{site_with_service}/csci391.html")
        page.evaluate("localStorage.setItem('csci391-checks', JSON.stringify({m1: 1, m2: 5}))")
        page.click(".anav [data-join=login]")
        page.click("#join [data-provider=github]")
        page.wait_for_selector("#acct:not([hidden])")
        assert page.inner_text("#acct-name") == "Octo"
        assert "#" not in page.url                                   # the one-time code is gone from the address
        assert page.is_hidden(".anav [data-join=login]")
        token = page.evaluate("JSON.parse(localStorage.getItem('aideation-session')).token")
        for _ in range(40):
            saved = access_service.call("GET", "/progress", token=token)[1].get("csci391-checks", {})
            if saved.get("m2") == 5:
                break
            page.wait_for_timeout(250)
        assert saved.get("m2") == 5 and saved.get("m1") >= 1          # what was done before signing in isn't lost

        page.click("#acct-btn")
        page.click("#acct-out")
        page.wait_for_selector(".anav [data-join=login]:not([hidden])")
        assert page.evaluate("localStorage.getItem('aideation-session')") is None
        for _ in range(40):                                          # the log-out call is sent in the background
            if access_service.call("GET", "/account", token=token)[0] == 401:
                break
            page.wait_for_timeout(250)
        assert access_service.call("GET", "/account", token=token)[0] == 401
    finally:
        context.close()
