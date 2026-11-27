"""The course as a playlist: an Apple Music–style header and track list, plus a docked player that keeps playing
while you read. Likes and favorites are kept in this browser until Aideation accounts sync them."""
import html
import os
import re

E = lambda s: html.escape(str(s), quote=True)  # noqa: E731

ICONS = {
    "play": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l11-6.5z" fill="currentColor"/></svg>',
    "pause": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h3.5v14H7zM13.5 5H17v14h-3.5z" fill="currentColor"/></svg>',
    "prev": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 5h2v14H6zM20 5v14L9 12z" fill="currentColor"/></svg>',
    "next": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M16 5h2v14h-2zM4 5v14l11-7z" fill="currentColor"/></svg>',
    "shuffle": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7h3.5c2 0 3.2 1 4.3 2.6l2.4 3.8C14.3 15 15.5 16 17.5 16H20m0 0-2.5-2.5M20 16l-2.5 2.5M3 16h3.5c1.3 0 2.2-.4 3-1.2M20 7h-2.5c-1.3 0-2.2.4-3 1.2M20 7l-2.5-2.5M20 7l-2.5 2.5" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "heart": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5s-7.5-4.4-7.5-10.1A4.3 4.3 0 0 1 12 7.6a4.3 4.3 0 0 1 7.5 2.8c0 5.7-7.5 10.1-7.5 10.1Z" fill="var(--fill,none)" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/></svg>',
    "star": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 3.8 2.5 5.1 5.6.8-4 4 .9 5.6-5-2.6-5 2.6.9-5.6-4-4 5.6-.8Z" fill="var(--fill,none)" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>',
    "more": '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="5.5" cy="12" r="1.8" fill="currentColor"/><circle cx="12" cy="12" r="1.8" fill="currentColor"/><circle cx="18.5" cy="12" r="1.8" fill="currentColor"/></svg>',
    "download": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v11m0 0-4.5-4.5M12 15l4.5-4.5M5 19.5h14" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "expand": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 4h6v6M10 20H4v-6M20 4l-7 7M4 20l7-7" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "full": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "close": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
    "cc": '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5.5" width="18" height="13" rx="2.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M10.5 10.2a2.2 2.2 0 1 0 0 3.6M17 10.2a2.2 2.2 0 1 0 0 3.6" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>',
}


def seconds(vtt_path):
    """Running time in seconds from the last caption cue."""
    try:
        h, m, s = re.findall(r"--> (\d+):(\d+):(\d+(?:\.\d+)?)", open(vtt_path, encoding="utf8").read())[-1]
    except (OSError, IndexError):
        return 0
    return int(h) * 3600 + int(m) * 60 + float(s) + 3.5   # the board holds for a beat after the last line


def clock(sec):
    sec = int(round(sec))
    return f"{sec // 60}:{sec % 60:02d}"


def total(sec):
    m = int(round(sec / 60))
    if m < 60:
        return f"{m} min"
    return f"{m // 60} hr" + (f" {m % 60} min" if m % 60 else "")


def html_block(tracks, sets, course, here, voices, media_stem, cover_art, module_of, part_name):
    """tracks: [(group, lec, art, href)] in course order. Returns the playlist section and the docked player."""
    from shell import voice_picker
    rows, n, secs = [], 0, 0.0
    for g, gname in sets:
        group = [(lec, art) for grp, lec, art, _ in tracks if grp == g]
        if not group:
            continue
        rows.append(f'<li class="pl-disc" role="presentation">{E(gname)}</li>')
        for lec, art in group:
            vid = lec["id"]
            n += 1
            sec = seconds(os.path.join(here, "video", vid + ".vtt"))
            secs += sec
            stems = {v["id"]: f"curriculum/video/{media_stem(vid, v)}" for v in voices
                     if os.path.exists(os.path.join(here, "video", media_stem(vid, v) + ".mp4"))}
            mod = module_of(lec)
            sub = f'{lec["track"]} · {lec.get("module", "")}'.rstrip(" ·")
            board = f"curriculum/img/{vid}-board.pdf"
            has_map = os.path.exists(os.path.join(here, "img", f"{vid}-board.pdf"))
            menu = []
            if has_map:
                menu.append(f'<a role="menuitem" href="{board}" download="CSCI391-{vid}-map.pdf">{ICONS["download"]}Download map</a>')
            if mod:
                menu.append(f'<a role="menuitem" href="#{mod}">Go to the module</a>')
            if lec.get("for"):
                menu.append(f'<a role="menuitem" href="{E(lec["for"])}">Open the {"lab" if lec.get("kind") == "lab" else "project"} brief</a>')
            menu.append(f'<button type="button" role="menuitem" data-copy="#{vid}-video">Copy link</button>')
            data = " ".join(f'data-{k}="{E(v)}"' for k, v in
                            {"vid": vid, "title": lec["name"], "sub": sub, "art": art, "poster": f"curriculum/video/{vid}.jpg",
                             "map": board if has_map else "", "stems": "|".join(f"{k}={v}" for k, v in stems.items())}.items())
            rows.append(
                f'<li class="pl-row" {data}>'
                f'<button type="button" class="pl-num" aria-label="Play {E(lec["name"])}"><span class="n">{n:02d}</span>{ICONS["play"]}<i class="eqz" aria-hidden="true"><b></b><b></b><b></b></i></button>'
                f'<span class="pl-art"><img src="{art}" alt="" loading="lazy"></span>'
                f'<span class="pl-t"><b>{E(lec["name"])}</b><small>{E(sub)}</small></span>'
                f'<span class="pl-album">{E(part_name(g))}</span>'
                f'<button type="button" class="pl-ic like" aria-pressed="false" aria-label="Like {E(lec["name"])}" title="Like">{ICONS["heart"]}</button>'
                f'<button type="button" class="pl-ic fav" aria-pressed="false" aria-label="Favorite {E(lec["name"])}" title="Favorite">{ICONS["star"]}</button>'
                f'<span class="pl-dur">{clock(sec)}</span>'
                f'<span class="pl-more"><button type="button" class="pl-ic" aria-haspopup="menu" aria-label="More for {E(lec["name"])}">{ICONS["more"]}</button>'
                f'<span class="pl-menu" role="menu" hidden>{"".join(menu)}</span></span>'
                f'</li>')
    mosaic = (f'<img src="{cover_art[0]}" alt=""><span class="pl-label"><b>{E(course["code"])}</b>Agentic AI</span>')
    course_map = "curriculum/img/overview-board.pdf"
    head = f'''<section class="pl" id="playlist" aria-label="Course playlist">
  <div class="pl-head">
    <div class="pl-cover" aria-hidden="true">{mosaic}</div>
    <div class="pl-meta">
      <small>Playlist · Course</small>
      <h1>{E(course["title"])}</h1>
      <a class="pl-by" href="index.html">{E(course["code"])} · Aideation</a>
      <p class="pl-stats">{n} tracks · {total(secs)} · captions · two voices</p>
      <p class="pl-desc">{E(course["subtitle"])}</p>
      <div class="pl-actions">
        <button type="button" class="pl-btn solid" data-pl="play">{ICONS["play"]}Play</button>
        <button type="button" class="pl-btn" data-pl="shuffle" aria-pressed="false">{ICONS["shuffle"]}Shuffle</button>
        <button type="button" class="pl-round like-course" aria-pressed="false" aria-label="Like this course" title="Like this course">{ICONS["heart"]}</button>
        <a class="pl-round" href="{course_map}" download="CSCI391-course-map.pdf" aria-label="Download the course map" title="Download the course map">{ICONS["download"]}</a>
      </div>
    </div>
  </div>
  <div class="pl-tabs" role="tablist" aria-label="Show">
    <button type="button" role="tab" aria-selected="true" data-show="all">All tracks</button>
    <button type="button" role="tab" aria-selected="false" data-show="fav">Favorites <span id="pl-favn">0</span></button>
    <button type="button" role="tab" aria-selected="false" data-show="like">Liked <span id="pl-liken">0</span></button>
  </div>
  <ol class="pl-list" aria-label="Tracks">{"".join(rows)}</ol>
  <p class="pl-empty" hidden>Nothing here yet. Tap the star or heart on any track.</p>
</section>'''
    vbtns = "".join(f'<button type="button" data-voice="{v["id"]}" aria-pressed="{"true" if not i else "false"}">{E(v["name"])}</button>' for i, v in enumerate(voices))
    dock = f'''<div class="dock" id="dock" hidden aria-label="Now playing">
  <div class="dk-video"><video playsinline preload="metadata"><source type="video/mp4"><track kind="captions" srclang="en" label="English" default></video></div>
  <div class="dk-info"><b id="dk-title"></b><small id="dk-sub"></small></div>
  <div class="dk-ctrl">
    <button type="button" class="dk-ic" data-dk="prev" aria-label="Previous track">{ICONS["prev"]}</button>
    <button type="button" class="dk-ic big" data-dk="toggle" aria-label="Pause">{ICONS["pause"]}</button>
    <button type="button" class="dk-ic" data-dk="next" aria-label="Next track">{ICONS["next"]}</button>
  </div>
  <div class="dk-scrub"><span id="dk-t">0:00</span><input type="range" id="dk-seek" min="0" max="1000" value="0" aria-label="Seek"><span id="dk-d">0:00</span></div>
  <div class="dk-side">
    <span class="dk-voices">{voice_picker(vbtns, up=True)}</span>
    <button type="button" class="dk-ic cc" data-dk="cc" aria-pressed="true" aria-label="Captions">{ICONS["cc"]}</button>
    <button type="button" class="dk-ic like" data-dk="like" aria-pressed="false" aria-label="Like this track">{ICONS["heart"]}</button>
    <button type="button" class="dk-ic" data-dk="expand" aria-pressed="false" aria-label="Expand player">{ICONS["expand"]}</button>
    <button type="button" class="dk-ic" data-dk="full" aria-pressed="false" aria-label="Full screen" title="Full screen">{ICONS["full"]}</button>
    <button type="button" class="dk-ic" data-dk="close" aria-label="Close player">{ICONS["close"]}</button>
  </div>
</div>'''
    return head, dock


CSS = r"""
/* ── playlist ── */
.pl{padding:8px 0 6px}
.pl-head{display:flex;gap:30px;align-items:flex-end}
.pl-cover{flex:none;position:relative;width:250px;aspect-ratio:1;border-radius:14px;overflow:hidden;box-shadow:0 18px 40px rgba(13,27,51,.25);background:#0d1b33}
.pl-cover img{width:100%;height:100%;object-fit:cover;object-position:50% 40%}
.pl-cover::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(13,27,51,0) 45%,rgba(13,27,51,.85))}
.pl-label{position:absolute;left:16px;right:16px;bottom:14px;z-index:1;color:#fff;font-size:14px;font-weight:600;line-height:1.2}
.pl-label b{display:block;font-family:Poppins,Inter,sans-serif;font-size:26px;background:linear-gradient(90deg,#ffd21f,#ff8a1f,#e0306a);-webkit-background-clip:text;background-clip:text;color:transparent}
.pl-meta small{font-size:12.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
.pl-meta h1{font-size:clamp(30px,4vw,48px);font-weight:700;letter-spacing:-.02em;margin:4px 0 2px;line-height:1.08}
.pl-by{display:inline-block;font-size:19px;font-weight:600;color:#f2522e;text-decoration:none}
.pl-by:hover{text-decoration:underline}
.pl-stats{margin:4px 0 0;color:var(--muted);font-size:14px}
.pl-desc{margin:8px 0 0;color:#3b4658;max-width:640px}
.pl-actions{display:flex;gap:10px;align-items:center;margin-top:18px;flex-wrap:wrap}
.pl-btn{display:inline-flex;align-items:center;gap:8px;border:0;border-radius:10px;padding:10px 22px;font:inherit;font-weight:700;font-size:15px;cursor:pointer;background:#eef4fb;color:var(--brand)}
.pl-btn svg{width:18px;height:18px}
.pl-btn.solid{background:linear-gradient(135deg,#ff8a1f,#f2522e);color:#fff}
.pl-btn.solid:hover{filter:brightness(1.06)}
.pl-btn[aria-pressed=true]{background:var(--brand);color:#fff}
.pl-round{display:grid;place-items:center;width:42px;height:42px;border-radius:50%;border:0;background:#eef4fb;color:var(--brand);cursor:pointer}
.pl-round svg{width:21px;height:21px}
.pl-round:hover,.pl-btn:not(.solid):hover{background:#dde9f8}
.pl-round[aria-pressed=true]{color:#f2522e;--fill:#f2522e}
.pl-tabs{display:flex;gap:6px;margin:24px 0 6px;border-bottom:1px solid var(--line)}
.pl-tabs button{border:0;background:none;font:inherit;font-weight:700;font-size:14px;color:var(--muted);padding:10px 12px;cursor:pointer;border-bottom:2.5px solid transparent;margin-bottom:-1px}
.pl-tabs button[aria-selected=true]{color:var(--ink);border-bottom-color:#f2522e}
.pl-tabs span{display:inline-block;min-width:20px;border-radius:999px;background:#eef4fb;color:var(--brand);font-size:12px;padding:0 6px;margin-left:3px}
.pl-list{list-style:none;margin:0;padding:0;max-height:520px;overflow:auto;scrollbar-width:thin}
.pl-disc{font-size:12px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#b8560b;padding:16px 10px 6px}
.pl-row{display:grid;grid-template-columns:36px 54px minmax(0,1fr) minmax(0,.55fr) 34px 34px 46px 34px;gap:10px;align-items:center;padding:6px 10px;border-radius:10px}
.pl-row:nth-child(even of .pl-row){background:#f8fafd}
.pl-row:hover{background:#eef4fb}
.pl-row.on{background:#fff1e6}
.pl-num{border:0;background:none;width:32px;height:32px;display:grid;place-items:center;cursor:pointer;color:var(--muted);font:inherit;font-size:14px;font-variant-numeric:tabular-nums;padding:0}
.pl-num svg{width:18px;height:18px;display:none;color:var(--ink)}
.pl-row:hover .pl-num .n,.pl-row:focus-within .pl-num .n{display:none}
.pl-row:hover .pl-num svg,.pl-row:focus-within .pl-num svg{display:block}
.pl-num .eqz{display:none;gap:2px;align-items:flex-end;height:14px}
.pl-num .eqz b{width:3px;background:#f2522e;border-radius:1px;animation:eqz 1s ease-in-out infinite}
.pl-num .eqz b:nth-child(2){animation-delay:-.35s}.pl-num .eqz b:nth-child(3){animation-delay:-.7s}
@keyframes eqz{0%,100%{height:4px}50%{height:14px}}
.pl-row.on .pl-num .n,.pl-row.on .pl-num svg{display:none!important}
.pl-row.on .pl-num .eqz{display:flex}
.pl-row.on.paused .pl-num .eqz b{animation-play-state:paused}
.pl-art{width:54px;aspect-ratio:16/10;border-radius:6px;overflow:hidden;background:#0d1b33}
.pl-art img{width:100%;height:100%;object-fit:cover}
.pl-t{min-width:0}
.pl-t b{display:block;font-size:15px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pl-row.on .pl-t b{color:#d6401f}
.pl-t small{display:block;color:var(--muted);font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pl-album{color:var(--muted);font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pl-dur{color:var(--muted);font-size:13.5px;font-variant-numeric:tabular-nums;text-align:right}
.pl-ic{border:0;background:none;width:32px;height:32px;display:grid;place-items:center;border-radius:50%;cursor:pointer;color:#9aa6b6;padding:0}
.pl-ic svg{width:19px;height:19px}
.pl-ic:hover{background:#dde9f8;color:var(--brand)}
.pl-row .like,.pl-row .fav{opacity:0}
.pl-row:hover .like,.pl-row:hover .fav,.pl-row:focus-within .like,.pl-row:focus-within .fav,.pl-ic[aria-pressed=true]{opacity:1}
.like[aria-pressed=true]{color:#f2522e;--fill:#f2522e}
.fav[aria-pressed=true]{color:#e8a400;--fill:#ffd21f}
.pl-more{position:relative}
.pl-menu{position:absolute;right:0;top:36px;z-index:20;min-width:210px;background:#fff;border:1px solid var(--line);border-radius:12px;box-shadow:0 16px 40px rgba(13,27,51,.2);padding:6px;display:grid}
.pl-menu a,.pl-menu button{display:flex;align-items:center;gap:8px;padding:9px 10px;border-radius:8px;text-decoration:none;color:var(--ink);font:inherit;font-size:14px;background:none;border:0;text-align:left;cursor:pointer}
.pl-menu a:hover,.pl-menu button:hover{background:#eef4fb}
.pl-menu svg{width:17px;height:17px}
.pl-empty{color:var(--muted);padding:18px 10px}
.pl-row[hidden],.pl-disc[hidden]{display:none}

/* ── docked player ── */
.dock{position:fixed;left:50%;bottom:14px;transform:translateX(-50%);z-index:60;width:min(1100px,calc(100vw - 24px));display:grid;grid-template-columns:auto minmax(0,1fr) auto minmax(180px,1.2fr) auto;gap:16px;align-items:center;
  background:rgba(255,255,255,.92);backdrop-filter:saturate(1.6) blur(18px);-webkit-backdrop-filter:saturate(1.6) blur(18px);border:1px solid rgba(13,27,51,.1);border-radius:18px;padding:10px 14px;box-shadow:0 18px 50px rgba(13,27,51,.28)}
.dock[hidden]{display:none}
.dk-video{width:128px;aspect-ratio:16/9;border-radius:9px;overflow:hidden;background:#0d1b33}
.dk-video video{width:100%;height:100%;display:block;object-fit:cover}
.dk-info{min-width:0}
.dk-info b{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.dk-info small{display:block;color:var(--muted);font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.dk-ctrl{display:flex;gap:4px;align-items:center}
.dk-ic{border:0;background:none;width:36px;height:36px;border-radius:50%;display:grid;place-items:center;cursor:pointer;color:var(--ink);padding:0}
.dk-ic svg{width:20px;height:20px}
.dk-ic.big{width:46px;height:46px;background:var(--ink);color:#fff}
.dk-ic.big svg{width:22px;height:22px}
.dk-ic:hover:not(.big){background:#eef4fb}
.dk-ic.cc[aria-pressed=false]{color:#9aa6b6}
.dk-scrub{display:flex;align-items:center;gap:8px;font-size:12px;color:var(--muted);font-variant-numeric:tabular-nums}
.dk-scrub input{flex:1;accent-color:#f2522e}
.dk-side{display:flex;align-items:center;gap:2px}
.dk-voices{margin-right:6px}
.dk-voices{display:inline-flex;color:var(--ink)}
.dk-voices .vp-btn{border-color:transparent;width:36px;height:36px}
/* expanded: the Now Playing view */
.dock.big{top:84px;bottom:14px;grid-template-columns:minmax(0,1fr);grid-template-rows:minmax(0,1fr) auto auto auto auto;justify-items:center;align-content:center;gap:14px;padding:22px}
.dock.big .dk-video{width:100%;height:100%;min-height:0;aspect-ratio:auto;border-radius:14px;background:#000}
.dock.big .dk-video video{object-fit:contain}
.dock.big .dk-info{text-align:center}
.dock.big .dk-info b{font-size:22px}
.dock.big .dk-scrub{width:min(640px,100%)}
/* full screen: the Now Playing view fills the screen, video above the title and controls */
.dock.full{position:fixed;inset:0;width:100vw;max-width:none;transform:none;border-radius:0;box-shadow:none;padding:16px 16px calc(16px + env(safe-area-inset-bottom))}
.dock.full .dk-video{border-radius:8px}
body.docked{padding-bottom:110px}
@media (max-width:900px){
  .pl-head{flex-direction:column;align-items:flex-start;gap:18px}
  .pl-cover{width:200px}
  .pl-row{grid-template-columns:30px 48px minmax(0,1fr) 30px 30px 40px 30px}
  .pl-album{display:none}
  .pl-row .like,.pl-row .fav{opacity:1}
  .dock{grid-template-columns:auto minmax(0,1fr) auto;gap:10px}
  .dk-video{width:88px}
  .dk-scrub{grid-column:1/-1;order:5}
  .dk-side{grid-column:1/-1;order:6;justify-content:center}
  .dock.big{top:0;bottom:0;left:0;width:100vw;transform:none;border-radius:0;gap:10px;padding:14px 12px calc(14px + env(safe-area-inset-bottom))}
  .dock.big .dk-info b{font-size:18px}
}
@media (max-width:560px){
  .pl-row{grid-template-columns:28px minmax(0,1fr) 28px 28px 36px 28px;gap:6px;padding:6px 4px}
  .pl-art{display:none}
  .pl-cover{width:160px}
}
/* a phone on its side, player expanded: the video fills the screen and the controls float over it (like a music video) */
@media (orientation:landscape) and (max-height:520px){
  .dock.big{inset:0;top:0;bottom:0;left:0;width:100vw;height:100vh;height:100dvh;transform:none;border-radius:0;box-shadow:none;padding:0;gap:0;background:#000;
    grid-template-columns:minmax(0,1fr);grid-template-rows:minmax(0,1fr) auto auto auto auto;color:#fff}
  .dock.big .dk-video{grid-row:1/-1;grid-column:1;width:100%;height:100%;border-radius:0;order:0}
  .dock.big>:not(.dk-video){grid-column:1;z-index:2;transition:opacity .3s;order:0;
    padding:0 max(16px,env(safe-area-inset-right)) 0 max(16px,env(safe-area-inset-left))}
  .dock.big::after{content:"";grid-row:2/-1;grid-column:1;justify-self:stretch;align-self:stretch;z-index:1;background:linear-gradient(rgba(0,0,0,0),rgba(0,0,0,.62) 30%,rgba(0,0,0,.88));pointer-events:none;transition:opacity .3s}
  .dock.big .dk-info{grid-row:2;align-self:end;text-align:left;justify-self:stretch;padding-top:28px}
  .dock.big .dk-info b{font-size:17px;color:#fff;text-shadow:0 1px 3px rgba(0,0,0,.6)}
  .dock.big .dk-info small{color:#d5deea}
  .dock.big .dk-scrub{grid-row:3;width:100%;color:#d5deea}
  .dock.big .dk-ctrl{grid-row:4;justify-self:center}
  .dock.big .dk-side{grid-row:5;justify-self:center;padding-bottom:max(8px,env(safe-area-inset-bottom))}
  .dock.big .dk-ic,.dock.big .dk-voices{color:#fff}
  .dock.big .dk-ic.big{background:#fff;color:#0d1b33}
  .dock.big .dk-ic:hover:not(.big){background:rgba(255,255,255,.16)}
  .dock.big.idle>:not(.dk-video),.dock.big.idle::after{opacity:0;pointer-events:none}
  .dock.big.idle{cursor:none}
}
@media (prefers-reduced-motion:reduce){.pl-num .eqz b{animation:none}}
"""

JS = r"""
(function () {
  var rows = Array.prototype.slice.call(document.querySelectorAll('.pl-row'));
  var dock = document.getElementById('dock');
  if (!rows.length || !dock) return;
  var video = dock.querySelector('video'), source = video.querySelector('source'), track = video.querySelector('track');
  var LKEY = 'aideation-liked', FKEY = 'aideation-favorites', VKEY = 'csci391-voice', CKEY = 'aideation-liked-courses';
  function load(k) { try { return JSON.parse(localStorage.getItem(k) || '{}') || {}; } catch (e) { return {}; } }
  function save(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  var liked = load(LKEY), favs = load(FKEY), courses = load(CKEY);
  var voice = (function () { try { return localStorage.getItem(VKEY) || 'david'; } catch (e) { return 'david'; } })();
  var cur = -1, shuffle = false, order = rows.map(function (_, i) { return i; });

  function stems(r) { var o = {}; (r.dataset.stems || '').split('|').forEach(function (p) { var kv = p.split('='); if (kv[1]) o[kv[0]] = kv[1]; }); return o; }
  function fmt(t) { t = Math.max(0, Math.floor(t || 0)); return Math.floor(t / 60) + ':' + ('0' + t % 60).slice(-2); }

  // likes and favorites
  function paintMarks() {
    rows.forEach(function (r) {
      r.querySelector('.like').setAttribute('aria-pressed', String(!!liked[r.dataset.vid]));
      r.querySelector('.fav').setAttribute('aria-pressed', String(!!favs[r.dataset.vid]));
    });
    document.getElementById('pl-liken').textContent = Object.keys(liked).length;
    document.getElementById('pl-favn').textContent = Object.keys(favs).length;
    if (cur >= 0) dock.querySelector('[data-dk=like]').setAttribute('aria-pressed', String(!!liked[rows[cur].dataset.vid]));
    var lc = document.querySelector('.like-course');
    if (lc) lc.setAttribute('aria-pressed', String(!!courses.csci391));
    filter(show);
  }
  function toggle(store, key, vid) { if (store[vid]) delete store[vid]; else store[vid] = Date.now(); save(key, store); paintMarks(); }

  // tabs: all / favorites / liked
  var show = 'all';
  function filter(what) {
    show = what;
    var n = 0;
    rows.forEach(function (r) {
      var ok = what === 'all' || (what === 'fav' ? favs : liked)[r.dataset.vid];
      r.hidden = !ok; if (ok) n++;
    });
    Array.prototype.forEach.call(document.querySelectorAll('.pl-disc'), function (d) {
      var any = false;
      for (var s = d.nextElementSibling; s && s.classList.contains('pl-row'); s = s.nextElementSibling) if (!s.hidden) { any = true; break; }
      d.hidden = !any;
    });
    document.querySelector('.pl-empty').hidden = n > 0;
    Array.prototype.forEach.call(document.querySelectorAll('.pl-tabs [data-show]'), function (b) { b.setAttribute('aria-selected', String(b.dataset.show === what)); });
  }

  // playback
  function setSource(r, keepTime) {
    var s = stems(r), stem = s[voice] || s[Object.keys(s)[0]], t = keepTime ? video.currentTime : 0, playing = keepTime && !video.paused;
    source.src = stem + '.mp4'; track.src = stem + '.vtt'; video.poster = r.dataset.poster; video.load();
    if (keepTime) video.addEventListener('loadedmetadata', function () { video.currentTime = t; if (playing) video.play(); }, { once: true });
    Array.prototype.forEach.call(dock.querySelectorAll('[data-voice]'), function (b) { b.setAttribute('aria-pressed', String(b.dataset.voice === voice)); b.hidden = !s[b.dataset.voice]; });
  }
  function play(i) {
    if (i < 0 || i >= rows.length) return;
    cur = i;
    var r = rows[i];
    rows.forEach(function (x) { x.classList.toggle('on', x === r); x.classList.remove('paused'); });
    document.getElementById('dk-title').textContent = r.dataset.title;
    document.getElementById('dk-sub').textContent = r.dataset.sub;
    setSource(r, false);
    dock.hidden = false; document.body.classList.add('docked');
    var p = video.play(); if (p && p.catch) p.catch(function () {});
    paintMarks();
  }
  function step(d) {
    var k = order.indexOf(cur), next = order[(k + d + order.length) % order.length];
    play(next);
  }
  function setShuffle(on) {
    shuffle = on;
    order = rows.map(function (_, i) { return i; });
    if (on) for (var i = order.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)); var t = order[i]; order[i] = order[j]; order[j] = t; }
    document.querySelector('[data-pl=shuffle]').setAttribute('aria-pressed', String(on));
  }
  video.addEventListener('play', function () { setToggle(true); if (cur >= 0) rows[cur].classList.remove('paused'); });
  video.addEventListener('pause', function () { setToggle(false); if (cur >= 0) rows[cur].classList.add('paused'); });
  video.addEventListener('ended', function () { if (order.indexOf(cur) < order.length - 1) step(1); });
  video.addEventListener('timeupdate', function () {
    document.getElementById('dk-t').textContent = fmt(video.currentTime);
    document.getElementById('dk-d').textContent = fmt(video.duration);
    if (video.duration) document.getElementById('dk-seek').value = Math.round(1000 * video.currentTime / video.duration);
  });
  document.getElementById('dk-seek').addEventListener('input', function (e) { if (video.duration) video.currentTime = video.duration * e.target.value / 1000; });
  var PLAY = document.querySelector('.pl-num svg').outerHTML;
  var PAUSE = dock.querySelector('[data-dk=toggle]').innerHTML;
  function setToggle(playing) {
    var b = dock.querySelector('[data-dk=toggle]');
    b.innerHTML = playing ? PAUSE : PLAY; b.setAttribute('aria-label', playing ? 'Pause' : 'Play');
  }

  document.addEventListener('click', function (e) {
    var t = e.target;
    var num = t.closest('.pl-num');
    if (num) { var i = rows.indexOf(num.closest('.pl-row')); if (i === cur) { video.paused ? video.play() : video.pause(); } else play(i); return; }
    var lk = t.closest('.pl-row .like'); if (lk) { toggle(liked, LKEY, lk.closest('.pl-row').dataset.vid); return; }
    var fv = t.closest('.pl-row .fav'); if (fv) { toggle(favs, FKEY, fv.closest('.pl-row').dataset.vid); return; }
    var more = t.closest('.pl-more > button');
    Array.prototype.forEach.call(document.querySelectorAll('.pl-menu'), function (m) { if (!more || m !== more.nextElementSibling) m.hidden = true; });
    if (more) { var m = more.nextElementSibling; m.hidden = !m.hidden; return; }
    var cp = t.closest('[data-copy]');
    if (cp) { var url = location.href.split('#')[0] + cp.dataset.copy; if (navigator.clipboard) navigator.clipboard.writeText(url); cp.textContent = 'Link copied'; return; }
    var pl = t.closest('[data-pl]');
    if (pl) { if (pl.dataset.pl === 'play') { setShuffle(false); play(0); } else { setShuffle(!shuffle); if (shuffle) play(order[0]); } return; }
    if (t.closest('.like-course')) { toggle(courses, CKEY, 'csci391'); return; }
    var tab = t.closest('.pl-tabs [data-show]'); if (tab) { filter(tab.dataset.show); return; }
    var v = t.closest('.dk-voices button[data-voice]');
    if (v) { voice = v.dataset.voice; try { localStorage.setItem(VKEY, voice); } catch (err) {} if (cur >= 0) setSource(rows[cur], true); return; }
    var dk = t.closest('[data-dk]');
    if (!dk) return;
    var a = dk.dataset.dk;
    if (a === 'toggle') video.paused ? video.play() : video.pause();
    else if (a === 'prev') { if (video.currentTime > 3) video.currentTime = 0; else step(-1); }
    else if (a === 'next') step(1);
    else if (a === 'like' && cur >= 0) toggle(liked, LKEY, rows[cur].dataset.vid);
    else if (a === 'cc') { var on = dk.getAttribute('aria-pressed') !== 'true'; dk.setAttribute('aria-pressed', String(on)); if (video.textTracks[0]) video.textTracks[0].mode = on ? 'showing' : 'hidden'; }
    else if (a === 'expand') { var big = !dock.classList.contains('big'); dock.classList.toggle('big', big); dk.setAttribute('aria-pressed', String(big)); landscape(); }
    else if (a === 'full') fullscreen(dk);
    else if (a === 'close') { video.pause(); dock.hidden = true; dock.classList.remove('big'); document.body.classList.remove('docked'); rows.forEach(function (x) { x.classList.remove('on', 'paused'); }); cur = -1; }
  });
  // full screen: the whole Now Playing view where the browser allows it, else the phone's own video full screen (iPhone)
  function fsEl() { return document.fullscreenElement || document.webkitFullscreenElement || null; }
  function fullscreen(btn) {
    if (fsEl() === dock) { (document.exitFullscreen || document.webkitExitFullscreen).call(document); return; }
    var req = dock.requestFullscreen || dock.webkitRequestFullscreen;
    function native() { if (video.webkitEnterFullscreen) video.webkitEnterFullscreen(); }
    if (!req) { native(); return; }
    dock.classList.add('big'); dock.querySelector('[data-dk=expand]').setAttribute('aria-pressed', 'true');
    try {
      var p = req.call(dock), turn = function () { try { if (screen.orientation && screen.orientation.lock && window.matchMedia('(pointer: coarse)').matches) screen.orientation.lock('landscape').catch(function () {}); } catch (e2) {} };
      if (p && p.then) p.then(turn, native); else turn();
    } catch (err) { native(); }
  }
  function fsSync() {
    var on = fsEl() === dock, b = dock.querySelector('[data-dk=full]');
    if (!on) { autoFull = false; try { if (screen.orientation && screen.orientation.unlock) screen.orientation.unlock(); } catch (e2) {} }
    dock.classList.toggle('full', on);
    b.setAttribute('aria-pressed', String(on)); b.setAttribute('aria-label', on ? 'Exit full screen' : 'Full screen'); b.title = b.getAttribute('aria-label');
    if (window.aideationFitMenus) window.aideationFitMenus();
  }
  // phone on its side: music-video mode. The controls fade while it plays; a tap brings them back.
  var landQ = window.matchMedia('(orientation: landscape) and (max-height: 520px)'), idleT = 0, autoFull = false;
  function wake() {
    clearTimeout(idleT); dock.classList.remove('idle');
    if (landQ.matches && dock.classList.contains('big') && !video.paused) idleT = setTimeout(function () { dock.classList.add('idle'); }, 3000);
  }
  function landscape() {
    if (landQ.matches && dock.classList.contains('big') && !dock.hidden) {
      wake();
      // where the browser allows it, hide its bars too (Android); a refusal just leaves the screen-filling layout
      var req = dock.requestFullscreen || dock.webkitRequestFullscreen;
      if (req && !fsEl()) { try { var p = req.call(dock); autoFull = true; if (p && p.catch) p.catch(function () { autoFull = false; }); } catch (err) { autoFull = false; } }
    } else {
      clearTimeout(idleT); dock.classList.remove('idle');
      if (autoFull && fsEl() === dock && !landQ.matches) { autoFull = false; (document.exitFullscreen || document.webkitExitFullscreen).call(document); }
    }
  }
  if (landQ.addEventListener) landQ.addEventListener('change', landscape); else if (landQ.addListener) landQ.addListener(landscape);
  dock.addEventListener('pointerdown', function (e) {
    if (dock.classList.contains('idle')) { e.preventDefault(); e.stopPropagation(); wake(); return; }   // first tap only shows the controls
    wake();
  }, true);
  dock.addEventListener('click', function (e) { if (landQ.matches && dock.classList.contains('big') && e.target.closest('.dk-video')) wake(); });
  video.addEventListener('play', wake);
  video.addEventListener('pause', wake);
  document.addEventListener('fullscreenchange', fsSync);
  document.addEventListener('webkitfullscreenchange', fsSync);
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      if (dock.classList.contains('big')) { dock.classList.remove('big'); dock.querySelector('[data-dk=expand]').setAttribute('aria-pressed', 'false'); }
      Array.prototype.forEach.call(document.querySelectorAll('.pl-menu'), function (m) { m.hidden = true; });
    }
  });
  // keep the module-page players and the dock from playing over each other
  document.addEventListener('play', function (e) { if (e.target !== video && e.target.tagName === 'VIDEO') video.pause(); else if (e.target === video) Array.prototype.forEach.call(document.querySelectorAll('video'), function (v) { if (v !== video) v.pause(); }); }, true);
  paintMarks();
})();
"""
