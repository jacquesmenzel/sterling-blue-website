#!/usr/bin/env python3
"""Build the whole site: every .html page, the menus and sitemap.xml. Standard library only.

    python3 tools/build.py      then      python3 tools/check.py

Never edit a built .html file. Edit its source:
  tools/pages/*.txt    simple service pages in the small format below
  tools/site/*.html    designed pages: "key: value" lines, "---", HTML, and optionally "---" and Q:/A: pairs

ADD A SERVICE PAGE: put the .txt in tools/pages, then add one line to a group in BUSINESS or HOME
below. That line puts it on the full index (/commercial/ or /services) and in sitemap.xml, gives it
the right colors, breadcrumb and form, and picks its related links from the same group. Add a new
group by adding a title and a list. The menus stay short on purpose: START and TRADES pick the commercial
pages in the menu, HOME_MENU the home pages. A listed page with no source file is left out
everywhere, and a link to a page that does not exist becomes plain text.

.txt format: "key: value" lines, "---", the body, "---", then Q:/A: pairs.
Keys: path crumb title desc h1 lede service req reqtext. Optional: photo (a name from PHOTOS),
related (up to 5 paths with commas; otherwise neighbors in its group). In the body:
  === [kind] Heading   new section. kind: diagram, paper, split, fact (optional)
  - item / x item      included list / not included list
  1. Step | detail     numbered steps
  | a | b | c |        table, first row is the header
  <...>                raw HTML; anything else is a paragraph
A diagram or paper section that comes first is placed beside the page heading.

In tools/site files (and in "key: value" lines) these also work:
  {{photo name|class|sizes|first}}   {{cta}}   {{closing}}   {{form}}   {{faq}}   {{related}}
  {{draw deck}} (deck, crawl, pond, suite)   {{reviews}}   {{business index}}   {{home index}}   {{towns}}   {{articles}}
  {{if /some/path}}shown when that page exists{{else}}shown when it does not{{end}}

REQUEST FORM: /request-form.json is the one switch for every page. false shows the call panel and _worker.js
refuses leads. Keep it true only while Sterling Blue has its own CRM account (STERLINGBLUE_TENANT_ID on the
server); without it the CRM would file these leads under another company.

REVIEWS: tools/reviews.json, a list of {name, date, stars, text}. Shown word for word on the home
page. No file or an empty list: no reviews section.
"""
import datetime
import hashlib
import html
import json
import pathlib
import re

import drawings

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://sterlingblueconstruction.com"
TEL, PHONE = "tel:+19197047447", "(919) 704-7447"

BUILDINGS = [
    ("/commercial/property-managers", "Property managers", "Several addresses, tenants to notify and an owner who wants photos."),
    ("/commercial/medical-dental-offices", "Medical and dental", "Work after the last patient, with dust kept out of treatment rooms."),
    ("/commercial/restaurants", "Restaurants", "Back doors, wall panels, floors and restrooms, between close and prep."),
    ("/commercial/retail-stores", "Retail stores", "Entrance trouble, fitting rooms and work orders from corporate."),
    ("/commercial/vendor-information", "Vendor information", "For the person who has to set us up before we can be paid."),
]
# (address, name in menus, line on the list page). These groups are the full lists on /commercial/ and /services.
REPAIRS = [
    ("/services/commercial-handyman", "Small repairs", "Shelves, blinds, hinges, trim and the odd jobs nobody has time for."),
    ("/services/commercial-door-repair", "Commercial door repair", "Closers, hinges, panic bars, latches and weatherstrip on swing doors."),
    ("/services/commercial-restroom-repair", "Restroom repair", "Partitions, stall latches, grab bars, dispensers and mirrors."),
    ("/services/storefront-glass-repair", "Storefront glass", "Cracked shop windows, broken door glass and foggy double panes replaced."),
    ("/services/commercial-overhead-door-repair", "Overhead and dock doors", "Roll up, sectional and dock doors that stick, drop or hang crooked."),
]
INSIDE = [
    ("/services/commercial-painting", "Commercial painting", "Walls, ceilings, doors and outside walls, in sections so you can stay open."),
    ("/services/commercial-carpet", "Commercial carpet", "Carpet and carpet tile replaced, patched, stretched and glued back down."),
    ("/services/commercial-flooring", "Commercial flooring", "Vinyl plank, vinyl tile, wall base and worn edges."),
    ("/services/commercial-drywall-repair", "Commercial drywall repair", "Holes, dents and leak damage, taken through to finished paint."),
    ("/services/ceiling-tile-replacement", "Ceiling tile", "Stained tile swapped for a match, sagging grid pulled level."),
    ("/services/drop-ceiling-installation", "Drop ceilings", "New grid and tile, laid out level."),
    ("/services/epoxy-floor-coating", "Epoxy floors", "Shop, kitchen and garage floors tested, ground and coated."),
]
TENANTS = [
    ("/services/apartment-turns", "Apartment turns", "Paint, patch, floors, doors and the punch list between tenants."),
    ("/commercial/suite-make-ready", "Suite make ready", "Empty offices and shops made ready to show."),
    ("/services/interior-demolition", "Interior demolition", "Old walls, ceilings and floors taken out, hauled off and swept."),
    ("/services/post-construction-cleaning", "Cleaning after construction", "Dust, stickers and specks cleared so the space is ready to hand over."),
]
SHELL = [
    ("/services/commercial-roof-repair", "Commercial roof repair", "Leaks, seams, flashing and drains on flat roofs, with photo care visits."),
    ("/services/commercial-pressure-washing", "Commercial pressure washing", "Entry walks, storefronts and dumpster pads."),
    ("/services/apartment-pressure-washing", "Apartment pressure washing", "Breezeways and walks, one building at a time."),
    ("/services/commercial-caulking-waterproofing", "Caulking and waterproofing", "Worn joints and window seals cut out and sealed again to keep rain out."),
    ("/services/commercial-window-cleaning", "Window cleaning", "Glass, frames and ledges on low buildings, once or on a schedule."),
    ("/services/restaurant-hood-cleaning", "Hood cleaning", "Hood, filters, duct and roof fan cleaned after close, with photos and records."),
]
GROUNDS = [
    ("/services/parking-lot-striping-repair", "Parking lots", "Potholes and cracks fixed first, then fresh lines and accessible spaces laid out right."),
    ("/services/concrete-trip-hazard-repair", "Concrete and trip hazards", "Raised edges ground, sunken slabs lifted, broken squares replaced."),
    ("/services/commercial-drainage", "Site drainage", "Standing water, clogged catch basins, short downspouts and washed out edges."),
    ("/services/commercial-fence-gate-repair", "Fences, gates and bollards", "Dumpster gates, chain link and steel posts repaired or set."),
    ("/services/playground-repair", "Playgrounds", "Mulch brought back to depth, and worn swings, bolts and panels replaced."),
    ("/services/erosion-control", "Erosion control", "Silt fence put in and repaired, and bare slopes covered."),
    ("/services/stormwater-pond-maintenance", "Stormwater ponds", "Banks cut, drains cleared and washouts fixed before the yearly report is due."),
]
BUSINESS = [
    ("Painting, carpet, floors and walls", INSIDE),
    ("Doors, restrooms and small repairs", REPAIRS),
    ("Roof, outside walls and washing", SHELL),
    ("Parking lots and grounds", GROUNDS),
    ("Between tenants", TENANTS),
]
# A plain line at the end of a group on /commercial/, for work that has no page.
GROUP_NOTE = {"Doors, restrooms and small repairs": "Clogged drains and worn parts such as flappers and washers. New pipes and water heaters are licensed plumbing work."}
HOME = [
    ("Roof, siding, windows and doors", [
        ("/services/roof-repair", "Roof repair", "Lost shingles, cracked pipe collars and loose flashing, shown in photos."),
        ("/services/roof-replacement", "Roof replacement", "The old shingles off, the wood under them checked, and a new roof on."),
        ("/services/siding-replacement", "Siding replacement", "Vinyl or fiber cement, with the wrap and flashing spelled out."),
        ("/services/window-replacement", "Window replacement", "Foggy, drafty or stuck windows, and which ones you can keep."),
        ("/services/door-installation", "Interior and exterior doors", "Front doors, patio doors and bedroom doors, hung so they close."),
        ("/services/gutter-cleaning-repair", "Gutter cleaning and repair", "Scooped, flushed and fastened, so the water ends up away from the house."),
        ("/services/garage-door-repair", "Garage door repair", "Broken springs, loose cables, noisy rollers and openers that quit."),
    ]),
    ("Decks and porches", [
        ("/services/deck-building", "Deck building", "New wood and composite decks, drawn, permitted and built for one price."),
        ("/services/screen-porches", "Screened porches", "Floor, roof and screens built as one job."),
        ("/services/deck-replacement", "Deck replacement", "The old one out, a new one in, on footings an inspector has looked at."),
    ]),
    ("Crawl space, foundation and attic", [
        ("/services/crawl-space-encapsulation", "Crawl space encapsulation", "We measure first, then seal, insulate and dry it, with the permit pulled. Three choices, side by side."),
        ("/crawl-space-encapsulation-cost", "Crawl space encapsulation cost", "The values on 309 local permits, by town, and what moves your price."),
        ("/services/crawl-space-insulation", "Crawl space insulation", "Under the floor or on the walls, and when each one is wrong."),
        ("/services/attic-insulation", "Attic insulation", "Leaks sealed first, then the depth your attic is missing."),
        ("/services/foundation-repair", "Foundation repair", "Cracks, leaning walls and sloping floors, starting with what moved."),
    ]),
    ("Renovations", [
        ("/services/home-renovation", "Home renovation", "Bedrooms, whole floors and whole houses, planned as one job."),
        ("/services/bathroom-remodeling", "Bathroom remodeling", "Tile, tubs and showers, with the waterproofing done right behind them."),
        ("/services/kitchen-remodeling", "Kitchen remodeling", "Cabinets, counters, floors and light, measured before anything comes down."),
        ("/services/flooring-installation", "Flooring installation", "Wood, vinyl, laminate and tile, after we check what is under it."),
    ]),
    ("Paint, drywall and small repairs", [
        ("/services/house-painting", "House painting", "Inside and outside, with every coat and color in writing."),
        ("/services/drywall-repair", "Drywall repair", "Holes, cracks and stains, once we know what caused them."),
        ("/services/water-damage-repair", "Water damage repair", "Wet walls, ceilings and floors after a leak, and what has to come out."),
        ("/services/popcorn-ceiling-removal", "Popcorn ceiling removal", "Tested first, then scraped, skimmed or covered."),
        ("/services/handyman", "Handyman", "Shelves, sticking doors, blinds and caulk, all in one visit."),
    ]),
    ("Driveway and yard", [
        ("/services/concrete-driveways-patios", "Driveways and patios", "Concrete with the base, the slope and the joints planned first."),
        ("/services/house-pressure-washing", "House pressure washing", "Siding, driveways and patios, each at its own pressure."),
        ("/services/fence-installation", "Fence installation", "New wood, vinyl, aluminum and chain link, with the height rules checked."),
        ("/services/yard-drainage", "Yard drainage", "Downspouts, grading and French drains, in that order."),
        ("/services/stump-grinding", "Stump grinding", "Ground below the grass, with the chips hauled off if you want."),
    ]),
]
HOME_PHOTO = {"Roof, siding, windows and doors": "raleigh-street", "Decks and porches": "deck-yard", "Crawl space, foundation and attic": "crawl-space", "Renovations": "vacant-unit"}

# Menus. The names come from the lists above.
_ROW = {r[0]: r for _, rows in BUSINESS + HOME for r in rows}
START = [_ROW[p] for p in ("/services/commercial-painting", "/services/commercial-carpet", "/services/commercial-flooring", "/services/commercial-drywall-repair",
                           "/services/commercial-door-repair", "/services/commercial-handyman", "/services/commercial-restroom-repair", "/services/commercial-roof-repair")]
TRADES = [_ROW[p] for p in ("/services/parking-lot-striping-repair", "/services/concrete-trip-hazard-repair", "/services/ceiling-tile-replacement", "/services/storefront-glass-repair",
                            "/services/commercial-pressure-washing", "/services/apartment-turns", "/commercial/suite-make-ready")]  # header() adds "All commercial services" to this column
BUSINESS_MENU = [("Repairs and maintenance", START), ("More services", TRADES), ("Your building", BUILDINGS)]
HOME_MENU = ["/services/roof-repair", "/services/roof-replacement", "/services/deck-building", "/services/screen-porches", "/services/crawl-space-encapsulation",
             "/services/home-renovation", "/services/house-painting", "/services/drywall-repair", "/services/window-replacement", "/services/siding-replacement"]

# A town becomes a link on the day its page exists. Until then it is plain text.
AREAS = [("/areas/raleigh-nc", "Raleigh"), ("/areas/durham-nc", "Durham"), ("/areas/cary-nc", "Cary"),
         ("/areas/wake-forest-nc", "Wake Forest"), ("/areas/apex-nc", "Apex"), ("/areas/garner-nc", "Garner"),
         ("/areas/holly-springs-nc", "Holly Springs"), ("/areas/clayton-nc", "Clayton")]
OTHER = [("/", "Home"), ("/commercial/", "Commercial services"), ("/services", "Residential services"),
         ("/areas", "Towns we serve"),
         ("/about", "About"), ("/contact", "Request service"), ("/privacy", "Privacy"), ("/blog/", "Articles"),
         ("/blog/deck-cost-raleigh-nc", "Deck cost guide"), ("/blog/composite-vs-wood-decking", "Composite vs wood decking"),
         ("/blog/best-time-build-deck-nc", "Best time to build a deck"),
         ("/blog/crawl-space-encapsulation-signs", "Signs a crawl space needs work"),
         ("/blog/crawl-space-vapor-barrier", "Vapor barrier guide")]

LISTS = [rows for _, rows in BUSINESS] + [BUILDINGS] + [rows for _, rows in HOME] + [AREAS, OTHER]
NAMES = {row[0]: row[1] for group in LISTS for row in group}
TOWNS = [n for _, n in AREAS]
HOME_PATHS = {row[0] for _, rows in HOME for row in rows}

# Shown as links near the end of a page. A page not listed here gets the next pages in its group.
RELATED = {
    "/services/commercial-door-repair": ["/services/commercial-handyman", "/services/apartment-turns", "/commercial/retail-stores", "/commercial/restaurants"],
    "/services/commercial-painting": ["/services/commercial-carpet", "/services/commercial-drywall-repair", "/services/apartment-turns", "/commercial/suite-make-ready"],
    "/services/commercial-drywall-repair": ["/services/commercial-painting", "/services/ceiling-tile-replacement", "/services/apartment-turns", "/commercial/suite-make-ready"],
    "/services/ceiling-tile-replacement": ["/services/commercial-drywall-repair", "/commercial/suite-make-ready", "/commercial/medical-dental-offices", "/areas/cary-nc"],
    "/services/commercial-flooring": ["/services/commercial-carpet", "/services/commercial-painting", "/services/apartment-turns", "/commercial/suite-make-ready", "/commercial/medical-dental-offices"],
    "/services/commercial-restroom-repair": ["/services/commercial-handyman", "/commercial/restaurants", "/services/commercial-door-repair", "/commercial/property-managers"],
    "/services/commercial-pressure-washing": ["/services/apartment-pressure-washing", "/commercial/retail-stores", "/commercial/restaurants", "/areas/raleigh-nc"],
    "/services/apartment-pressure-washing": ["/services/apartment-turns", "/services/commercial-pressure-washing", "/commercial/property-managers", "/areas/durham-nc"],
    "/commercial/property-managers": ["/services/apartment-turns", "/commercial/vendor-information", "/services/commercial-handyman", "/services/apartment-pressure-washing"],
    "/commercial/medical-dental-offices": ["/services/commercial-flooring", "/services/ceiling-tile-replacement", "/services/commercial-painting", "/commercial/suite-make-ready"],
    "/commercial/restaurants": ["/services/restaurant-hood-cleaning", "/services/commercial-door-repair", "/services/commercial-restroom-repair", "/services/commercial-pressure-washing", "/commercial/vendor-information"],
    "/commercial/retail-stores": ["/services/commercial-painting", "/services/commercial-carpet", "/services/commercial-door-repair", "/commercial/vendor-information"],
    "/services/stormwater-pond-maintenance": ["/services/erosion-control", "/commercial/property-managers", "/services/parking-lot-striping-repair", "/areas/raleigh-nc", "/areas/durham-nc"],
    "/services/parking-lot-striping-repair": ["/services/commercial-pressure-washing", "/services/stormwater-pond-maintenance", "/commercial/retail-stores", "/commercial/property-managers"],
    "/services/interior-demolition": ["/commercial/suite-make-ready", "/services/commercial-drywall-repair", "/services/ceiling-tile-replacement", "/commercial/restaurants"],
    "/services/playground-repair": ["/services/commercial-handyman", "/services/erosion-control", "/services/commercial-pressure-washing", "/commercial/property-managers"],
    "/services/commercial-roof-repair": ["/services/commercial-caulking-waterproofing", "/services/ceiling-tile-replacement", "/services/commercial-drywall-repair", "/commercial/property-managers"],
    "/services/restaurant-hood-cleaning": ["/commercial/restaurants", "/services/commercial-roof-repair", "/services/commercial-pressure-washing", "/commercial/vendor-information"],
    "/services/erosion-control": ["/services/stormwater-pond-maintenance", "/services/parking-lot-striping-repair", "/commercial/property-managers", "/commercial/vendor-information"],
    "/services/commercial-caulking-waterproofing": ["/services/commercial-roof-repair", "/services/commercial-door-repair", "/services/commercial-painting", "/commercial/property-managers"],
    "/services/commercial-overhead-door-repair": ["/services/commercial-door-repair", "/services/commercial-fence-gate-repair", "/services/concrete-trip-hazard-repair", "/services/storefront-glass-repair"],
    "/services/storefront-glass-repair": ["/services/commercial-door-repair", "/services/commercial-window-cleaning", "/services/commercial-caulking-waterproofing", "/commercial/retail-stores"],
    "/services/commercial-window-cleaning": ["/services/commercial-pressure-washing", "/services/storefront-glass-repair", "/services/post-construction-cleaning", "/commercial/retail-stores"],
    "/services/post-construction-cleaning": ["/services/commercial-window-cleaning", "/services/interior-demolition", "/commercial/suite-make-ready", "/services/apartment-turns"],
    "/services/epoxy-floor-coating": ["/services/commercial-flooring", "/services/concrete-trip-hazard-repair", "/commercial/restaurants", "/services/commercial-overhead-door-repair"],
    "/services/drop-ceiling-installation": ["/services/ceiling-tile-replacement", "/services/commercial-drywall-repair", "/services/interior-demolition", "/commercial/suite-make-ready"],
    "/services/commercial-fence-gate-repair": ["/services/parking-lot-striping-repair", "/services/concrete-trip-hazard-repair", "/services/commercial-overhead-door-repair", "/commercial/property-managers"],
    "/services/concrete-trip-hazard-repair": ["/services/parking-lot-striping-repair", "/services/commercial-fence-gate-repair", "/services/erosion-control", "/commercial/property-managers"],
    "/services/handyman": ["/services/drywall-repair", "/services/house-painting", "/services/popcorn-ceiling-removal", "/services/window-replacement"],
    "/services/drywall-repair": ["/services/house-painting", "/services/popcorn-ceiling-removal", "/services/roof-repair", "/services/handyman"],
    "/services/house-painting": ["/services/drywall-repair", "/services/popcorn-ceiling-removal", "/services/siding-replacement", "/services/house-pressure-washing"],
    "/services/popcorn-ceiling-removal": ["/services/drywall-repair", "/services/house-painting", "/services/attic-insulation", "/services/flooring-installation"],
    "/services/flooring-installation": ["/services/kitchen-remodeling", "/services/bathroom-remodeling", "/services/house-painting", "/services/crawl-space-insulation"],
    "/services/kitchen-remodeling": ["/services/bathroom-remodeling", "/services/flooring-installation", "/services/drywall-repair", "/services/house-painting"],
    "/services/bathroom-remodeling": ["/services/kitchen-remodeling", "/services/flooring-installation", "/services/drywall-repair", "/services/handyman"],
    "/services/attic-insulation": ["/services/crawl-space-insulation", "/services/roof-repair", "/services/window-replacement", "/services/popcorn-ceiling-removal"],
    "/services/roof-repair": ["/services/gutter-cleaning-repair", "/services/siding-replacement", "/services/attic-insulation", "/services/drywall-repair"],
    "/services/gutter-cleaning-repair": ["/services/roof-repair", "/services/yard-drainage", "/services/house-pressure-washing", "/services/crawl-space-encapsulation"],
    "/services/siding-replacement": ["/services/window-replacement", "/services/house-painting", "/services/gutter-cleaning-repair", "/services/house-pressure-washing"],
    "/services/window-replacement": ["/services/siding-replacement", "/services/attic-insulation", "/services/house-painting", "/services/handyman"],
    "/services/house-pressure-washing": ["/services/house-painting", "/services/gutter-cleaning-repair", "/services/siding-replacement", "/services/concrete-driveways-patios"],
    "/services/concrete-driveways-patios": ["/services/yard-drainage", "/services/deck-building", "/services/screen-porches", "/services/stump-grinding"],
    "/services/fence-installation": ["/services/stump-grinding", "/services/deck-building", "/services/yard-drainage", "/services/concrete-driveways-patios"],
    "/services/yard-drainage": ["/services/gutter-cleaning-repair", "/services/crawl-space-encapsulation", "/services/concrete-driveways-patios", "/services/erosion-control"],
    "/services/foundation-repair": ["/services/crawl-space-encapsulation", "/services/yard-drainage", "/services/gutter-cleaning-repair", "/services/drywall-repair"],
    "/services/water-damage-repair": ["/services/drywall-repair", "/services/roof-repair", "/services/flooring-installation", "/services/house-painting"],
    "/services/garage-door-repair": ["/services/door-installation", "/services/handyman", "/services/concrete-driveways-patios", "/services/epoxy-floor-coating"],
    "/services/stump-grinding": ["/services/fence-installation", "/services/concrete-driveways-patios", "/services/yard-drainage", "/services/deck-building"],
    "/services/commercial-carpet": ["/services/commercial-flooring", "/services/commercial-painting", "/services/apartment-turns", "/commercial/suite-make-ready", "/commercial/retail-stores"],
    "/services/commercial-drainage": ["/services/parking-lot-striping-repair", "/services/erosion-control", "/services/concrete-trip-hazard-repair", "/commercial/property-managers"],
    "/commercial/vendor-information": ["/commercial/", "/commercial/property-managers", "/commercial/retail-stores", "/services/commercial-handyman"],
}

PHOTOS = {  # name: what is in the picture
    "brick-row": "One story brick building with glass storefront doors and a ladder standing by one of them",
    "ceiling-tile": "Gloved hands lifting a white ceiling tile into its metal grid",
    "chalk-line": "Blue chalk line across pine deck boards beside a red chalk reel",
    "crawl-space": "Closed crawl space with a white liner on the ground and walls and a dehumidifier",
    "deck-yard": "Low deck with a table and chairs behind a brick house",
    "door-closer": "Gloved hands turning a screw on a metal door closer",
    "pond-bank": "Stormwater pond with a grass bank and a concrete outlet beside a parking lot",
    "pressure-wash": "Concrete walk being pressure washed, half dark and half clean",
    "raleigh-street": "Street of brick houses under tall pines",
    "screened-porch": "Screened porch with wicker chairs, looking out at trees",
    "vacant-unit": "Empty painted room with a paint tray on a drop cloth",
}
PHOTO_FOR = {  # pictures for the .txt pages; a "photo:" line in the .txt does the same
    "/services/commercial-door-repair": "door-closer", "/services/ceiling-tile-replacement": "ceiling-tile",
    "/services/commercial-pressure-washing": "pressure-wash", "/services/apartment-pressure-washing": "pressure-wash",
    "/services/commercial-painting": "vacant-unit", "/services/commercial-flooring": "vacant-unit",
    "/services/stormwater-pond-maintenance": "pond-bank", "/services/erosion-control": "pond-bank",
    "/services/commercial-roof-repair": "brick-row", "/services/parking-lot-striping-repair": "brick-row",
    "/services/storefront-glass-repair": "brick-row",
    "/services/commercial-window-cleaning": "brick-row",
    "/services/post-construction-cleaning": "vacant-unit",
    "/services/drop-ceiling-installation": "ceiling-tile",
    "/services/concrete-trip-hazard-repair": "pressure-wash",
    "/services/drywall-repair": "vacant-unit",
    "/services/house-painting": "vacant-unit",
    "/services/flooring-installation": "vacant-unit",
    "/services/window-replacement": "vacant-unit",
    "/services/roof-repair": "raleigh-street",
    "/services/gutter-cleaning-repair": "raleigh-street",
    "/services/house-pressure-washing": "pressure-wash",
    "/services/fence-installation": "deck-yard",
    "/services/interior-demolition": "vacant-unit", "/services/commercial-drainage": "pond-bank",
    "/services/commercial-caulking-waterproofing": "brick-row",
    "/commercial/property-managers": "brick-row", "/commercial/retail-stores": "brick-row",
}


# ---------------------------------------------------------------- small pieces

def smart(text):
    """Curly quotes in visible text. Tags, scripts, drawings and reviews are left alone."""
    out, skip = [], None
    for part in re.split(r"(<[^>]+>)", text):
        if part.startswith("<"):
            tag = re.match(r"</?(\w+)", part)
            name = tag[1].lower() if tag else ""
            if skip:
                if part.startswith("</") and name == skip:
                    skip = None
            elif name in ("script", "style", "blockquote") and not part.startswith("</"):
                skip = name
        elif not skip:
            part = re.sub(r'(^|[\s(\[])"', r"\1“", part).replace('"', "”")
            part = re.sub(r"(^|[\s(\[“])'", r"\1‘", part).replace("'", "’")
        out.append(part)
    return "".join(out)


def tel(label="Call "):
    return f'{label}<span class="nb">{PHONE}</span>'


CTA = f'<div class="cta"><a class="btn" href="/contact">Book a free walkthrough</a><a class="btn btn-line" href="{TEL}"><span>{tel()}</span></a></div>'


def photo(name, cls="", sizes="", first=""):
    small = "" if "|" in sizes else sizes
    # Phones are told a little less than the full width: the same look at half the download.
    sizes = small or "(min-width:1024px) 50vw, 70vw"
    srcset = ", ".join(f"/images/{name}-{w}.webp {w}w" for w in (480, 800, 1200, 1536))
    load = 'fetchpriority="high"' if first == "first" else 'decoding="async"' if first == "eager" else 'loading="lazy" decoding="async"'
    return (f'<div class="photo {cls}"><img src="/images/{name}-1200.webp" srcset="{srcset}" sizes="{sizes}" '
            f'width="1536" height="1024" alt="{PHOTOS[name]}" {load}></div>')


def request_box(meta):
    return (f'<div class="request-box" data-request-form data-service="{html.escape(meta.get("service") or meta.get("formservice") or "General request")}" '
            f'data-page-type="{meta.get("page_type", "service")}" data-audience="{meta["kind"]}">'
            f'<div class="call-panel"><a class="btn btn-big" href="{TEL}"><span>{tel()}</span></a>'
            f'<p>Monday to Friday, 8 am to 6 pm. No answer? Leave your number, the address and the problem.</p></div></div>')


def closing(meta):
    heading, text = meta.get("req", "Request service"), meta.get("reqtext", "")
    return (f'<section id="request" class="sec {"b-pine" if meta["kind"] == "home" else "b-steel"}"><div class="wrap g c48"><div><h2 class="display h2">{heading}</h2>'
            + (f'<p class="mt4">{text}</p>' if text else "")
            + f'<p class="mt4"><a class="link" href="{TEL}">{tel()}</a>. Monday to Friday, 8 am to 6 pm. Closed Saturday and Sunday.</p></div>'
            + f"{request_box(meta)}</div></section>")


def questions(title, faq):
    rows = "".join(f"<div><dt>{q}</dt><dd>{a}</dd></div>" for q, a in faq)
    return f'<section class="sec faq"><div class="wrap"><h2 class="display h2">{title}</h2><dl>{rows}</dl></div></section>'


def neighbors(path):
    for _, rows in BUSINESS + HOME:
        paths = [r[0] for r in rows if r[0] in EXIST]
        if path in paths:
            n = paths.index(path)
            near = paths[n + 1:] + paths[:n]
            if len(near) < 3:  # a small group borrows from the main pages of its side
                near += [p for p in (HOME_MENU if path in HOME_PATHS else [r[0] for r in START]) if p in EXIST and p not in near + [path]]
            return near[:3] + ["/services" if path in HOME_PATHS else "/commercial/"]
    return ["/commercial/", "/services", "/contact"]


def related(meta):
    paths = [p.strip() for p in meta["related"].split(",")] if meta.get("related") else RELATED.get(meta["path"]) or neighbors(meta["path"])
    paths = [p for p in paths if p in EXIST and p != meta["path"]][:5]
    items = "".join(f'<li><a class="link" href="{p}">{NAMES[p]}</a></li>' for p in paths)
    return f'<nav aria-labelledby="rel" class="related {"b-pine-l" if meta["kind"] == "home" else "b-steel-l"}"><div class="wrap"><h2 id="rel">Related pages</h2><ul>{items}</ul></div></nav>'


def crumbs(meta):
    up = parent_of(meta["path"])
    trail = [("/", "Home")] + ([(up, NAMES[up])] if up else [])
    links = "".join(f'<li><a href="{u}">{n}</a></li>' for u, n in trail)
    return f'<nav class="crumbs" aria-label="Breadcrumb"><ol>{links}<li aria-current="page">{NAMES[meta["path"]]}</li></ol></nav>'


def reviews():
    file = ROOT / "tools" / "reviews.json"
    rows = json.loads(file.read_text() or "[]") if file.exists() else []
    if not rows:
        return ""
    out = ""
    for r in rows:
        day = datetime.date.fromisoformat(r["date"])
        stars = int(r["stars"])
        out += (f'<li><p class="stars" role="img" aria-label="{stars} out of 5 stars">{"★" * stars}{"☆" * (5 - stars)}</p>'
                f'<blockquote>{html.escape(r["text"], quote=False)}</blockquote>'
                f'<p class="by"><strong>{html.escape(r["name"])}</strong> <time datetime="{r["date"]}">{day:%B} {day.day}, {day.year}</time></p></li>')
    return f'<section class="sec reviews b-steel-l"><div class="wrap"><h2 class="display h2">What customers wrote</h2><p class="mt3">From Google</p><ul>{out}</ul></div></section>'


def fix_list(rows, note=""):
    return '<ul class="fixes">' + "".join(f'<li><a class="link" href="{u}">{n}</a><span>{line}</span></li>' for u, n, line in rows if u in EXIST) + (f'<li class="note"><span>{note}</span></li>' if note else "") + "</ul>"


def business_index():
    out, tones = "", ["b-steel-l", ""]
    for title, rows in BUSINESS:
        if any(r[0] in EXIST for r in rows):
            out += f'<section class="sec {tones[0]}"><div class="wrap"><h2 class="display h2">{title}</h2>{fix_list(rows, GROUP_NOTE.get(title, ""))}</div></section>'
            tones.reverse()
    return out


def home_index():
    out, tones = "", ["b-pine-l", ""]
    for title, rows in HOME:
        rows = [r for r in rows if r[0] in EXIST]
        if rows:
            pic = photo(HOME_PHOTO[title], "mt8", "(min-width:1024px) 40vw, 70vw") if title in HOME_PHOTO else ""
            items = "".join(f'<li><a class="link h3" href="{u}">{n}</a><p class="mt2">{line}</p></li>' for u, n, line in rows)
            out += f'<section class="sec {tones[0]}"><div class="wrap g c57"><div><h2 class="display h2">{title}</h2>{pic}</div><ul class="lines">{items}</ul></div></section>'
            tones.reverse()
    return out


def towns():
    return '<ul class="towns display">' + "".join(
        "<li>" + (f'<a href="{u}">{n}</a>' if u in EXIST else f"<span>{n}</span>") + ("." if n == AREAS[-1][1] else ",") + "</li>" for u, n in AREAS) + "</ul>"


def articles():
    rows = sorted((p for p in PAGES if p["path"].startswith("/blog/") and p["path"] != "/blog/"), key=lambda p: p["order"])
    return '<ul class="articles">' + "".join(
        f'<li><a href="{p["path"]}">{photo(p["photo"], "", "(min-width:768px) 20rem, 70vw", "eager" if n < 2 else "")}<div><h2 class="display h3">{plain(p["h1"])}</h2><p>{p["lede"]}</p><span class="link">Read it</span></div></a></li>'
        for n, p in enumerate(rows)) + "</ul>"


# ---------------------------------------------------------------- header and footer

LOGO = ('<a href="/" class="logo"><img src="/images/logo-mark-112.webp" width="48" height="48" alt="Hammer and level logo">'
        '<span><b>Sterling Blue</b> <small>Construction</small></span></a>')
BADGE = ('<a href="/" class="badge"><img src="/images/logo-badge-400.webp" width="168" height="168" loading="lazy" '
         'alt="Sterling Blue Construction, quality craftsmanship"></a>')
CARET = '<svg class="caret" viewBox="0 0 12 8" width="12" height="8" aria-hidden="true"><path d="M1 1.5 6 6.5 11 1.5" fill="none" stroke="currentColor" stroke-width="2"/></svg>'


def menu_list(rows):
    items = "".join(f'<li><a href="{r[0]}">{r[1]}</a></li>' if r[0] in EXIST else f"<li><span>{r[1]}</span></li>"
                    for r in rows if r[0] in EXIST or rows is AREAS)
    return f'<ul{" class=two" if rows is AREAS else ""}>{items}</ul>'


def header():
    more = {id(TRADES): [("/commercial/", "All commercial services")]}
    cols = [(title, rows + more.get(id(rows), [])) for title, rows in BUSINESS_MENU if any(r[0] in EXIST for r in rows)]
    homes = [(p, NAMES[p]) for p in HOME_MENU] + [("/services", "All residential services")]
    wide = "".join(f"<div><p>{t}</p>{menu_list(rows)}</div>" for t, rows in cols)
    tall = "".join(f"<div><h3>{t}</h3>{menu_list(rows)}</div>" for t, rows in cols)

    def drop(key, label, inner, cls):
        return (f'<div class="drop{" drop-full" if len(cols) > 3 and key == "buildings" else ""}"><button type="button" aria-expanded="false" aria-controls="menu-{key}">{label}{CARET}</button>'
                f'<div id="menu-{key}" class="panel {cls}" hidden>{inner}</div></div>')

    return f"""<a class="skip" href="#main">Skip to content</a>
<header class="header"><div class="wrap bar">{LOGO}
<nav class="nav" aria-label="Main">{drop("buildings", "Commercial", wide, f"cols-{len(cols)} b-steel-l")}{drop("homes", "Residential", menu_list(homes), "one b-pine-l")}{drop("areas", "Areas", menu_list(AREAS) + '<p class="all"><a href="/areas">All towns we serve</a></p>', "areas")}<a href="/about">About</a></nav>
<a class="head-tel" href="{TEL}"><span class="nb">{PHONE}</span></a><a class="btn head-btn" href="/contact">Free walkthrough</a>
<button type="button" class="menu-btn" aria-expanded="false" aria-controls="menu-all">Menu</button></div>
<nav id="menu-all" class="menu-all" aria-label="All pages" hidden><div class="ma-top"><div class="b-steel ma-b"><h2 class="display">Commercial</h2><div class="ma-cols">{tall}</div></div>
<div class="b-pine ma-h"><h2 class="display">Residential</h2>{menu_list(homes)}</div></div>
<div class="ma-a"><h2 class="display">Areas</h2>{menu_list(AREAS)}<div class="ma-end"><a href="/areas">All towns we serve</a><a href="/about">About</a><a href="/blog/">Articles</a><a class="ma-tel" href="{TEL}"><span class="nb">{PHONE}</span></a><a class="btn ma-tel" href="/contact">Free walkthrough</a></div></div></nav></header>"""


def footer():
    quick = [("/commercial/", "Commercial services"), ("/services", "Residential services"), ("/services/commercial-painting", "Commercial painting"),
             ("/services/commercial-handyman", "Commercial small repairs"), ("/services/roof-repair", "Roof repair"), ("/services/deck-building", "Deck building"),
             ("/blog/", "Articles"), ("/about", "About")]
    q = "".join(f'<li><a class="link" href="{u}">{n}</a></li>' for u, n in quick)
    a = "".join(f'<li><a class="link" href="{u}">{n}</a></li>' if u in EXIST else f"<li><span>{n}</span></li>" for u, n in AREAS)
    return f"""<footer class="footer dark"><div class="wrap foot"><div>{BADGE}
<p>Facility maintenance and repairs for stores, offices, restaurants and apartments. For homeowners, roofing, decks, crawl spaces, painting and renovations. Raleigh, Durham and the towns around them.</p></div>
<ul class="foot-quick">{q}</ul>
<div><a class="display link foot-tel" href="{TEL}"><span class="nb">{PHONE}</span></a><p>Monday to Friday, 8 am to 6 pm.<br>Closed Saturday and Sunday.</p><ul class="foot-towns">{a}</ul></div></div>
<div class="wrap foot-end"><p>&copy; 2026 Sterling Blue Construction LLC</p><p><a class="link" href="/privacy">Privacy</a></p></div></footer>
<nav class="phone-bar dark" aria-label="Call or request"><a href="{TEL}">Call</a><a href="/contact">Request</a></nav>"""


# ---------------------------------------------------------------- the .txt format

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
                items.append(f"<li><p><strong>{head}</strong> {inline(rest)}</p></li>")
            out.append('<ol class="steps">' + "".join(items) + "</ol>")
        elif s.startswith("| "):
            rows = [[c.strip() for c in x.strip().strip("|").split("|")] for x in take(lambda l: l.startswith("| "))]
            head, body = rows[0], rows[1:]
            out.append('<table class="tbl"><thead><tr>' + "".join(f'<th scope="col">{c}</th>' for c in head) + "</tr></thead><tbody>"
                       + "".join("<tr>" + f'<th scope="row">{r[0]}</th>' + "".join(f'<td data-l="{h}">{inline(c)}</td>' for h, c in zip(head[1:], r[1:])) + "</tr>" for r in body)
                       + "</tbody></table>")
        elif s.startswith("<"):
            out.append(s)
            i += 1
        else:
            out.append(f"<p>{inline(s)}</p>")
            i += 1
    return "\n".join(out)


def read_meta(text):
    return dict(l.split(": ", 1) if ": " in l else (l.split(":")[0], "") for l in text.strip().splitlines())


def read_faq(text, src):
    faq = re.findall(r"^Q: (.+)\nA: (.+)$", text.strip(), re.M)
    assert text.count("Q: ") == len(faq), f"{src}: a Q: line without an A: line right under it"
    return faq


def read_txt(src):
    meta_txt, body, faq_txt = src.read_text().split("\n---\n")
    meta = read_meta(meta_txt)
    sections = []
    for line in body.strip().splitlines():
        m = re.match(r"=== (?:\[(\w+)\] )?(.+)", line)
        if m:
            sections.append((m[1] or "", m[2], []))
        else:
            sections[-1][2].append(line)
    home = meta["path"] in HOME_PATHS
    meta.update(kind="home" if home else "business", faq=read_faq(faq_txt, src.name), sections=sections, src=src.name,
                page_type="service" if meta.get("service") else "vendor", formservice="Vendor setup")
    meta.setdefault("crumb", meta["h1"])
    return meta


def txt_main(meta):
    """Lay out a .txt page: heading beside its drawing or picture, then one band per section."""
    sections = meta["sections"]
    first = sections[0] if sections[0][0] in ("diagram", "paper") else None
    picture = meta.get("photo") or PHOTO_FOR.get(meta["path"])
    if first:
        side = f'<div class="card {first[0]}"><h2 class="display h3">{first[1]}</h2>{blocks(first[2])}</div>'
    else:
        side = photo(picture, "", "", "first") if picture else ""
        picture = None
    home = meta["kind"] == "home"
    out = [f'<section class="{"b-pine" if home else "b-steel"} hero"><div class="wrap g{" c66" if side else ""} mid"><div><h1 class="display h1i">{meta["h1"]}</h1><p class="lede">{meta["lede"]}</p>{CTA}</div>{side}</div></section>']
    tones = ["", "b-pine-l", "", "b-pine"] if home else ["", "b-steel-l", "", "b-steel"]
    n = 0
    for kind, head, lines in sections[1:] if first else sections:
        body = blocks(lines)
        h2 = f'<h2 class="display h2">{head}</h2>'
        if kind == "fact":
            out.append(f'<section class="sec b-deep dark"><div class="wrap g c57">{h2}<div class="flow">{body}</div></div></section>')
            continue
        tone, n = tones[n % 4], n + 1
        if kind in ("diagram", "paper"):
            inner = f'<div class="wrap g c57"><div>{h2}</div><div class="card {kind}">{body}</div></div>'
        elif '<table' in body or 'class="cards"' in body:
            inner = f'<div class="wrap">{h2}<div class="flow mt8">{body}</div></div>'
        else:
            pic = ""
            if picture and "<ol" not in body and "<ul" not in body:
                pic, picture = photo(picture, "mt8", "(min-width:1024px) 40vw, 70vw"), None
            inner = f'<div class="wrap g c57"><div>{h2}{pic}</div><div class="flow">{body}</div></div>'
        out.append(f'<section class="sec {tone}">{inner}</section>')
    out.append(questions("Common questions", meta["faq"]))
    out.append(related(meta))
    out.append(closing(meta))
    return "\n".join(out)


# ---------------------------------------------------------------- designed pages

def read_site(src):
    parts = src.read_text().split("\n---\n")
    meta = read_meta(parts[0])
    meta.setdefault("kind", "business")
    meta.setdefault("crumb", meta.get("h1", ""))
    meta.update(body=parts[1], faq=read_faq(parts[2], src.name) if len(parts) > 2 else [], src=src.name)
    return meta


def conditions(text):
    def pick(m):
        yes, _, no = m[2].partition("{{else}}")
        return yes if m[1] in EXIST else no
    return re.sub(r"\{\{if (/[^}]*)\}\}(.*?)\{\{end\}\}", pick, text, flags=re.S)


def site_main(meta):
    body = meta["body"]
    if meta.get("layout") == "article":
        body = article(meta, body)

    def macro(m):
        name, _, arg = m[1].partition(" ")
        if name == "photo":
            return photo(*arg.split("|"))
        if name == "draw":
            return drawings.ALL[arg]()
        if name == "faq":
            return questions("Common questions", meta["faq"])
        return {"cta": lambda: CTA, "closing": lambda: closing(meta), "form": lambda: request_box(meta), "related": lambda: related(meta),
                "reviews": reviews, "business": business_index, "home": home_index, "towns": towns, "articles": articles,
                "buildings": lambda: "".join(f'<li><a class="link h3" href="{u}">{n}</a><p>{line}</p></li>' for u, n, line in BUILDINGS if u in EXIST)}[name]()
    return re.sub(r"\{\{([^}]+)\}\}", macro, body)


def article(meta, body):
    tone = "b-pine"
    return (f'<article><section class="{tone} hero"><div class="wrap g c66 mid"><div><h1 class="display h1i">{meta["h1"]}</h1><p class="lede">{meta["lede"]}</p></div>'
            f'{photo(meta["photo"], "", "", "first")}</div></section><div class="wrap art"><div class="prose">{body}</div>'
            f'<aside><div class="card"><h2 class="display h3">{meta["asidehead"]}</h2><p>{meta["asidetext"]}</p><a class="btn" href="/contact">Book a free walkthrough</a><p><a class="link" href="{TEL}">{tel()}</a></p></div></aside></div></article>{{{{related}}}}{{{{closing}}}}')


# ---------------------------------------------------------------- the page around it

def plain(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", t))).strip()


def parent_of(path):
    if path.startswith("/areas/"):
        return "/areas"
    if path.startswith("/blog/") and path != "/blog/":
        return "/blog/"
    if path in HOME_PATHS:
        return "/services"
    if path.startswith(("/services/", "/commercial/")) and path != "/commercial/":
        return "/commercial/"
    return None


def schema(meta):
    url = SITE + meta["path"]
    area = [{"@type": "City", "name": f"{t}, NC"} for t in TOWNS]
    graph = [{"@type": "GeneralContractor", "@id": SITE + "/#business", "name": "Sterling Blue Construction LLC", "url": SITE + "/",
              "logo": SITE + "/images/logo-512.png", "image": SITE + "/images/share.png", "telephone": "+19197047447", "areaServed": area,
              "openingHoursSpecification": {"@type": "OpeningHoursSpecification", "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
                                            "opens": "08:00", "closes": "18:00"}}]
    if meta["path"] != "/":
        trail = ["/"] + ([parent_of(meta["path"])] if parent_of(meta["path"]) else []) + [meta["path"]]
        names = [NAMES[p] for p in trail]
        graph.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": n, "name": t, "item": SITE + p} for n, (t, p) in enumerate(zip(names, trail), 1)]})
    said = meta.get("service") or meta.get("schema_service")   # schema_service names the work for Google without changing what the form sends
    if said:
        graph.append({"@type": "Service", "name": said, "serviceType": said, "url": url,
                      "description": re.sub(r"\s*(Call )?\(919\) 704-7447\.$", "", meta["desc"]), "areaServed": area, "provider": {"@id": SITE + "/#business"}})
    if meta.get("layout") == "article":
        graph.append({"@type": "Article", "headline": plain(meta["h1"]), "description": meta["desc"], "mainEntityOfPage": url,
                      "image": f'{SITE}/images/{meta["photo"]}-1200.webp', "datePublished": meta["published"], "dateModified": meta["modified"],
                      "author": {"@id": SITE + "/#business"}, "publisher": {"@id": SITE + "/#business"}})
    if meta["faq"]:
        graph.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in meta["faq"]]})
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":"))


def unlink_missing(text):
    """A link to a page that does not exist becomes plain text."""
    return re.sub(r'<a [^>]*?href="(/[^"#?]*)[^"]*"[^>]*>(.*?)</a>', lambda m: m[0] if m[1] in EXIST else m[2], text, flags=re.S)


def render(meta):
    e = html.escape
    missing = meta["path"] == "/404"
    main = txt_main(meta) if "sections" in meta else site_main(meta)
    if meta["path"] in NAMES and meta["path"] != "/":
        main = main.replace("<h1", crumbs(meta) + "<h1", 1)
    main = unlink_missing(main)
    foot = footer()
    if meta["path"] == "/contact":  # the phone bar goes to the form on this page
        foot = foot.replace('<a href="/contact">Request</a>', '<a href="#request">Request</a>')
    patterns = drawings.PATTERNS if 'class="drawing"' in main else ""
    canonical = "" if missing else f'\n<link rel="canonical" href="{SITE}{meta["path"]}">\n<meta property="og:url" content="{SITE}{meta["path"]}">'
    body = smart(f"""{header()}
<main id="main">
{main}
</main>
{foot}""")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<!-- Built by tools/build.py from {meta["src"]}. Edit the source, not this file. -->
<title>{e(meta["title"], quote=False)}</title>
<meta name="description" content="{e(meta["desc"])}">{'<meta name="robots" content="noindex">' if missing else ""}{canonical}
<meta property="og:type" content="{"article" if meta.get("layout") == "article" else "website"}">
<meta property="og:site_name" content="Sterling Blue Construction">
<meta property="og:title" content="{e(meta["title"])}">
<meta property="og:description" content="{e(meta["desc"])}">
<meta property="og:image" content="{SITE}/images/share.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#12324F">
<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" href="/images/icon-96.png" sizes="96x96" type="image/png"><link rel="icon" href="/images/icon-192.png" sizes="192x192" type="image/png"><link rel="apple-touch-icon" href="/images/apple-touch-icon.png">
<link rel="preload" href="/fonts/archivo.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/css/site.css?v={VERSION}">
<script>document.documentElement.className="js"</script>
<script src="/js/site.js?v={VERSION}" defer></script>
<script type="application/ld+json">{schema(meta) if not missing else "{}"}</script>
</head>
<body>
<svg class="defs" width="0" height="0" aria-hidden="true"><filter id="chalk-dust" x="-2%" y="-150%" width="104%" height="400%"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="7" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="2.6" xChannelSelector="R" yChannelSelector="G"/></filter>{f"<defs>{patterns}</defs>" if patterns else ""}</svg>
{body}
</body>
</html>
""".replace('<script type="application/ld+json">{}</script>\n', "")


# ---------------------------------------------------------------- files

def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_text() != text:
        path.write_text(text)


def file_for(path):
    return ROOT / ((path.strip("/") + "/index.html").lstrip("/") if path.endswith("/") else path.strip("/") + ".html")


def sitemap(pages):
    old = dict(re.findall(r"<loc>(.*?)</loc><lastmod>(.*?)</lastmod>", (ROOT / "sitemap.xml").read_text()))
    state_file = ROOT / "tools" / "content-hash.json"
    state = json.loads(state_file.read_text()) if state_file.exists() else {}
    today, rows, new = datetime.date.today().isoformat(), [], {}
    for path, text in pages:
        digest = hashlib.sha256(text[text.find("<main"):text.find("</main>")].encode()).hexdigest()[:16]
        loc = SITE + path
        date = old[loc] if state.get(path) == digest and loc in old else today
        new[path] = digest
        rows.append(f"  <url><loc>{loc}</loc><lastmod>{date}</lastmod></url>")
    write(state_file, json.dumps(new, indent=1) + "\n")
    write(ROOT / "sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "\n".join(rows) + "\n</urlset>\n")


VERSION = hashlib.sha256((ROOT / "css/site.css").read_bytes() + (ROOT / "js/site.js").read_bytes()).hexdigest()[:10]
PAGES = [read_txt(p) for p in sorted((ROOT / "tools/pages").glob("*.txt"))] + [read_site(p) for p in sorted((ROOT / "tools/site").glob("*.html"))]
EXIST = {p["path"] for p in PAGES}


def main():
    assert len(EXIST) == len(PAGES), "two sources share one address"
    order = [row[0] for group in LISTS for row in group]
    for p in PAGES:
        assert p["path"] in order or p["path"] == "/404", f'{p["src"]}: add {p["path"]} to a list at the top of tools/build.py'
        for key, value in p.items():
            if isinstance(value, str):
                p[key] = conditions(value)
        assert len(p["title"]) <= 60, (p["src"], "title is over 60", len(p["title"]))
        assert len(p["desc"]) <= 160, (p["src"], "description is over 160", len(p["desc"]))
    built = {p["path"]: render(p) for p in PAGES}
    for path, text in built.items():
        write(file_for(path), text)
    ours = {file_for(p) for p in built}
    for stray in ROOT.rglob("*.html"):
        if stray not in ours and not {"tools", ".git", ".wrangler", "node_modules"} & set(stray.relative_to(ROOT).parts):
            print("no source for", stray.relative_to(ROOT), "(delete it, or add its source)")
    sitemap([(u, built[u]) for u in order if u in built])
    left_out = [u for u in order if u not in built]
    print(f"built {len(built)} pages. Listed but not written yet, so left out of links: {', '.join(left_out) or 'none'}")


if __name__ == "__main__":
    main()
