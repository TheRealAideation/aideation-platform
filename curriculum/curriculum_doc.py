"""The course handover: shared text for the instructor's guide, and the curriculum as a Word document.

The guide (instructor-guide.html) shows these sections, and links to a .docx of the whole curriculum. The .docx is
built here with the standard library only (a .docx is a zip of XML files), and is embedded in the guide as a
data: URI, so like the rest of the guide it only exists inside the encrypted page.
"""
import io
import zipfile
from xml.sax.saxutils import escape

import course_data as D

FILENAME = "CSCI391_Agentic_AI_Curriculum.docx"
SYLLABUS = "CSCI391_Agentic_AI_Syllabus_Template.docx"  # committed at the repository root: it holds no answers

DESCRIPTION = [
    "This course introduces the emerging field of agentic artificial intelligence: AI systems that reason, plan, use tools, "
    "retrieve information, remember, and complete tasks on their own, and know when to stop. Students learn how modern agents are "
    "built from large language models, tool interfaces, memory and retrieval, planning and orchestration patterns, and the "
    "observability, evaluation and safety practices that keep them reliable.",
    "The course emphasizes practical engineering over mathematical theory. Through weekly implementation labs and two projects, "
    "students design, evaluate, and defend agent systems that interact with users, tools, documents, and external services.",
]

FORMAT = [
    ("Session 1 · Concepts & architecture", "Agent architecture, the week's framework, design patterns, evaluation, ethics, and "
     "industry case studies. Each module also has a narrated video track and a printable module map on the course site."),
    ("Session 2 · Guided implementation lab", "Hands-on coding: the week's lab, project workshops, debugging, and collaborative engineering."),
]

GRADE_SCALE = [("A", "93–100"), ("A-", "90–93"), ("B+", "87–90"), ("B", "83–87"), ("B-", "80–83"), ("C+", "77–80"),
               ("C", "73–77"), ("C-", "70–73"), ("D+", "67–70"), ("D", "63–67"), ("D-", "60–63"), ("F", "below 60")]

# the syllabus words the policies for students
SYLLABUS_POLICIES = [
    ("Attendance & quizzes", [
        "Attendance is strongly encouraged for both sessions each week. It is not strictly required; however, quizzes are given "
        "in class, unannounced, throughout the term.",
        "If you are absent on a quiz day, you receive a 0 for that quiz. Makeups are given only for documented extenuating circumstances."]),
    ("Late assignments", [
        "You may use one late pass during the term to submit one assignment late without penalty, by the due date of the next "
        "assignment. The late pass does not apply to projects. Tell the instructor when you use it."]),
    ("Time commitment", ["Expect to spend about 6–9 hours per week outside class on readings, labs, projects, and study."]),
    ("Use of AI tools", [
        "Unless an assignment explicitly says otherwise, assume that public AI tools are prohibited.",
        "When an assignment authorizes AI use, it names the permitted tools, the acceptable uses, and any restrictions. Approved tools "
        "may include models available through OpenRouter and the libraries in the course labs and code examples. A tool being "
        "available does not make it permitted for every assignment."]),
    ("Accessibility & inclusion", [
        "This course is committed to an inclusive, respectful, and accessible learning environment. If you need accommodations, "
        "contact the instructor early in the term and work with the institution's disability services office."]),
    ("Academic integrity & conduct", ["All work is subject to the institution's student conduct code."]),
]

# What a new instructor needs to know, in the order they need it.
INCLUDED = [
    ("This guide", "The whole course arranged for teaching: the schedule, grading and policies, and, for every module, "
                   "its module map, the narration script of its track, the reading outline, a quiz bank with its answer key, "
                   "the pilot's graded quiz, the week's assignment, and teaching notes."),
    ("The curriculum document", "Everything in this guide except the track scripts and the figures, as one Word file to edit, "
                                "print, or file with the department. Download it from the top of this page."),
    ("The student site", "csci391.html: the narrated, captioned video tracks, printable module maps, practice quizzes, "
                         "and the assignment briefs. It's free and open, so students need no account."),
    ("The syllabus", "A ready-to-fill student syllabus built from this curriculum, with the current schedule, outcomes, "
                     "grading and policies. Add your name, contact details, meeting times and dates where it's highlighted."),
    ("The course repository", "Lab and project briefs, starter code, and the Autumn 2026 pilot syllabus for reference. Fork it, "
                              "or ask for access to the source that builds this site."),
    ("The textbook", "Caldwell, The Agentic AI Bible. Every module names its chapters; the course paraphrases and synthesizes "
                     "it and never reproduces it."),
]

RHYTHM = [
    ("Session 1 · Concepts", "The module's ideas and architecture: open with the case, teach the framework, "
                             "use the discussion prompts. Students watch the track before or after class."),
    ("Session 2 · Lab", "A guided implementation: the week's lab, project workshop, or code example, started in class."),
    ("Every week", "The assigned reading. In quiz weeks, a short graded quiz at the start of class, unannounced."),
]

EACH_TERM = [
    "Map the week numbers to your calendar (modules are numbered by week, never dated).",
    "Set due dates for 5 labs, 6 quizzes, the midterm (Encore) and the capstone (Encore Ensemble).",
    "Write fresh graded quizzes: the pilot's are in this guide to show level and coverage. Retire them once given.",
    "Get students model access: the labs call models through OpenRouter, so set up keys or a class budget.",
    "Copy the briefs into your learning management system, or link to the student site.",
    "Fill in the syllabus template (.docx): your name, office hours, meeting times, dates, and institutional policies.",
]

POLICIES = [
    ("Attendance & unannounced quizzes", "Attendance is strongly encouraged but not strictly required. Quizzes are unannounced and "
     "given in class; an absence on a quiz day earns a zero, with makeups only for documented extenuating circumstances."),
    ("Late pass", "Each student may use one late pass to submit one assignment late without penalty, by the due date of the "
     "next assignment. The late pass does not apply to projects."),
    ("AI-use policy", "Assume public AI tools are prohibited unless an assignment explicitly allows them. Authorized assignments "
     "name the permitted tools: for example, models through OpenRouter, the course lab libraries, and an approved course TA agent."),
    ("Time commitment", "Plan for about 6–9 hours per week outside class for readings, labs, projects, and study."),
    ("Accessibility & conduct", "Point students to your institution's disability services office and student conduct code, "
     "and invite accommodation requests early in the term."),
]

PROJECTS = [
    ("Midterm · Encore", "Weeks 6–11 · 20%", "A ListenBrainz music agent that remembers",
     "Students build a tool-using agent with reliability safeguards and all four memory types (working, episodic, semantic, "
     "and procedural), then present it to the class.", "Assignments/Midterm/Midterm.html"),
    ("Capstone · Encore Ensemble", "Weeks 12–15 · 25%", "From a single agent to a production-minded system",
     "Students extend their work into a coordinated, observable, and safe agent system, defended with traces, evaluation "
     "evidence, a threat model, and a human-oversight plan.", "Assignments/Final_Project/Final.html"),
]

KIND = {"lab": "Lab", "project": "Project", "code": "Code example", "quiz": "Quiz"}


def work(m):
    """The work assigned in a module, as short labels."""
    return [a["title"] for a in m["activities"]]


def schedule():
    """(weeks, part, n, module, reading, assigned work) for every module."""
    return [(m["weeks"], D.PARTS[m["part"]][0], n, m["title"], m["chapters"], work(m)) for n, m in enumerate(D.MODULES, 1)]


# ───────────── a small WordprocessingML writer ─────────────
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
BLUE, MUTED, GREEN = "1D4F9C", "566173", "2E7D32"


def _run(text, b=False, i=False, color=None, size=None, hl=False):
    props = ("<w:b/>" if b else "") + ('<w:highlight w:val="yellow"/>' if hl else "") + ("<w:i/>" if i else "") + (f'<w:color w:val="{color}"/>' if color else "") + (f'<w:sz w:val="{size}"/>' if size else "")
    parts = str(text).split("\n")
    body = "<w:br/>".join(f'<w:t xml:space="preserve">{escape(p)}</w:t>' for p in parts)
    return f"<w:r>{f'<w:rPr>{props}</w:rPr>' if props else ''}{body}</w:r>"


class Doc:
    def __init__(self):
        self.body, self.nums = [], []

    def p(self, *runs, style=None, num=None, keep=False, space_after=None):
        ppr = (f'<w:pStyle w:val="{style}"/>' if style else "") + ("<w:keepNext/>" if keep else "")
        if num is not None:
            ppr += f'<w:numPr><w:ilvl w:val="{num[1]}"/><w:numId w:val="{num[0]}"/></w:numPr>'
        if space_after is not None:
            ppr += f'<w:spacing w:after="{space_after}"/>'
        rs = "".join(r if r.startswith("<w:r>") else _run(r) for r in runs)
        self.body.append(f"<w:p>{f'<w:pPr>{ppr}</w:pPr>' if ppr else ''}{rs}</w:p>")

    def h(self, level, text):
        self.p(_run(text), style=f"Heading{level}")

    def para(self, text, **kw):
        self.p(_run(text, **kw))

    def label(self, name, text):
        self.p(_run(name + ": ", b=True), _run(text))

    def blank(self, name, hint):
        """A field the instructor fills in, highlighted so none is missed."""
        self.p(_run(name + ": ", b=True), _run(f"[{hint}]", hl=True), space_after=40)

    def _list(self, items, kind, level=0):
        self.nums.append(kind)
        nid = len(self.nums)
        for it in items:
            if isinstance(it, tuple):  # (bold lead, rest) or (text, [children])
                if isinstance(it[1], list):
                    self.p(_run(it[0], b=True), num=(nid, level))
                    self._list(it[1], "bullet", level + 1)
                else:
                    self.p(_run(it[0] + ": ", b=True), _run(it[1]), num=(nid, level))
            elif isinstance(it, str):
                self.p(_run(it), num=(nid, level))
            else:  # a list of runs
                self.p(*it, num=(nid, level))

    def bullets(self, items):
        self._list(items, "bullet")

    def numbered(self, items):
        self._list(items, "decimal")

    def letters(self, items):
        self._list(items, "upperLetter")

    def table(self, head, rows, widths, keep=False):
        def cell(v, w, hdr=False, last=False):
            shade = '<w:shd w:val="clear" w:color="auto" w:fill="E3EDF9"/>' if hdr else ""
            lines = v if isinstance(v, list) else [v]
            kn = "<w:keepNext/>" if keep and not last else ""
            ps = "".join(f'<w:p><w:pPr>{kn}<w:spacing w:after="0"/></w:pPr>{_run(x, b=hdr, size=19)}</w:p>' for x in lines) or "<w:p/>"
            return f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{shade}</w:tcPr>{ps}</w:tc>'
        grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
        trs = [f'<w:tr><w:trPr><w:tblHeader/><w:cantSplit/></w:trPr>{"".join(cell(v, w, True) for v, w in zip(head, widths))}</w:tr>'] if head else []
        trs += [f'<w:tr><w:trPr><w:cantSplit/></w:trPr>{"".join(cell(v, w, last=k == len(rows) - 1) for v, w in zip(r, widths))}</w:tr>'
                for k, r in enumerate(rows)]
        self.body.append(f'<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/><w:tblW w:w="{sum(widths)}" w:type="dxa"/>'
                         f'<w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>{grid}</w:tblGrid>{"".join(trs)}</w:tbl>')
        self.p("", space_after=60)

    def page_break(self):
        self.body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')

    # the package parts
    def _numbering(self):
        fmt = {"bullet": ("bullet", "•"), "decimal": ("decimal", "%1."), "upperLetter": ("upperLetter", "%1.")}
        abstract, nums = [], []
        for k, kind in enumerate(self.nums, 1):
            f, txt = fmt[kind]
            lvls = "".join(
                f'<w:lvl w:ilvl="{lv}"><w:start w:val="1"/><w:numFmt w:val="{f if lv == 0 else "bullet"}"/>'
                f'<w:lvlText w:val="{txt if lv == 0 else "–"}"/><w:lvlJc w:val="left"/>'
                f'<w:pPr><w:ind w:left="{360 * (lv + 1) + 360}" w:hanging="360"/><w:spacing w:after="40"/></w:pPr></w:lvl>' for lv in range(3))
            abstract.append(f'<w:abstractNum w:abstractNumId="{k}"><w:multiLevelType w:val="hybridMultilevel"/>{lvls}</w:abstractNum>')
            nums.append(f'<w:num w:numId="{k}"><w:abstractNumId w:val="{k}"/></w:num>')
        return f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering {W}>{"".join(abstract)}{"".join(nums)}</w:numbering>'

    def save(self, title, footer):
        sect = ('<w:sectPr><w:footerReference w:type="default" r:id="rFooter"/><w:pgSz w:w="12240" w:h="15840"/>'
                '<w:pgMar w:top="1080" w:right="1080" w:bottom="1080" w:left="1080" w:header="540" w:footer="540" w:gutter="0"/></w:sectPr>')
        document = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {W}><w:body>{"".join(self.body)}{sect}</w:body></w:document>'
        foot = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr {W}><w:p><w:pPr><w:jc w:val="center"/></w:pPr>'
                f'{_run(footer + "  ·  page ", color=MUTED, size=16)}'
                f'<w:r><w:rPr><w:color w:val="{MUTED}"/><w:sz w:val="16"/></w:rPr><w:fldChar w:fldCharType="begin"/></w:r>'
                f'<w:r><w:rPr><w:color w:val="{MUTED}"/><w:sz w:val="16"/></w:rPr><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
                f'<w:r><w:rPr><w:color w:val="{MUTED}"/><w:sz w:val="16"/></w:rPr><w:fldChar w:fldCharType="separate"/></w:r>{_run("1", color=MUTED, size=16)}'
                f'<w:r><w:rPr><w:color w:val="{MUTED}"/><w:sz w:val="16"/></w:rPr><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>')
        heading = lambda n, sz, color, before: (  # noqa: E731
            f'<w:style w:type="paragraph" w:styleId="Heading{n}"><w:name w:val="heading {n}"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>'
            f'<w:pPr><w:keepNext/><w:spacing w:before="{before}" w:after="100"/><w:outlineLvl w:val="{n - 1}"/></w:pPr>'
            f'<w:rPr><w:b/><w:color w:val="{color}"/><w:sz w:val="{sz}"/></w:rPr></w:style>')
        styles = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {W}>'
                  '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:eastAsia="Calibri" w:cs="Calibri"/>'
                  '<w:sz w:val="21"/><w:lang w:val="en-US"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="100" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
                  '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
                  f'<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="60"/></w:pPr><w:rPr><w:b/><w:color w:val="{BLUE}"/><w:sz w:val="52"/></w:rPr></w:style>'
                  f'<w:style w:type="paragraph" w:styleId="Subtitle"><w:name w:val="Subtitle"/><w:basedOn w:val="Normal"/><w:qFormat/><w:rPr><w:color w:val="{MUTED}"/><w:sz w:val="26"/></w:rPr></w:style>'
                  + heading(1, 34, BLUE, 360) + heading(2, 26, BLUE, 240) + heading(3, 22, "1B2533", 180) +
                  '<w:style w:type="table" w:styleId="TableGrid"><w:name w:val="Table Grid"/><w:tblPr><w:tblBorders>'
                  + "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="C9D3E0"/>' for s in ("top", "left", "bottom", "right", "insideH", "insideV")) +
                  '</w:tblBorders><w:tblCellMar><w:top w:w="50" w:type="dxa"/><w:left w:w="90" w:type="dxa"/><w:bottom w:w="50" w:type="dxa"/><w:right w:w="90" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>'
                  '</w:styles>')
        ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
              '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
              '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
              '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
              '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>'
              '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
              '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>')
        rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>')
        doc_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="rStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
                    '<Relationship Id="rNumbering" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>'
                    '<Relationship Id="rFooter" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/></Relationships>')
        core = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
                'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
                f'<dc:title>{escape(title)}</dc:title><dc:creator>{escape(D.COURSE["author"])}</dc:creator></cp:coreProperties>')
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for name, data in [("[Content_Types].xml", ct), ("_rels/.rels", rels), ("word/_rels/document.xml.rels", doc_rels),
                               ("word/document.xml", document), ("word/styles.xml", styles), ("word/numbering.xml", self._numbering()),
                               ("word/footer1.xml", foot), ("docProps/core.xml", core)]:
                zi = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))  # fixed, so a rebuild with no changes is identical
                zi.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(zi, data.encode("utf8"))
        return buf.getvalue()


def chapter_titles(m):
    import re
    nums = [int(x) for x in re.findall(r"\d+", m["chapters"])]
    if len(nums) == 2:
        nums = list(range(nums[0], nums[1] + 1))
    return [(k, D.CHAPTERS[k - 1]) for k in nums]


def build(checks=None, graded=None):
    """The whole curriculum as .docx bytes. checks: the quiz banks (with keys); graded: the pilot's graded quizzes (questions only)."""
    checks, graded = checks or {}, graded or {}
    C, B = D.COURSE, D.COURSE["book"]
    d = Doc()
    d.p(_run(f'{C["code"]} · Curriculum handover', b=True, color=MUTED, size=22))
    d.p(_run(C["title"]), style="Title")
    d.p(_run(C["subtitle"]), style="Subtitle")
    d.table(None, [["Credits", str(C["credits"])], ["Length", C["length"]], ["Level", C["level"]], ["Prerequisite", C["prereq"]],
                       ["Textbook", f'{B["author"]}, {B["title"]}: {B["subtitle"]} ({B["edition"]})'],
                       ["Pilot", C["pilot"]], ["Curriculum author", C["author"]], ["Repository", C["repo"]]], [2200, 7880])
    d.para("Confidential: for instructors. This document contains quiz answer keys and the pilot's graded quizzes; "
           "don't post it where students can see it.", i=True, color="9A3412")

    d.h(1, "Taking over this course")
    d.para(f"Everything needed to teach {C['code']} without its author: the schedule, assessments, policies, and, for every module, "
           "its objectives, teaching notes, readings, assignments, and quizzes. The course is semester- and instructor-neutral: "
           "modules are numbered by week, never dated.")
    d.h(2, "What's included")
    d.bullets(INCLUDED)
    d.h(2, "The weekly rhythm")
    d.bullets(RHYTHM)
    d.h(2, "Before each term")
    d.numbered(EACH_TERM)

    d.h(1, "Learning outcomes")
    d.para("By the end of the course, students can:")
    d.numbered(D.OUTCOMES)
    d.label("Skills", ", ".join(D.SKILLS))

    d.h(1, "Schedule at a glance")
    d.table(["Weeks", "Module", "Reading", "Assigned work"],
            [[w, f"{n:02d} · {t} ({part})", r, a or ["—"]] for w, part, n, t, r, a in schedule()], [1250, 3900, 1100, 3830])

    d.h(1, "Assessment & grading")
    d.table(["Component", "Weight"], [[k, f"{w}%"] for k, w in D.GRADING], [7880, 2200])
    d.label("Grading scale (pilot)", "; ".join(f"{g} {r}" for g, r in GRADE_SCALE))
    d.label("Syllabus", f"{SYLLABUS} in the course repository is a ready-to-fill syllabus built from this curriculum: "
                        "add your name, contact details, meeting times, and dates.")
    for name, when, title, desc, brief in PROJECTS:
        d.h(3, f"{name} · {when}")
        d.p(_run(title + ". ", b=True), _run(desc))
        d.label("Brief", brief + " (in the course repository and on the student site)")

    d.h(1, "Course policies")
    d.para("Templates from the pilot: adapt them to your institution.", i=True, color=MUTED)
    d.bullets(POLICIES)
    d.h(2, "Development environment")
    d.para(", ".join(D.TECH))

    d.h(1, "Textbook map")
    d.para(f'{B["author"]}. {B["title"]}: {B["subtitle"]}. {B["edition"]}. The course paraphrases and synthesizes the book; '
           "students should read the assigned chapters for the author's complete treatment.")
    owner = {k: n for n, m in enumerate(D.MODULES, 1) for k, _ in chapter_titles(m)}
    d.table(["Ch.", "Chapter", "Taught in"],
            [[str(k), t, f"Module {owner[k]} · {D.MODULES[owner[k] - 1]['title']}" if k in owner else "—"] for k, t in enumerate(D.CHAPTERS, 1)],
            [700, 4900, 4480])

    current = None
    for n, m in enumerate(D.MODULES, 1):
        if m["part"] != current:
            current = m["part"]
            label, name, desc = D.PARTS[current]
            d.page_break()
            d.p(_run(label.upper(), b=True, color=MUTED, size=20))
            d.h(1, name)
            d.para(desc)
        d.h(2, f"Module {n} · {m['title']}")
        d.p(_run(f"{m['weeks']} · Reading {m['chapters']}", color=MUTED), _run("  ·  " + m["tagline"], i=True, color=MUTED))
        d.para(m["summary"])
        d.h(3, "Learning objectives")
        d.bullets(m["objectives"])
        fname, fitems = m["framework"]
        d.h(3, f"Key framework · {fname}")
        d.numbered(fitems)
        d.h(3, "Opening case")
        d.para(m["case"])
        d.h(3, "Reading")
        d.bullets([f"{B['author'].split()[-1]}, Chapter {k}: {t}" for k, t in chapter_titles(m)]
                  + [f"Supplemental: {t} ({u})" for t, u in D.SUPPLEMENTAL.get(m["id"], [])])
        d.p(_run("Big idea: ", b=True), _run(m["big_idea"], i=True))
        d.bullets([(h, list(leaves)) for h, leaves in m["branches"]])
        d.p(_run("Textbook foundation: ", b=True), _run(m["textbook"]))
        d.h(3, f"Enterprise lens · {C['author']}")
        d.bullets(m["lens"])
        d.h(3, "Discussion prompts")
        d.bullets(m["prompts"])
        if m["activities"]:
            d.h(3, "Assigned this week")
            d.bullets([(f'{KIND[a["kind"]]} · {a["title"]}', a["desc"] + (f' ({a["href"]})' if a.get("href") else "")) for a in m["activities"]])
        if m["id"] in checks:
            d.h(3, f"Quiz question bank · {len(checks[m['id']])} questions, with answers")
            for k, q in enumerate(checks[m["id"]], 1):
                d.p(_run(f"{k}. {q['q']}", b=True), keep=True)
                d.letters([[_run(t, b=(i == q["answer"]), color=GREEN if i == q["answer"] else None),
                            _run(("  ✓ answer. " if i == q["answer"] else "  ") + why, color=MUTED, size=19)]
                           for i, (t, why) in enumerate(q["options"])])
        gq = graded.get(m["id"])
        if gq:
            d.h(3, f"The pilot's graded quiz · {gq['title']}")
            d.para("Shown without answers, for level and coverage. Write a fresh one each semester.", i=True, color=MUTED)
            for k, q in enumerate(gq["questions"], 1):
                tag = "Extra credit · " if q.get("extra") else ("Fill in the blanks · " if q.get("blank") else "")
                d.p(_run(f"{k}. {tag}{q['q']}", b=True), keep=True)
                if q.get("img"):
                    d.para("(Figure: see this question in the online guide.)", i=True, color=MUTED)
                if q.get("items"):
                    d.bullets(q["items"])
                if q.get("options"):
                    d.letters(q["options"])

    d.page_break()
    d.h(1, "About this curriculum")
    d.para(f"{C['author']} designed this curriculum to pair the textbook's concepts with lessons from building and operating software "
           "in enterprise settings. Each module separates the two voices: the Textbook foundation (concepts and frameworks from "
           f"{B['author']}'s text) and the Enterprise lens (production rules of thumb and practitioner judgment).")
    d.para("Generated from the course source (curriculum/course_data.py): rebuild the site to regenerate it.", color=MUTED)
    return d.save(f'{C["code"]} {C["title"]}: curriculum', f'{C["code"]} · {C["title"]} · curriculum handover')


def syllabus():
    """A semester-neutral student syllabus, built from the same course data. Highlighted brackets are for the instructor."""
    C, B = D.COURSE, D.COURSE["book"]
    d = Doc()
    d.p(_run("[Institution]", b=True, hl=True))
    d.p(_run(f'{C["code"]} · {C["title"]}'), style="Title")
    d.p(_run("Syllabus · "), _run("[Term and year]", hl=True), style="Subtitle")
    d.para("Highlighted brackets are for the instructor to fill in; delete this line when done.", i=True, color="9A3412")

    d.h(1, "Course information")
    d.label("Course", f'{C["code"]}, {C["title"]}')
    d.label("Credits", str(C["credits"]))
    d.label("Prerequisite", C["prereq"])
    d.blank("CRN / section", "CRN and section number")
    d.h(1, "Instructor")
    for name, hint in [("Instructor", "Name"), ("Email", "Email address"), ("Office", "Building and room"),
                       ("Office hours", "Days and times, or by appointment")]:
        d.blank(name, hint)
    d.h(1, "Meeting times & place")
    for name, hint in [("Session 1 · Concepts", "Day and time"), ("Session 2 · Lab", "Day and time"), ("Location", "Building and room"),
                       ("Term dates", "First and last day of class"), ("Online classroom", "Learning management system or Teams")]:
        d.blank(name, hint)

    d.h(1, "Course description")
    for t in DESCRIPTION:
        d.para(t)
    d.h(1, "Required textbook")
    d.para(f'{B["author"]}. {B["title"]}: {B["subtitle"]}. {B["edition"]}.')
    d.para("The textbook is the course's foundation; each module assigns its chapters. Additional readings may be provided to cover "
           "new developments in the field.")
    d.label("Textbook link", B["url"])

    d.h(1, "Learning outcomes")
    d.para("By the end of the course, students will be able to:")
    d.numbered(D.OUTCOMES)

    d.h(1, "Course format")
    d.bullets(FORMAT)

    d.h(1, "Course schedule (tentative)")
    d.para("Modules are numbered by week. Graded quizzes are given in class, unannounced, in the weeks shown.", i=True, color=MUTED)
    rows = []
    for w, part, n, t, r, work_ in schedule():
        rows.append([w, f"{n:02d} · {t}", r, work_ or ["—"], [""]])
    d.table(["Weeks", "Module", "Reading", "Assigned work", "Dates"], rows, [1350, 3350, 1000, 3280, 1100])
    d.blank("Important dates", "Holidays, the last day to drop, and the final exam slot")

    d.h(1, "Assessment")
    d.table(["Component", "Weight"], [[k, f"{w}%"] for k, w in D.GRADING], [7880, 2200])
    for name, when, title, desc, _ in PROJECTS:
        d.p(_run(f"{name} ({when}). ", b=True), _run(f"{title}. {desc}"))
    d.p(_run("Grading scale"), style="Heading2", keep=True)
    half = (len(GRADE_SCALE) + 1) // 2
    left, right = GRADE_SCALE[:half], GRADE_SCALE[half:]
    d.table(["Grade", "Percent", "Grade", "Percent"],
            [[a[0], a[1], *(right[k] if k < len(right) else ("", ""))] for k, a in enumerate(left)], [2520, 2520, 2520, 2520], keep=True)

    d.h(1, "Policies & expectations")
    for name, paras in SYLLABUS_POLICIES:
        d.h(2, name)
        for t in paras:
            d.para(t)
    d.blank("Institutional policies", "Required statements: disability services, conduct code, Title IX, and others")

    d.h(1, "Course resources")
    import catalog as K
    d.bullets([("Course site", K.BRAND["site"] + next(c["page"] for c in K.COURSES if c["code"] == C["code"])
                + ": narrated video tracks, module maps, practice quizzes, and assignment briefs"),
               ("Course repository", f'{C["repo"]}: lab and project briefs, starter code, and examples'),
               ("Development environment", ", ".join(D.TECH)),
               ("Model access", "OpenRouter, for assignments that authorize AI use")])
    d.blank("Other resources", "Virtual TA, tutoring, or department lab hours")
    return d.save(f'{C["code"]} {C["title"]}: syllabus', f'{C["code"]} · {C["title"]} · syllabus')


if __name__ == "__main__":
    import os
    import sys
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(here, "private"))
    try:
        from checks import CHECKS
    except ImportError:
        CHECKS = {}
    try:
        from graded_quizzes import QUIZZES
    except ImportError:
        QUIZZES = {}
    out = sys.argv[1] if len(sys.argv) > 1 else FILENAME
    with open(out, "wb") as f:
        f.write(syllabus() if "--syllabus" in sys.argv else build(CHECKS, QUIZZES))
    print("Wrote", out)
