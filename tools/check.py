#!/usr/bin/env python3
"""Check the built site. Standard library only. Prints every problem and exits 1 if there is one.

    python3 tools/check.py                              the files
    python3 tools/check.py --url http://localhost:8788  also ask a running local server for every address
A service page needs at least 2 links from inside sentences on other pages (NEED_LINKS below).
"""
import html
import json
import pathlib
import re
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://sterlingblueconstruction.com"
NEED_LINKS = True

# Every address in the sitemap before the December 2026 redesign. They must answer forever.
OLD = """/ /commercial/ /services/commercial-handyman /services/commercial-door-repair /services/commercial-painting
/services/commercial-drywall-repair /services/ceiling-tile-replacement /services/commercial-flooring /services/commercial-restroom-repair
/services/commercial-pressure-washing /services/apartment-pressure-washing /commercial/property-managers /commercial/medical-dental-offices
/commercial/restaurants /commercial/retail-stores /commercial/vendor-information /services /services/deck-building /services/screen-porches
/services/crawl-space-encapsulation /services/crawl-space-insulation /services/crawl-space-repair /services/deck-repair /about /contact /blog/
/blog/best-time-build-deck-nc /blog/composite-vs-wood-decking /blog/crawl-space-encapsulation-signs /blog/crawl-space-vapor-barrier
/blog/deck-cost-raleigh-nc""".split()
REDIRECTS = {"/services/deck-repair": "/services/deck-replacement", "/services/crawl-space-repair": "/services/crawl-space-encapsulation"}

# Never on any page, in text, alt text, descriptions or labels for Google.
BANNED = [
    r"subcontract", r"\bsub crew", r"\bour subs\b", r"partner compan", r"third.party", r"specialist we hire", r"right trade", r"in.house",
    r"our own employees", r"line up (the|an) engineer", r"done by (a )?licensed", r"questions we get", r"\bre.?key", r"locksmith", r"landscape contractor", r"plumbing services", r"\bmonthly\b", r"\bquarterly\b", r"once a quarter", r"licensed (plumbers|electricians) (and|do)", r"goes to a licensed",  r"sort out the trades", r"\bfully licensed\b", r"licensed contractor", r"licensed and insured", r"we.re insured", r"we are insured",
    r"\bwe are licensed\b", r"we.re licensed", r"\bbonded\b", r"\bour (license|insurance)\b", r"years in business", r"years of experience", r"since (19|20)\d\d, we",
    r"guarantee", r"satisfaction", r"\b911\b", r"\btestimonial", r"five.star", r"5.star", r"top.rated", r"of our clients",
    r"charge to come out", r"\billustrations?\b", r"stock (photo|picture|image)", r"(sample|example) (photo|picture|image)", r"not our work",
    r"photos? (to come|coming)", r"our (recent|finished|completed) (work|deck|job)", r"use the chat", r"\blive chat\b", r"chat with us", r"junk.removal", r"\bwe have (built|fixed|installed|repaired|replaced)\b", r"we.ve (built|fixed|installed|repaired|replaced|done|seen)", r"our past", r"we are certified", r"handyman is a better", r"lorem ipsum", r"\{\{", r"\bundefined\b",
]
# Work we never offer. Allowed in a "not offered" list, or in a sentence listed here that says no or states a plain fact.
NOT_OFFERED = r"balcon|\brailings?\b|\bstairs?\b|\bwood repair\b|deck repair"
NOT_OFFERED_OK = ["we don't take on separate stair, railing or balcony jobs", "Exterior wood repair is not part of this service",
                  "Stair step crack", "like stairs",  # cracks in brick, not work on stairs
                  "stairwells", "Steps, railings and platforms", "we don't take on railings, stairs, balconies or rotted wood", "We don't build separate stairs, railings or balconies", "Occupied apartment balconies and patios"]
DASHES_OK = {"/blog/composite-vs-wood-decking"}  # its words are kept as they are
INDEXES = {"/", "/commercial/", "/services", "/areas", "/blog/"}

problems = []


def bad(page, text):
    problems.append(f"{page}: {text}")


class Page(HTMLParser):
    """Collects what the checks need, and the sentence around each link."""
    VOID = {"meta", "link", "img", "input", "br", "hr", "path", "rect", "circle", "polyline", "line"}

    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.stack, self.links, self.ids, self.assets, self.h1, self.images = [], [], [], [], 0, []
        self.meta, self.canon, self.title, self.ld, self.text, self.review, self.nots = {}, None, "", [], [], [], []
        self.blocks, self.titles = [], 0
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag not in self.VOID:
            self.stack.append((tag, a))
        if a.get("id"):
            self.ids.append(a["id"])
        if tag == "meta":
            self.meta.setdefault(a.get("name") or a.get("property") or "", []).append(a.get("content", ""))
        elif tag == "link":
            if a.get("rel") == "canonical":
                self.canon = a["href"]
            else:
                self.assets.append(a["href"])
        elif tag == "img":
            self.images.append(a)
            self.assets += [a.get("src", "")] + [s.split()[0] for s in a.get("srcset", "").split(",") if s.strip()]
        elif tag in ("script", "iframe", "source", "video"):
            self.assets += [a["src"]] if a.get("src") else []
        elif tag == "a":
            self.links.append([a.get("href", ""), "", None, self.where()])
        elif tag == "h1":
            self.h1 += 1
        elif tag == "title":
            self.titles += 1
        if tag in ("p", "li", "dd", "td"):
            self.blocks.append({"text": "", "links": []})
            self.stack[-1][1]["_block"] = self.blocks[-1]
        if tag == "a":
            block = next((s[1]["_block"] for s in reversed(self.stack) if "_block" in s[1]), None)
            if block is not None:
                block["links"].append(self.links[-1])
                self.links[-1][2] = block
        for key in ("alt", "aria-label", "title"):
            if a.get(key) and a.get("class") != "stars":
                self.text.append(a[key])

    def where(self):
        tags = {t for t, _ in self.stack}
        return "main" if "main" in tags and "nav" not in tags else "other"

    def handle_endtag(self, tag):
        while self.stack and tag not in self.VOID:
            if self.stack.pop()[0] == tag:
                break

    def handle_data(self, data):
        tags = [t for t, _ in self.stack]
        if "title" in tags and "svg" not in tags:
            self.title += data
        elif "script" in tags:
            if any(a.get("type") == "application/ld+json" for _, a in self.stack):
                self.ld.append(data)
        elif "style" not in tags:
            classes = " ".join(a.get("class") or "" for _, a in self.stack)
            (self.review if "reviews" in classes else self.nots if "nots" in classes else self.text).append(data)
            for _, a in self.stack:
                if "_block" in a:
                    a["_block"]["text"] += data
            if "a" in tags and self.links:
                self.links[-1][1] += data


def address(file):
    rel = file.relative_to(ROOT).as_posix()
    return "/" + (rel[:-10] if rel.endswith("index.html") else rel[:-5])


files = [f for f in sorted(ROOT.rglob("*.html")) if not {"tools", ".git", ".wrangler", "node_modules"} & set(f.relative_to(ROOT).parts)]
pages = {address(f): Page(f.read_text()) for f in files}
raw = {address(f): f.read_text() for f in files}
real = {p for p in pages if p != "/404"}

titles, descs, incoming, outgoing = {}, {}, {p: set() for p in real}, {}
for path, p in pages.items():
    title, desc = p.title.strip(), (p.meta.get("description") or [""])[0]
    for name, value, limit, seen in (("title", title, 60, titles), ("description", desc, 160, descs)):
        if not value:
            bad(path, f"no {name}")
        elif len(value) > limit:
            bad(path, f"{name} is {len(value)} characters, the limit is {limit}")
        if value in seen:
            bad(path, f"same {name} as {seen[value]}")
        seen[value] = path
    if p.titles != 1 or len(p.meta.get("description", [])) != 1:
        bad(path, "more than one title or description")
    if p.h1 != 1:
        bad(path, f"{p.h1} h1 headings")
    for i in {i for i in p.ids if p.ids.count(i) > 1}:
        bad(path, f"id {i} is used twice")
    if path == "/404":
        if "noindex" not in p.meta.get("robots", [""])[0]:
            bad(path, "should be noindex")
    else:
        if p.canon != SITE + path:
            bad(path, f"canonical is {p.canon}")
        if "robots" in p.meta:
            bad(path, "has a robots tag")
        for key in ("og:title", "og:description", "og:url", "og:image"):
            if key not in p.meta:
                bad(path, f"no {key}")
        share = p.meta.get("og:image", [""])[0].removeprefix(SITE + "/")
        if not (ROOT / share).is_file():
            bad(path, f"og:image {share} does not exist")
        kinds = set()
        if not p.ld:
            bad(path, "no JSON-LD")
        for block in p.ld:
            try:
                graph = json.loads(block)["@graph"]
            except (ValueError, KeyError) as err:
                bad(path, f"JSON-LD does not parse: {err}")
                continue
            kinds |= {g["@type"] for g in graph}
            if re.search(r"aggregateRating|ratingValue|\"Review\"", block, re.I):
                bad(path, "ratings or reviews in JSON-LD")
        need = {"GeneralContractor"} | ({"BreadcrumbList"} if path != "/" else set()) | ({"Article"} if path.startswith("/blog/") and path != "/blog/" else set())
        need |= {"Service"} if path.startswith("/services/") else set()
        if need - kinds:
            bad(path, f"JSON-LD is missing {', '.join(sorted(need - kinds))}")

    # links
    for href, text, block, where in p.links:
        if href.startswith(("tel:+19197047447", "https://", "http://")):
            if href.startswith(SITE):
                bad(path, f"write {href} without the domain")
            continue
        target, _, anchor = href.partition("#")
        target = target.split("?")[0] or path
        if target not in pages or target == "/404" != path:
            bad(path, f"broken link {href} ({text.strip()})")
            continue
        if anchor and anchor not in pages[target].ids:
            bad(path, f"link to {href}, but there is no #{anchor}")
        if where == "main" and path in real:
            outgoing.setdefault(path, set()).add(target)
            if block and path not in INDEXES and target != path:
                rest = block["text"]
                for other in block["links"]:
                    rest = rest.replace(other[1], " ", 1)
                if len(re.findall(r"\w+", rest)) >= 4:
                    incoming[target].add(path)

    # outside requests and missing files
    for src in p.assets:
        clean = src.split("?")[0]
        if not clean.startswith("/") or clean.startswith("//"):
            bad(path, f"loads something from outside: {src}")
        elif not (ROOT / clean.lstrip("/")).is_file():
            bad(path, f"missing file {src}")
    for img in p.images:
        if not (img.get("width") and img.get("height") and img.get("alt")):
            bad(path, f"picture without width, height or alt: {img.get('src')}")

    # words
    words = " ".join([title, desc] + p.text + p.nots)
    words = re.sub(r"\s+", " ", words + " " + " ".join(p.ld)).replace("’", "'")
    for pattern in BANNED:
        for m in re.finditer(pattern, words, re.I):
            bad(path, f'forbidden words: "...{words[max(0, m.start() - 30):m.end() + 30]}..."')
    offered = re.sub(r"\s+", " ", " ".join([title, desc] + p.text)).replace("’", "'")
    for ok in NOT_OFFERED_OK:
        offered = offered.replace(ok, "")
    for m in re.finditer(NOT_OFFERED, offered, re.I):
        bad(path, f'work we do not offer: "...{offered[max(0, m.start() - 40):m.end() + 40]}..."')
    if path not in DASHES_OK:
        for m in re.finditer("[—–]", words):
            bad(path, f'dash: "...{words[max(0, m.start() - 30):m.end() + 30]}..."')
    if re.search(r"(^|[^\d])(\(?919\)?[ .-]\d{3}[ .-]\d{4})", words):
        for m in re.finditer(r"\(?919\)?[ .-]\d{3}[ .-]\d{4}", words):
            if m[0] != "(919) 704-7447":
                bad(path, f"phone number written {m[0]}")

# style sheet and script
css = (ROOT / "css/site.css").read_text()
for url in re.findall(r"url\([\"']?([^)\"']+)", css):
    if not url.startswith(("/", "#")) or not (url.startswith("#") or (ROOT / url.lstrip("/")).is_file()):
        bad("css/site.css", f"loads {url}")
if "@import" in css:
    bad("css/site.css", "@import")
for m in re.findall(r"https?://[^'\"]+", (ROOT / "js/site.js").read_text()):
    bad("js/site.js", f"talks to {m}")

# reviews: word for word, or not there
file = ROOT / "tools/reviews.json"
rows = json.loads(file.read_text() or "[]") if file.exists() else []
home = html.unescape(raw["/"])
for r in rows:
    if f"<blockquote>{r['text']}</blockquote>" not in home or r["name"] not in home:
        bad("/", f"review by {r['name']} is not shown word for word")
if rows and "From Google" not in home or not rows and 'class="sec reviews' in home:
    bad("/", "the reviews section and tools/reviews.json do not agree")

# sitemap, robots, old addresses
listed = [u.removeprefix(SITE) for u in re.findall(r"<loc>(.*?)</loc>", (ROOT / "sitemap.xml").read_text())]
for p in real - set(listed):
    bad("sitemap.xml", f"{p} is missing")
for p in set(listed) - real:
    bad("sitemap.xml", f"{p} is not a page")
if len(listed) != len(set(listed)):
    bad("sitemap.xml", "an address is listed twice")
if f"Sitemap: {SITE}/sitemap.xml" not in (ROOT / "robots.txt").read_text():
    bad("robots.txt", "no sitemap line")
worker = (ROOT / "_worker.js").read_text()
for old in OLD:
    if old in REDIRECTS:
        if f'"{old}": "{REDIRECTS[old]}"' not in worker or REDIRECTS[old] not in real or old in real:
            bad(old, "must redirect to " + REDIRECTS[old])
    elif old not in real:
        bad(old, "was in the old sitemap and no longer answers")

# every page links out to three related pages
for p in real:
    if len(outgoing.get(p, set()) | {l[0] for l in pages[p].links if "nav" in raw[p] and l[0] in real and l[3] == "other" and f'<a class="link" href="{l[0]}"' in raw[p][raw[p].find("<main"):raw[p].find("</main>")]} - {p}) < 3 and p not in ("/contact", "/privacy"):
        bad(p, "links to fewer than three pages")

    block = re.search(r'<nav aria-labelledby="rel".*?</nav>', raw[p], re.S)
    if p not in INDEXES | {"/contact", "/privacy"} and not (block and 3 <= block[0].count("<a ") <= 5):
        bad(p, "the related block should have 3 to 5 links")

# links from inside sentences
services = sorted(p for p in real if p.startswith("/services/") or p in ("/crawl-space-encapsulation-cost", "/commercial/suite-make-ready"))
print("Links each service page gets from inside sentences on other pages:")
for p in sorted(services, key=lambda s: (len(incoming[s]), s)):
    n = len(incoming[p])
    print(f"  {n:2}  {p}{'   <-- under 2' if n < 2 else ''}")
    if n < 2 and (NEED_LINKS or "--need-links" in sys.argv):
        bad(p, f"gets {n} links from inside sentences, needs 2")

# a running server
if "--url" in sys.argv:
    base = sys.argv[sys.argv.index("--url") + 1].rstrip("/")
    if "sterlingblue" in base and "localhost" not in base:
        print("note: checking a public address, reading only")

    class Stay(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None

    opener = urllib.request.build_opener(Stay)

    def ask(path):
        try:
            r = opener.open(urllib.request.Request(base + path, headers={"User-Agent": "site-check"}), timeout=20)
            return r.status, r.headers
        except urllib.error.HTTPError as err:
            return err.code, err.headers
    for p in sorted(real | set(OLD)):
        code, head = ask(p)
        if p in REDIRECTS:
            if code != 301 or not head["Location"].endswith(REDIRECTS[p]):
                bad(p, f"answers {code} {head['Location']}, should be a 301")
        elif code != 200:
            bad(p, f"answers {code}")
    for p in ("/no-such-page", "/tools/build.py", "/tools/reviews.json", "/tools/pages/restaurants.txt"):
        code, _ = ask(p)
        if code != 404:
            bad(p, f"answers {code}, should be 404")
    print(f"asked {base} for {len(real | set(OLD)) + 4} addresses")

print(f"\n{len(real)} pages, {len(problems)} problems")
for p in problems:
    print("  " + p)
sys.exit(1 if problems else 0)
