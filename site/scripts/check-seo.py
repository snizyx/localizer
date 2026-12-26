#!/usr/bin/env python3
# Copyright (c) 2026 Snizyx Software LLC. All rights reserved.
# SPDX-License-Identifier: NCSA
"""Checks what search engines and link previews see on the built site.

    python3 site/scripts/check-seo.py   # after `npm run build` in site/

Every page in site/dist that may be indexed (no robots noindex; not the 404 page) needs a unique <title> of at
most 60 characters, a unique meta description of 50 to 160 characters, a canonical URL that is its own,
og:title, og:description, og:url, a summary_large_image Twitter card, and an og:image on locale.dev that
exists in dist with the size its og:image:width and og:image:height state. The sitemap lists exactly those
pages, and robots.txt points to it. Prints each problem and exits 1 when there are any.
"""

from __future__ import annotations

import re
import struct
import sys
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

SITE = "https://locale.dev"
DIST = Path(__file__).resolve().parents[1] / "dist"
SITEMAP_NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
TITLE_MAX = 60
DESCRIPTION = (50, 160)


class Head(HTMLParser):
    """The <title>, <meta> and <link> tags of a page's <head>."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title: str | None = None
        self.meta: dict[str, str] = {}
        self.links: dict[str, str] = {}
        self._in_title = False
        self._done = False

    def handle_starttag(self, tag, attrs):
        if self._done:
            return
        a = {k: v or "" for k, v in attrs}
        if tag == "title":
            self._in_title, self.title = True, ""
        elif tag == "meta" and ("name" in a or "property" in a):
            self.meta.setdefault(a.get("name") or a.get("property"), a.get("content", ""))
        elif tag == "link" and "rel" in a:
            self.links.setdefault(a["rel"], a.get("href", ""))
        elif tag == "body":
            self._done = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


def png_size(path: Path) -> tuple[int, int] | None:
    data = path.read_bytes()[:24]
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", data[16:24])


def sitemap_urls() -> set[str]:
    urls: set[str] = set()
    index = ElementTree.parse(DIST / "sitemap-index.xml")
    for loc in index.findall("sm:sitemap/sm:loc", SITEMAP_NS):
        part = DIST / loc.text.strip().removeprefix(SITE + "/")
        urls |= {u.text.strip() for u in ElementTree.parse(part).findall("sm:url/sm:loc", SITEMAP_NS)}
    return urls


def main() -> int:
    pages = sorted(p for p in DIST.rglob("*.html") if p.relative_to(DIST).parts[0] != "pagefind")
    if not pages:
        sys.exit(f"check-seo.py: no HTML under {DIST}; run `npm run build` in site/ first")
    problems: list[str] = []
    indexable: dict[str, Head] = {}
    for page in pages:
        rel = page.relative_to(DIST).as_posix()
        head = Head()
        head.feed(page.read_text(encoding="utf-8"))
        if rel == "404.html" or "noindex" in head.meta.get("robots", ""):
            continue
        url = f"{SITE}/{rel.removesuffix('index.html')}"
        indexable[url] = head

        def problem(message: str) -> None:
            problems.append(f"{rel}: {message}")

        title = (head.title or "").strip()
        if not title:
            problem("no <title>")
        elif len(title) > TITLE_MAX:
            problem(f"<title> has {len(title)} characters, more than {TITLE_MAX}: {title!r}")
        description = head.meta.get("description", "")
        if not DESCRIPTION[0] <= len(description) <= DESCRIPTION[1]:
            problem(f"meta description has {len(description)} characters, not {DESCRIPTION[0]}-{DESCRIPTION[1]}: {description!r}")
        if head.links.get("canonical") != url:
            problem(f"canonical is {head.links.get('canonical')!r}, not {url!r}")
        if head.meta.get("og:url") != url:
            problem(f"og:url is {head.meta.get('og:url')!r}, not {url!r}")
        for key in ("og:title", "og:description", "og:image:alt"):
            if not head.meta.get(key):
                problem(f"no {key}")
        if head.meta.get("twitter:card") != "summary_large_image":
            problem("twitter:card is not summary_large_image")
        image = head.meta.get("og:image", "")
        if not image.startswith(SITE + "/"):
            problem(f"og:image {image!r} is not on {SITE}")
        elif not (DIST / image.removeprefix(SITE + "/")).is_file():
            problem(f"og:image {image!r} is not in dist")
        else:
            size = png_size(DIST / image.removeprefix(SITE + "/"))
            stated = (head.meta.get("og:image:width"), head.meta.get("og:image:height"))
            if size is None or tuple(map(str, size)) != stated:
                problem(f"og:image is {size or 'not a PNG'}, but og:image:width/height say {stated}")

    for key, what in ((lambda h: (h.title or "").strip(), "title"), (lambda h: h.meta.get("description", ""), "description")):
        seen: dict[str, str] = {}
        for url, head in indexable.items():
            value = key(head)
            if value and value in seen:
                problems.append(f"{url}: same {what} as {seen[value]}: {value!r}")
            seen.setdefault(value, url)

    listed = sitemap_urls()
    for url in sorted(set(indexable) - listed):
        problems.append(f"{url}: indexable but not in the sitemap")
    for url in sorted(listed - set(indexable)):
        problems.append(f"{url}: in the sitemap but not an indexable page (noindex, or not built)")
    robots = (DIST / "robots.txt").read_text(encoding="utf-8") if (DIST / "robots.txt").is_file() else ""
    if not re.search(rf"^Sitemap: {re.escape(SITE)}/sitemap-index\.xml$", robots, re.M):
        problems.append("robots.txt does not point to the sitemap")

    for p in problems:
        print(p)
    print(f"{len(indexable)} indexable pages checked, {len(listed)} sitemap entries, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
