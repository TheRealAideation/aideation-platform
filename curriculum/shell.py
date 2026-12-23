"""The Aideation shell shared by every page: brand fonts, top bar, footer, and the join / log-in dialog.

Pages include SHELL_CSS in their <style>, topbar() and footer() in their body, join_dialog() once, and SHELL_JS once.
"""
import html
import re

import catalog as K
import progress_store as PS

E = lambda s: html.escape(str(s), quote=True)  # noqa: E731

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Poppins:wght@600;700&display=swap" rel="stylesheet">')

HEAD = (f'<link rel="icon" type="image/png" href="{K.BRAND["favicon"]}">'
        f'<meta name="aideation-api" content="{E(K.API_BASE)}">'
        f'<meta name="aideation-booking" content="{E(K.CONTACT["booking_url"])}"><meta name="aideation-contact" content="{E(K.CONTACT["email"])}">' + FONTS
        + "<script>" + PS.JS + "</script>")

SHELL_CSS = r"""
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
svg.lock{width:1em;height:1em;vertical-align:-.14em;margin-right:.35em;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round;flex:none}
a.locked,.locked{display:inline-flex;align-items:center;gap:0}
:root{
  --navy:#143a75; --a-blue:#1d4f9c; --sky:#1e8fd6; --teal:#1fc3c4; --lime:#7cc242;
  --sun:#ffd21f; --orange:#ff8a1f; --flame:#f2522e; --pink:#e0306a;
  --grad-cool:linear-gradient(135deg,#1d4f9c,#1e8fd6 45%,#1fc3c4 75%,#7cc242);
  --grad-warm:linear-gradient(135deg,#ffd21f,#ff8a1f 50%,#f2522e 80%,#e0306a);
  --grad:linear-gradient(90deg,#1d4f9c,#1e8fd6,#1fc3c4,#7cc242,#ffd21f,#ff8a1f,#e0306a);
}
h1,h2,h3{font-family:Poppins,Inter,'Segoe UI',system-ui,sans-serif;letter-spacing:-.01em}
.atop{position:sticky;top:0;z-index:40;background:#fff;border-bottom:1px solid #e1e7ef}
.atop::after{content:"";position:absolute;left:0;right:0;bottom:-1px;height:3px;background:var(--grad);opacity:.9}
.atop .bar-in{max-width:1280px;margin:0 auto;padding:0 24px;height:68px;display:flex;align-items:center;gap:18px}
.alogo{display:flex;align-items:center;gap:10px;text-decoration:none;flex:none}
.alogo img{width:40px;height:40px;object-fit:contain}
.alogo .wm{display:flex;flex-direction:column;line-height:1}
.alogo .wm b{font-family:Poppins,Inter,sans-serif;font-size:22px;font-weight:700;letter-spacing:-.01em}
.alogo .wm b .c1{background:linear-gradient(90deg,#1d4f9c,#1e8fd6);-webkit-background-clip:text;background-clip:text;color:transparent}
.alogo .wm b .c2{background:linear-gradient(90deg,#ff8a1f,#f2522e);-webkit-background-clip:text;background-clip:text;color:transparent}
.alogo .wm b .tm{font-size:.42em;font-weight:600;color:#566173;vertical-align:super;margin-left:1px;-webkit-text-fill-color:#566173}
.alogo .wm small{font-size:10.5px;color:#566173;font-weight:600;letter-spacing:.06em;text-transform:uppercase;margin-top:3px}
.atop .explore{font-weight:700;font-size:14px;color:#fff;background:var(--a-blue);border-radius:6px;padding:9px 14px;text-decoration:none}
.atop .explore:hover{background:var(--navy)}
.asearch{flex:1;max-width:460px;position:relative}
.asearch input{width:100%;border:1px solid #c3d2e6;border-radius:999px;padding:10px 16px 10px 40px;font:inherit;font-size:14px;background:#f5f8fc}
.asearch input:focus{outline:2px solid var(--sky);background:#fff}
.asearch svg{position:absolute;left:14px;top:50%;transform:translateY(-50%);width:16px;height:16px;stroke:#566173;fill:none;stroke-width:2}
.anav{margin-left:auto;display:flex;align-items:center;gap:18px}
.anav a{color:#1b2533;text-decoration:none;font-size:14px;font-weight:600}
.anav a:hover{color:var(--a-blue)}
.anav a.cur{color:var(--a-blue)}
.abtn{white-space:nowrap;display:inline-flex;align-items:center;justify-content:center;gap:8px;border-radius:6px;padding:9px 16px;font:inherit;font-size:14px;font-weight:700;cursor:pointer;text-decoration:none;border:1.5px solid var(--a-blue);background:#fff;color:var(--a-blue)}
.abtn:hover{background:#eef4fb}
.abtn.solid{background:var(--a-blue);color:#fff}
.abtn.solid:hover{background:var(--navy);border-color:var(--navy)}
.abtn.warm{background:var(--grad-warm);border:0;color:#fff;padding:10.5px 17.5px}
.abtn.warm:hover{filter:brightness(1.05)}
.abtn.lg{padding:13px 24px;font-size:15.5px}
.abtn.warm.lg{padding:14.5px 25.5px}
.anav a,.anav .abtn{white-space:nowrap}
@media (max-width:1100px){.anav .hide-sm{display:none}}
@media (max-width:900px){.asearch{display:none}}
@media (max-width:640px){.atop .explore{display:none}}
@media (max-width:560px){.anav{gap:8px}.anav .abtn{padding:8px 11px;font-size:13px}.alogo .wm small{display:none}}

.afoot{background:#0d1b33;color:#c9d4e2;font-size:14px;margin-top:40px}
.afoot::before{content:"";display:block;height:4px;background:var(--grad)}
.afoot .in{max-width:1280px;margin:0 auto;padding:40px 24px;display:grid;grid-template-columns:1.6fr 1fr 1fr 1fr;gap:28px}
.afoot h4{color:#fff;font-size:14px;margin:0 0 10px}
.afoot a{display:block;color:#c9d4e2;text-decoration:none;margin:6px 0}
.afoot a:hover{color:#fff}
.afoot .who{display:flex;gap:12px;align-items:flex-start}
.afoot .who img{width:48px;height:48px;border-radius:10px;background:#fff;padding:3px}
.afoot .fine{max-width:1280px;margin:0 auto;padding:16px 24px 28px;border-top:1px solid #22324f;font-size:12.5px;color:#93a3bb}
@media (max-width:760px){.afoot .in{grid-template-columns:1fr 1fr}}

/* narrator picker: one speaking-head button, a small menu of personas */
.lpick{position:relative;display:inline-flex}
.lp-btn{display:inline-flex;align-items:center;gap:5px;height:36px;padding:0 10px;border-radius:999px;border:1px solid #d5deea;background:#fff;color:#1b2533;font:inherit;font-size:13px;font-weight:700;cursor:pointer}
.lp-btn:hover,.lp-btn[aria-expanded=true]{border-color:var(--a-blue);color:var(--a-blue)}
.lp-btn svg{width:18px;height:18px}
.lp-menu{position:absolute;right:0;top:44px;z-index:70;width:250px;max-height:min(70vh,480px);overflow:auto;background:#fff;color:#1b2533;border:1px solid #e1e7ef;border-radius:12px;box-shadow:0 16px 40px rgba(13,27,51,.22);padding:8px;display:grid;gap:2px;text-align:left}
.lp-menu[hidden]{display:none}
.lp-head{font-size:11px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#566173;padding:4px 10px 6px}
.lp-list{display:grid;grid-template-columns:1fr 1fr;gap:2px}
.lp-list button{border:0;border-radius:8px;background:none;color:#1b2533;font:inherit;font-size:14px;font-weight:600;padding:8px 10px;text-align:left;cursor:pointer}
.lp-list button:hover{background:#eef4fb}
.lp-list button[aria-pressed=true]{background:#e6effb;color:var(--a-blue)}
.lp-note{font-size:11.5px;line-height:1.4;color:#566173;padding:8px 10px 4px;border-top:1px solid #eef2f7;margin-top:4px}
@media (max-width:560px){.lp-btn .lp-code{display:none}.lp-btn{padding:0 9px}}
@media (max-width:420px){.atop .bar-in{padding:0 16px;gap:10px}.anav [data-join=login]{display:none}}
@media (max-width:360px){.atop .bar-in{gap:6px}.alogo{gap:6px}.alogo img{width:32px;height:32px}.alogo .wm b{font-size:18px}.anav{gap:6px}.anav .abtn{padding:7px 9px;font-size:12.5px}.lp-btn{padding:0 7px}}
/* Google Translate brings its own bar, tooltips and highlights: keep the page looking like ours */
.skiptranslate>iframe,.goog-te-banner-frame,#goog-gt-tt,.goog-te-balloon-frame,.VIpgJd-ZVi9od-ORHb-OEVmcd,.VIpgJd-ZVi9od-aZ2wEe-wOHMyf{display:none!important}
body{top:0!important}
#gt-el{display:none}
.goog-text-highlight{background:none!important;box-shadow:none!important}
.vpick{position:relative;display:inline-flex;margin-left:auto}
.vp-btn{display:grid;place-items:center;width:34px;height:34px;border-radius:50%;border:1px solid currentColor;background:transparent;color:inherit;cursor:pointer;padding:0;opacity:.85}
.vp-btn:hover,.vp-btn[aria-expanded=true]{opacity:1;background:rgba(127,160,210,.18)}
.vp-btn svg{width:20px;height:20px}
.vp-menu{position:absolute;right:0;top:40px;z-index:70;min-width:220px;background:#fff;color:#1b2533;border:1px solid #e1e7ef;border-radius:12px;box-shadow:0 16px 40px rgba(13,27,51,.22);padding:8px;display:grid;gap:2px;text-align:left}
.vp-menu[hidden]{display:none}
.vpick.up .vp-menu{top:auto;bottom:42px}
/* a menu with no room on its side of the button opens on the other side (see fitMenus in SHELL_JS) */
.vp-menu{overflow:auto;overscroll-behavior:contain}
.vpick .vp-menu.flip{top:auto;bottom:42px}
.vpick.up .vp-menu.flip{top:40px;bottom:auto}
.lpick .lp-menu.flip{top:auto;bottom:44px}
.vp-head{font-size:11.5px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#566173;padding:4px 8px 6px}
.vpick .voices{display:grid;gap:2px;margin:0;color:inherit}
.vpick .voices button,.vpick .voices button[aria-pressed]{display:flex;align-items:center;gap:8px;width:100%;text-align:left;border:0;border-radius:8px;background:none;color:#1b2533;font:inherit;font-size:14px;font-weight:600;padding:8px 10px;cursor:pointer}
.vpick .voices button::before{content:"";width:16px;height:16px;flex:none;border-radius:50%;border:2px solid #c3d2e6}
.vpick .voices button[aria-pressed=true]::before{border-color:#1d4f9c;background:radial-gradient(circle,#1d4f9c 45%,transparent 50%)}
.vpick .voices button:hover{background:#eef4fb}
.vpick .voices button[hidden]{display:none}
.vp-av{width:32px;height:32px;border-radius:50%;object-fit:cover;flex:none;box-shadow:0 0 0 2px #fff,0 0 0 3px #e1e7ef}
.vpick .voices button[aria-pressed=true] .vp-av{box-shadow:0 0 0 2px #fff,0 0 0 4px #1d4f9c}
.vp-locked{display:flex;align-items:center;gap:8px;padding:8px 10px;border-radius:8px;color:#566173;font-size:14px;cursor:default}
.vp-locked .vp-av{filter:grayscale(.35);opacity:.8}
.vp-locked b{display:block;color:#1b2533;font-weight:600}
.vp-locked small{display:block;font-size:12px;color:#8592a5}
.vp-locked > span{flex:1}
.vp-locked svg.lock{color:#8592a5;margin:0}
.vp-soon{margin-top:4px;padding:9px 10px;border-top:1px dashed #e1e7ef;color:#8592a5;font-size:13px;font-style:italic;cursor:default}

/* signed in: who, and a menu to log out */
.acct{position:relative}
.acct[hidden],.acct-menu[hidden]{display:none}
.acct-btn{display:inline-flex;align-items:center;gap:8px;border:1.5px solid #e1e7ef;background:#fff;border-radius:999px;padding:3px 12px 3px 3px;font:inherit;font-size:14px;font-weight:700;color:#1b2533;cursor:pointer;max-width:200px}
.acct-btn:hover{border-color:var(--a-blue)}
.acct-btn img,.acct-btn .ini{width:30px;height:30px;border-radius:50%;object-fit:cover;flex:none}
.acct-btn .ini{display:grid;place-items:center;background:var(--a-blue);color:#fff;font-size:13px}
.acct-btn .nm{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.acct-menu{position:absolute;right:0;top:calc(100% + 8px);z-index:60;background:#fff;border:1px solid #e1e7ef;border-radius:12px;box-shadow:0 14px 40px rgba(13,27,51,.16);padding:14px;min-width:230px}
.acct-menu p{margin:0 0 4px;font-size:13px;color:#566173;overflow-wrap:anywhere}
.acct-menu b{display:block;font-size:15px;color:#1b2533}
.acct-menu .note{margin:10px 0 12px;font-size:12.5px}
.acct-menu .abtn{width:100%}
@media (max-width:420px){.acct-btn .nm{display:none}.acct-btn{padding:3px}}
.join .soon.err{background:#fbe9e7;color:#8c1d18;border-color:#f0c9c5}

/* join / log in */
dialog.join{border:0;border-radius:18px;padding:0;width:min(640px,calc(100vw - 24px));max-height:calc(100vh - 32px);box-shadow:0 30px 80px rgba(13,27,51,.35);color:#1b2533}
dialog.join::backdrop{background:rgba(13,27,51,.55)}
.join .hd{background:var(--grad-cool);color:#fff;padding:22px 26px 20px;position:relative}
.join .hd small{font-weight:700;letter-spacing:.08em;text-transform:uppercase;font-size:11.5px;opacity:.9}
.join .hd h2{font-size:24px;margin:4px 0 0;color:#fff}
.join .x{position:absolute;right:14px;top:12px;background:rgba(255,255,255,.18);border:0;color:#fff;width:34px;height:34px;border-radius:50%;font-size:20px;cursor:pointer}
.join .bd{padding:20px 26px 24px}
.join .jstep[hidden]{display:none}
.roles{display:grid;gap:10px;margin:6px 0 16px}
.role{display:flex;gap:12px;align-items:flex-start;border:1.5px solid #e1e7ef;border-radius:12px;padding:13px 14px;cursor:pointer}
.role:hover{border-color:#9fb6d6}
.role input{margin-top:4px;accent-color:var(--a-blue)}
.role b{display:block;font-size:15.5px}
.role span.who{display:block;color:#566173;font-size:14px}
.role ul{margin:6px 0 0;padding-left:18px;font-size:13.5px;color:#1b2533}
.role em{display:inline-block;margin-top:6px;font-style:normal;font-size:12px;font-weight:700;color:#b8560b;background:#fff3e0;border-radius:999px;padding:2px 9px}
.role:has(input:checked){border-color:var(--a-blue);background:#f2f7fd;box-shadow:0 0 0 3px rgba(30,143,214,.15)}
.providers{display:grid;gap:10px;margin:8px 0 12px}
.prov{display:flex;align-items:center;justify-content:center;gap:10px;border:1.5px solid #c9d4e2;background:#fff;border-radius:10px;padding:12px;font:inherit;font-weight:700;font-size:15px;cursor:pointer;color:#1b2533}
.prov:hover{background:#f5f8fc;border-color:#9fb6d6}
.prov svg{width:20px;height:20px}
.join .fine{font-size:12.5px;color:#566173;margin:8px 0 0}
.join .row-btns{display:flex;gap:10px;justify-content:space-between;align-items:center;flex-wrap:wrap}
dialog.talk .hd{background:linear-gradient(120deg,#143a75,#1d4f9c 45%,#119c9d)}
.aud{border:0;padding:0;margin:0 0 14px;display:flex;flex-wrap:wrap;gap:8px}
.aud legend{font-weight:700;font-size:14px;margin-bottom:8px;padding:0}
.aud label{display:inline-flex;align-items:center;gap:7px;border:1.5px solid var(--c);color:var(--c);background:#fff;border-radius:999px;padding:7px 13px;font-weight:700;font-size:14px;cursor:pointer;position:relative}
.aud label::before{content:"";width:10px;height:10px;border-radius:50%;background:var(--c)}
.aud input{position:absolute;opacity:0;pointer-events:none}
.aud label:has(input:checked){background:var(--t);box-shadow:0 0 0 3px color-mix(in srgb,var(--c) 22%,transparent)}
.aud label:has(input:focus-visible){outline:3px solid #1e8fd6;outline-offset:2px}
.tf{display:grid;gap:12px}
.tf[hidden]{display:none}
.tf .two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:12px}
.tf label.f{display:grid;gap:5px;font-weight:600;font-size:14px}
.tf input,.tf textarea{font:inherit;font-size:15px;padding:10px 12px;border:1.5px solid #c9d4e2;border-radius:9px;width:100%;box-sizing:border-box}
.tf input:focus,.tf textarea:focus{outline:none;border-color:#1d4f9c;box-shadow:0 0 0 3px rgba(29,79,156,.15)}
.talk .done{border-radius:12px;padding:14px 16px;background:#eef7e6;color:#24451a;font-size:14.5px}
.talk .done[hidden]{display:none}
@media (max-width:560px){.tf .two{grid-template-columns:minmax(0,1fr)}}
.join .back{background:none;border:0;color:#1d4f9c;font:inherit;font-weight:700;cursor:pointer;padding:6px 0}
.join .soon{background:#fff8e6;border:1px solid #ffe2a3;border-radius:10px;padding:12px 14px;font-size:14px;margin-top:10px}
.join .soon[hidden]{display:none}
.join .chosen{font-size:14px;color:#566173;margin:0 0 6px}
"""

ICON_LOCK = ('<svg class="lock" viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="10.5" width="14" height="10" rx="2.2"/>'
             '<path d="M8.2 10.5V7.8a3.8 3.8 0 0 1 7.6 0v2.7"/></svg>')


def locked(label):
    """A link label for locked content: a padlock, the label, and screen-reader text."""
    return f'{ICON_LOCK}{E(label)}<span class="sr"> (locked)</span>'


ICON_SEARCH = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
ICON_GITHUB = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="#1b2533" d="M12 .5a11.5 11.5 0 0 0-3.64 22.42c.58.1.79-.25.79-.56v-2c-3.2.7-3.88-1.37-3.88-1.37-.52-1.33-1.28-1.69-1.28-1.69-1.05-.71.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.77 2.7 1.26 3.36.96.1-.75.4-1.26.73-1.55-2.55-.29-5.24-1.28-5.24-5.68 0-1.26.45-2.28 1.19-3.09-.12-.29-.52-1.46.11-3.05 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.77 0c2.2-1.49 3.17-1.18 3.17-1.18.63 1.59.23 2.76.11 3.05.74.81 1.19 1.83 1.19 3.09 0 4.41-2.69 5.38-5.25 5.67.41.36.78 1.06.78 2.14v3.17c0 .31.21.67.8.56A11.5 11.5 0 0 0 12 .5Z"/></svg>')
ICON_GOOGLE = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="#4285F4" d="M23.5 12.27c0-.85-.08-1.67-.22-2.45H12v4.64h6.45a5.5 5.5 0 0 1-2.39 3.62v3h3.87c2.26-2.09 3.57-5.17 3.57-8.81Z"/>'
               '<path fill="#34A853" d="M12 24c3.24 0 5.95-1.07 7.93-2.91l-3.87-3c-1.07.72-2.45 1.15-4.06 1.15-3.13 0-5.78-2.11-6.72-4.95h-4v3.1A12 12 0 0 0 12 24Z"/>'
               '<path fill="#FBBC05" d="M5.28 14.29A7.2 7.2 0 0 1 4.9 12c0-.8.14-1.57.38-2.29V6.6h-4A12 12 0 0 0 0 12c0 1.94.46 3.77 1.28 5.4l4-3.11Z"/>'
               '<path fill="#EA4335" d="M12 4.77c1.76 0 3.34.61 4.59 1.8l3.43-3.43A11.5 11.5 0 0 0 12 0 12 12 0 0 0 1.28 6.6l4 3.11C6.22 6.88 8.87 4.77 12 4.77Z"/></svg>')


ICON_GLOBE = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">'
              '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.6 2.6 3.8 5.6 3.8 9s-1.2 6.4-3.8 9c-2.6-2.6-3.8-5.6-3.8-9S9.4 5.6 12 3Z"/></svg>')

ICON_SPEAK = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9.6 4.5a5.2 5.2 0 0 0-5.2 5.3c0 1.5.6 2.6 1.2 3.4.4.6.4 1.3.4 2v1.4c0 .8.7 1.5 1.5 1.5h1.4v2.4h5.2v-2.9h1.4c.8 0 1.5-.7 1.5-1.5v-2l1.3-.4-1.3-2.5A5.8 5.8 0 0 0 9.6 4.5Z" '
              'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M18.7 8a5.6 5.6 0 0 1 0 6M21 5.8a8.8 8.8 0 0 1 0 10.4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>')


def social(title, desc, path=""):
    """Link-preview tags (Open Graph + Twitter card): what a shared link shows in chat apps and social sites."""
    site, card = K.BRAND["site"], K.BRAND["site"] + K.BRAND["card"]
    t, d = E(title), E(desc)
    return (f'<meta name="description" content="{d}">'
            f'<meta property="og:type" content="website"><meta property="og:site_name" content="{E(K.BRAND["name"])}">'
            f'<meta property="og:title" content="{t}"><meta property="og:description" content="{d}">'
            f'<meta property="og:url" content="{site}{path}"><meta property="og:image" content="{card}">'
            f'<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
            f'<meta property="og:image:alt" content="{E(K.BRAND["name"])}: {E(K.BRAND["slogan"])}">'
            f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{t}">'
            f'<meta name="twitter:description" content="{d}"><meta name="twitter:image" content="{card}">'
            f'<link rel="canonical" href="{site}{path}">')


def _with_avatar(m):
    p = K.PERSONAS.get(m.group(2))
    return m.group(1) + (f'<img class="vp-av" src="{p["avatar"]}" alt="" width="32" height="32">' if p else "")


def voice_picker(buttons, up=False):
    """One speaking-head button that opens the narrator menu: each voice with its portrait, any locked personas, then a note
    that more are coming. The voice buttons keep class/data-voice/aria-pressed, so every page's voice logic still drives them."""
    buttons = re.sub(r'(<button\b[^>]*\bdata-voice="([\w-]+)"[^>]*>)', _with_avatar, buttons)
    locked = "".join(
        f'<span class="vp-locked" title="{E(p["name"])}: coming soon"><img class="vp-av" src="{p["avatar"]}" alt="" width="32" height="32">'
        f'<span><b>{E(p["name"])}</b><small>{E(p["price"])} · coming soon</small></span>{ICON_LOCK}</span>'
        for p in K.PERSONAS.values() if p.get("locked"))
    return (f'<span class="vpick{" up" if up else ""}"><button type="button" class="vp-btn" aria-haspopup="true" aria-expanded="false" '
            f'aria-label="Narrator voice" title="Narrator voice">{ICON_SPEAK}</button>'
            f'<span class="vp-menu" hidden><span class="vp-head">Narrator</span>'
            f'<span class="voices" role="group" aria-label="Narrator voice">{buttons}</span>{locked}'
            f'<span class="vp-soon">Additional personas coming soon</span></span></span>')


def lang_picker():
    """Globe button + menu of languages. The page itself stays English; the script in SHELL_JS translates on request."""
    items = "".join(f'<button type="button" data-lang="{c}" lang="{c}" aria-pressed="{"true" if c == "en" else "false"}" translate="no">{E(n)}</button>'
                    for c, n in K.LANGUAGES)
    return (f'<span class="lpick notranslate" translate="no"><button type="button" class="lp-btn" aria-haspopup="true" aria-expanded="false" '
            f'aria-label="Language" title="Language">{ICON_GLOBE}<span class="lp-code">EN</span></button>'
            f'<span class="lp-menu" hidden><span class="lp-head">Language</span><span class="lp-list" role="group" aria-label="Language">{items}</span>'
            f'<span class="lp-note">Machine translation by Google Translate, loaded only when you pick a language. '
            f'Lesson videos and captions stay in English.</span></span></span>')


def topbar(home, here=""):
    """home: link to the catalog ('#' on the catalog itself). here: 'courses' | 'instructors' | course id."""
    srch = ('<label class="asearch">' + ICON_SEARCH +
            '<input type="search" id="asearch" placeholder="What do you want to learn?" aria-label="Search courses"></label>') if home == "#" else ""
    cur = lambda k: ' class="cur"' if here == k else ""  # noqa: E731
    base = "" if home == "#" else "index.html"
    return f'''<header class="atop">
  <div class="bar-in">
    <a class="alogo" href="{"#" if home == "#" else "index.html"}" aria-label="{K.BRAND["name"]} home"><img src="{K.BRAND["mark"]}" alt="" width="40" height="40"><span class="wm"><b translate="no" class="notranslate"><span class="c1">Aid</span><span class="c2">eation</span><sup class="tm" aria-label="trademark">™</sup></b><small>{E(K.BRAND["parent"])}</small></span></a>
    <a class="explore" href="{base}#courses">Explore</a>
    {srch}
    <nav class="anav" aria-label="Account">
      <a class="hide-sm" href="{base}#paths"{cur("paths")}>How it works</a>
      <a class="hide-sm" href="{base}#instructors"{cur("instructors")}>For instructors</a>
      <a class="hide-sm" href="{base}#partners"{cur("partners")}>Partners</a>
      {lang_picker()}
      <button type="button" class="abtn" data-join="login">Log in</button>
      <button type="button" class="abtn warm" data-join="join">Join for free</button>
      <span class="acct" id="acct" hidden>
        <button type="button" class="acct-btn" id="acct-btn" aria-haspopup="true" aria-expanded="false" aria-controls="acct-menu"><span class="ini" id="acct-ini" aria-hidden="true"></span><img id="acct-img" alt="" hidden referrerpolicy="no-referrer"><span class="nm" id="acct-name"></span></button>
        <span class="acct-menu" id="acct-menu" role="menu" hidden>
          <p><b id="acct-full"></b><span id="acct-email"></span></p>
          <p class="note">Your progress is saved to your account and follows you to any device.</p>
          <button type="button" class="abtn" id="acct-out" role="menuitem">Log out</button>
        </span>
      </span>
    </nav>
  </div>
</header>'''


def footer():
    links = "".join(f'<a href="{c["page"]}">{E(c["code"])} · {E(c["title"])}</a>' for c in K.COURSES)
    return f'''<footer class="afoot">
  <div class="in">
    <div class="who"><img src="{K.BRAND["mark"]}" alt=""><div><b style="color:#fff;font-size:16px">{K.BRAND["name"]}</b><br>{E(K.BRAND["parent"])}<br><span style="color:#93a3bb">{E(K.BRAND["tagline"])}</span><br><span style="color:#93a3bb">Also from Boyer, LLC: <a href="https://therealaideation.github.io/abt-airlines/" target="_blank" rel="noopener" style="display:inline;text-decoration:underline">AB&amp;T Airlines</a> (demo project)</span></div></div>
    <div><h4>Courses</h4>{links}</div>
    <div><h4>Learn</h4><a href="index.html#paths">How it works</a><a href="index.html#courses">Explore courses</a><button type="button" class="linklike" data-join="join" style="all:unset;cursor:pointer;display:block;margin:6px 0">Join for free</button></div>
    <div><h4>Teach</h4><a href="index.html#instructors">For instructors</a><a href="index.html#partners">Partner with us</a><button type="button" data-talk style="all:unset;cursor:pointer;display:block;margin:6px 0">Book a conversation</button><a class="locked" href="instructor-guide.html" title="Locked: for approved instructors">{locked("Instructor's guide")}</a><a href="https://github.com/addiboyer24/CSCI391_ST_AgenticAI_Autumn2026" target="_blank" rel="noopener">Course repository</a></div>
  </div>
  <div class="fine">© {K.BRAND["year"]} {E(K.BRAND["legal"])}. All rights reserved. {K.BRAND["name"]}™ and the {K.BRAND["name"]} logo are trademarks of {E(K.BRAND["legal"])}; {K.BRAND["name"]} is {E(K.BRAND["parent"].replace("A ", "a "))}. Course content is free and open. Other logos and course names belong to their owners; no university endorsement is implied. Visits are counted without cookies or anything that identifies you, and not at all if your browser asks not to be tracked.</div>
</footer>'''


def talk_dialog():
    """'Book a conversation': a short note from a university, author, professor or industry partner."""
    aud = "".join(f'<label style="--c:{a["color"]};--t:{a["tint"]}"><input type="radio" name="aud" value="{a["id"]}" data-ask="{E(a["ask"])}"{" checked" if not i else ""}>{E(a["name"])}</label>'
                  for i, a in enumerate(K.AUDIENCES))
    return f'''<dialog class="join talk" id="talk" aria-labelledby="talk-title">
  <div class="hd"><small>Partner with {K.BRAND["name"]}</small><h2 id="talk-title">Book a conversation</h2>
    <button type="button" class="x" data-close aria-label="Close">×</button></div>
  <div class="bd">
    <form class="tf" id="talk-form">
      <fieldset class="aud"><legend>I'm reaching out as</legend>{aud}</fieldset>
      <div class="two"><label class="f">Name<input name="name" required autocomplete="name"></label>
        <label class="f">Email<input name="email" type="email" required autocomplete="email"></label></div>
      <label class="f">University or organization<input name="org" autocomplete="organization"></label>
      <label class="f">What would you like to talk about?<textarea name="msg" rows="3" placeholder="A course, a book, a semester, a question…"></textarea></label>
      <div class="row-btns"><span class="fine">No commitment. Every program is different, so it starts with a conversation.</span>
        <button type="submit" class="abtn solid lg">Request a conversation</button></div>
    </form>
    <div class="done" id="talk-done" role="status" hidden></div>
  </div>
</dialog>'''


def join_dialog():
    roles = "".join(
        f'''<label class="role"><input type="radio" name="role" value="{r["id"]}"{" checked" if not i else ""}>
          <span><b>{E(r["name"])}</b><span class="who">{E(r["who"])}</span><ul>{"".join(f"<li>{E(g)}</li>" for g in r["gets"])}</ul>{f'<em>{E(r["note"])}</em>' if r.get("note") else ""}</span></label>'''
        for i, r in enumerate(K.ROLES))
    courses = "".join(f'<option value="{c["id"]}">{E(c["code"])} · {E(c["title"])}</option>' for c in K.COURSES)
    return f'''<dialog class="join" id="join" aria-labelledby="join-title">
  <div class="hd"><small id="join-kicker">Join {K.BRAND["name"]}</small><h2 id="join-title">Who are you joining as?</h2>
    <button type="button" class="x" data-close aria-label="Close">×</button></div>
  <div class="bd">
    <div class="jstep" data-step="role">
      <label class="chosen" {"hidden" if len(K.COURSES) < 2 else ""}>Course <select id="join-course">{courses}</select></label>
      <p class="chosen">Your role decides what you can open. You can ask to change it later.</p>
      <div class="roles">{roles}</div>
      <div class="row-btns"><span class="fine">Free · no payment details, ever</span><button type="button" class="abtn solid lg" data-next>Continue</button></div>
    </div>
    <div class="jstep" data-step="sign" hidden>
      <p class="chosen" id="join-summary"></p>
      <div class="providers">
        <button type="button" class="prov" data-provider="github">{ICON_GITHUB}Continue with GitHub</button>
        <button type="button" class="prov" data-provider="google">{ICON_GOOGLE}Continue with Google</button>
      </div>
      <p class="fine">We only receive your name, email, and profile picture, and use them only for your account. Instructor accounts are approved by hand; until then, an invite code opens the instructor's guide.</p>
      <div class="soon err" id="join-err" hidden role="alert"></div>
      <div class="soon" id="join-soon" hidden role="status"><b>Accounts open soon.</b> Sign-in arrives with the {K.BRAND["name"]} accounts service. Until then, everything here is open — no account needed. <a href="{K.COURSES[0]["page"]}">Start {E(K.COURSES[0]["code"])} now →</a></div>
      <div class="row-btns" style="margin-top:12px"><button type="button" class="back" data-back>← Back</button></div>
    </div>
  </div>
</dialog>''' + talk_dialog()


SHELL_JS = r"""
(function fitMenus() {
  // keep the language and narrator menus inside the screen: phones, long translations, either side of the button
  var SEL = '.lp-menu,.vp-menu', G = 12;
  function box(m) { return m.getBoundingClientRect(); }
  function fit(m) {
    m.classList.remove('flip'); m.style.transform = ''; m.style.maxHeight = '';
    if (m.hidden) return;
    var W = document.documentElement.clientWidth, H = window.innerHeight;
    m.style.maxWidth = (W - 2 * G) + 'px';
    var r = box(m), room = function (b) { return Math.min(b.bottom, H - G) - Math.max(b.top, G); };
    if (r.top < G || r.bottom > H - G) {
      m.classList.add('flip');
      if (room(box(m)) <= room(r)) m.classList.remove('flip');
      r = box(m);
      if (r.top < G) m.style.maxHeight = Math.max(120, r.bottom - G) + 'px';
      else if (r.bottom > H - G) m.style.maxHeight = Math.max(120, H - G - r.top) + 'px';
      r = box(m);
    }
    var dx = 0;
    if (r.right > W - G) dx = W - G - r.right;
    if (r.left + dx < G) dx = G - r.left;
    if (dx) m.style.transform = 'translateX(' + Math.round(dx) + 'px)';
  }
  function fitOpen() { Array.prototype.forEach.call(document.querySelectorAll(SEL), function (m) { if (!m.hidden) fit(m); }); }
  var pending = 0;
  function later() { cancelAnimationFrame(pending); pending = requestAnimationFrame(fitOpen); }
  var watch = window.MutationObserver && new MutationObserver(function (list) {
    list.forEach(function (x) { if (x.attributeName === 'hidden') fit(x.target); else later(); });
  });
  Array.prototype.forEach.call(document.querySelectorAll(SEL), function (m) {
    // 'hidden' = opened or closed; text changes = a translation arrived and the menu grew
    if (watch) watch.observe(m, { attributes: true, attributeFilter: ['hidden'], childList: true, characterData: true, subtree: true });
  });
  window.addEventListener('resize', later);
  window.addEventListener('orientationchange', later);
  window.aideationFitMenus = fitOpen;
})();

(function () {
  // language menu: English is the page; another choice loads Google's translator (only then) and remembers it on every page
  var KEY = 'aideation-lang', loaded = false;
  function get() { try { return localStorage.getItem(KEY) || 'en'; } catch (e) { return 'en'; } }
  function put(v) { try { localStorage.setItem(KEY, v); } catch (e) {} }
  function cookie(v) {
    var gone = ';expires=Thu, 01 Jan 1970 00:00:00 GMT', host = location.hostname;
    if (v === 'en') {
      document.cookie = 'googtrans=;path=/' + gone;
      if (host) document.cookie = 'googtrans=;path=/;domain=' + host + gone;
    } else document.cookie = 'googtrans=/en/' + v + ';path=/';
  }
  function mark(v) {
    Array.prototype.forEach.call(document.querySelectorAll('.lpick'), function (p) {
      p.querySelector('.lp-code').textContent = v === 'en' ? 'EN' : v.split('-')[0].toUpperCase();
      Array.prototype.forEach.call(p.querySelectorAll('[data-lang]'), function (b) {
        b.setAttribute('aria-pressed', String(b.getAttribute('data-lang') === v));
      });
    });
  }
  function engine(v) {
    var combo = document.querySelector('.goog-te-combo');
    if (combo) { combo.value = v; combo.dispatchEvent(new Event('change')); return; }
    if (loaded) return;
    loaded = true;
    var el = document.getElementById('gt-el');
    if (!el) { el = document.createElement('div'); el.id = 'gt-el'; document.body.appendChild(el); }
    window.aideationTranslate = function () {
      new google.translate.TranslateElement({ pageLanguage: 'en', autoDisplay: false }, 'gt-el');
    };
    var s = document.createElement('script');
    s.src = 'https://translate.google.com/translate_a/element.js?cb=aideationTranslate';
    s.async = true;
    document.head.appendChild(s);
  }
  function choose(v) {
    var was = get();
    put(v); mark(v); cookie(v);
    if (v === 'en') { if (was !== 'en' || loaded) location.reload(); return; }
    engine(v);
  }
  function closeLang() {
    Array.prototype.forEach.call(document.querySelectorAll('.lpick'), function (p) {
      p.querySelector('.lp-menu').hidden = true; p.querySelector('.lp-btn').setAttribute('aria-expanded', 'false');
    });
  }
  // code, commands and math read the same in every language
  Array.prototype.forEach.call(document.querySelectorAll('pre, code, kbd, .katex, .notranslate-auto'), function (n) { n.classList.add('notranslate'); });
  // the translator rewrites the tab title too; the brand name in it stays a name
  var T0 = document.title, SEP = /( · | \| )/, P0 = T0.split(SEP), tEl = document.querySelector('title');
  if (tEl && window.MutationObserver) new MutationObserver(function () {
    var p = document.title.split(SEP), fix = false;
    if (document.title === T0 || p.length !== P0.length) return;
    P0.forEach(function (s, i) { if (s === 'Aideation' && p[i] !== s) { p[i] = s; fix = true; } });
    if (fix) document.title = p.join('');
  }).observe(tEl, { childList: true, characterData: true, subtree: true });
  var start = get();
  mark(start);
  if (start !== 'en') { cookie(start); engine(start); }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('.lp-btn');
    if (b) {
      var m = b.parentNode.querySelector('.lp-menu'), open = m.hidden;
      closeLang(); m.hidden = !open; b.setAttribute('aria-expanded', String(open));
      return;
    }
    var l = e.target.closest('.lpick [data-lang]');
    if (l) { closeLang(); choose(l.getAttribute('data-lang')); return; }
    if (!e.target.closest('.lp-menu')) closeLang();
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeLang(); });
})();

(function () {
  // narrator picker: open/close its menu; a voice choice (handled by the page) closes it and updates the label
  function closeAll(except) {
    Array.prototype.forEach.call(document.querySelectorAll('.vpick'), function (p) {
      if (p === except) return;
      p.querySelector('.vp-menu').hidden = true; p.querySelector('.vp-btn').setAttribute('aria-expanded', 'false');
    });
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('.vp-btn');
    if (b) {
      var p = b.parentNode, m = p.querySelector('.vp-menu');
      closeAll(p); m.hidden = !m.hidden; b.setAttribute('aria-expanded', String(!m.hidden));
      return;
    }
    var v = e.target.closest('.vpick .voices button');
    if (v) {
      var name = v.textContent.trim();
      setTimeout(function () { Array.prototype.forEach.call(document.querySelectorAll('.vp-btn'), function (x) { x.title = x.ariaLabel = 'Narrator voice: ' + name; }); closeAll(); }, 0);
      return;
    }
    if (!e.target.closest('.vp-menu')) closeAll();
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeAll(); });
})();
(function () {
  var dlg = document.getElementById('join');
  if (!dlg) return;
  var api = (document.querySelector('meta[name="aideation-api"]') || {}).content || '';
  var steps = dlg.querySelectorAll('.jstep'), course = document.getElementById('join-course');
  var mode = 'join';
  function step(name) { Array.prototype.forEach.call(steps, function (s) { s.hidden = s.dataset.step !== name; }); }
  function role() { var r = dlg.querySelector('input[name=role]:checked'); return r ? r.value : 'explorer'; }
  function roleName() { var r = dlg.querySelector('input[name=role]:checked'); return r ? r.closest('.role').querySelector('b').textContent : ''; }
  function open(how, opts) {
    opts = opts || {};
    mode = how;
    document.getElementById('join-soon').hidden = true;
    var err = document.getElementById('join-err');
    err.hidden = !opts.error; err.textContent = opts.error || '';
    if (opts.course && course) course.value = opts.course;
    if (opts.role) { var r = dlg.querySelector('input[name=role][value="' + opts.role + '"]'); if (r) r.checked = true; }
    document.getElementById('join-kicker').textContent = how === 'login' ? 'Welcome back' : 'Join for free';
    if (how === 'login') {
      document.getElementById('join-title').textContent = 'Log in';
      document.getElementById('join-summary').textContent = 'Use the account you joined with.';
      dlg.querySelector('[data-back]').hidden = true;
      step('sign');
    } else {
      document.getElementById('join-title').textContent = 'Who are you joining as?';
      dlg.querySelector('[data-back]').hidden = false;
      step('role');
    }
    if (!dlg.open) dlg.showModal();
  }
  window.aideationJoin = open;
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-join]');
    if (!b) return;
    e.preventDefault();
    var other = document.querySelector('dialog[open]:not(#join)');
    if (other) other.close();
    open(b.dataset.join, { course: b.dataset.course, role: b.dataset.role });
  });
  dlg.querySelector('[data-next]').onclick = function () {
    document.getElementById('join-title').textContent = 'Create your account';
    var c = course ? course.options[course.selectedIndex].text : '';
    document.getElementById('join-summary').textContent = 'Joining ' + c + ' as ' + roleName() + '.';
    step('sign');
  };
  dlg.querySelector('[data-back]').onclick = function () { open('join'); };
  // Signed in: the account button replaces "Log in" and "Join"; a failed sign-in reopens Log in with the reason.
  var A = (window.Aideation || {}).auth, acct = document.getElementById('acct');
  function showAccount() {
    if (!A || !acct) return;
    var a = A.account(), joins = document.querySelectorAll('.anav [data-join]');
    Array.prototype.forEach.call(joins, function (b) { b.hidden = !!a; });
    acct.hidden = !a;
    if (a) {
      var name = a.name || a.email || 'Your account', first = name.split(/\s+/)[0];
      document.getElementById('acct-name').textContent = first;
      document.getElementById('acct-full').textContent = name;
      document.getElementById('acct-email').textContent = a.email || '';
      document.getElementById('acct-ini').textContent = first.charAt(0).toUpperCase();
      var img = document.getElementById('acct-img');
      if (a.avatar && /^https:\/\//.test(a.avatar)) { img.src = a.avatar; img.hidden = false; document.getElementById('acct-ini').hidden = true; }
      if (dlg.open) dlg.close();
    }
    var e = A.error();
    if (e) { A.clearError(); open('login', { error: e }); }
  }
  if (A) {
    A.on(showAccount);
    showAccount();
    var btn = document.getElementById('acct-btn'), menu = document.getElementById('acct-menu');
    btn.onclick = function () { menu.hidden = !menu.hidden; btn.setAttribute('aria-expanded', String(!menu.hidden)); };
    document.addEventListener('click', function (e) { if (!acct.contains(e.target)) { menu.hidden = true; btn.setAttribute('aria-expanded', 'false'); } });
    document.getElementById('acct-out').onclick = function () { menu.hidden = true; A.signOut(); };
  }
  dlg.querySelector('[data-close]').onclick = function () { dlg.close(); };
  dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); });
  Array.prototype.forEach.call(dlg.querySelectorAll('[data-provider]'), function (b) {
    b.onclick = function () {
      if (!api) { document.getElementById('join-soon').hidden = false; return; }
      var q = new URLSearchParams({ return_to: location.href.split('#')[0] });
      if (mode === 'join') { q.set('intent', 'signup'); q.set('role', role()); if (course) q.set('course', course.value); }
      location.href = api.replace(/\/$/, '') + '/auth/' + b.dataset.provider + '/start?' + q.toString();
    };
  });
})();
(function () {
  // count this visit (no cookies, nothing that identifies the visitor: see worker/src/stats.js); skipped for Do Not Track
  var api = (document.querySelector('meta[name="aideation-api"]') || {}).content || '';
  if (!api || navigator.doNotTrack === '1' || window.doNotTrack === '1' || navigator.globalPrivacyControl) return;
  try { navigator.sendBeacon(api.replace(/\/$/, '') + '/hit', JSON.stringify({ path: location.pathname })); } catch (e) {}
})();
(function () {
  // "Book a conversation": the API if deployed, else the booking page, else a drafted email, else "opens soon"
  var dlg = document.getElementById('talk');
  if (!dlg) return;
  var meta = function (n) { return (document.querySelector('meta[name="' + n + '"]') || {}).content || ''; };
  var form = document.getElementById('talk-form'), done = document.getElementById('talk-done');
  function open(aud) {
    form.hidden = false; done.hidden = true;
    if (aud) { var r = form.querySelector('input[name=aud][value="' + aud + '"]'); if (r) r.checked = true; }
    var other = document.querySelector('dialog[open]:not(#talk)');
    if (other) other.close();
    if (!dlg.open) dlg.showModal();
  }
  window.aideationTalk = open;
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-talk]');
    if (!b) return;
    e.preventDefault(); open(b.dataset.talk);
  });
  dlg.querySelector('[data-close]').onclick = function () { dlg.close(); };
  dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); });
  function finish(html) { form.hidden = true; done.innerHTML = html; done.hidden = false; }
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var f = new FormData(form), a = form.querySelector('input[name=aud]:checked');
    var note = { audience: f.get('aud'), about: a ? a.dataset.ask : '', name: f.get('name'), email: f.get('email'), org: f.get('org'), message: f.get('msg') };
    var api = meta('aideation-api'), book = meta('aideation-booking'), mail = meta('aideation-contact');
    if (api) {
      fetch(api.replace(/\/$/, '') + '/interest', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(note) })
        .then(function (r) { if (!r.ok) throw r; finish('<b>Thanks.</b> We’ll be in touch within a few business days.'); })
        .catch(function () { finish('<b>That didn’t go through.</b> Please try again in a moment.'); });
    } else if (book) {
      window.open(book, '_blank', 'noopener');
      finish('<b>Pick a time on the booking page that just opened.</b> If it didn’t open, <a href="' + book.replace(/"/g, '') + '" target="_blank" rel="noopener">open it here</a>.');
    } else if (mail) {
      var body = 'About: ' + note.about + '\nName: ' + note.name + '\nEmail: ' + note.email + '\nOrganization: ' + (note.org || '') + '\n\n' + (note.message || '');
      location.href = 'mailto:' + mail + '?subject=' + encodeURIComponent('Conversation with Aideation: ' + note.about) + '&body=' + encodeURIComponent(body);
      finish('<b>Your email app should open with the note ready to send.</b>');
    } else {
      finish('<b>Online booking opens soon.</b> Thanks for your interest. Scheduling arrives with the Aideation accounts service.');
    }
  });
})();
"""
