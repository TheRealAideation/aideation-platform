"""The Aideation company track: what Aideation does, narrated and drawn on the same explainer engine as the course tracks.

    python curriculum/build_explainer.py aideation

Colour-coded by who each idea is about, and the colours hold for the whole track:
    blue = universities · orange = authors · teal = professors · pink = industry · green = ideas crossing between them
It is not part of a course's setlist; the catalog's home page plays it.
"""
from explainer_scenes import C, P, Board, arrow, grid, rrect  # noqa: F401
import html

NAVY, ORANGE, TEAL, PINK, GREEN = "#1d4f9c", "#ef7a10", "#119c9d", "#e0306a", "#4f9a26"
TINT = {NAVY: "#dce7f7", ORANGE: "#ffe5cc", TEAL: "#d2f2f2", PINK: "#fbd8e3", GREEN: "#e1f1d3"}
INK, MUTED, PAPER = "#1b2533", "#566173", "#f8fafd"
MARK = "aideation-mark-clear.png"   # beside curriculum/explainer/engine.html: the mark with its white keyed out
THEME = {"paper": PAPER, "font": "'Segoe UI Semibold','Segoe UI',Arial,sans-serif", "grain": .12, "vignette": "rgba(20,58,117,.10)"}
W = 5

TRACK = {
    "id": "aideation", "track": "About", "name": "What Aideation Does", "kind": "company",
    "module": "Aideation · A Boyer, LLC company", "chapters": "",
    "scenes": [
        {"type": "title", "lines": [
            "This is Aideation, a Boyer, LLC company.",
            "In the next few minutes: what we do, who it's for, and why it matters.",
            "Watch the colors. Blue is universities, orange is authors, teal is professors, and pink is industry.",
        ]},
        {"type": "gap", "lines": [
            "Some of the most important ideas in technology are written down in books.",
            "But a book rarely becomes a course. Curricula take years to change, and most authors never see a class built around their work.",
            "Meanwhile, industry is already building with those ideas, and it needs graduates who know them.",
            "That gap, between the page, the classroom, and the job, is where Aideation works.",
        ]},
        {"type": "cards", "lines": [
            "First, we pilot courses at universities.",
            "Each course is curated around a book. Its ideas become narrated tracks, readings, practice checks, and labs.",
            "Then it's taught for real, in a real semester, and refined by what the classroom shows us.",
            "Our first, CSCI 391, Agentic AI, is piloting at the University of Montana.",
        ]},
        {"type": "cards", "lines": [
            "Second, we give authors recognition.",
            "Plenty of strong books never get a course built around them. We build one, and credit the author on every track and every map.",
            "A course turns readers into practitioners, and gives the author's ideas a life in the classroom.",
        ]},
        {"type": "cards", "lines": [
            "Third, we offer each course to other professors.",
            "An instructor can adopt it, with the guide, the maps, and the question banks, and teach it in their own style.",
            "Every adoption reaches new students, and gives the author more exposure.",
        ]},
        {"type": "cards", "lines": [
            "Here's how it works with a university.",
            "The instructor who teaches the course is paid the usual adjunct fees, set by the university.",
            "A flat curriculum curation fee covers producing the course and sharing it on the platform.",
            "And the department keeps the teaching curriculum, so someone else can teach it next time, plus the content, for instructors and students alike.",
            "Every program is different, so the first step is a conversation.",
        ]},
        {"type": "bridge", "lines": [
            "All of it serves one goal: bridging academia and industry.",
            "Ideas from the people building the field reach the classroom in a semester, not a decade.",
            "And students leave knowing what industry actually needs.",
        ]},
        {"type": "flywheel", "lines": [
            "Put together, it's a flywheel.",
            "An author's book becomes a pilot course. The pilot becomes a course other professors adopt. And their students carry the ideas into industry.",
            "What industry learns comes back as the next book, and the next course.",
        ]},
        {"type": "close", "lines": [
            "That's Aideation: courses built around great books, piloted in real classrooms, and shared with professors everywhere.",
            "Explore the courses, join for free, or book a conversation with us.",
        ]},
    ],
}
TRACKS = [TRACK]


def _register_pronunciations():
    import build_videos as BV
    for fix in reversed(SAY):
        if fix not in BV.SAY_FIXES:
            BV.SAY_FIXES.insert(0, fix)
SAY = [(r"\bAideation\b", "Aid-ee-ation"), (r"\bCSCI\b", "C-S-C-I"), (r"\bLLC\b", "L-L-C")]


# ───────────────────────── drawings: each fits a ~240px box centred on (cx, cy) at s=1, in one context colour ─────────────────────────
def T(x, y, s, size=54, color=INK, anchor="middle", weight="700"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{html.escape(s)}</text>'


def R(x, y, w, h, c, fill="#fff", r=10, sw=W):
    return P(rrect(x, y, w, h, r), c, fill=fill, w=sw)


def university(cx, cy, s, c):
    t = TINT[c]
    out = P(f"M{cx-125*s} {cy-45*s} L{cx} {cy-125*s} L{cx+125*s} {cy-45*s}Z", c, fill=t)
    out += R(cx - 115 * s, cy - 45 * s, 230 * s, 22 * s, c, t, 4)
    for dx in (-80, -27, 27, 80):
        out += R(cx + (dx - 11) * s, cy - 18 * s, 22 * s, 92 * s, c, "#fff", 4)
    return out + R(cx - 130 * s, cy + 74 * s, 260 * s, 26 * s, c, t, 4) + C(cx, cy - 75 * s, 13 * s, c, fill=c)


def factory(cx, cy, s, c):
    t = TINT[c]
    out = R(cx + 55 * s, cy - 125 * s, 34 * s, 110 * s, c, t, 4)
    out += P(f"M{cx-125*s} {cy+95*s} V{cy-55*s} L{cx-65*s} {cy-15*s} V{cy-55*s} L{cx-5*s} {cy-15*s} V{cy-55*s} L{cx+55*s} {cy-15*s} H{cx+125*s} V{cy+95*s}Z", c, fill=t)
    for dx in (-95, -40, 15, 70):
        out += R(cx + dx * s, cy + 15 * s, 32 * s, 32 * s, c, "#fff", 4)
    return out + C(cx + 82 * s, cy - 150 * s, 14 * s, c, fill=t, w=3) + C(cx + 108 * s, cy - 175 * s, 10 * s, c, fill=t, w=3)


def book(cx, cy, s, c):
    t = TINT[c]
    out = P(f"M{cx} {cy-55*s} Q{cx-60*s} {cy-90*s} {cx-130*s} {cy-70*s} V{cy+70*s} Q{cx-60*s} {cy+50*s} {cx} {cy+85*s}Z", c, fill=t)
    out += P(f"M{cx} {cy-55*s} Q{cx+60*s} {cy-90*s} {cx+130*s} {cy-70*s} V{cy+70*s} Q{cx+60*s} {cy+50*s} {cx} {cy+85*s}Z", c, fill="#fff")
    for i in range(3):
        out += P(f"M{cx+25*s} {cy-35*s+i*35*s} Q{cx+65*s} {cy-50*s+i*35*s} {cx+105*s} {cy-42*s+i*35*s}", c, w=3)
    return out + P(f"M{cx} {cy-55*s} V{cy+85*s}", c)


def person(cx, cy, s, c):
    return C(cx, cy - 55 * s, 38 * s, c, fill=TINT[c]) + P(f"M{cx-80*s} {cy+90*s} Q{cx-80*s} {cy+5*s} {cx} {cy+5*s} Q{cx+80*s} {cy+5*s} {cx+80*s} {cy+90*s}Z", c, fill=TINT[c])


def people(cx, cy, s, c):
    return person(cx - 75 * s, cy + 15 * s, .62 * s, c) + person(cx + 75 * s, cy + 15 * s, .62 * s, c) + person(cx, cy - 5 * s, .78 * s, c)


def star(cx, cy, s, c):
    import math
    pts = [(cx + (95 if i % 2 == 0 else 40) * s * math.cos(math.radians(-90 + i * 36)), cy + 8 * s + (95 if i % 2 == 0 else 40) * s * math.sin(math.radians(-90 + i * 36))) for i in range(10)]
    return P("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z", c, fill=TINT[c])


def screen(cx, cy, s, c):
    return (R(cx - 120 * s, cy - 85 * s, 240 * s, 150 * s, c, TINT[c], 14) + P(f"M{cx-22*s} {cy-45*s} L{cx+32*s} {cy-10*s} L{cx-22*s} {cy+25*s}Z", c, fill=c)
            + P(f"M{cx} {cy+65*s} V{cy+95*s} M{cx-55*s} {cy+98*s} H{cx+55*s}", c))


def calendar(cx, cy, s, c):
    out = R(cx - 110 * s, cy - 85 * s, 220 * s, 180 * s, c, "#fff", 14) + R(cx - 110 * s, cy - 85 * s, 220 * s, 45 * s, c, TINT[c], 14)
    for i in range(4):
        for j in range(3):
            out += C(cx - 70 * s + i * 47 * s, cy - 5 * s + j * 35 * s, 6 * s, c, fill=c, w=2)
    return out + P(f"M{cx+15*s} {cy+30*s} l{25*s} {25*s} l{55*s} {-70*s}", GREEN, w=W + 3)


def flag(cx, cy, s, c):
    return P(f"M{cx-80*s} {cy+100*s} V{cy-110*s}", c, w=W + 2) + P(f"M{cx-80*s} {cy-105*s} Q{cx-20*s} {cy-135*s} {cx+30*s} {cy-100*s} Q{cx+80*s} {cy-70*s} {cx+110*s} {cy-95*s} V{cy-5*s} Q{cx+80*s} {cy+20*s} {cx+30*s} {cy-10*s} Q{cx-20*s} {cy-45*s} {cx-80*s} {cy-15*s}Z", c, fill=TINT[c])


def docs(cx, cy, s, c):
    out = ""
    for k, (dx, dy) in enumerate([(-40, -30), (-10, -5), (20, 20)]):
        out += R(cx + (dx - 70) * s, cy + (dy - 80) * s, 140 * s, 170 * s, c, TINT[c] if k == 2 else "#fff", 10)
    for i in range(3):
        out += P(f"M{cx-30*s} {cy+(-20+i*30)*s} H{cx+70*s}", c, w=3)
    return out


def pencil(cx, cy, s, c):
    return (P(f"M{cx-95*s} {cy+95*s} L{cx-75*s} {cy+35*s} L{cx+55*s} {cy-95*s} L{cx+95*s} {cy-55*s} L{cx-35*s} {cy+75*s}Z", c, fill=TINT[c])
            + P(f"M{cx-75*s} {cy+35*s} L{cx-35*s} {cy+75*s} M{cx+35*s} {cy-75*s} L{cx+75*s} {cy-35*s}", c)
            + P(f"M{cx-130*s} {cy+110*s} Q{cx-60*s} {cy+70*s} {cx+10*s} {cy+110*s} T{cx+130*s} {cy+110*s}", c, w=3))


def network(cx, cy, s, c):
    import math
    out, pts = "", [(cx + 105 * s * math.cos(math.radians(a)), cy + 95 * s * math.sin(math.radians(a))) for a in range(-90, 270, 60)]
    for x, y in pts:
        out += P(f"M{cx} {cy} L{x:.1f} {y:.1f}", c, w=3)
    for x, y in pts:
        out += C(round(x, 1), round(y, 1), 20 * s, c, fill="#fff")
    return out + C(cx, cy, 34 * s, c, fill=TINT[c])


def bulb(cx, cy, s, c):
    out = P(f"M{cx-40*s} {cy+40*s} Q{cx-85*s} {cy-5*s} {cx-75*s} {cy-55*s} Q{cx-55*s} {cy-125*s} {cx} {cy-125*s} Q{cx+55*s} {cy-125*s} {cx+75*s} {cy-55*s} Q{cx+85*s} {cy-5*s} {cx+40*s} {cy+40*s}Z", c, fill=TINT[c])
    out += R(cx - 38 * s, cy + 45 * s, 76 * s, 22 * s, c, "#fff", 6) + R(cx - 30 * s, cy + 72 * s, 60 * s, 20 * s, c, "#fff", 6)
    for a, b, x2, y2 in [(-110, -150, -135, -175), (110, -150, 135, -175), (0, -150, 0, -185), (-140, -60, -175, -60), (140, -60, 175, -60)]:
        out += P(f"M{cx+a*s} {cy+b*s} L{cx+x2*s} {cy+y2*s}", c, w=4)
    return out


def coin(cx, cy, s, c):
    return (C(cx + 30 * s, cy + 25 * s, 80 * s, c, fill=TINT[c]) + C(cx - 30 * s, cy - 25 * s, 80 * s, c, fill="#fff")
            + f'<text x="{cx-30*s:.0f}" y="{cy+2*s:.0f}" font-size="{80*s:.0f}" fill="{c}" text-anchor="middle" font-weight="800">$</text>')


def mark(cx, cy, size):
    return f'<image href="{MARK}" x="{cx-size/2}" y="{cy-size/2}" width="{size}" height="{size}"/>'


def wordmark(x, y, size, anchor="middle"):
    return (f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="800" fill="{NAVY}">'
            f'<tspan fill="{NAVY}">Aid</tspan><tspan fill="#f2522e">eation</tspan></text>')


def wrap(s, n):
    lines, cur = [], ""
    for w in s.split():
        if cur and len(cur) + 1 + len(w) > n:
            lines.append(cur); cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + ([cur] if cur else [])


# ───────────────────────── stations ─────────────────────────
def title_station(b, x, y, f):
    b.look(f, x, y, 1700, t=0)
    b.add(f'<circle cx="{x-470}" cy="{y-70}" r="250" fill="{TINT[NAVY]}" stroke="none"/>', "fade", f, -0.7, 0.8)
    b.add(mark(x - 470, y - 70, 470), "fade", f, -0.4, 1.0)
    b.add(wordmark(x + 220, y - 60, 190), "write", f, 0.0, 1.3)
    b.write(x + 220, y + 40, "A BOYER, LLC COMPANY", f, 0.9, 50, MUTED)
    b.write(x + 220, y + 150, "what we do · who it's for · why it matters", f + 1, 0.3, 46, INK)
    chips = [(NAVY, "Universities", 1.2), (ORANGE, "Authors", 2.4), (TEAL, "Professors", 3.6), (PINK, "Industry", 5.0)]
    for k, (c, label, off) in enumerate(chips):
        cx = x - 630 + k * 420
        b.add(R(cx - 185, y + 270, 370, 96, c, TINT[c], 48, 4) + C(cx - 130, y + 318, 18, c, fill=c), "pop", f + 2, off, 0.6)
        b.write(cx - 95, y + 336, label, f + 2, off + 0.2, 50, c, "start")


def gap_station(b, x, y, f):
    b.look(f, x, y, 1700)
    cols = [(x - 580, book, ORANGE, "the page", f, 0.6), (x, university, NAVY, "the classroom", f + 1, 0.6), (x + 580, factory, PINK, "the job", f + 2, 0.6)]
    for cx, draw, c, label, li, off in cols:
        b.add(draw(cx, y - 110, 1.25, c), "draw", li, off, 1.1)
        b.write(cx, y + 120, label, li, off + 0.8, 60, c)
    # page -> classroom: slow and broken
    b.add(P(f"M{x-420} {y-110} Q{x-290} {y-200} {x-170} {y-110}", ORANGE, w=W + 1) + P(f"M{x-196} {y-140} L{x-170} {y-110} L{x-205} {y-100}", ORANGE, w=W + 1), "draw", f + 1, 2.2, 1.0)
    b.add(P(f"M{x-300} {y-180} l14 -20 M{x-286} {y-162} l18 -14", INK, w=4), "draw", f + 1, 3.2, 0.4)
    b.write(x - 290, y - 230, "years", f + 1, 3.3, 44, MUTED)
    b.add(arrow(x + 420, y - 110, x + 170, y - 110, PINK, W + 1, 50), "draw", f + 2, 1.8, 0.9)
    b.write(x + 290, y - 215, "needs it now", f + 2, 2.4, 42, PINK)
    b.add(P(f"M{x-640} {y+200} Q{x} {y+330} {x+640} {y+200}", GREEN, w=W + 5), "draw", f + 3, 0.2, 1.4)
    b.write(x, y + 380, "That gap is where Aideation works", f + 3, 1.6, 74, GREEN)


def cards_station(b, x, y, f, kicker, heading, c, cards):
    """cards: [(drawing, heading, detail, line, offset)] in one context colour."""
    b.look(f, x, y, 1700)
    b.add(R(x - 820, y - 470, 1640, 10, c, c, 5, 0), "fade", f, -0.2, 0.6)
    b.write(x - 800, y - 380, kicker.upper(), f, 0.0, 44, c, "start")
    b.write(x - 800, y - 280, heading, f, 0.3, 92, INK, "start")
    n = len(cards)
    cw, gap = (380, 40) if n == 4 else (510, 55)
    hn, rn, hs, rs = (14, 20, 50, 38) if n == 4 else (18, 25, 56, 42)
    for k, (draw, head, rest, li, off) in enumerate(cards):
        cx, cy = x - (n * cw + (n - 1) * gap) / 2 + cw / 2 + k * (cw + gap), y + 130
        b.add(R(cx - cw / 2, cy - 280, cw, 590, c, "#fff", 26, 4) + R(cx - cw / 2, cy - 280, cw, 14, c, c, 7, 0), "draw", li, off, 0.8)
        b.add(draw(cx, cy - 155, .74, c), "draw", li, off + 0.3, 1.0)
        rows = [(t, hs, c) for t in wrap(head, hn)] + [(t, rs, INK) for t in wrap(rest, rn)]
        yy = cy + 20
        for j, (t, sz, col) in enumerate(rows):
            b.write(cx, yy, t, li, off + 0.8 + j * 0.3, sz, col)
            yy += sz * 1.25 + (12 if j == len(wrap(head, hn)) - 1 else 0)
        if k:
            b.look(li, x + (cx - x) * .12, y, 1660, off=off - 0.2)
    b.look(cards[-1][3], x, y, 1700, off=cards[-1][4] + 2.5)


def bridge_station(b, x, y, f):
    b.look(f, x, y, 1700)
    b.write(x, y - 380, "Bridging academia and industry", f, 0.0, 88, GREEN)
    b.add(university(x - 610, y + 40, 1.3, NAVY), "draw", f, 0.8, 1.0)
    b.write(x - 610, y + 250, "Academia", f, 1.4, 60, NAVY)
    b.add(factory(x + 610, y + 40, 1.3, PINK), "draw", f, 1.4, 1.0)
    b.write(x + 610, y + 250, "Industry", f, 2.0, 60, PINK)
    deck = f"M{x-430} {y+120} H{x+430}"
    hangers = " ".join(f"M{x+dx} {y+120} V{y+120-int(300*(1-(dx/430)**2))+30}" for dx in range(-330, 331, 110))
    b.add(P(f"M{x-430} {y+120} Q{x} {y-280} {x+430} {y+120}", GREEN, w=12) + P(deck, GREEN, w=10) + P(hangers, GREEN, w=4), "draw", f, 2.2, 1.4)
    b.add(arrow(x + 330, y - 60, x - 330, y - 60, GREEN, W + 2, 40), "draw", f + 1, 0.4, 1.0)
    b.add(bulb(x, y - 175, .45, ORANGE), "pop", f + 1, 1.0, 0.6)
    for j, t in enumerate(["new ideas reach the classroom", "in a semester, not a decade"]):
        b.write(x, y + 220 + j * 62, t, f + 1, 1.5 + j * 0.8, 50, GREEN)
    b.add(arrow(x - 330, y + 380, x + 330, y + 380, PINK, W + 2, -40), "draw", f + 2, 0.2, 1.0)
    b.write(x, y + 460, "graduates with the skills industry needs", f + 2, 0.9, 50, PINK)


def flywheel_station(b, x, y, f):
    b.look(f, x, y, 1700)
    b.write(x - 800, y - 380, "A flywheel", f, 0.0, 88, INK, "start")
    cy, r = y + 40, 280
    b.add(C(x, cy, 120, GREEN, fill=TINT[GREEN], w=4), "draw", f, 0.5, 0.8)
    b.add(mark(x, cy - 10, 200), "fade", f, 0.9, 0.8)
    nodes = [  # (angle position, drawing, colour, label, line, offset)
        ((x, cy - r), book, ORANGE, "Author's book", f + 1, 0.2),
        ((x + r + 130, cy), university, NAVY, "Pilot course", f + 1, 2.3),
        ((x, cy + r), people, TEAL, "Professors adopt", f + 1, 4.8),
        ((x - r - 130, cy), factory, PINK, "Into industry", f + 1, 7.2),
    ]
    for (nx, ny), draw, c, label, li, off in nodes:
        b.add(C(nx, ny, 115, c, fill="#fff", w=4) + draw(nx, ny - 8, .62, c), "pop", li, off, 0.6)
        lx, anchor = (nx + 135, "start") if nx >= x else (nx - 135, "end")
        ly = ny - 30 if ny < cy else (ny + 40 if ny > cy else ny + 18)
        b.write(lx, ly, label, li, off + 0.5, 50, c, anchor)
    pairs = [((x + 120, cy - r + 40), (x + r + 60, cy - 110), ORANGE, f + 1, 1.7), ((x + r + 60, cy + 110), (x + 120, cy + r - 40), NAVY, f + 1, 4.2),
             ((x - 120, cy + r - 40), (x - r - 60, cy + 110), TEAL, f + 1, 6.6), ((x - r - 60, cy - 110), (x - 120, cy - r + 40), PINK, f + 2, 0.4)]
    for (x1, y1), (x2, y2), c, li, off in pairs:
        b.add(arrow(x1, y1, x2, y2, c, W + 2, -70), "draw", li, off, 0.8)
    b.write(x - 250, cy - 250, "the next book", f + 2, 1.4, 44, PINK, "end")


def close_station(b, x, y, f):
    b.look(f, x, y + 60, 1700)
    b.add(f'<circle cx="{x}" cy="{y-170}" r="210" fill="{TINT[NAVY]}" stroke="none"/>', "fade", f, 0.0, 0.8)
    b.add(mark(x, y - 170, 390), "fade", f, 0.2, 1.0)
    b.add(wordmark(x, y + 120, 150), "write", f, 0.8, 1.2)
    for j, (t, c) in enumerate([("built around great books", ORANGE), ("piloted in real classrooms", NAVY), ("shared with professors everywhere", TEAL)]):
        b.write(x, y + 210 + j * 60, t, f, 2.0 + j * 1.4, 48, c)
    b.add(R(x - 700, y + 400, 660, 110, PINK, PINK, 55, 0), "pop", f + 1, 0.3, 0.6)
    b.write(x - 370, y + 473, "Explore · Join free", f + 1, 0.6, 50, "#ffffff")
    b.add(R(x + 40, y + 400, 660, 110, NAVY, "#fff", 55, 5), "pop", f + 1, 2.0, 0.6)
    b.write(x + 370, y + 473, "Book a conversation", f + 1, 2.3, 50, NAVY)


def aideation(b):
    b.theme = THEME
    first, li = [], 0
    for sc in TRACK["scenes"]:
        first.append(li); li += len(sc["lines"])
    b.cells = cells = grid(9)
    title_station(b, *cells[0], first[0])
    gap_station(b, *cells[1], first[1])
    f = first[2]
    cards_station(b, *cells[2], f, "What we do · 1", "We pilot courses at universities", NAVY, [
        (book, "Curated around a book", "One book's ideas, built into a course", f + 1, 0.3),
        (screen, "Tracks, readings, checks, labs", "Narrated and illustrated", f + 1, 3.2),
        (calendar, "Taught in a real semester", "Refined by what the class shows us", f + 2, 0.8),
        (flag, "Piloting now", "CSCI 391 · Agentic AI, University of Montana", f + 3, 0.4)])
    f = first[3]
    cards_station(b, *cells[3], f, "What we do · 2", "We give authors recognition", ORANGE, [
        (book, "A course around your book", "Even when no one has built one before", f + 1, 0.3),
        (star, "Credited everywhere", "On every track and every map", f + 1, 4.5),
        (people, "Readers become practitioners", "Your ideas, alive in a classroom", f + 2, 0.4)])
    f = first[4]
    cards_station(b, *cells[4], f, "What we do · 3", "We share courses with professors", TEAL, [
        (docs, "Adopt a ready course", "Guide, maps and question banks", f + 1, 0.3),
        (pencil, "Teach it your way", "Your dates, your quizzes, your style", f + 1, 4.0),
        (network, "More reach for the author", "Every adoption, new students", f + 2, 0.4)])
    f = first[5]
    cards_station(b, *cells[5], f, "Working with a university", "The engagement model", NAVY, [
        (person, "Usual adjunct fees", "Set by the university, as always", f + 1, 0.3),
        (coin, "One flat curation fee", "Produce the course, share it on the platform", f + 2, 0.3),
        (university, "The department keeps it", "Curriculum to teach it again, content for everyone", f + 3, 0.4)])
    b.write(cells[5][0] - 800, cells[5][1] - 200, "Every program is different, so it starts with a conversation", f + 4, 0.3, 44, NAVY, "start")
    bridge_station(b, *cells[6], first[6])
    flywheel_station(b, *cells[7], first[7])
    close_station(b, *cells[8], first[8])
    b.finale()


STORYBOARDS = {"aideation": aideation}


_register_pronunciations()
