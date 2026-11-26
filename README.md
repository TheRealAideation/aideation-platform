# Aideation platform

**Aideation — a Boyer, LLC company.** The course catalog, the course sites, and (soon) sign-up for every Aideation course.

Live site: https://therealaideation.github.io/aideation-platform/

## What's here

| Path | What it is |
|---|---|
| `index.html` | The Aideation catalog (generated) |
| `csci391.html` | CSCI 391 · Agentic Artificial Intelligence, the first course (generated) |
| `instructor-guide.html` | The CSCI 391 instructor's guide, encrypted (generated) |
| `brand/` | Aideation logo, mark, and favicon |
| `curriculum/` | Course content (`course_data.py`, `video_scripts.py`, `checks.py`), the page builders, and the rendered tracks |
| `Assignments/` | Lab and project briefs the course page links to |
| `tests/` | The test suite that gates every deploy |

## Build

```
python -m pip install -r requirements-dev.txt
python curriculum/build_site.py        # rebuilds index.html, csci391.html, instructor-guide.html
python -m pytest                       # add  -m "not browser"  to skip the browser tests
```

`curriculum/private/` is never committed: it holds the graded quizzes and the guide password. Without it the build still runs; the guide just omits the graded quizzes.

Lecture videos are rendered locally (they need Windows speech voices): `python curriculum/build_explainer.py <track id>`.

## Deploy

Every push and pull request runs the tests in GitHub Actions. Pushes to `main` that pass are deployed to GitHub Pages. Nothing reaches the site without passing.

## Related

- Ongoing course materials for the current CSCI 391 offering: https://github.com/addiboyer24/CSCI391_ST_AgenticAI_Autumn2026
