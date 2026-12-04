"""The Aideation course catalog: every course the site offers, and the roles a person can join one in.

One course today. A new course is one more entry here (and, later, its own repository that builds its own page).
"""

BRAND = {
    "name": "Aideation",
    "parent": "A Boyer, LLC company",
    "legal": "Boyer, LLC",
    "year": 2026,   # first published; the copyright notice
    "placeholder": "brand/course-placeholder.webp",  # one shared artwork for every course until each has its own
    "slogan": "Great books, turned into courses",   # the browser tab title on the home page
    "tagline": "Courses built around great books, piloted in real classrooms.",
    "logo": "brand/aideation-logo.webp",
    "mark_lg": "brand/aideation-mark-lg.webp",
    "mark": "brand/aideation-mark.png",
    "favicon": "brand/favicon.png",
    # link previews (Teams, Slack, LinkedIn, iMessage...) need absolute addresses
    "site": "https://therealaideation.github.io/aideation-platform/",
    "card": "brand/social-card.jpg",   # 1200 x 630
    "about": "Courses built around great books, piloted in real classrooms, and shared with professors everywhere.",
}

# Where sign-up and log-in go: the access service (worker/), which signs learners in with GitHub or Google, keeps
# their progress, and takes "Book a conversation" notes. Set by `python curriculum/access_service.py deploy`.
# Empty: the site says accounts open soon, and everything stays in the visitor's browser.
API_BASE = "https://aideation-access.aideation-access.workers.dev"

# The access service (worker/): admin sign-in and invite codes for locked content. Set by
# `python curriculum/access_service.py deploy`. Empty: admin.html says it isn't connected yet, and the instructor's
# guide opens only with the password (or codes made with curriculum/admin.py).
ACCESS_API = "https://aideation-access.aideation-access.workers.dev"

# "Book a conversation": where a partner's note goes. The form uses the first one that is set:
#   API_BASE (POST {API_BASE}/interest), then booking_url (a scheduling page: Cal.com, Calendly, Microsoft Bookings...),
#   then email (the visitor's mail app opens with the note drafted). With none set, the form says online booking opens soon.
# The language menu: English is the source; every other choice is machine-translated in the visitor's browser
# (Google Translate, loaded only after someone picks a language). Native names, so people can find their own.
LANGUAGES = [("en", "English"), ("es", "Español"), ("fr", "Français"), ("de", "Deutsch"), ("pt", "Português"),
             ("it", "Italiano"), ("zh-CN", "中文 (简体)"), ("ja", "日本語"), ("ko", "한국어"), ("vi", "Tiếng Việt"),
             ("hi", "हिन्दी"), ("ar", "العربية"), ("ru", "Русский"), ("tl", "Tagalog")]

CONTACT = {"booking_url": "", "email": ""}

# Who Aideation works with, colour-coded the same way everywhere (the company track uses these colours too).
AUDIENCES = [
    {"id": "university", "name": "Universities", "color": "#1d4f9c", "tint": "#e6eefa",
     "pitch": "Pilot a course built around a book, taught by your instructor and kept by your department.",
     "more": ['A course built around a book, ready for a real semester', 'Your instructor teaches it, at the usual adjunct fees', 'One flat curation fee covers producing and hosting it', 'Your department keeps the curriculum and the content'],
     "ask": "Piloting a course at my university"},
    {"id": "author", "name": "Authors", "color": "#c25e00", "tint": "#fff0e0",
     "pitch": "See a full course built around your book, with your name on every lesson and map.",
     "more": ['A full course around your book: lessons, readings, quizzes and projects', 'Your name and your book on every lesson and map', 'New readers every semester, as professors adopt it', 'Built with your blessing, and your say in how your ideas are taught'],
     "ask": "A course built around my book"},
    {"id": "professor", "name": "Professors", "color": "#0e8586", "tint": "#e0f6f6",
     "pitch": "Adopt a ready course with the guide, maps and question banks, and teach it your way.",
     "more": ["The instructor's guide: lesson scripts, outlines and question banks", 'Semester-neutral: your dates, your quizzes, your style', 'Every lesson and reading free for your students', 'Adoption after a quick approval'],
     "ask": "Adopting a course"},
    {"id": "industry", "name": "Industry", "color": "#c51f57", "tint": "#fde6ee",
     "pitch": "Help shape what graduates learn, and meet them while they're learning it.",
     "more": ['See what graduates learn, module by module', 'Suggest the problems worth teaching next', 'Guest projects and talks inside a course', "Meet students while they're learning it"],
     "ask": "An industry partnership"},
]

# Narrator personas: a portrait for each voice in the narrator menu. A locked persona shows with its price
# and "coming soon" until its voice is rendered and payments run through the accounts API.
PERSONAS = {
    "david": {"name": "David", "avatar": "brand/personas/david.webp"},
    "zira": {"name": "Zira", "avatar": "brand/personas/zira.webp"},
    "founder": {"name": "Founder", "avatar": "brand/personas/founder.webp", "locked": True, "price": "$1.99"},
}

# Who you are decides what you can see. Instructors are approved by hand and must use a second factor.
ROLES = [
    {"id": "student", "name": "Student", "who": "I'm taking the course for credit",
     "gets": ["Every lesson, reading, and quiz", "Progress saved across devices", "Assignment and project briefs"]},
    {"id": "explorer", "name": "Explorer", "who": "I'm learning on my own",
     "gets": ["Every lesson, reading, and quiz", "Progress saved across devices", "No deadlines, no grades"]},
    {"id": "instructor", "name": "Instructor", "who": "I want to teach or adopt the course",
     "gets": ["Everything students see", "The instructor's guide: lesson scripts, outlines, question banks", "Course materials access, after approval"],
     "note": "Approved by hand · passkey or authenticator app required"},
]

COURSES = [
    {
        "id": "csci391", "code": "CSCI 391", "page": "csci391.html",
        "title": "Agentic Artificial Intelligence",
        "blurb": "Design, build, and operate AI agents that reason, plan, use tools, remember, and know when to stop.",
        "kind": "Course", "level": "Intermediate", "length": "15 weeks", "subject": "Computer science · Artificial intelligence",
        "partner": "Piloted at the University of Montana",
        "pilot_at": "University of Montana",
        "pilot_info": {"dept": "Department of Computer Science", "place": "Missoula, Montana",
                       "url": "https://www.umt.edu/computer-science/people/default.php",
                       "logo": "brand/universities/umt.svg",
                       "about": "The University of Montana's Department of Computer Science piloted CSCI 391 in Autumn 2026, "
                                "the first course on the platform, taught as a special topic for upper-division students."},
        "book": "The Agentic AI Bible", "author": "Thomas R. Caldwell",
        "book_info": {"year": "2026", "url": "https://www.amazon.com/clp/B0FJ9QGK8S",
                      "cover": "brand/books/agentic-ai-bible.jpg",   # used once the file is in the repository
                      "about": "A practical guide to AI agents: what makes a system an agent, the anatomy of one "
                               "(model, tools, memory, loop, and when to stop), and when not to build one at all."},
        # each course has its own look: its card, preview and course page use these, never the platform's
        "theme": {"accent": "#1d4f9c", "accent2": "#ff8a1f", "ink": "#143a75"},
        "cover": BRAND["placeholder"],
        "overview": "overview",          # the course-level overview track
        "map": "curriculum/img/overview-board.pdf",
        "skills": ["AI agents", "Tool use", "Agent memory", "Planning", "MCP", "Multi-agent systems", "Human oversight", "Evaluation", "Guardrails"],
        "badges": ["Free", "New"],
    },
]
