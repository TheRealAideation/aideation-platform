"""The platform's numbers: the one place the home page's statistics come from.

platform_stats() returns a plain dict. Today it is computed from the catalog (catalog.py) and each course's own
files (its tracks, captions, modules and practice checks). To serve it from a database or the Aideation API
instead, replace platform_stats() (or course_content()) with a function that returns the same keys; the home page
only renders what it is given.

    {
      "courses": 1, "universities": 1, "books": 1, "authors": 1,
      "tracks": 22, "video_seconds": 4300.0, "modules": 14, "checks": 14, "labs": 5, "projects": 2,
      "languages": 14, "voices": 2, "captioned": 1.0,
      "mix": [("Lessons", 14), ("Labs", 5), ("Projects", 2), ("Overview", 1)],
    }
"""
import os

import catalog as K

HERE = os.path.dirname(os.path.abspath(__file__))
KIND = {"lesson": "Lessons", "lab": "Labs", "project": "Projects", "overview": "Overview"}


def course_content(course):
    """What one course contains. Only courses built in this repository have content here (None otherwise)."""
    import build_site as BS
    import course_data as D
    import playlist as PL
    if course["id"] != BS.CATALOG_ID:
        return None
    tracks = BS.setlist(False)
    kinds = {}
    for _, lec, *_ in tracks:
        k = KIND.get(lec.get("kind", "lesson"), "Lessons")
        kinds[k] = kinds.get(k, 0) + 1
    vids = [lec["id"] for _, lec, *_ in tracks]
    secs = sum(PL.seconds(os.path.join(HERE, "video", f"{v}.vtt")) for v in vids)
    captioned = sum(os.path.exists(os.path.join(HERE, "video", f"{v}.vtt")) for v in vids)
    return {"tracks": len(tracks), "video_seconds": secs, "modules": len(D.MODULES),
            "checks": sum(1 for m in D.MODULES if m["id"] in BS.CHECKS),
            "labs": kinds.get("Labs", 0), "projects": kinds.get("Projects", 0),
            "captioned": captioned / len(vids) if vids else 0, "mix": kinds}


def platform_stats():
    s = {"courses": len(K.COURSES),
         "universities": len({c["pilot_at"] for c in K.COURSES}),
         "books": len({c["book"] for c in K.COURSES}),
         "authors": len({c["author"] for c in K.COURSES}),
         "tracks": 0, "video_seconds": 0.0, "modules": 0, "checks": 0, "labs": 0, "projects": 0,
         "languages": len(K.LANGUAGES), "voices": sum(1 for p in K.PERSONAS.values() if not p.get("locked")),
         "captioned": 1.0}
    mix, caps = {}, []
    for c in K.COURSES:
        got = course_content(c)
        if not got:
            continue
        for k in ("tracks", "video_seconds", "modules", "checks", "labs", "projects"):
            s[k] += got[k]
        caps.append(got["captioned"])
        for k, n in got["mix"].items():
            mix[k] = mix.get(k, 0) + n
    s["captioned"] = min(caps) if caps else 1.0
    s["mix"] = sorted(mix.items(), key=lambda kv: -kv[1])
    return s
