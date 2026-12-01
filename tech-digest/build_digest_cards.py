#!/usr/bin/env python3
"""Build the daily tech digest card (an HTML fragment for post_widget).

Usage: python3 build_digest_cards.py digest.json > widget.html

digest.json:
{
  "date": "2026-12-01",
  "stories": [
    {
      "section": "AI" | "Consumer" | "Maker",
      "headline": "short factual headline, in our own words",
      "synopsis": "one or two sentences, only from the page the url points to",
      "url": "https://... the page the synopsis came from",
      "secondary": true,            # optional: the url is a report, not the first party
      "image": "https://cdn.jsdelivr.net/gh/Hbara1/duetShopperPhotos@<sha>/img/<hash>.jpg",  # optional
      "lead": true                  # optional: lead of its tab; the first one marked opens first
    }
  ]
}

Stories sit under AI / Consumer / Maker tabs (CSS-only radio tabs, no
script). Each tab opens on its lead story with a full-width 16:9 photo; the
rest are smaller bordered cards with a photo on the right. The tab holding the
story marked lead (default: the first story) is open first. The whole card or row is one
link to the story's own page. A missing or broken photo simply leaves the photo
out. An image that is not a pinned jsDelivr URL from the photo repo, or a url
that is not plain https, is dropped and reported on stderr.

Post the output whole as widget_code in post_widget (family visualize, widget
show_widget). Restyle here, once, never per post.
"""
import datetime
import html
import json
import re
import secrets
import sys
from urllib.parse import urlsplit

SECTIONS = ["AI", "Consumer", "Maker"]
PHOTO_URL = re.compile(
    r"^https://cdn\.jsdelivr\.net/gh/Hbara1/duetShopperPhotos@[0-9a-f]{40}/img/[0-9a-f]{16}\.jpg$")

STYLE = """
.td{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--text-primary);max-width:560px}
.td *{box-sizing:border-box;margin:0}
.td a{color:inherit;text-decoration:none;display:block}
.td .hd{display:flex;justify-content:space-between;align-items:baseline;padding:0 0 12px}
.td .hd b{font-size:16px;font-weight:500}
.td .hd span{font-size:12px;color:var(--text-muted)}
.td .lead{border:0.5px solid var(--border);border-radius:12px;overflow:hidden;background:var(--surface-2)}
.td .lead .ph{aspect-ratio:16/9;background:var(--bg-neutral)}
.td .ph img{width:100%;height:100%;object-fit:cover;display:block}
.td .lead .tx{padding:16px}
.td .lead h3{font-size:17px;line-height:24px;font-weight:500}
.td .syn{font-size:14px;line-height:20px;color:var(--text-secondary);padding-top:4px}
.td .src{font-size:12px;line-height:16px;color:var(--text-muted);padding-top:8px;display:flex;align-items:center;gap:4px}
.td .src svg{width:12px;height:12px;flex:none}
.td .tabs{display:flex;border-bottom:0.5px solid var(--border);margin-bottom:16px}
.td .tabs label{flex:1;text-align:center;font-size:14px;line-height:20px;padding:8px 0 10px;color:var(--text-muted);cursor:pointer;border-bottom:2px solid transparent;margin-bottom:-0.5px}
.td .tabs label i{font-style:normal;font-size:12px;padding-left:4px}
.td input.tb{position:absolute;opacity:0;pointer-events:none}
.td .pn{display:none}
.td .row{display:flex;gap:12px;padding:12px;border:0.5px solid var(--border);border-radius:12px;background:var(--surface-2);margin-top:8px}
.td .row .tx{flex:1;min-width:0}
.td .row h3{font-size:15px;line-height:20px;font-weight:500}
.td .row .syn{font-size:13px;line-height:18px}
.td .row .ph{flex:none;width:96px;height:64px;border-radius:8px;overflow:hidden;background:var(--bg-neutral)}
.td a:active .tx h3{text-decoration:underline}
.td .sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
"""

ARROW = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
         '<path d="M12 6h-6a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6"/>'
         '<path d="M11 13l9-9"/><path d="M15 4h5v5"/></svg>')


def esc(s):
    return html.escape(str(s), quote=True)


def warn(msg):
    sys.stderr.write(f"build_digest_cards: {msg}\n")


def safe_url(u):
    p = urlsplit(u or "")
    if p.scheme != "https" or not p.netloc or "%" in u or ".." in u or any(c.isspace() for c in u):
        return None
    return u


def photo(s):
    u = s.get("image")
    if not u:
        return ""
    if not PHOTO_URL.match(u):
        warn(f"dropped image not on the pinned photo repo: {u}")
        return ""
    return f'<div class="ph"><img src="{esc(u)}" alt="" loading="lazy" onerror="this.parentNode.remove()"></div>'


def source(s, url):
    host = urlsplit(url).netloc.lower()
    host = host[4:] if host.startswith("www.") else host
    label = esc(host) + (" · secondary report" if s.get("secondary") else "")
    return f'<p class="src">{label}{ARROW}</p>'


def story(s, lead):
    url = safe_url(s.get("url"))
    if not url:
        warn(f"dropped story with an unusable url: {s.get('headline')!r}")
        return ""
    body = (f'<h3>{esc(s["headline"])}</h3><p class="syn">{esc(s["synopsis"])}</p>'
            + source(s, url))
    if lead:
        inner = (photo(s) + f'<div class="tx">{body}</div>')
        cls = "lead"
    else:
        inner = f'<div class="tx">{body}</div>' + photo(s)
        cls = "row"
    return f'<a class="{cls}" href="{esc(url)}" target="_blank" rel="noopener noreferrer">{inner}</a>'


def build(d):
    stories = [s for s in d["stories"] if s.get("section") in SECTIONS]
    for s in d["stories"]:
        if s.get("section") not in SECTIONS:
            warn(f"dropped story with unknown section {s.get('section')!r}")
    if not stories:
        raise SystemExit("no stories")
    top = next((s for s in stories if s.get("lead")), stories[0])
    day = datetime.date.fromisoformat(d["date"])
    when = f"{day:%a}, {day:%b} {day.day}"
    uid = "td" + secrets.token_hex(4)
    tabs, panels, css = [], [], []
    for i, sec in enumerate(SECTIONS):
        group = [s for s in stories if s["section"] == sec]
        if not group:
            continue
        lead = top if top in group else next((s for s in group if s.get("lead")), group[0])
        cards = [story(lead, True)] + [story(s, False) for s in group if s is not lead]
        tid = f"{uid}-{i}"
        checked = " checked" if top in group else ""
        tabs.append(f'<input class="tb" type="radio" name="{uid}" id="{tid}"{checked}>')
        panels.append((tid, sec, len(group), f'<div class="pn p{i}">' + "".join(c for c in cards if c) + "</div>"))
        css.append(f"#{tid}:checked~.tabs label[for={tid}]{{color:var(--text-primary);font-weight:500;"
                   f"border-bottom-color:var(--text-primary)}}#{tid}:checked~.pns .p{i}{{display:block}}"
                   f"#{tid}:focus-visible~.tabs label[for={tid}]{{outline:2px solid var(--text-accent);outline-offset:-2px}}")
    labels = "".join(f'<label for="{t}">{esc(sec)}<i>{n}</i></label>' for t, sec, n, _ in panels)
    style = STYLE.replace(".td", "#" + uid) + "".join(css)
    return "\n".join([
        f"<style>{style}</style>",
        f'<div class="td" id="{uid}">',
        f'<h2 class="sr">Tech digest for {esc(when)}: {len(stories)} stories</h2>',
        f'<div class="hd"><b>Tech digest</b><span>{esc(when)} · {len(stories)} stories</span></div>',
        *tabs,
        f'<div class="tabs">{labels}</div>',
        '<div class="pns">' + "".join(p for *_, p in panels) + "</div>",
        "</div>"])


if __name__ == "__main__":
    with open(sys.argv[1]) as f:
        sys.stdout.write(build(json.load(f)) + "\n")
