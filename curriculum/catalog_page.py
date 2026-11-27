"""index.html: the Aideation catalog. Every course as a card; each card opens a preview with its overview track,
and from there you enroll (choose a role, then sign in) or go straight to the course."""
import html
import os

import build_site as BS
import catalog as K
import course_data as D
import shell as SH

E = lambda s: html.escape(str(s), quote=True)  # noqa: E731

# Old links pointed into the course page at the site root (index.html#m03). They now live on the course page.
LEGACY = r"^#(intro|start|modules|projects|textbook|author|adopt|faq|m\d\d.*|lab\d.*|encore.*|ensemble.*|overview.*)$"

CSS = r"""
*,*::before,*::after{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:84px}
body{margin:0;font-family:Inter,'Segoe UI',system-ui,Arial,sans-serif;color:#1b2533;background:#fff;line-height:1.55;font-size:16px}
img{max-width:100%;display:block}
a{color:#1d4f9c}
h1,h2,h3{margin:0;line-height:1.15}
.w{max-width:1280px;margin:0 auto;padding:0 24px}
[hidden]{display:none!important}
section{padding:56px 0}
.kick{display:inline-block;font-weight:700;font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:#1d4f9c}
.sub{color:#566173;font-size:17px;max-width:720px;margin:10px 0 0}

/* hero */
.hero{position:relative;overflow:hidden;background:linear-gradient(180deg,#f2f7fd,#fff)}
.hero .w{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,.9fr);gap:40px;align-items:center;padding-top:56px;padding-bottom:56px}
.hero h1{font-size:clamp(34px,4.6vw,56px);font-weight:700;letter-spacing:-.02em;margin:12px 0 16px}
.hero h1 .g{background:var(--grad-warm);-webkit-background-clip:text;background-clip:text;color:transparent}
.hero p{font-size:18.5px;color:#3b4658;max-width:560px;margin:0}
.ctas{display:flex;gap:12px;flex-wrap:wrap;margin-top:28px}
.stats{display:flex;gap:28px;flex-wrap:wrap;margin-top:34px;padding-top:22px;border-top:1px solid #e1e7ef}
.stats b{display:block;font-family:Poppins,Inter,sans-serif;font-size:26px;color:#143a75}
.stats span{font-size:13.5px;color:#566173}
.stats a.stat{display:block;text-decoration:none;border-radius:10px;padding:4px 8px;margin:-4px -8px;transition:background .15s}
.stats a.stat:hover,.stats a.stat:focus-visible{background:#eef4fb}
.stats a.stat:hover span{color:var(--a-blue);text-decoration:underline;text-underline-offset:3px}
.stats a.stat span::after{content:" →";opacity:0;transition:opacity .15s}
.stats a.stat:hover span::after,.stats a.stat:focus-visible span::after{opacity:1}
.art{display:flex;flex-direction:column;align-items:center;gap:18px;max-width:460px;width:100%;justify-self:center}
.halo{position:relative;aspect-ratio:1/1;width:88%}
.halo::before{content:"";position:absolute;inset:4%;border-radius:50%;background:conic-gradient(from 200deg,#1d4f9c33,#1fc3c433,#7cc24233,#ffd21f33,#ff8a1f33,#e0306a33,#1d4f9c33);filter:blur(30px)}
.halo img.logo{position:absolute;inset:6%;width:88%;height:88%;object-fit:contain;mix-blend-mode:multiply}
.peek{display:flex;align-items:center;gap:12px;width:100%;max-width:380px;padding:8px 10px 8px 8px;border:1px solid #e1e7ef;border-radius:999px;background:#fff;box-shadow:0 8px 26px rgba(13,27,51,.10);font:inherit;color:inherit;text-align:left;cursor:pointer;transition:box-shadow .15s,transform .15s}
.peek:hover{box-shadow:0 12px 32px rgba(13,27,51,.16);transform:translateY(-1px)}
.peek:focus-visible{outline:3px solid #1e8fd6;outline-offset:3px}
.pk-play{flex:none;display:grid;place-items:center;width:42px;height:42px;border-radius:50%;background:linear-gradient(135deg,#1d4f9c,#1fc3c4)}
.pk-play svg{width:18px;height:18px;fill:#fff;margin-left:2px}
.pk-t{flex:1;min-width:0}
.pk-t small{display:block;color:#566173;font-size:12px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pk-t b{display:block;font-size:15px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pk-go{flex:none;font-size:13px;font-weight:700;color:#1d4f9c;padding:0 10px}

/* partners */
#partners .lede{color:#3b4658;max-width:640px;margin:6px 0 22px}
.pcards{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}
.pcard{background:#fff;border:1px solid #e1e7ef;border-top:6px solid var(--c);border-radius:14px;padding:18px 18px 20px;display:flex;flex-direction:column;gap:8px}
.pcard h3{margin:0;color:var(--c);font-size:19px}
.pcard p{margin:0 0 6px;color:#3b4658;font-size:14.5px;flex:1}
.pcard .abtn{align-self:flex-start;border-color:var(--c);color:var(--c)}
.pcard .abtn:hover{background:var(--t)}
.engage{margin-top:22px;display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,.7fr);gap:24px;align-items:center;background:#f2f6fc;border-radius:16px;padding:22px 24px}
.engage b{font-family:Poppins,Inter,sans-serif;font-size:18px;color:#143a75}
.engage ul{margin:8px 0 0;padding-left:20px;color:#1b2533;font-size:14.5px}
.engage li{margin:5px 0}
.engage .cta{display:flex;flex-direction:column;gap:10px;align-items:flex-start}
.engage .cta span{color:#3b4658;font-size:14.5px}
.awheel{margin:0 0 16px}
.aw-ring{position:relative;aspect-ratio:4/3;max-width:380px;margin:0 auto}
.aw-ring svg{position:absolute;inset:0;width:100%;height:100%}
.aw-hub{position:absolute;left:50%;top:50%;width:64px;height:64px;transform:translate(-50%,-50%);border-radius:50%;background:#fff;box-shadow:0 0 0 6px #e1f1d3}
.aw-node{position:absolute;transform:translate(-50%,-50%);border:2px solid var(--c);background:#fff;color:var(--c);border-radius:999px;padding:7px 12px;font:inherit;font-weight:700;font-size:13.5px;cursor:pointer;white-space:nowrap;display:inline-flex;align-items:center;gap:6px;transition:background .15s,box-shadow .15s}
.aw-node::before{content:"";width:9px;height:9px;border-radius:50%;background:var(--c)}
.aw-node:hover{background:var(--t)}
.aw-node[aria-pressed=true]{background:var(--c);color:#fff;box-shadow:0 6px 18px color-mix(in srgb,var(--c) 35%,transparent)}
.aw-node[aria-pressed=true]::before{background:#fff}
.aw-node:focus-visible{outline:3px solid #1e8fd6;outline-offset:3px}
.aw-hint{text-align:center;font-size:12.5px;color:#8592a5;margin:2px 0 10px}
.aw-panel{border-left:5px solid var(--c);background:var(--t);border-radius:10px;padding:12px 14px}
.aw-panel[hidden]{display:none}
.aw-panel b{color:var(--c);font-size:16px}
.aw-panel p{margin:4px 0 6px;font-size:14px;color:#1b2533}
.aw-panel ul{margin:0 0 10px;padding-left:18px;font-size:13.5px;color:#1b2533}
.aw-panel li{margin:3px 0}
.aw-panel .abtn{border-color:var(--c);color:var(--c);background:#fff}

/* course cards */
.head{display:flex;justify-content:space-between;align-items:flex-end;gap:20px;flex-wrap:wrap}
.head h2{font-size:clamp(26px,3vw,34px)}
.count{color:#566173;font-size:14px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:22px;margin-top:26px}
.card{display:flex;flex-direction:column;text-align:left;background:#fff;border:1px solid #e1e7ef;border-radius:14px;overflow:hidden;padding:0;font:inherit;color:inherit;cursor:pointer;transition:box-shadow .2s,transform .2s}
.card:hover{box-shadow:0 16px 36px rgba(13,27,51,.14);transform:translateY(-2px)}
.card{border-top:5px solid var(--ca,#1d4f9c)}
.card .cv{position:relative;aspect-ratio:16/9;background:#0d1b33}
.card .cv img{width:100%;height:100%;object-fit:cover}
.card .cv .play{position:absolute;right:12px;bottom:12px;background:rgba(255,255,255,.95);border-radius:999px;padding:5px 12px 5px 9px;font-size:12.5px;font-weight:700;display:flex;gap:6px;align-items:center;color:var(--ci,#143a75)}
.card .cv .play::before{content:"";border-left:9px solid var(--ca,#1d4f9c);border-top:6px solid transparent;border-bottom:6px solid transparent}
.badges{position:absolute;left:12px;top:12px;display:flex;gap:6px}
.badges span{background:#fff;color:#143a75;font-size:11.5px;font-weight:800;border-radius:6px;padding:3px 8px;letter-spacing:.03em}
.badges span:nth-child(2){background:var(--grad-warm);color:#fff}
.card .bd{padding:16px 18px 18px;display:flex;flex-direction:column;gap:8px;flex:1}
.partner{display:flex;align-items:center;gap:8px;font-size:13px;color:#566173;font-weight:600}
.partner img{width:24px;height:24px;border:1px solid #e1e7ef;border-radius:6px;padding:1px}
.card h3{font-size:18.5px;line-height:1.3}
.card .sk{font-size:13.5px;color:#3b4658}
.card .sk b{color:#1b2533}
.card .mt{margin-top:auto;font-size:13px;color:#566173;padding-top:6px}
.nb-grid{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:16px;margin-top:22px}
.nb-card{grid-column:span 3;background:#fff;border:1px solid #e1e7ef;border-radius:14px;padding:20px 22px;display:flex;flex-direction:column;gap:10px;min-width:0}
.nb-card.nb-wide{grid-column:span 6}.nb-card.nb-half{grid-column:span 6}
.nb-h h3{margin:0;font-size:16px}
.nb-bigs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;flex:1}
.nb-big{display:flex;flex-direction:column;gap:2px;border:1px solid #e1e7ef;border-radius:12px;padding:14px 16px;text-decoration:none;color:#1b2533;transition:border-color .15s,box-shadow .15s}
.nb-big:hover{border-color:var(--a-blue);box-shadow:0 8px 20px rgba(13,27,51,.08)}
.nb-big b{font-family:Poppins,Inter,sans-serif;font-size:36px;line-height:1.1}
.nb-big>span:last-child{font-size:13.5px;color:#566173}
.nb-ic{display:grid;place-items:center;width:34px;height:34px;border-radius:9px;background:#143a75;color:#fff;margin-bottom:6px}
.nb-card svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;flex:none}
.nb-kv{display:flex;justify-content:space-between;align-items:center;gap:10px;font-size:15px;padding:7px 0;border-bottom:1px solid #eef2f7}
.nb-kv:last-child{border-bottom:0}
.nb-kv span{display:inline-flex;align-items:center;gap:9px;color:#3b4658}
.nb-kv svg{color:var(--a-blue)}
.nb-kv b{font-family:Poppins,Inter,sans-serif;font-size:17px}
.nb-donut{position:relative;width:min(160px,100%);aspect-ratio:1;margin:6px auto 4px;border-radius:50%;background:var(--g);display:grid;place-content:center;text-align:center}
.nb-donut::before{content:"";position:absolute;inset:22%;border-radius:50%;background:#fff}
.nb-donut b,.nb-donut small{position:relative}
.nb-donut b{font-family:Poppins,Inter,sans-serif;font-size:26px;line-height:1}
.nb-donut small{font-size:12px;color:#566173}
.nb-legend{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:1fr 1fr;gap:6px 12px}
.nb-legend li{display:flex;justify-content:space-between;align-items:center;font-size:13.5px}
.nb-legend li span{display:inline-flex;align-items:center;gap:6px;color:#3b4658}
.nb-legend li span::before{content:"";width:9px;height:9px;border-radius:50%;background:var(--c)}
.nb-free{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}
.nb-free b{font-family:Poppins,Inter,sans-serif;font-size:44px;line-height:1;color:#143a75}
.nb-free span{color:#566173;font-size:14.5px}
.nb-meter{display:flex;justify-content:space-between;font-size:14.5px;margin-top:4px}
.nb-bar{display:block;height:9px;border-radius:999px;background:#e5e9ef;overflow:hidden}
.nb-bar i{display:block;height:100%;border-radius:inherit}
.nb-pills{display:flex;flex-wrap:wrap;gap:8px;margin-top:4px}
.nb-pills span{border:1px solid #e1e7ef;border-radius:999px;padding:5px 12px;font-size:13px;font-weight:600;color:#3b4658;background:#f8fafd}
.nb-grow p{margin:0;color:#3b4658;font-size:15px}
.nb-grow-btns{display:flex;flex-wrap:wrap;gap:8px;margin-top:auto}
@media (max-width:1050px){.nb-card,.nb-card.nb-wide,.nb-card.nb-half{grid-column:span 6}}
@media (max-width:640px){.nb-grid{grid-template-columns:minmax(0,1fr)}.nb-card,.nb-card.nb-wide,.nb-card.nb-half{grid-column:auto}.nb-big b{font-size:30px}}
.card.lib{cursor:default}
.card .cv.book{display:grid;place-items:center;background:linear-gradient(150deg,color-mix(in srgb,var(--ca,#1d4f9c) 14%,#fff),color-mix(in srgb,var(--cb,#ff8a1f) 14%,#fff))}
.card .cv.book img{width:auto;height:84%;object-fit:contain;box-shadow:0 10px 24px rgba(13,27,51,.28);border-radius:2px 4px 4px 2px}
.card .cv.book .bk{position:relative;height:84%;aspect-ratio:2/3;border-radius:3px 7px 7px 3px;padding:12% 9% 9% 16%;display:flex;flex-direction:column;justify-content:space-between;color:#fff;
  background:linear-gradient(150deg,var(--ca,#1d4f9c),var(--ci,#143a75));box-shadow:0 10px 24px rgba(13,27,51,.28),inset -3px 0 0 rgba(255,255,255,.25)}
.card .cv.book .bk b{font-family:Poppins,Inter,sans-serif;font-size:15px;line-height:1.15}
.card .cv.book .bk small{font-size:11px;opacity:.85}
.card .cv.book .sp{position:absolute;left:0;top:0;bottom:0;width:8px;border-radius:3px 0 0 3px;background:var(--cb,#ff8a1f)}
.card .cv.uni{display:grid;place-items:center;background:#fff;border-bottom:1px solid #eef2f7;padding:0 12%}
.card .cv.uni img{width:100%;height:auto;max-height:62%;object-fit:contain}
.card .cv.uni .uname{font-family:Poppins,Inter,sans-serif;font-size:22px;color:var(--ci,#143a75);text-align:center}
.card .lk{font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--ca,#1d4f9c)}
.card.lib h3{margin:0}
.card .by{font-size:14px;color:#566173;margin-top:-4px}
.card.lib .sk{margin:2px 0 0;line-height:1.5}
.card.lib .mt{display:flex;flex-direction:column;gap:4px}
.card.lib .mt a{color:var(--a-blue);font-weight:600;text-decoration:none}
.card.lib .mt a:hover{text-decoration:underline}
.card.soon{border-style:dashed;cursor:default;justify-content:center;align-items:center;text-align:center;padding:30px;background:#f8fafd;color:#566173}
.card.soon:hover{box-shadow:none;transform:none}
.card.soon b{display:block;font-family:Poppins,Inter,sans-serif;color:#143a75;font-size:18px;margin-bottom:4px}
.empty{margin-top:20px;color:#566173}

/* paths + steps */
.alt{background:#f5f8fc}
.paths{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px;margin-top:28px}
.path{background:#fff;border:1px solid #e1e7ef;border-radius:16px;padding:24px;display:flex;flex-direction:column;gap:10px;position:relative;overflow:hidden}
.path::before{content:"";position:absolute;left:0;right:0;top:0;height:5px}
.path:nth-child(1)::before{background:linear-gradient(90deg,#1d4f9c,#1e8fd6)}
.path:nth-child(2)::before{background:linear-gradient(90deg,#1fc3c4,#7cc242)}
.path:nth-child(3)::before{background:var(--grad-warm)}
.path h3{font-size:21px}
.path .who{color:#566173}
.path ul{margin:0;padding-left:20px;font-size:14.5px;flex:1}
.path li{margin:4px 0}
.path em{font-style:normal;font-size:12.5px;font-weight:700;color:#b8560b}
.path .abtn{align-self:flex-start;margin-top:6px}
.steps{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:18px;margin-top:28px;counter-reset:s}
.step{border-radius:14px;padding:20px;background:#fff;border:1px solid #e1e7ef}
.step::before{counter-increment:s;content:counter(s);display:grid;place-items:center;width:34px;height:34px;border-radius:50%;color:#fff;font-weight:800;margin-bottom:10px;background:var(--grad-cool)}
.step:nth-child(even)::before{background:var(--grad-warm)}
.step b{display:block;font-size:17px;margin-bottom:4px}
.step span{color:#566173;font-size:14.5px}
.teach{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,.8fr);gap:36px;align-items:center}
.teach ul{padding-left:20px;margin:16px 0 22px}
.teach li{margin:6px 0}
.teach .panel{border-radius:18px;padding:26px;background:linear-gradient(150deg,#143a75,#1d4f9c 55%,#1e8fd6);color:#dde9f8}
.teach .panel b{color:#fff;font-family:Poppins,Inter,sans-serif;font-size:20px;display:block;margin-bottom:6px}
.teach .panel .abtn{margin-top:14px;background:#fff}

/* course preview */
dialog.cmodal{border:0;border-radius:18px;padding:0;width:min(1040px,calc(100vw - 24px));max-height:calc(100vh - 32px);box-shadow:0 30px 80px rgba(13,27,51,.35);color:#1b2533}
dialog.cmodal::backdrop{background:rgba(13,27,51,.6)}
.cm-top{display:flex;justify-content:space-between;align-items:flex-start;gap:16px;padding:20px 24px 14px;border-bottom:1px solid #e1e7ef;position:sticky;top:0;background:#fff;z-index:2}
.cm-top small{color:#566173;font-weight:600;font-size:13px}
.cm-top h2{font-size:24px;margin-top:2px}
.cmodal.course .cm-top{border-top:6px solid var(--ca);background:linear-gradient(180deg,color-mix(in srgb,var(--ca) 7%,#fff),#fff)}
.cmodal.course .cm-top h2{color:var(--ci)}
.cm-x{border:0;background:#eef4fb;width:36px;height:36px;border-radius:50%;font-size:20px;cursor:pointer;color:#143a75;flex:none}
.cm-body{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(0,1fr);gap:24px;padding:20px 24px 26px}
.player{margin:0}
.player video{width:100%;aspect-ratio:16/9;border-radius:12px;background:#0d1b33;display:block}
.player figcaption{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;margin-top:8px;font-size:13px;color:#566173}
.player figcaption b{color:#1b2533;font-size:14px}
.voices{display:inline-flex;gap:4px;align-items:center}
.voices button{border:1px solid #c9d4e2;background:#fff;border-radius:999px;padding:2px 10px;font:inherit;font-size:12.5px;cursor:pointer}
.voices button[aria-pressed=true]{background:#1d4f9c;color:#fff;border-color:#1d4f9c}
.player .note{display:none}
.facts{list-style:none;margin:0;padding:0;display:grid;gap:10px}
.facts li{display:flex;gap:10px;align-items:baseline;font-size:14.5px}
.facts li b{min-width:92px;color:#566173;font-weight:600;font-size:13px}
.cm-ctas{display:grid;gap:10px;margin:18px 0}
.cm-ctas .abtn{width:100%}
.dlmap{display:flex;gap:12px;align-items:center;border:1px solid #e1e7ef;border-radius:12px;padding:10px;text-decoration:none;color:#1b2533}
.dlmap img{width:110px;border-radius:8px;border:1px solid #e1e7ef}
.dlmap small{display:block;color:#566173}
.dlmap:hover{border-color:#9fb6d6;background:#f5f8fc}
.cm-more{grid-column:1/-1;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:24px;border-top:1px solid #e1e7ef;padding-top:18px}
.cm-more h3{font-size:17px;margin-bottom:8px}
.cm-more ul{margin:0;padding-left:20px;font-size:14.5px}
.cm-more li{margin:4px 0}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:12px}
.chips span{background:#eef4fb;color:#143a75;border-radius:999px;padding:4px 11px;font-size:12.5px;font-weight:600}
.mods{columns:2;column-gap:28px;font-size:14px;padding-left:30px!important}.mods li{padding-left:2px;break-inside:avoid}

@media (max-width:900px){
  .hero .w,.teach{grid-template-columns:minmax(0,1fr)}
  .art{max-width:340px}
  .paths{grid-template-columns:minmax(0,1fr)}
  .steps{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}
  .cm-body,.cm-more{grid-template-columns:minmax(0,1fr)}
}
@media (max-width:900px){.pcards{grid-template-columns:repeat(2,minmax(0,1fr))}.engage{grid-template-columns:minmax(0,1fr)}}
@media (max-width:560px){.pcards{grid-template-columns:minmax(0,1fr)}}
@media (max-width:560px){
  .w{padding:0 16px}
  section{padding:40px 0}
  .steps{grid-template-columns:minmax(0,1fr)}
  .mods{columns:1}
  .stats{gap:18px}
}
"""

JS = r"""
(function () {
  // old course links (index.html#m03) now live on the course page
  if (new RegExp(LEGACY_RE).test(location.hash)) { location.replace('csci391.html' + location.hash); return; }
  function openCourse(id) {
    var d = document.getElementById('course-' + id);
    if (d && !d.open) d.showModal();
  }
  document.addEventListener('click', function (e) {
    var c = e.target.closest('[data-course-open]');
    if (c) { openCourse(c.dataset.courseOpen); return; }
    var w = e.target.closest('.aw-node');
    if (w) {
      var wh = w.closest('.awheel');
      Array.prototype.forEach.call(wh.querySelectorAll('.aw-node'), function (n) { n.setAttribute('aria-pressed', String(n === w)); });
      Array.prototype.forEach.call(wh.querySelectorAll('.aw-panel'), function (p) { p.hidden = p.id !== 'aw-' + w.dataset.aw; });
      return;
    }
    var o = e.target.closest('[data-dialog-open]');
    if (o) { var od = document.getElementById(o.dataset.dialogOpen); if (od && !od.open) od.showModal(); return; }
    var x = e.target.closest('[data-cm-close]');
    if (x) x.closest('dialog').close();
  });
  Array.prototype.forEach.call(document.querySelectorAll('dialog.cmodal'), function (d) {
    d.addEventListener('click', function (e) { if (e.target === d) d.close(); });
    d.addEventListener('close', function () {
      var v = d.querySelector('video'); if (v) v.pause();
      if (location.hash === '#' + d.id) history.replaceState(null, '', location.pathname);
    });
    d.addEventListener('toggle', function () { if (d.open) history.replaceState(null, '', '#' + d.id); });
  });
  var m = location.hash.match(/^#course-([\w-]+)$/);
  if (m) openCourse(m[1]);
  if (location.hash === '#about' && document.getElementById('about')) document.getElementById('about').showModal();

  // search filters the course cards
  var q = document.getElementById('asearch'), cards = document.querySelectorAll('.grid .card[data-text]');
  var empty = document.getElementById('empty'), count = document.getElementById('count');
  if (q) q.addEventListener('input', function () {
    var t = q.value.trim().toLowerCase(), n = 0;
    Array.prototype.forEach.call(cards, function (c) { var ok = !t || c.dataset.text.indexOf(t) >= 0; c.hidden = !ok; if (ok) n++; });
    empty.hidden = n > 0;
    count.textContent = n + (n === 1 ? ' course' : ' courses');
    if (t && document.getElementById('courses').getBoundingClientRect().top > 200) document.getElementById('courses').scrollIntoView();
  });

  // narrator voice
  var VKEY = 'csci391-voice';
  function setVoice(id) {
    Array.prototype.forEach.call(document.querySelectorAll('figure.player'), function (f) {
      var b = f.querySelector('.voices button[data-voice="' + id + '"]');
      if (!b || b.getAttribute('aria-pressed') === 'true') return;
      var v = f.querySelector('video'), stem = b.getAttribute('data-stem');
      f.querySelector('source').src = stem + '.mp4'; f.querySelector('track').src = stem + '.vtt'; v.load();
      Array.prototype.forEach.call(f.querySelectorAll('.voices button'), function (x) { x.setAttribute('aria-pressed', String(x === b)); });
    });
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('.voices button'); if (!b) return;
    try { localStorage.setItem(VKEY, b.dataset.voice); } catch (err) {}
    setVoice(b.dataset.voice);
  });
  try { var s = localStorage.getItem(VKEY); if (s) setVoice(s); } catch (err) {}
})();
"""


def course_card(c, n_tracks):
    text = " ".join([c["code"], c["title"], c["blurb"], c["subject"], " ".join(c["skills"])]).lower()
    badges = "".join(f"<span>{E(b)}</span>" for b in c["badges"])
    th = c["theme"]
    return f'''<button type="button" class="card" style="--ca:{th["accent"]};--cb:{th["accent2"]};--ci:{th["ink"]}" data-course-open="{c["id"]}" data-text="{E(text)}" aria-haspopup="dialog">
      <span class="cv"><img src="{c["cover"]}" alt="" loading="lazy"><span class="badges">{badges}</span><span class="play">Preview</span></span>
      <span class="bd">
        <span class="partner"><img src="{K.BRAND["mark"]}" alt="">{K.BRAND["name"]} · {E(c["partner"])}</span>
        <h3>{E(c["code"])} · {E(c["title"])}</h3>
        <span class="sk"><b>Skills you'll gain:</b> {E(", ".join(c["skills"][:6]))}</span>
        <span class="mt">{E(c["level"])} · {E(c["kind"])} · {E(c["length"])} · {n_tracks} video lessons</span>
      </span>
    </button>'''


def course_modal(c, n_tracks):
    lec = BS.track_video(c["overview"])
    video = BS.player_for(lec, "Course overview", f'{c["id"]}-overview') if lec else ""
    jpg = c["map"].replace(".pdf", ".jpg")
    dl = (f'<a class="dlmap" href="{c["map"]}" download="{BS.pdf_name(c["map"])}"><img src="{jpg}" alt="" loading="lazy">'
          f'<span><b>Download the course map</b><small>The whole course on one board · PDF</small></span></a>') if os.path.exists(os.path.join(BS.ROOT, c["map"])) else ""
    parts = {}
    for m in D.MODULES:
        parts.setdefault(m["part"], []).append(m)
    mods = "".join(f"<li>{E(m['title'])}</li>" for m in D.MODULES)
    learn = "".join(f"<li>{E(o)}</li>" for o in D.OUTCOMES[:5])
    chips = "".join(f"<span>{E(s)}</span>" for s in c["skills"])
    n_labs = sum(1 for m in D.MODULES for a in m["activities"] if a["kind"] == "lab")
    return f'''<dialog class="cmodal course" style="--ca:{c["theme"]["accent"]};--cb:{c["theme"]["accent2"]};--ci:{c["theme"]["ink"]}" id="course-{c["id"]}" aria-labelledby="cm-{c["id"]}-t">
  <div class="cm-top"><div><small>{K.BRAND["name"]} · {E(c["partner"])}</small><h2 id="cm-{c["id"]}-t">{E(c["code"])} · {E(c["title"])}</h2></div>
    <button type="button" class="cm-x" data-cm-close aria-label="Close">×</button></div>
  <div class="cm-body">
    <div>{video}<p style="margin:14px 0 0;color:#3b4658">{E(c["blurb"])}</p></div>
    <div>
      <ul class="facts">
        <li><b>Level</b>{E(c["level"])} · {E(D.COURSE["level"])}</li>
        <li><b>Length</b>{E(D.COURSE["length"])}</li>
        <li><b>Includes</b>{len(D.MODULES)} modules · {n_tracks} video lessons · {n_labs} assignments · 2 projects</li>
        <li><b>Built around</b>{E(c["book"])} by {E(c["author"])}</li>
        <li><b>Prerequisite</b>{E(D.COURSE["prereq"])}</li>
        <li><b>Cost</b>Free and open</li>
      </ul>
      <div class="cm-ctas">
        <button type="button" class="abtn warm lg" data-join="join" data-course="{c["id"]}">Enroll for free</button>
        <a class="abtn lg" href="{c["page"]}">Go to the course →</a>
      </div>
      {dl}
    </div>
    <div class="cm-more">
      <div><h3>What you'll learn</h3><ul>{learn}</ul><div class="chips">{chips}</div></div>
      <div><h3>{len(D.MODULES)} modules</h3><ol class="mods">{mods}</ol></div>
    </div>
  </div>
</dialog>'''


def stats():
    """The hero figures, each a link to what it counts: the course library, the piloting university, the books, why it's free."""
    unis = {c["pilot_at"] for c in K.COURSES}
    books = {c["book"] for c in K.COURSES}
    uni = 'href="#universities" title="The universities piloting our courses"'
    book = 'href="#library" title="The library: the books our courses are built around"'
    cells = [(len(K.COURSES), "courses, more coming", 'href="#courses" title="Browse the course library"'),
             (len(unis), "universities piloting", uni),
             (len(books), "books at the core", book),
             ("$0", "to learn", 'href="#paths" title="How learning here works: free, no payment details"')]
    return '<div class="stats">' + "".join(f'<a class="stat" {h}><b>{n}</b><span>{t}</span></a>' for n, t, h in cells) + "</div>"


def company_track():
    """The Aideation company track, if it has been rendered (python curriculum/build_explainer.py aideation)."""
    import explainer_company as XC
    return XC.TRACK if os.path.exists(os.path.join(BS.HERE, "video", XC.TRACK["id"] + ".mp4")) else None


WHEEL = [  # flywheel order (matches the company video): the book, its pilot, its adopters, the field it serves
    ("author", 50, 11), ("university", 87, 50), ("professor", 50, 89), ("industry", 13, 50)]


def audience_wheel():
    """A clickable flywheel of who Aideation works with: each node opens its details and a booking button for that audience."""
    by = {a["id"]: a for a in K.AUDIENCES}
    nodes = "".join(
        f'<button type="button" class="aw-node" style="left:{x}%;top:{y}%;--c:{by[i]["color"]};--t:{by[i]["tint"]}" data-aw="{i}" '
        f'aria-pressed="{"true" if i == "university" else "false"}" aria-controls="aw-{i}">{E(by[i]["name"])}</button>' for i, x, y in WHEEL)
    # clockwise arcs between neighbours, each in its source's colour
    pts = [(x * 4, y * 3) for _, x, y in WHEEL]
    arcs = ""
    for k, (i, _, _) in enumerate(WHEEL):
        (x1, y1), (x2, y2) = pts[k], pts[(k + 1) % 4]
        cx, cy = (x1 + x2) / 2 + (40 if x2 > x1 else -40) * (1 if y2 > y1 else -1) * 0 + (x1 + x2 - 400) * .35, (y1 + y2) / 2 + (y1 + y2 - 300) * .35
        sx, sy = x1 + (x2 - x1) * .28, y1 + (y2 - y1) * .28
        ex, ey = x1 + (x2 - x1) * .72, y1 + (y2 - y1) * .72
        arcs += (f'<path d="M{sx:.0f} {sy:.0f} Q{cx:.0f} {cy:.0f} {ex:.0f} {ey:.0f}" stroke="{by[i]["color"]}" stroke-width="3" fill="none" '
                 f'stroke-linecap="round" marker-end="url(#aw-h-{i})"/>')
    marks = "".join(f'<marker id="aw-h-{i}" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
                    f'<path d="M1 1 L9 5 L1 9" fill="none" stroke="{by[i]["color"]}" stroke-width="2"/></marker>' for i, _, _ in WHEEL)
    panels = "".join(
        f'''<div class="aw-panel" id="aw-{a["id"]}" style="--c:{a["color"]};--t:{a["tint"]}"{"" if a["id"] == "university" else " hidden"}>
          <b>{E(a["name"])}</b><p>{E(a["pitch"])}</p><ul>{"".join(f"<li>{E(m)}</li>" for m in a["more"])}</ul>
          <button type="button" class="abtn" data-talk="{a["id"]}">Book a conversation</button></div>''' for a in K.AUDIENCES)
    return f'''<div class="awheel">
      <div class="aw-ring"><svg viewBox="0 0 400 300" aria-hidden="true"><defs>{marks}</defs>{arcs}</svg>
        <img class="aw-hub" src="{K.BRAND["mark"]}" alt="" width="64" height="64">{nodes}</div>
      <p class="aw-hint">Tap a name for details</p>
      {panels}
    </div>'''


def about_modal():
    co = company_track()
    if not co:
        return ""
    return f'''<dialog class="cmodal" id="about" aria-labelledby="about-t">
  <div class="cm-top"><div><small>{K.BRAND["name"]} · {E(K.BRAND["parent"])}</small><h2 id="about-t">{E(co["name"])}</h2></div>
    <button type="button" class="cm-x" data-cm-close aria-label="Close">×</button></div>
  <div class="cm-body">
    <div>{BS.player_for(co, K.BRAND["name"], "about")}</div>
    <div>
      <p style="margin:0 0 12px;color:#3b4658">We pilot courses at universities, each built around a book; credit the authors whose work deserves a course;
        and share those courses with professors everywhere, so ideas move between academia and industry in a semester, not a decade.</p>
      {audience_wheel()}
      <div class="cm-ctas"><button type="button" class="abtn solid lg" data-talk>Book a conversation</button><a class="abtn lg" href="#courses" data-cm-close>Explore courses</a></div>
    </div>
  </div>
</dialog>'''


def _img(path):
    """An image the repository actually has (so a missing cover never shows as a broken picture)."""
    return path if path and os.path.exists(os.path.join(BS.ROOT, path)) else ""


def library_section():
    """The library of books the courses are built around, and the universities piloting them. Both grow with the catalog."""
    books, unis = {}, {}
    for c in K.COURSES:
        books.setdefault(c["book"], {**c.get("book_info", {}), "author": c["author"], "courses": []})["courses"].append(c)
        unis.setdefault(c["pilot_at"], {**c.get("pilot_info", {}), "courses": []})["courses"].append(c)
    th = lambda c: f'--ca:{c["theme"]["accent"]};--cb:{c["theme"]["accent2"]};--ci:{c["theme"]["ink"]}'  # noqa: E731
    taught = lambda cs: "".join(f'<a href="{c["page"]}">{E(c["code"])} · {E(c["title"])} →</a>' for c in cs)  # noqa: E731
    ext = lambda url, label: f'<a class="ext" href="{E(url)}" target="_blank" rel="noopener">{label} ↗</a>' if url else ""  # noqa: E731

    shelf = ""
    for b, info in books.items():
        cover = _img(info.get("cover", ""))
        art = (f'<img src="{cover}" alt="Cover of {E(b)}" loading="lazy">' if cover else
               f'<span class="bk" aria-hidden="true"><span class="sp"></span><b>{E(b)}</b><small>{E(info["author"])}</small></span>')
        shelf += f'''<article class="card lib" style="{th(info["courses"][0])}">
        <div class="cv book">{art}</div>
        <div class="bd"><span class="lk">Book · {E(info.get("year", ""))}</span><h3>{E(b)}</h3><span class="by">by {E(info["author"])}</span>
          <p class="sk">{E(info.get("about", ""))}</p>
          <div class="mt">{taught(info["courses"])}{ext(info.get("url"), "See the book")}</div></div>
      </article>'''
    shelf += '''<div class="card soon"><div><b>Your book could be next</b>A full course built around it, with your name on every lesson.
        <br><button type="button" class="abtn" data-talk="author" style="margin-top:12px">Book a conversation</button></div></div>'''

    campus = ""
    for n, u in unis.items():
        logo = _img(u.get("logo", ""))
        art = f'<img src="{logo}" alt="{E(n)}" loading="lazy">' if logo else f'<b class="uname">{E(n)}</b>'
        campus += f'''<article class="card lib" style="{th(u["courses"][0])}">
        <div class="cv uni">{art}</div>
        <div class="bd"><span class="lk">{E(u.get("place", "University"))}</span><h3>{E(n)}</h3><span class="by">{E(u.get("dept", ""))}</span>
          <p class="sk">{E(u.get("about", ""))}</p>
          <div class="mt">{taught(u["courses"])}{ext(u.get("url"), "Visit the department")}</div></div>
      </article>'''
    campus += '''<div class="card soon"><div><b>Your university</b>Pilot a course with your department, taught by your instructor.
        <br><button type="button" class="abtn" data-talk="university" style="margin-top:12px">Book a conversation</button></div></div>'''

    return f'''<section id="library" class="alt">
  <div class="w">
    <div class="head"><div><span class="kick">The library</span><h2>Great books at the core</h2></div><span class="count">{len(books)} book{"s" if len(books) != 1 else ""}</span></div>
    <p class="sub">Every course is built around one book, and credits its author on every lesson.</p>
    <div class="grid">{shelf}</div>
  </div>
</section>

<section id="universities">
  <div class="w">
    <div class="head"><div><span class="kick">Piloting universities</span><h2>Tried in real classrooms first</h2></div><span class="count">{len(unis)} universit{"ies" if len(unis) != 1 else "y"}</span></div>
    <p class="sub">Every course runs a full semester at a university before it's shared with professors everywhere.</p>
    <div class="grid">{campus}</div>
  </div>
</section>'''


NB_ICON = {
    "course": '<svg viewBox="0 0 24 24"><path d="M4 6.5 12 3l8 3.5-8 3.5z"/><path d="M7 8.5V14c0 1.7 2.2 3 5 3s5-1.3 5-3V8.5M20 6.5V12"/></svg>',
    "uni": '<svg viewBox="0 0 24 24"><path d="M3 9.5 12 4l9 5.5M5 10v8M9.5 10v8M14.5 10v8M19 10v8M3 20h18"/></svg>',
    "book": '<svg viewBox="0 0 24 24"><path d="M5 4.5h9a3 3 0 0 1 3 3V20H8a3 3 0 0 1-3-3z"/><path d="M5 17a3 3 0 0 1 3-3h9"/></svg>',
    "author": '<svg viewBox="0 0 24 24"><circle cx="12" cy="8" r="3.6"/><path d="M5 20c.8-3.6 3.6-5.6 7-5.6s6.2 2 7 5.6"/></svg>',
    "play": '<svg viewBox="0 0 24 24"><rect x="3.5" y="5" width="17" height="14" rx="3"/><path d="m10.5 9.3 4.2 2.7-4.2 2.7z"/></svg>',
    "clock": '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/></svg>',
    "grid": '<svg viewBox="0 0 24 24"><rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/></svg>',
    "check": '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8.5"/><path d="m8.3 12.3 2.6 2.6 4.9-5.4"/></svg>',
    "lab": '<svg viewBox="0 0 24 24"><path d="M9.5 3.5h5M10.5 3.5v5L5 18.2A1.6 1.6 0 0 0 6.4 20.5h11.2a1.6 1.6 0 0 0 1.4-2.3L13.5 8.5v-5"/><path d="M7.5 14h9"/></svg>',
}
NB_COLORS = ["#1d4f9c", "#ff8a1f", "#1fc3c4", "#7cc242", "#e0306a"]


def numbers_section(s=None):
    """'By the numbers': the platform at a glance. s is platform_stats.platform_stats() unless given."""
    import platform_stats as PS
    s = s or PS.platform_stats()
    mins = round(s["video_seconds"] / 60)
    hours = f"{mins // 60} hr {mins % 60} min" if mins >= 90 else f"{mins} min"
    big = [("course", s["courses"], "Courses", "#courses"),
           ("uni", s["universities"], "Universities piloting", "#universities"),
           ("book", s["books"], "Books at the core", "#library"),
           ("author", s["authors"], "Authors credited", "#library")]
    tiles = "".join(f'<a class="nb-big" href="{h}"><span class="nb-ic">{NB_ICON[i]}</span><b>{n}</b><span>{E(t)}</span></a>' for i, n, t, h in big)
    inside = [("play", "Video lessons", s["tracks"]), ("clock", "Hours of video", hours), ("grid", "Modules", s["modules"]),
              ("check", "Practice checks", s["checks"]), ("lab", "Labs and projects", s["labs"] + s["projects"])]
    rows = "".join(f'<div class="nb-kv"><span>{NB_ICON[i]}{E(t)}</span><b>{E(v)}</b></div>' for i, t, v in inside)
    total = sum(n for _, n in s["mix"]) or 1
    at, stops, legend = 0.0, [], ""
    for i, (name, n) in enumerate(s["mix"]):
        share, c = 100 * n / total, NB_COLORS[i % len(NB_COLORS)]
        stops.append(f"{c} {at:.2f}% {at + share:.2f}%")
        at += share
        legend += f'<li style="--c:{c}"><span>{E(name)}</span><b>{share:.0f}%</b></li>'
    cap = round(100 * s["captioned"])
    return f'''<section id="numbers" class="alt">
  <div class="w">
    <div class="head"><div><span class="kick">By the numbers</span><h2>The platform at a glance</h2></div></div>
    <div class="nb-grid">
      <div class="nb-card nb-wide"><div class="nb-h"><h3>The platform</h3></div><div class="nb-bigs">{tiles}</div></div>
      <div class="nb-card"><div class="nb-h"><h3>Inside the courses</h3></div>{rows}</div>
      <div class="nb-card"><div class="nb-h"><h3>What a course is made of</h3></div>
        <div class="nb-donut" style="--g:conic-gradient({",".join(stops)})" role="img" aria-label="Tracks by kind"><b>{s["tracks"]}</b><small>tracks</small></div>
        <ul class="nb-legend">{legend}</ul></div>
      <div class="nb-card nb-half"><div class="nb-h"><h3>Open to everyone</h3></div>
        <div class="nb-free"><b>$0</b><span>to learn, with no payment details, ever</span></div>
        <div class="nb-meter"><span>Tracks with captions</span><b>{cap}%</b></div><span class="nb-bar"><i style="width:{cap}%;background:var(--lime,#7cc242)"></i></span>
        <div class="nb-pills"><span>{s["languages"]} languages</span><span>{s["voices"]} narrator voices</span><span>Works on any phone</span></div></div>
      <div class="nb-card nb-half nb-grow"><div class="nb-h"><h3>Grow the library</h3></div>
        <p>Every new course starts with a book and a classroom. Bring either one.</p>
        <div class="nb-grow-btns"><button type="button" class="abtn" data-talk="author">I'm an author</button><button type="button" class="abtn" data-talk="university">I'm at a university</button><button type="button" class="abtn" data-talk="industry">I'm in industry</button></div></div>
    </div>
  </div>
</section>'''


def partners_section():
    cards = "".join(f'''<div class="pcard" style="--c:{a["color"]};--t:{a["tint"]}"><h3>{E(a["name"])}</h3><p>{E(a["pitch"])}</p>
        <button type="button" class="abtn" data-talk="{a["id"]}">Book a conversation</button></div>''' for a in K.AUDIENCES)
    return f'''<section id="partners">
  <div class="w">
    <span class="kick">Partner with {K.BRAND["name"]}</span><h2 style="font-size:clamp(26px,3vw,34px)">Bring a course to your university</h2>
    <p class="lede">Courses built around great books, piloted in real classrooms, and shared with professors everywhere.</p>
    <div class="pcards">{cards}</div>
    <div class="engage">
      <div><b>How it works with a university</b>
        <ul><li>The instructor who teaches the course is paid the usual adjunct fees, set by the university.</li>
          <li>One flat curriculum curation fee covers producing the course and sharing it on the platform.</li>
          <li>The department keeps the teaching curriculum, so someone else can teach it next time, and the content, for instructors and students.</li></ul></div>
      <div class="cta"><span>Every program is different, so it starts with a conversation.</span><button type="button" class="abtn warm lg" data-talk>Book a conversation</button>
        {'<button type="button" class="abtn lg" data-dialog-open="about">Watch: what we do</button>' if company_track() else ""}</div>
    </div>
  </div>
</section>'''


def page():
    n_tracks = len(BS.setlist(False))
    c0 = K.COURSES[0]
    n_labs = sum(1 for m in D.MODULES for a in m["activities"] if a["kind"] == "lab")
    cards = "".join(course_card(c, n_tracks) for c in K.COURSES)
    soon = '<div class="card soon" aria-hidden="false"><span><b>More courses on the way</b>Join for free to hear when the next one opens.</span></div>'
    modals = "".join(course_modal(c, n_tracks) for c in K.COURSES)
    paths = "".join(
        f'''<div class="path"><h3>{E(r["name"])}</h3><span class="who">{E(r["who"])}</span>
          <ul>{"".join(f"<li>{E(g)}</li>" for g in r["gets"])}</ul>{f'<em>{E(r["note"])}</em>' if r.get("note") else ""}
          <button type="button" class="abtn{" solid" if r["id"] != "instructor" else ""}" data-join="join" data-role="{r["id"]}">Join as {E(r["name"].lower())}</button></div>'''
        for r in K.ROLES)
    co = company_track()
    peek = (f'<button type="button" class="peek" data-dialog-open="about" aria-label="Watch {E(co["name"])}">'
            f'<span class="pk-play" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5.5v13l11-6.5z"/></svg></span>'
            f'<span class="pk-t"><small>{K.BRAND["name"]} · {E(co["track"])} · {BS.duration(co["id"])}</small><b>{E(co["name"])}</b></span>'
            f'<span class="pk-go" aria-hidden="true">Watch</span></button>') if co else ""
    legacy_js = JS.replace("LEGACY_RE", repr(LEGACY))
    return f'''<!DOCTYPE html>
<!-- GENERATED FILE: edit curriculum/catalog.py, catalog_page.py or shell.py, then run  python curriculum/build_site.py -->
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{K.BRAND["name"]} · {E(K.BRAND["slogan"])}</title>
{SH.social(f'{K.BRAND["name"]} · {K.BRAND["slogan"]}', f'{K.BRAND["about"]} Free to learn, from {K.BRAND["name"]}, {K.BRAND["parent"].replace("A ", "a ", 1)}.')}
{SH.HEAD}
<style>{SH.SHELL_CSS}{CSS}</style>
</head>
<body>
{SH.topbar("#", "courses")}
<main>
<div class="hero">
  <div class="w">
    <div>
      <span class="kick">Free courses · built with universities and authors</span>
      <h1>Great books, turned into <span class="g">courses</span> anyone can take.</h1>
      <p>{K.BRAND["name"]} builds each course around a book whose ideas deserve a classroom, pilots it at a university, and shares it with professors and learners everywhere.</p>
      <div class="ctas"><button type="button" class="abtn warm lg" data-join="join">Join for free</button><a class="abtn lg" href="#courses">Explore courses</a></div>
      {stats()}
    </div>
    <div class="art"><div class="halo"><img class="logo" src="{K.BRAND["mark_lg"]}" alt="{K.BRAND["name"]}: half brain, half light bulb"></div>{peek}</div>
  </div>
</div>

<section id="courses">
  <div class="w">
    <div class="head"><div><span class="kick">Explore</span><h2>Courses</h2></div><span class="count" id="count">{len(K.COURSES)} course{"s" if len(K.COURSES) != 1 else ""}</span></div>
    <div class="grid">{cards}{soon}</div>
    <p class="empty" id="empty" hidden>No course matches that yet. Try a subject, a skill, or a course code.</p>
  </div>
</section>

{library_section()}

{numbers_section()}

<section id="paths">
  <div class="w">
    <span class="kick">Learn your way</span><h2 style="font-size:clamp(26px,3vw,34px)">Join as who you are</h2>
    <p class="sub">When you join, you pick a role. It decides what you can open — and you can ask to change it later.</p>
    <div class="paths">{paths}</div>
  </div>
</section>

<section>
  <div class="w">
    <span class="kick">How it works</span><h2 style="font-size:clamp(26px,3vw,34px)">Every course, module by module</h2>
    <p class="sub">Each course has its own look and rhythm. These are the parts they all share.</p>
    <div class="steps">
      <div class="step"><b>Lessons</b><span>Short video lessons, captioned, with notes to keep.</span></div>
      <div class="step"><b>Readings</b><span>Chapters from the book the course is built around.</span></div>
      <div class="step"><b>Quizzes</b><span>Practice quizzes you can retake until it clicks.</span></div>
      <div class="step"><b>Assignments</b><span>Hands-on assignments and projects that put it to work.</span></div>
    </div>
  </div>
</section>

<section id="instructors" class="alt">
  <div class="w teach">
    <div>
      <span class="kick">For instructors</span><h2 style="font-size:clamp(26px,3vw,34px)">Teach it as your own</h2>
      <ul>
        <li>Each course's instructor's guide: lesson scripts, reading outlines, assignment notes, and question banks</li>
        <li>Semester- and instructor-neutral: swap in your dates, your quizzes, your style</li>
        <li>Course materials access for adopting instructors, after a quick approval</li>
      </ul>
      <button type="button" class="abtn solid lg" data-join="join" data-role="instructor">Join as an instructor</button>
    </div>
    <div class="panel"><b>Already approved?</b>Open the instructor's guide with the password you were given. Signing in replaces the password once {K.BRAND["name"]} accounts launch.
      <br><a class="abtn locked" href="instructor-guide.html" title="Locked: for approved instructors">{SH.locked(f"{c0['code']} instructor's guide")}</a></div>
  </div>
</section>
{partners_section()}
</main>
{SH.footer()}
{modals}
{about_modal()}
{SH.join_dialog()}
<script>{legacy_js}</script>
<script>{SH.SHELL_JS}</script>
</body>
</html>
'''
