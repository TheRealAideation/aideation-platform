"""The built pages: up to date with their sources, structurally sound, every link resolving, nothing private leaking."""
import base64
import os
import re
import subprocess
import sys

import pytest

from conftest import ROOT, parse, read

SECRET_PATTERNS = [
    (r"sk-[A-Za-z0-9_-]{20,}", "an API key (sk-…)"),
    (r"sk-ant-[A-Za-z0-9_-]{20,}", "an Anthropic API key"),
    (r"ghp_[A-Za-z0-9]{30,}", "a GitHub token"),
    (r"github_pat_[A-Za-z0-9_]{30,}", "a GitHub token"),
    (r"AKIA[0-9A-Z]{16}", "an AWS access key"),
    (r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "a private key"),
    (r"xox[baprs]-[A-Za-z0-9-]{10,}", "a Slack token"),
]
TEXT_EXT = {".py", ".html", ".md", ".txt", ".json", ".yml", ".yaml", ".js", ".css", ".ini", ".cfg", ".toml", ".vtt", ".csv"}


# ───────────── freshness ─────────────
def test_index_is_up_to_date_with_its_sources(site, course_html):
    """index.html is generated. If this fails, run  python curriculum/build_site.py  and commit the result."""
    built = site.page(False).replace("\r\n", "\n")
    assert built == course_html.replace("\r\n", "\n"), "index.html is stale: rebuild with python curriculum/build_site.py"


def test_no_template_placeholders_left(course_html):
    leftovers = re.findall(r"\$\$?[A-Za-z_]{3,}", re.sub(r"<script>.*?</script>", "", course_html, flags=re.S))
    assert not leftovers, f"unfilled template fields: {sorted(set(leftovers))[:10]}"


# ───────────── structure ─────────────
@pytest.fixture(scope="module")
def page(course_html):
    return parse(course_html)


def test_basic_document_shape(page, course_html):
    assert course_html.lstrip().lower().startswith("<!doctype html>")
    tags = [t for t, _ in page.tags]
    assert tags.count("h1") == 1, "exactly one main heading"
    assert ("meta", {"name": "viewport", "content": "width=device-width, initial-scale=1.0"}) in page.tags
    assert re.search(r"<title>[^<]{10,}</title>", course_html)
    assert ("html", {"lang": "en"}) in page.tags


def test_ids_are_unique(page):
    dup = sorted({i for i in page.ids if page.ids.count(i) > 1})
    assert not dup, f"duplicate ids: {dup}"


def test_in_page_links_resolve(page):
    ids = set(page.ids)
    broken = sorted({h[1:] for _, k, h in page.links if k == "href" and h.startswith("#") and len(h) > 1 and h[1:] not in ids})
    assert not broken, f"links to missing anchors: {broken}"


def test_local_files_exist_and_are_committed(page, tracked):
    missing = []
    for _, _, url in page.links:
        if url.startswith(("http://", "https://", "#", "mailto:", "data:")) or not url:
            continue
        path = url.split("#")[0].split("?")[0]
        if path and path not in tracked:
            missing.append(path)
    assert not missing, f"linked but not committed (will 404 on GitHub Pages): {sorted(set(missing))[:15]}"


def test_images_have_alt_text(page):
    assert all("alt" in img for img in page.imgs), "every <img> needs an alt attribute (empty for decoration)"


def test_external_links_open_safely(page):
    for tag, a in page.tags:
        if tag == "a" and a.get("target") == "_blank":
            assert "noopener" in (a.get("rel") or ""), f"target=_blank without rel=noopener: {a.get('href')}"


def test_every_track_is_in_the_playlist(course_html):
    """The course opens as a playlist: every track once, in course order, each with its media and its map."""
    import video_scripts as VS
    rows = re.findall(r'<li class="pl-row" ([^>]*)>', course_html)
    vids = [re.search(r'data-vid="([^"]+)"', r).group(1) for r in rows]
    assert sorted(vids) == sorted(l["id"] for l in VS.LECTURES), "the playlist should list every track exactly once"
    assert vids[0] == "overview", "the playlist starts with the course overview"
    for r in rows:
        vid = re.search(r'data-vid="([^"]+)"', r).group(1)
        assert re.search(r'data-stems="[^"]*david=curriculum/video/' + vid + r'[|"]', r), f"{vid}: no default-voice video"
        assert f'data-map="curriculum/img/{vid}-board.pdf"' in r, f"{vid}: no map to download"
    assert course_html.count('id="dock"') == 1, "one docked player"

def test_every_module_has_track_reading_and_quiz(course_html):
    import course_data as D
    for m in D.MODULES:
        block = course_html.split(f'<article class="module" id="{m["id"]}">', 1)[1].split("</article>", 1)[0]
        for part in ("Track", "Reading"):
            assert f"<h4>{part}</h4>" in block, f"{m['id']} has no {part} section"
        if any(a["kind"] in ("lab", "project", "code") for a in m["activities"]):
            assert "<h4>Application</h4>" in block, f"{m['id']} has an assignment but no Application section"


def test_page_weight_is_reasonable(course_html):
    assert len(course_html.encode("utf8")) < 1_500_000, "index.html is getting heavy; check for inlined media"


# ───────────── privacy ─────────────
def test_instructor_guide_is_encrypted(guide_html):
    """The guide holds quiz questions and answer keys; only its password prompt may be readable."""
    assert 'id="gate"' in guide_html and '"ct":"' in guide_html, "instructor-guide.html must be the encrypted build"
    assert '<meta name="robots" content="noindex, nofollow">' in guide_html
    for leak in ("Teaching notes", "Question bank", "Scene 1 ·", "Reading outline", 'class="bank'):
        assert leak not in guide_html, f"plaintext guide content leaked: {leak!r}"


def test_private_sources_are_not_committed(tracked):
    leaked = [f for f in tracked if f.startswith("curriculum/private/") or f.endswith(("guide_password.txt", "graded_quizzes.py"))]
    assert not leaked, f"private files are committed: {leaked}"


def test_no_env_files_are_committed(tracked):
    envs = [f for f in tracked if os.path.basename(f) == ".env" or f.endswith((".env.local", ".pem", ".key"))]
    assert not envs, f"secret-bearing files are committed: {envs}"


def test_no_secrets_in_committed_text(tracked):
    hits = []
    for f in tracked:
        if os.path.splitext(f)[1].lower() not in TEXT_EXT or not os.path.exists(os.path.join(ROOT, f)):
            continue
        if os.path.getsize(os.path.join(ROOT, f)) > 3_000_000:
            continue
        text = read(f) if f else ""
        for pat, what in SECRET_PATTERNS:
            if re.search(pat, text):
                hits.append(f"{f}: {what}")
    assert not hits, "possible secrets committed:\n" + "\n".join(hits)


def test_graded_quiz_text_never_reaches_the_public_files(tracked):
    """Runs only where the private quiz source exists (an instructor's machine): no graded question may appear in a committed file."""
    src = os.path.join(ROOT, "curriculum", "private", "graded_quizzes.py")
    if not os.path.exists(src):
        pytest.skip("private quiz source not present (expected in CI)")
    import importlib.util
    spec = importlib.util.spec_from_file_location("gq", src)
    gq = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gq)
    stems = [q["q"][:60] for quiz in gq.QUIZZES.values() for q in quiz["questions"]]
    out = subprocess.run(["git", "grep", "-l", "-F", "-e", stems[0], *sum((["-e", s] for s in stems[1:]), [])],
                         cwd=ROOT, capture_output=True, text=True)
    assert not out.stdout.strip(), f"graded quiz text found in committed files: {out.stdout.split()}"


def test_guide_decrypts_with_the_real_password(guide_html):
    """With GUIDE_PASSWORD set (a CI secret, or locally from curriculum/private), the guide must open and be complete."""
    pw = os.environ.get("GUIDE_PASSWORD")
    local = os.path.join(ROOT, "curriculum", "private", "guide_password.txt")
    if not pw and os.path.exists(local):
        pw = open(local, encoding="utf8").read().strip()
    if not pw:
        pytest.skip("no guide password available")
    import guide_lock
    html = guide_lock.decrypt(guide_lock.read_blob(guide_html), pw)
    assert html, "the password must open the published guide"
    g = parse(html)
    assert html.count('<article class="module"') == 14
    assert not sorted({i for i in g.ids if g.ids.count(i) > 1}), "duplicate ids in the guide"
    ids = set(g.ids)
    assert not sorted({h[1:] for _, k, h in g.links if k == "href" and h.startswith("#") and len(h) > 1 and h[1:] not in ids})
    for block in re.findall(r'<ol class="bank graded">(.*?)</ol>\s*</div>', html, re.S):
        assert 'class="key"' not in block, "a graded quiz shows its answer key"
    for sec in ("handover", "outcomes", "schedule", "grading"):
        assert f'<section id="{sec}">' in html, f"the guide has no {sec} section"
    assert "Enroll for free" not in html and 'id="faq"' not in html and "SITEONLY" not in html, "student-site blocks leaked into the guide"
    assert re.search(r'href="data:application/vnd\.openxmlformats[^"]+" download="CSCI391_Agentic_AI_Curriculum\.docx"', html)


# ───────────── the curriculum handover document ─────────────
def test_curriculum_document_is_a_valid_word_file():
    """The .docx is hand-built XML: every part must parse, and it must cover every module, the schedule and the grading."""
    import io
    import zipfile
    from xml.dom import minidom
    import course_data as D
    import curriculum_doc as CD
    q = {"q": "Which part stops the loop?", "options": [("The model", "no"), ("The termination policy", "yes")], "answer": 1}
    g = {"title": "Quiz X", "questions": [{"q": "Name two memory types.", "items": ["a", "b"]}, {"q": "Pick one", "options": ["A", "B"]}]}
    data = CD.build({D.MODULES[0]["id"]: [q]}, {D.MODULES[1]["id"]: g})
    assert CD.build({D.MODULES[0]["id"]: [q]}, {D.MODULES[1]["id"]: g}) == data, "the document must build the same way twice"
    z = zipfile.ZipFile(io.BytesIO(data))
    assert z.testzip() is None
    for name in z.namelist():
        minidom.parseString(z.read(name))
    doc = re.sub(r"<[^>]+>", "", z.read("word/document.xml").decode("utf8"))
    for m in D.MODULES:
        assert m["title"].replace("&", "&amp;") in doc, m["title"]
    for name, _ in D.GRADING:
        assert name.replace("&", "&amp;") in doc
    for text in ("Taking over this course", "Schedule at a glance", "Course policies", "The termination policy", "Quiz X", "Name two memory types."):
        assert text in doc, text


def test_student_site_keeps_its_own_sections(course_html):
    for sec in ('id="about"', 'id="author"', 'id="adopt"', 'id="faq"', "Enroll for free"):
        assert sec in course_html, sec
    assert "SITEONLY" not in course_html and 'id="handover"' not in course_html
    assert "openxmlformats" not in course_html, "the curriculum document must only exist inside the encrypted guide"


# ───────────── the Aideation catalog ─────────────
def test_catalog_is_up_to_date(catalog_html):
    import catalog_page
    assert catalog_page.page().replace("\r\n", "\n") == catalog_html.replace("\r\n", "\n"), "index.html is stale: rebuild"


@pytest.fixture(scope="module")
def cat(catalog_html):
    return parse(catalog_html)


def test_catalog_structure(cat, catalog_html, tracked):
    dup = sorted({i for i in cat.ids if cat.ids.count(i) > 1})
    assert not dup, f"duplicate ids on the catalog: {dup}"
    ids = set(cat.ids)
    broken = sorted({h[1:] for _, k, h in cat.links if k == "href" and h.startswith("#") and len(h) > 1 and h[1:] not in ids})
    assert not broken, f"catalog links to missing anchors: {broken}"
    missing = sorted({u.split("#")[0] for _, _, u in cat.links
                      if not u.startswith(("http", "#", "data:", "mailto:")) and u.split("#")[0] not in tracked})
    assert not missing, f"catalog links to files that aren't committed: {missing}"
    assert all("alt" in i for i in cat.imgs)
    assert catalog_html.count("<h1") == 1


def test_every_course_has_a_card_a_preview_and_a_page(catalog_html, tracked):
    import catalog as K
    for c in K.COURSES:
        assert f'data-course-open="{c["id"]}"' in catalog_html, f"{c['id']}: no course card"
        assert f'id="course-{c["id"]}"' in catalog_html, f"{c['id']}: no preview dialog"
        assert c["page"] in tracked and c["cover"] in tracked, f"{c['id']}: page or cover not committed"
        assert c["map"] in tracked, f"{c['id']}: course map not committed"
        block = catalog_html.split(f'id="course-{c["id"]}"', 1)[1].split("</dialog>", 1)[0]
        assert f'{c["overview"]}.mp4' in block, f"{c['id']}: the preview has no overview track"
        assert 'data-join="join"' in block, f"{c['id']}: the preview has no way to enroll"


def test_join_dialog_offers_every_role_on_every_page(catalog_html, course_html):
    import catalog as K
    for name, html in (("catalog", catalog_html), ("course page", course_html)):
        assert html.count('id="join"') == 1, f"{name}: join dialog missing or duplicated"
        for r in K.ROLES:
            assert f'name="role" value="{r["id"]}"' in html, f"{name}: no '{r['id']}' role"
        assert 'data-provider="github"' in html and 'data-provider="google"' in html
        assert '<meta name="aideation-api"' in html


def test_old_course_links_redirect_to_the_course_page(course_html):
    """index.html used to be the course page; its anchors must still land somewhere."""
    import catalog_page
    p = parse(course_html)
    anchors = [i for i in p.ids if re.match(r"^(m\d\d|lab\d|encore|ensemble|overview)", i)] + ["intro", "modules", "faq"]
    assert all(re.match(catalog_page.LEGACY, "#" + a) for a in anchors)
    assert not re.match(catalog_page.LEGACY, "#courses") and not re.match(catalog_page.LEGACY, "#course-csci391")


def test_brand_assets_are_committed(tracked):
    import catalog as K
    for k in ("logo", "mark", "mark_lg", "favicon"):
        assert K.BRAND[k] in tracked, f"brand asset not committed: {K.BRAND[k]}"


def test_every_player_has_one_narrator_picker(course_html, catalog_html):
    """Voices sit behind one speaking-head button, with room for more personas."""
    for name, html in (("course page", course_html), ("catalog", catalog_html)):
        players = html.count('<figure class="player"') + html.count('id="dock"')
        assert html.count('class="vpick') == players, f"{name}: every player needs exactly one narrator picker"
        assert html.count("Additional personas coming soon") == players


def test_instructor_guide_links_show_a_lock(course_html, catalog_html):
    """Every link to the instructor's guide is marked as locked content (icon plus screen-reader text)."""
    for html in (course_html, catalog_html):
        links = re.findall(r'<a[^>]*href="instructor-guide\.html"[^>]*>.*?</a>', html, re.S)
        assert links, "no link to the instructor's guide"
        for a in links:
            assert 'class="lock"' in a and "(locked)" in a, a[:160]


def test_guide_gate_says_it_is_locked():
    gate = open(os.path.join(ROOT, "instructor-guide.html"), encoding="utf8").read()
    assert 'class="padlock"' in gate and "Locked content" in gate


def test_breadcrumb_follows_the_real_path(course_html):
    crumb = re.search(r'<nav class="crumbs".*?</nav>', course_html, re.S).group(0)
    assert re.findall(r'href="([^"]+)"', crumb) == ["index.html", "index.html#courses"]
    assert "Computer Science" not in crumb and 'aria-current="page"' in crumb


def test_every_course_uses_the_shared_placeholder():
    import catalog as K
    assert all(c["cover"] == K.BRAND["placeholder"] for c in K.COURSES)


def test_every_page_can_book_a_conversation(catalog_html, course_html):
    import catalog as K
    for html in (catalog_html, course_html):
        assert html.count('id="talk"') == 1 and "data-talk" in html
        for a in K.AUDIENCES:
            assert f'value="{a["id"]}"' in html


def test_partners_section_names_no_prices(catalog_html):
    """The engagement model is described in words; figures are for the conversation."""
    sec = re.search(r'<section id="partners">.*?</section>', catalog_html, re.S).group(0)
    assert "Book a conversation" in sec and not re.search(r"\$\s?\d", sec)


def test_company_track_names_no_prices():
    import explainer_company as XC
    words = " ".join(l for sc in XC.TRACK["scenes"] for l in sc["lines"])
    assert not re.search(r"\$\s?\d|\d,\d{3}", words)


def test_company_video_is_on_the_home_page_when_rendered(catalog_html):
    if os.path.exists(os.path.join(ROOT, "curriculum", "video", "aideation.mp4")):
        assert 'data-dialog-open="about"' in catalog_html and 'id="about"' in catalog_html


def test_every_narrator_has_a_portrait_and_locked_personas_cannot_be_chosen(course_html, catalog_html, tracked):
    import catalog as K
    for html in (course_html, catalog_html):
        for menu in re.findall(r'<span class="vp-menu".*?</span></span></span>', html, re.S):
            for vid in re.findall(r'data-voice="([\w-]+)"', menu):
                assert K.PERSONAS[vid]["avatar"] in menu, vid
            for p in K.PERSONAS.values():
                if p.get("locked"):
                    assert f'title="{p["name"]}: coming soon"' in menu
    for p in K.PERSONAS.values():
        assert p["avatar"] in tracked, p["avatar"]
    assert not any(f'data-voice="{k}"' in course_html for k, p in K.PERSONAS.items() if p.get("locked"))


def test_site_build_needs_no_video_tooling():
    """CI installs only the test tools: building the pages must not import the renderers (Pillow, ffmpeg, voices)."""
    code = ("import sys; sys.modules['PIL'] = None; sys.path.insert(0, 'curriculum'); import catalog_page, build_site; "
            "assert 'build_videos' not in sys.modules and 'encore_sprites' not in sys.modules")
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", code], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-800:]


@pytest.mark.parametrize("page", ["index.html", "csci391.html"])
def test_shared_links_preview_properly(page, tracked):
    """Chat apps and social sites read these tags; the image must be absolute, on this site, and committed."""
    import catalog as K
    html = read(page)
    tags = dict(re.findall(r'<meta (?:property|name)="((?:og|twitter):[\w:]+)" content="([^"]*)"', html))
    for k in ("og:title", "og:description", "og:image", "og:url", "twitter:card"):
        assert tags.get(k), f"{page}: missing {k}"
    assert tags["og:image"].startswith(K.BRAND["site"]) and tags["og:image"][len(K.BRAND["site"]):] in tracked
    assert "boyer company" not in tags["og:description"].lower() and "agentic ai" not in tags["og:title"].lower() or page != "index.html"
    assert html.count('name="description"') == 1


def test_every_page_offers_a_language_menu(catalog_html, course_html):
    import catalog as K
    for html in (catalog_html, course_html):
        assert 'class="lpick' in html and html.count('class="lp-btn"') == 1
        for code, name in K.LANGUAGES:
            assert f'data-lang="{code}"' in html
        # nothing goes to Google until a visitor picks a language: the translator is never in the page itself
        assert '<script src="https://translate.google.com' not in html


def test_hero_has_no_duplicate_figures(catalog_html):
    """The platform's figures live in 'By the numbers', not in the hero as well."""
    assert 'class="stats"' not in catalog_html and 'id="numbers"' in catalog_html


def test_library_and_universities_list_every_book_and_pilot(catalog_html):
    import catalog as K
    lib = re.search(r'<section id="library".*?</section>', catalog_html, re.S).group(0)
    uni = re.search(r'<section id="universities".*?</section>', catalog_html, re.S).group(0)
    for c in K.COURSES:
        assert c["book"] in lib and c["author"] in lib and c["book_info"]["about"] in lib
        assert c["pilot_at"] in uni and c["pilot_info"]["about"].replace("'", "&#x27;") in uni
        assert c["page"] in lib and c["page"] in uni
    assert 'data-talk="author"' in lib and 'data-talk="university"' in uni
    # every picture used is really in the repository
    for src in re.findall(r'<img src="([^"]+)"', lib + uni):
        assert os.path.exists(os.path.join(ROOT, src)), src


def test_brand_carries_its_marks_on_every_page(catalog_html, course_html):
    import catalog as K
    for html in (catalog_html, course_html):
        assert 'class="tm"' in html and "™</sup>" in html
        assert f'© {K.BRAND["year"]} {K.BRAND["legal"]}' in html
        assert f'logo are trademarks of {K.BRAND["legal"]}' in html


def test_pages_read_progress_only_through_the_store():
    """Progress has one door (progress_store.py), so it can move from this browser to an account without page changes."""
    for f in ("template.html", "playlist.py", "dashboard.py"):
        src = open(os.path.join(ROOT, "curriculum", f), encoding="utf8").read()
        for key in ("csci391-checks", "csci391-watched", "aideation-liked", "aideation-favorites"):
            assert f"localStorage.getItem('{key}')" not in src and f'localStorage.getItem("{key}")' not in src
    import progress_store as PS
    assert "RemoteAdapter" in PS.JS and "LocalAdapter" in PS.JS


def test_store_is_in_every_page_head(catalog_html, course_html):
    for html in (catalog_html, course_html):
        head = html.split("</head>")[0]
        assert "window.Aideation.progress = store" in head


def test_course_page_has_the_learning_dashboard(course_html):
    for i in ("learning", "lrn-next", "lrn-rate", "lrn-total", "lrn-donut"):
        assert f'id="{i}"' in course_html


def test_home_numbers_come_from_platform_stats(catalog_html):
    import platform_stats as PS
    s = PS.platform_stats()
    sec = re.search(r'<section id="numbers".*?</section>', catalog_html, re.S).group(0)
    assert s["tracks"] > 0 and s["captioned"] == 1.0
    for label in ("Courses", "Universities piloting", "Books at the core", "Authors credited"):
        assert label in sec
    assert f'<b>{s["tracks"]}</b><small>tracks</small>' in sec
    assert sum(n for _, n in s["mix"]) == s["tracks"]


def test_syllabus_template_is_up_to_date_and_current():
    """The public syllabus is built from the course data: it must match a fresh build and carry today's schedule and outcomes."""
    import io
    import zipfile
    from xml.dom import minidom
    import course_data as D
    import curriculum_doc as CD
    data = CD.syllabus()
    parts = lambda z: {n: z.read(n) for n in z.namelist()}  # noqa: E731  (compressed bytes vary with the zlib build: compare contents)
    z = zipfile.ZipFile(io.BytesIO(data))
    assert parts(zipfile.ZipFile(os.path.join(ROOT, CD.SYLLABUS))) == parts(z), f"{CD.SYLLABUS} is stale: rebuild with python curriculum/build_site.py"
    for name in z.namelist():
        minidom.parseString(z.read(name))
    doc = re.sub(r"<[^>]+>", "", z.read("word/document.xml").decode("utf8"))
    for text in [m["title"] for m in D.MODULES] + list(D.OUTCOMES) + [n for n, _ in D.GRADING] + ["93–100", "[Name]", "[Email address]"]:
        assert text.replace("&", "&amp;") in doc, text
    assert "answer" not in doc.lower(), "the public syllabus must not hold quiz answers"
