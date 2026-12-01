---
name: tech-digest-cards
description: Load this when posting the daily tech digest. It turns the day's stories into one scannable card with a headline, header photo, synopsis and source link per story.
---

# Tech digest cards

The digest is posted as one card the person scans on a phone: AI, Consumer and Maker tabs, each opening on a lead story with a big photo, then the rest as smaller bordered cards. Each story is one tap to its own page. Mark the day's top story `"lead": true`; its tab opens first.

## 1. Every word on a story comes from the page it links to

Read the page itself before writing its synopsis. One or two sentences, plain, exact on names, numbers and dates. The headline is a short factual line in your own words, not the outlet's. Link the first-party page when there is one (the company's post, the author's essay, the project's blog). When only a report exists, link it and mark it `"secondary": true`; the card labels it.

## 2. The photo is the page's own, or nothing

Use the story's og:image or the lead image on that same page, never a generated or stock picture, and never one from a different page. A video lead, a logo-only image or anything you are unsure of means no photo: the row simply goes without one. The app loads images only from a few public CDNs, so photos are rehosted in the public repo Hbara1/duetShopperPhotos and served through jsDelivr pinned to a commit. Never embed base64.

The container usually can't download from news hosts, so: open the image URL itself in your own browser, save a screenshot, and publish that file. `publish_digest_photos.py` trims the viewer backdrop, shrinks to 720 px, names files by a hash of their bytes (nothing names a story), commits "add photos" and prints pinned URLs.

## 3. One look for every day

The card uses system type, a 16px grid, flat bordered cards and theme variables, so it follows light and dark mode. Change the template in `build_digest_cards.py` once if the look needs to change; never restyle per post.

## How to build it

Scripts are in `tech-digest/` on branch `claude/tech-digest-photos` of Hbara1/duetShopperPhotos; run them from that clone, on that branch, so photos and the ledger commit there. Both need Pillow for photos (`python3 -m pip install Pillow`).

1. Clone Hbara1/duetShopperPhotos, check out `claude/tech-digest-photos`, then run
   `python3 publish_digest_photos.py --repo <clone> shot1.png shot2.png ...`
2. Write `digest-YYYY-MM-DD.json` in the shape the docstring of `build_digest_cards.py` gives (date; stories with section, headline, synopsis, url, optional secondary, image, lead). `sample-2026-12-01.json` is a worked example.
3. `python3 -I build_digest_cards.py digest-YYYY-MM-DD.json > widget.html`. Anything it drops (a bad url, an image not pinned to the repo) is named on stderr.
4. Post the output whole as `widget_code` with post_widget, family `visualize`, widget `show_widget`, with a one-line text stand-in such as "Today's tech digest: 7 stories."

## Dedupe ledger

`tech-digest/seen.json` on the same branch holds `{"items":[{"date","title","url"}],"lastRun"}`. Read it before picking stories: skip any url already in it, and use `lastRun` as the start of the freshness window (at most 36 hours back). Keep digest json and widget html outside the clone, because the photo script refuses a dirty clone. After posting, append today's stories, set `lastRun` to now (ISO 8601 with offset), drop items older than 14 days, then commit as "update ledger" and push to `claude/tech-digest-photos` (pull --rebase first; never force-push). If the push fails, say so in the post and carry on.
