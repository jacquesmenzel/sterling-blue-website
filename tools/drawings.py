"""The line drawings: deck, crawl space, pond and suite plan. Used by build.py.

Each labelled drawing is written twice, with large labels for phones and small ones for wide
screens, so the labels stay readable. The chalk line is the ground (or the water).
"""
INK, BLUE = "var(--ink)", "var(--action)"
LINE = f'fill="none" stroke="{INK}" stroke-width="2" stroke-linejoin="round"'
THIN = f'fill="none" stroke="{INK}" stroke-width="1" stroke-linejoin="round"'
MID = f'fill="none" stroke="{INK}" stroke-width="1.5" stroke-linejoin="round"'
SOLID = f'fill="var(--paper,#fff)" stroke="{INK}" stroke-width="2" stroke-linejoin="round"'
CHALK = 'fill="var(--chalk)" filter="url(#chalk-dust)"'

PATTERNS = """<pattern id="dr-soil" width="14" height="14" patternUnits="userSpaceOnUse"><path d="M2 12 8 4" stroke="var(--ink)" opacity=".45"/></pattern><pattern id="dr-block" width="28" height="20" patternUnits="userSpaceOnUse"><path d="M0 0H28M0 10H28M7 0V10M21 10V20" stroke="var(--ink)" opacity=".55" fill="none"/></pattern><pattern id="dr-concrete" width="12" height="12" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1" fill="var(--ink)" opacity=".6"/><circle cx="9" cy="8" r="1" fill="var(--ink)" opacity=".6"/></pattern><pattern id="dr-foam" width="6" height="6" patternUnits="userSpaceOnUse"><path d="M0 6 6 0" stroke="var(--ink)" opacity=".7"/></pattern>"""


def rect(x, y, w, h, style=SOLID):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" {style}/>'


def path(d, style=LINE):
    return f'<path d="{d}" {style}/>'


def fill(p):
    return f'fill="url(#dr-{p})"'


def labels(items, size):
    out = ""
    for num, text, x, y, leader in items:
        pts = " ".join(f"{a},{b}" for a, b in leader)
        ex, ey = leader[-1]
        n = f'<tspan font-weight="800" fill="{BLUE}">{num} </tspan>' if num else ""
        out += (f'<polyline points="{pts}" {MID}/><circle cx="{ex}" cy="{ey}" r="4" fill="{INK}"/>'
                f'<text x="{x}" y="{y}" font-size="{size}" font-weight="650" fill="{INK}">{n}{text}</text>')
    return out


def drawing(title, box, body, items, small=15):
    w, h = box.split()[2:]
    return (f'<div class="drawing"><svg class="dr-phone" viewBox="{box}" width="{w}" height="{h}" role="img" aria-label="{title}">{body}{labels(items, 24)}</svg>'
            f'<svg class="dr-wide" viewBox="{box}" width="{w}" height="{h}" aria-hidden="true">{body}{labels(items, small)}</svg></div>')


def deck():
    body = "".join([
        rect(110, 240, 530, 62, fill("soil")), path("M0 118H70M0 132H70"), path("M70 -6 80 2 100 -12 110 -4V132H70Z", SOLID),
        path("M110 12H104M110 28H104M110 44H104M110 60H104M110 76H104M110 92H104", MID),
        rect(60, 132, 50, 170), rect(60, 132, 50, 170, fill("block")), rect(110, 233.5, 530, 5, CHALK),
        path("M460 236H512V282H520V298H452V282H460Z", SOLID), path("M460 236H512V282H520V298H452V282H460Z", fill("concrete")),
        rect(478, 206, 16, 30), rect(474, 172, 12, 34), rect(486, 172, 12, 34), path("M474 172 486 206M486 172 498 206", THIN),
        rect(110, 134, 14, 38), path("M110 134 124 172", THIN), rect(124, 134, 406, 38),
        *[rect(114 + i * 38, 120, 34, 12) for i in range(11)],
        path("M112 98V133H128V141", f'fill="none" stroke="{BLUE}" stroke-width="4" stroke-linejoin="round"')])
    return drawing("Cutaway drawing of a low deck: footing, post and beam, joists, flashing and boards.", "0 -100 640 470", body, [
        (4, "Flashing", 128, -70, [(160, -60), (112, 108)]), (5, "Boards", 290, -70, [(321, -60), (321, 120)]),
        (2, "Post and beam", 432, -70, [(566, -60), (566, 190), (498, 190)]), (3, "Joists", 150, 352, [(205, 326), (205, 162)]),
        (1, "Footing", 404, 352, [(486, 326), (486, 280)])])


def crawl():
    walls = "".join(rect(x, 60, 30, 190) + rect(x, 60, 30, 190, fill("block")) + rect(x - 14, 250, 58, 16) + rect(x - 14, 250, 58, 16, fill("concrete")) for x in (70, 540))
    body = "".join([
        rect(0, 209, 56, 90, fill("soil")), rect(584, 209, 56, 90, fill("soil")), rect(114, 230, 412, 69, fill("soil")),
        path("M70 -34 78 -26 90 -40 96 -32V18H70Z", SOLID), path("M544 -32 552 -40 562 -26 570 -34V18H544Z", SOLID),
        rect(70, 18, 500, 6), rect(70, 24, 500, 28), rect(70, 52, 30, 8), rect(540, 52, 30, 8), walls,
        rect(70, 120, 30, 28), path("M70 120 100 148M100 120 70 148", MID), rect(65, 117, 6, 34, f'fill="{INK}"'),
        rect(0, 202.5, 65, 5, CHALK), rect(575, 202.5, 65, 5, CHALK), path("M100 227H540", MID),
        path("M462 192 540 197H592V203", f'fill="none" stroke="{INK}" stroke-width="3.5" stroke-linejoin="round"'),
        *[rect(x, 84, 12, 130) + rect(x, 84, 12, 130, fill("foam")) for x in (106, 522)],
        path("M103 82V223H537V82", f'fill="none" stroke="{BLUE}" stroke-width="4" stroke-linejoin="round"'),
        rect(402, 202, 14, 19), rect(442, 202, 14, 19), rect(396, 160, 66, 42), path("M406 172H436M406 180H436M406 188H436", MID)])
    return drawing("Section drawing of a closed crawl space: liner, sealed vent, dehumidifier, drain, insulated wall and the gap at the top of the wall.", "0 -100 640 470", body, [
        (0, "Sealed vent", 6, -70, [(30, -60), (30, 134), (68, 134)]), (0, "Drain", 556, -70, [(612, -60), (612, 199), (592, 199)]),
        (0, "Gap at top of wall", 142, 79, [(136, 71), (101, 71)]), (0, "Insulated wall", 142, 124, [(136, 116), (118, 116)]),
        (0, "Dehumidifier", 352, 138, [(429, 146), (429, 160)]), (0, "Liner", 186, 352, [(218, 326), (218, 223)])])


def pond():
    ground = "M0 150H90L170 270H400L500 130H548L640 260"
    body = "".join([
        path(ground + "V310H0Z", fill("soil")), path(ground, f'fill="none" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"'),
        path("M394 246H629L637 258H394Z", SOLID), path("M0 156 95 158 103 170 0 168Z", SOLID), rect(107, 172.5, 360, 5, CHALK),
        path("M150 196H196M250 212H310M200 232H236M300 190H340", MID + ' opacity=".5"'),
        rect(366, 150, 28, 120), rect(366, 150, 28, 120, fill("concrete")), path("M360 150H400", f'fill="none" stroke="{INK}" stroke-width="4"')])
    return drawing("Section drawing of a wet pond: inlet, water level, outlet structure and dam.", "0 -100 640 410", body, [
        (0, "Inlet", 6, -70, [(34, -60), (34, 157)]), (0, "Water level", 150, -70, [(220, -60), (220, 174)]),
        (0, "Outlet structure", 330, -70, [(380, -60), (380, 150)]), (0, "Dam", 566, -70, [(590, -60), (524, 128)])], small=20)


def suite():
    def s(w, extra="", color=INK):
        return f'fill="none" stroke="{color}" stroke-width="{w}"{extra}'
    return ('<svg class="suite-plan" viewBox="0 0 420 280" width="420" height="280" role="img" aria-label="Line drawing of the floor plan of an empty suite.">'
            + path("M150 268H12V12H408V268H210", s(6)) + path("M232 262H386M232 274H386", s(1.5)) + path("M150 268V208", s(3))
            + path("M150 208A60 60 0 0 1 210 268", s(1.5, ' stroke-dasharray="4 4"'))
            + path("M12 110H96M134 110H250M288 110H408M192 12V110", s(4)) + path("M96 110V72M96 72A38 38 0 0 1 134 110", s(1.5))
            + path("M250 110V72M250 72A38 38 0 0 1 288 110", s(1.5)) + path("M300 110V176M300 214V268", s(4))
            + path("M300 176H338M338 176A38 38 0 0 1 300 214", s(1.5)) + path("M12 190H120", s(4, ' stroke-dasharray="10 7"', BLUE))
            + path("M40 150H280M40 230H130M230 150V250M180 130V190", s(1.5, ' opacity=".35"')) + "</svg>")


ALL = {"deck": deck, "crawl": crawl, "pond": pond, "suite": suite}
