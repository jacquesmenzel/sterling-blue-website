#!/usr/bin/env python3
"""Build the site's shared parts and the commercial pages. Standard library only.

    python3 tools/build.py

1. tools/pages/*.txt        -> the 15 commercial pages (edit the .txt, never the built .html)
2. header, menu and footer  -> stamped into every page, so a menu change is made once, here
3. sitemap.xml              -> rebuilt; a page's date changes only when its content changes

Page source: "key: value" lines, "---", the body, "---", then Q:/A: pairs. In the body:
  === [kind] Heading   new section. kind: diagram, paper, split, fact (optional)
  - item / x item      included list / not included list
  1. Step | detail     numbered steps
  | a | b | c |        table, first row is the header
  <...>                raw HTML; anything else is a paragraph
A diagram or paper section that comes first is placed beside the page heading.

JOB PHOTOS: each page has a hidden <section class="job-photos">. The "photos:" line says what
proof belongs there. To use it, put real photos in /images/jobs/, add them as <figure> elements
in JOB_PHOTOS below, and the section appears. Only photos of our own work, with permission.
"""
import datetime
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://sterlingblueconstruction.com"
TEL, PHONE = "tel:+19197047447", "(919) 704-7447"
VERSION = "20261222c"
TOWNS = ["Raleigh", "Durham", "Cary", "Garner", "Clayton", "Apex", "Holly Springs",
         "Fuquay-Varina", "Wake Forest", "Knightdale"]
JOB_PHOTOS = {}  # {"/services/commercial-door-repair": '<figure><img ...><figcaption>...</figcaption></figure>'}

COMMERCIAL = [
    ("/services/commercial-handyman", "Small repairs"),
    ("/services/commercial-door-repair", "Doors"),
    ("/services/commercial-painting", "Painting"),
    ("/services/commercial-drywall-repair", "Drywall"),
    ("/services/ceiling-tile-replacement", "Ceiling tile"),
    ("/services/commercial-flooring", "Flooring"),
    ("/services/commercial-restroom-repair", "Restrooms"),
    ("/services/commercial-pressure-washing", "Pressure washing"),
    ("/services/apartment-pressure-washing", "Apartment washing"),
]
BUILDINGS = [
    ("/commercial/property-managers", "Property managers"),
    ("/commercial/medical-dental-offices", "Medical and dental"),
    ("/commercial/restaurants", "Restaurants"),
    ("/commercial/retail-stores", "Retail stores"),
    ("/commercial/vendor-information", "Vendor information"),
]
HOMES = [
    ("/services/deck-building", "Deck building"),
    ("/services/screen-porches", "Screen porches"),
    ("/services/crawl-space-encapsulation", "Crawl space encapsulation"),
    ("/services/crawl-space-insulation", "Crawl space insulation"),
    ("/services/crawl-space-repair", "Crawl space repair"),
]


def links(items, tag="a"):
    out = "".join(f'<a href="{u}">{t}</a>' for u, t in items)
    return out if tag == "a" else "".join(f'<li><a href="{u}">{t}</a></li>' for u, t in items)


PHONE_ICON = ('<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M6.6 10.8a15 15 0 0 0 6.6 6.6l2.2-2.2'
              'a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.57 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5'
              'a1 1 0 0 1 1 1c0 1.25.2 2.45.57 3.57a1 1 0 0 1-.25 1z"/></svg>')
LOGO = '<a href="/" class="logo"><span class="logo-icon">SB</span><span class="logo-text">Sterling Blue<small>Construction LLC</small></span></a>'

HEADER = f"""<!-- shared:header (built by tools/build.py) -->
  <a class="skip" href="#main">Skip to content</a>
  <header class="header" id="header">
    <div class="top-bar"><div class="container"><span>Licensed contractor. Raleigh, Garner and Clayton, NC</span><span>Monday to Friday, 8 am to 6 pm</span></div></div>
    <nav class="nav" aria-label="Main">
      {LOGO}
      <ul class="nav-links">
        <li class="nav-dropdown"><a href="/commercial/">For businesses and property managers</a>
          <div class="nav-dropdown-menu nav-wide"><div><b>Services</b>{links(COMMERCIAL)}</div><div><b>Your building</b>{links(BUILDINGS)}</div></div></li>
        <li class="nav-dropdown"><a href="/services">For homeowners</a>
          <div class="nav-dropdown-menu">{links(HOMES)}</div></li>
        <li><a href="/about">About</a></li>
        <li><a href="/contact">Contact</a></li>
      </ul>
      <a href="{TEL}" class="nav-phone">{PHONE_ICON}<span>{PHONE}</span></a>
      <button class="mobile-toggle" id="menuToggle" aria-expanded="false" aria-controls="mobileMenu">Menu</button>
    </nav>
  </header>
  <div class="mobile-menu" id="mobileMenu" role="dialog" aria-label="Menu">
    <button class="mobile-menu-close" data-menu-close>Close</button>
    <details open><summary>For businesses and property managers</summary><a href="/commercial/">All commercial services</a>{links(COMMERCIAL)}<hr>{links(BUILDINGS)}</details>
    <details><summary>For homeowners</summary><a href="/services">All home services</a>{links(HOMES)}</details>
    <a class="mm-top" href="/about">About</a><a class="mm-top" href="/contact">Contact</a><a class="mm-top" href="/blog/">Blog</a>
    <a class="btn btn-primary" href="{TEL}">Call {PHONE}</a>
  </div>
  <!-- /shared:header -->"""

FOOTER = f"""<!-- shared:footer (built by tools/build.py) -->
  <footer class="footer"><div class="container"><div class="footer-grid">
    <div class="footer-brand">{LOGO}<p>Building repairs for businesses and property managers. Decks, porches and crawl spaces for homeowners.</p>
      <ul class="footer-contact"><li><a href="{TEL}">{PHONE}</a></li><li>Raleigh, Garner and Clayton, NC</li><li>Monday to Friday, 8 am to 6 pm</li></ul></div>
    <div><h2>Business services</h2><ul>{links(COMMERCIAL, "li")}</ul></div>
    <div><h2>Your building</h2><ul><li><a href="/commercial/">Commercial services</a></li>{links(BUILDINGS, "li")}</ul></div>
    <div><h2>For homeowners</h2><ul>{links(HOMES, "li")}<li><a href="/blog/">Blog</a></li><li><a href="/about">About</a></li><li><a href="/contact">Contact</a></li></ul></div>
  </div><div class="footer-bottom">&copy; 2026 Sterling Blue Construction LLC</div></div></footer>
  <div class="floating-cta"><a href="{TEL}">{PHONE_ICON} Call {PHONE}</a></div>
  <!-- /shared:footer -->"""

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
         '  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&amp;family=Montserrat:wght@700;800&amp;display=swap" rel="stylesheet">')


def inline(t):
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)


def blocks(lines):
    """Turn the small page syntax into HTML."""
    out, i = [], 0

    def take(pred):
        nonlocal i
        got = []
        while i < len(lines) and pred(lines[i]):
            got.append(lines[i])
            i += 1
        return got

    while i < len(lines):
        s = lines[i]
        if not s.strip():
            i += 1
        elif s.startswith("- "):
            out.append('<ul class="ticks">' + "".join(f"<li>{inline(x[2:])}</li>" for x in take(lambda l: l.startswith("- "))) + "</ul>")
        elif s.startswith("x "):
            out.append('<ul class="nots">' + "".join(f"<li>{inline(x[2:])}</li>" for x in take(lambda l: l.startswith("x "))) + "</ul>")
        elif re.match(r"\d+\. ", s):
            items = []
            for x in take(lambda l: re.match(r"\d+\. ", l)):
                head, _, rest = re.sub(r"^\d+\. ", "", x).partition(" | ")
                items.append(f"<li><strong>{head}</strong> <span>{inline(rest)}</span></li>")
            out.append('<ol class="steps">' + "".join(items) + "</ol>")
        elif s.startswith("| "):
            rows = [[c.strip() for c in x.strip().strip("|").split("|")] for x in take(lambda l: l.startswith("| "))]
            head, body = rows[0], rows[1:]
            out.append('<div class="tbl"><table><thead><tr>' + "".join(f'<th scope="col">{c}</th>' for c in head) + "</tr></thead><tbody>"
                       + "".join("<tr>" + f'<th scope="row">{r[0]}</th>' + "".join(f'<td data-l="{h}">{c}</td>' for h, c in zip(head[1:], r[1:])) + "</tr>" for r in body)
                       + "</tbody></table></div>")
        elif s.startswith("<"):
            out.append(s)
            i += 1
        else:
            out.append(f"<p>{inline(s)}</p>")
            i += 1
    return "\n".join(out)


def parse(path):
    meta_txt, body, faq_txt = path.read_text().split("\n---\n")
    meta = dict(l.split(": ", 1) if ": " in l else (l.split(":")[0], "") for l in meta_txt.strip().splitlines())
    sections = []
    for line in body.strip().splitlines():
        m = re.match(r"=== (?:\[(\w+)\] )?(.+)", line)
        if m:
            sections.append((m[1] or "", m[2], []))
        else:
            sections[-1][2].append(line)
    faq = re.findall(r"^Q: (.+)\nA: (.+)$", faq_txt.strip(), re.M)
    assert faq_txt.count("Q: ") == len(faq), path
    return meta, sections, faq


def plain(t):
    return html.unescape(re.sub(r"<[^>]+>", "", t))


def request_panel(heading, text, service, page_type="service", audience="business"):
    return f"""<section class="request" id="request"><div class="wrap">
    <div class="request-copy"><h2>{heading}</h2><p>{text}</p></div>
    <div class="request-box" data-request-form data-service="{html.escape(service)}" data-page-type="{page_type}" data-audience="{audience}">
      <a class="btn btn-primary btn-big" href="{TEL}">{PHONE_ICON} Call {PHONE}</a>
      <p>Monday to Friday, 8 am to 6 pm. No answer? Leave your number, the address and the problem.</p>
    </div></div></section>"""


def schema(meta, faq):
    url, name = SITE + meta["path"], meta["crumb"]
    trail = [("Home", SITE + "/")]
    if meta["path"] != "/commercial/":
        trail.append(("Commercial", SITE + "/commercial/"))
    trail.append((name, url))
    graph = [{"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": n, "name": t, "item": u} for n, (t, u) in enumerate(trail, 1)]}]
    if meta["service"]:
        graph.append({"@type": "Service", "name": meta["service"], "url": url, "description": meta["desc"].split(" (919)")[0].rsplit(" Call", 1)[0],
                      "areaServed": [f"{t}, NC" for t in TOWNS] + ["Johnston County, NC"],
                      "provider": {"@type": "HomeAndConstructionBusiness", "@id": SITE + "/#business",
                                   "name": "Sterling Blue Construction LLC", "url": SITE + "/", "telephone": "+19197047447"}})
    graph.append({"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in faq]})
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, indent=1, ensure_ascii=False)


def page(meta, sections, faq):
    e = html.escape
    first = sections[0] if sections[0][0] in ("diagram", "paper") else None
    aside = f'<div class="hero-card kind-{first[0]}"><h2>{first[1]}</h2>{blocks(first[2])}</div>' if first else ""
    body = []
    for kind, head, lines in sections[1:] if first else sections:
        body.append(f'<section class="sec {("kind-" + kind) if kind else ""}"><div class="wrap"><h2>{head}</h2><div class="sec-body">\n{blocks(lines)}\n</div></div></section>')
    photos = JOB_PHOTOS.get(meta["path"], "")
    slot = f'<section class="sec job-photos"{"" if photos else " hidden"}><div class="wrap"><h2>From our jobs</h2><div class="sec-body">{photos}</div></div></section>'
    crumbs = '<a href="/">Home</a> <span aria-hidden="true">/</span> '
    if meta["path"] != "/commercial/":
        crumbs += '<a href="/commercial/">Commercial</a> <span aria-hidden="true">/</span> '
    qa = "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in faq)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <!-- Built from tools/pages by tools/build.py. Edit the source, not this file. -->
  <title>{e(meta["title"])}</title>
  <meta name="description" content="{e(meta["desc"])}">
  <link rel="canonical" href="{SITE}{meta["path"]}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{e(meta["title"])}">
  <meta property="og:description" content="{e(meta["desc"])}">
  <meta property="og:url" content="{SITE}{meta["path"]}">
  <meta property="og:site_name" content="Sterling Blue Construction LLC">
  {FONTS}
  <link rel="stylesheet" href="/css/style.css?v={VERSION}">
  <script type="application/ld+json">
{schema(meta, faq)}
  </script>
</head>
<body class="cp">
  {HEADER}
  <main id="main">
    <section class="cp-hero{"" if first else " cp-hero-solo"}"><div class="wrap">
      <div class="cp-hero-copy"><nav class="crumbs" aria-label="Breadcrumb">{crumbs}<span aria-current="page">{meta["crumb"]}</span></nav>
        <h1>{meta["h1"]}</h1>
        <p class="lede">{meta["lede"]}</p>
        <div class="cp-actions"><a class="btn btn-primary btn-big" href="{TEL}">{PHONE_ICON} Call {PHONE}</a><a class="textlink" href="#request">Request service</a></div></div>
      {aside}
    </div></section>
    {"".join(body)}
    {slot}
    <section class="sec faq"><div class="wrap"><h2>Questions we get</h2><div class="sec-body">{qa}</div></div></section>
    {request_panel(meta["req"], meta["reqtext"], meta["service"] or "Vendor setup", "vendor" if not meta["service"] else "service")}
  </main>
  {FOOTER}
  <script src="/js/site.js?v={VERSION}" defer></script>
</body>
</html>
"""


def stamp(text):
    """Put the shared header and footer into a hand-written page."""
    text = re.sub(r"<!-- shared:header.*?/shared:header -->", lambda m: HEADER, text, flags=re.S)
    text = re.sub(r"<!-- shared:footer.*?/shared:footer -->", lambda m: FOOTER, text, flags=re.S)
    text = re.sub(r'(/(?:css|js)/[\w.-]+\.(?:css|js))(?:\?v=[\w-]+)?"', rf'\1?v={VERSION}"', text)
    return text


def write(path, text):
    path.parent.mkdir(exist_ok=True)
    if not path.exists() or path.read_text() != text:
        path.write_text(text)


def sitemap(order):
    old = dict(re.findall(r"<loc>(.*?)</loc><lastmod>(.*?)</lastmod>", (ROOT / "sitemap.xml").read_text()))
    state_file = ROOT / "tools" / "content-hash.json"
    state = json.loads(state_file.read_text()) if state_file.exists() else {}
    import hashlib
    today, rows, new = datetime.date.today().isoformat(), [], {}
    for path, file in order:
        t = file.read_text()
        main = t[t.find("<main"):t.find("</main>")] if "<main" in t else t
        digest = hashlib.sha256(main.encode()).hexdigest()[:16]
        loc = SITE + path
        date = old[loc] if state.get(path) == digest and loc in old else today
        new[path] = digest
        rows.append(f"  <url><loc>{loc}</loc><lastmod>{date}</lastmod></url>")
    write(state_file, json.dumps(new, indent=1) + "\n")
    write(ROOT / "sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "\n".join(rows) + "\n</urlset>\n")


def file_for(path):
    return ROOT / ((path.strip("/") + "/index.html").lstrip("/") if path.endswith("/") else path.strip("/") + ".html")


def main():
    built = {}
    for src in sorted((ROOT / "tools" / "pages").glob("*.txt")):
        meta, sections, faq = parse(src)
        assert len(meta["title"]) <= 60, (src.name, "title", len(meta["title"]))
        assert len(meta["desc"]) <= 160, (src.name, "desc", len(meta["desc"]))
        built[meta["path"]] = page(meta, sections, faq)
    for path, text in built.items():
        write(file_for(path), text)
    by_hand = [p for p in ROOT.rglob("*.html") if ".git" not in p.parts and "tools" not in p.parts
               and p not in {file_for(x) for x in built}]
    for p in by_hand:
        write(p, stamp(p.read_text()))
    order = ["/", "/commercial/"] + [u for u, _ in COMMERCIAL + BUILDINGS] + ["/services"] + [u for u, _ in HOMES] + ["/about", "/contact", "/blog/"]
    order += ["/blog/" + p.stem for p in sorted((ROOT / "blog").glob("*.html")) if p.stem != "index"]
    assert set(built) <= set(order)
    sitemap([(u, file_for(u)) for u in order])
    print(f"built {len(built)} pages, stamped {len(by_hand)}")


if __name__ == "__main__":
    main()
