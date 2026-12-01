#!/usr/bin/env python3
"""Publish digest header photos and print their pinned jsDelivr URLs.

Usage: python3 publish_digest_photos.py --repo /path/to/clone shot1.png [shot2.png ...]

Input is a browser screenshot of the story's own og:image (or lead image)
opened on its own, as the browser's image viewer shows it on a dark backdrop.
Each picture has that backdrop trimmed (one pass, matched to the corner pixel),
is shrunk to WIDTH px wide, saved as a JPEG and named by a short sha256 of its
bytes, so a file name never says what the story is. Files go in img/ of a local
clone of the public photo repo (Hbara1/duetShopperPhotos), are committed as
"add photos" and pushed to the clone's current branch. Never force-pushes.

Output (stdout) is JSON: {"commit": SHA, "photos": {source_path: url}}, with
each url pinned to the full commit SHA:
https://cdn.jsdelivr.net/gh/Hbara1/duetShopperPhotos@SHA/img/HASH.jpg

Needs Pillow (python3 -m pip install Pillow) and git with push access.
"""
import argparse
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time

WIDTH = 720
QUALITY = 78
REPO_SLUG = "Hbara1/duetShopperPhotos"
CDN = "https://cdn.jsdelivr.net/gh/{slug}@{sha}/img/{name}"


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], check=True,
                          capture_output=True, text=True).stdout.strip()


def prepare(path):
    from PIL import Image, ImageChops
    im = Image.open(path)
    im.load()
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        im = bg
    im = im.convert("RGB")
    edge = Image.new("RGB", im.size, im.getpixel((0, 0)))
    box = ImageChops.difference(im, edge).convert("L").point(
        lambda v: 255 if v > 8 else 0).getbbox()
    if box and (box[2] - box[0]) * (box[3] - box[1]) < im.size[0] * im.size[1]:
        im = im.crop(box)
    if im.size[0] > WIDTH:
        im = im.resize((WIDTH, round(im.size[1] * WIDTH / im.size[0])), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=QUALITY, optimize=True, progressive=True)
    return buf.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="local clone of the photo repo")
    ap.add_argument("photos", nargs="+")
    a = ap.parse_args()
    repo = os.path.abspath(a.repo)
    if git(repo, "status", "--porcelain"):
        raise SystemExit("The photo repo clone has uncommitted changes; clean it first.")
    os.makedirs(os.path.join(repo, "img"), exist_ok=True)

    names = {}
    for src in a.photos:
        data = prepare(src)
        name = hashlib.sha256(data).hexdigest()[:16] + ".jpg"
        dest = os.path.join(repo, "img", name)
        if not os.path.exists(dest):
            with open(dest, "wb") as f:
                f.write(data)
        names[src] = name
        sys.stderr.write(f"publish_digest_photos: {src} -> img/{name} ({len(data)} bytes)\n")

    git(repo, "add", "--", *[f"img/{n}" for n in names.values()])
    if git(repo, "diff", "--cached", "--name-only"):
        git(repo, "commit", "-q", "-m", "add photos")
        branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
        for attempt in range(4):
            try:
                git(repo, "-c", "push.negotiate=true", "push", "-q", "-u", "origin", branch)
                break
            except subprocess.CalledProcessError as e:
                if attempt == 3:
                    raise SystemExit(f"push failed: {e.stderr}")
                time.sleep(2 ** (attempt + 1))
    sha = git(repo, "rev-parse", "HEAD")
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise SystemExit(f"unexpected commit id {sha}")
    json.dump({"commit": sha,
               "photos": {s: CDN.format(slug=REPO_SLUG, sha=sha, name=n) for s, n in names.items()}},
              sys.stdout, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
