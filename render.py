#!/usr/bin/env python3
"""Draw "Thursday 3 December 2026 — the world in one image" (1024x1024 PNG).

Deterministic: no randomness from the clock, no network. Every story and number
comes from the build's fact sheet for 3 Dec 2026 (UTC). Scenes are drawn in
code, never photos.

    python3 render.py      ->  writes entry.png beside this file

After drawing it runs a layout self-check: every text box must sit inside its
parent panel and the canvas, and no two text boxes may overlap.
"""
import json
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W = H = 1024
SS = 3  # supersampling factor for drawn scenes

# ------------------------------------------------------------------ palette
PAPER = (248, 242, 229)
PAPER2 = (240, 232, 214)
NAVY = (17, 30, 58)
NAVY2 = (28, 44, 82)
INK = (22, 22, 26)
BODY = (52, 52, 58)
MUTED = (110, 104, 96)
RED = (190, 26, 30)
GOLD = (240, 190, 60)
RULE = (206, 194, 170)
WHITE = (255, 255, 255)

CERT = {
    "OFFICIAL": (20, 60, 120),
    "CONFIRMED": (24, 120, 64),
    "REPORTED": (196, 120, 10),
    "CLAIM": (196, 30, 36),
}
CERT_MEANING = [
    ("OFFICIAL", "authority's own word"),
    ("CONFIRMED", "2+ outlets"),
    ("REPORTED", "one outlet"),
    ("CLAIM", "one side, unverified"),
]

REGION_ORDER = ["Europe", "E. Europe", "Middle East", "Africa", "South Asia",
                "East Asia", "SE Asia", "Oceania", "N. America",
                "Latin America", "Global"]
REGION_COL = {
    "Europe": (37, 99, 235),
    "E. Europe": (124, 58, 237),
    "Middle East": (161, 84, 16),
    "Africa": (214, 40, 40),
    "South Asia": (13, 140, 128),
    "East Asia": (190, 18, 80),
    "SE Asia": (70, 140, 20),
    "Oceania": (8, 140, 190),
    "N. America": (200, 40, 140),
    "Latin America": (232, 98, 12),
    "Global": (70, 84, 104),
}
REGION_CHIP = {"Latin America": "LATIN AM.", "Middle East": "MIDDLE EAST"}

# -------------------------------------------------------------------- fonts
SLAB = os.path.join(HERE, "fonts", "RobotoSlab[wght].ttf")
INTER = os.path.join(HERE, "fonts", "Inter[opsz,wght].ttf")
ITAL = os.path.join(HERE, "fonts", "NotoSerif-SemiBoldItalic.ttf")
_FC = {}


def font(path, size, var=None):
    key = (path, size, var)
    if key not in _FC:
        f = ImageFont.truetype(path, size)
        if var:
            f.set_variation_by_name(var)
        _FC[key] = f
    return _FC[key]


def slab(size, var="Bold"):
    return font(SLAB, size, var)


def inter(size, var="Regular"):
    return font(INTER, size, var)


# ------------------------------------------------------- text box recorder
TEXT_BOXES = []   # (bbox, panel_name, panel_rect, text)
PANELS = {}       # name -> rect
PROBLEMS = []


def panel(name, rect):
    PANELS[name] = tuple(rect)
    return rect


def text(d, xy, s, fnt, fill, parent, anchor="la"):
    """Draw text and record its ink box against its parent panel."""
    d.text(xy, s, font=fnt, fill=fill, anchor=anchor)
    bb = d.textbbox(xy, s, font=fnt, anchor=anchor)
    TEXT_BOXES.append((bb, parent, PANELS[parent], s))
    return bb


def tw(s, fnt):
    return fnt.getlength(s)


def wrap(s, fnt, maxw):
    words = s.split()
    lines, cur = [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if tw(t, fnt) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


def check_layout():
    n = 0
    for bb, pname, pr, s in TEXT_BOXES:
        if bb[0] < pr[0] or bb[1] < pr[1] or bb[2] > pr[2] or bb[3] > pr[3]:
            PROBLEMS.append(f"outside panel {pname}: {s!r} {bb} vs {pr}")
        if bb[0] < 0 or bb[1] < 0 or bb[2] > W or bb[3] > H:
            PROBLEMS.append(f"outside canvas: {s!r} {bb}")
    boxes = [b for b in TEXT_BOXES if b[3].strip()]
    for i in range(len(boxes)):
        a = boxes[i][0]
        for j in range(i + 1, len(boxes)):
            b = boxes[j][0]
            ix = min(a[2], b[2]) - max(a[0], b[0])
            iy = min(a[3], b[3]) - max(a[1], b[1])
            if ix > 0 and iy > 0:
                PROBLEMS.append(f"overlap: {boxes[i][3]!r} x {boxes[j][3]!r}")
                n += 1
    return PROBLEMS


# --------------------------------------------------------------- the stories
# n, region, field, place (kicker), headline, body, why, chip, cert, sources,
# scene, lat, lon, map label
CARDS = [
    dict(n=1, region="E. Europe", field="WAR", place="KYIV",
         head="Russian drones hit a Kyiv mall, killing 6",
         body="Drones struck the Obolon shopping centre: 6 killed, 53 injured.",
         why="Third straight day of Russian attacks on Kyiv.",
         chip="6 KILLED · 53 INJURED", cert="CONFIRMED",
         src="Kyiv Independent · BBC", scene="kyiv",
         lat=50.45, lon=30.52, label="Kyiv"),
    dict(n=2, region="Global", field="MARKETS", place="NEW YORK",
         head="Bitcoin crashes 13% to a two-year low",
         body="Falls to about $51,000 after the NSA warns AI threatens encryption.",
         why="Crypto confidence shaken; investors run to gold.",
         chip="−13% · ~$51,000", cert="CONFIRMED",
         src="InvestingLive · Investopedia", scene="bitcoin",
         lat=40.71, lon=-74.01, label="New York"),
    dict(n=3, region="Middle East", field="DIPLOMACY", place="RAFAH",
         head="500 peacekeepers to deploy in Gaza within 60 days",
         body="A US general says 500 foreign troops will deploy to Rafah.",
         why="First step toward an international Gaza force.",
         chip="500 TROOPS · 60 DAYS", cert="CONFIRMED",
         src="AP · Reuters · 16:31 UTC", scene="gaza",
         lat=31.29, lon=34.24, label="Rafah"),
    dict(n=4, region="Middle East", field="SHIPPING", place="HORMUZ",
         head="Iran says a tanker hit a mine in Hormuz",
         body="IRGC: tanker caught fire on an unauthorised route.",
         chip="1 TANKER ON FIRE", cert="CLAIM",
         src="IRGC Navy · Reuters", scene="tanker",
         lat=26.57, lon=56.25, label="Hormuz"),
    dict(n=5, region="Africa", field="HEALTH", place="BUNIA, DR CONGO",
         head="Congo's Ebola deaths reach 6,162",
         body="12,484 cases, 49.4% fatal: Congo's deadliest outbreak ever.",
         chip="6,162 DEAD", cert="OFFICIAL",
         src="DRC ministry · UAE BARQ", scene="ebola",
         lat=1.57, lon=30.25, label="Bunia"),
    dict(n=6, region="Global", field="SPACE", place="OVER THE ATLANTIC",
         head="Europa Clipper slingshots past Earth",
         body="NASA probe passes 3,140 km up at 20:14 UTC, bound for Jupiter.",
         chip="3,140 KM FLYBY", cert="OFFICIAL",
         src="NASA/JPL · Sky at Night", scene="clipper",
         lat=15.0, lon=-25.0, label="Atlantic"),
    dict(n=7, region="Global", field="CLIMATE", place="GENEVA",
         head="WMO: strongest El Niño on record",
         body="Strongest since 1950 and lasting into 2027; seas 3°C above normal.",
         chip="+3°C SEAS", cert="OFFICIAL",
         src="WMO · BBC", scene="elnino",
         lat=46.20, lon=6.14, label="Geneva"),
    dict(n=8, region="N. America", field="TECH", place="WASHINGTON",
         head="Senators grill Nvidia's Jensen Huang",
         body="Three-hour hearing over advanced chips reaching China.",
         chip="3-HOUR GRILLING", cert="CONFIRMED",
         src="USA Today · Senate", scene="senate",
         lat=38.91, lon=-77.04, label="Washington DC"),
    dict(n=9, region="Europe", field="DEFENCE", place="DENMARK",
         head="Denmark joins France's nuclear shield",
         body="Frederiksen and Macron sign a deterrence declaration in Paris.",
         chip="2 LEADERS SIGN", cert="CONFIRMED",
         src="Reuters · Open Chronicle", scene="shield",
         lat=55.68, lon=12.57, label="Denmark"),
    dict(n=10, region="East Asia", field="DIPLOMACY", place="BEIJING",
         head="Kim Jong Un makes a state visit to Beijing",
         body="North Korea's leader arrives for full state ceremonies.",
         chip="STATE VISIT", cert="CONFIRMED",
         src="Korea News · Mizzima", scene="kim",
         lat=39.90, lon=116.40, label="Beijing"),
    dict(n=11, region="Latin America", field="POLITICS", place="CARACAS",
         head="Exiled González returns to Venezuela",
         body="Opposition leader flies home after a year in exile in Spain.",
         chip="1 YEAR IN EXILE", cert="REPORTED",
         src="Breitbart · CrisisBrief", scene="gonzalez",
         lat=10.48, lon=-66.88, label="Caracas"),
    dict(n=12, region="South Asia", field="AVIATION", place="NEW DELHI",
         head="India grounds cash-strapped SpiceJet",
         body="DGCA restricts its flights, stranding passengers nationwide.",
         chip="ALL FLIGHTS HALTED", cert="OFFICIAL",
         src="DGCA · Monitor the Situation", scene="spicejet",
         lat=28.61, lon=77.21, label="Delhi"),
    dict(n=13, region="SE Asia", field="JUSTICE", place="BANGKOK",
         head="Thaksin's acquittal upheld on appeal",
         body="Appeals Court upholds his acquittal in the royal insult case.",
         chip="ACQUITTAL UPHELD", cert="OFFICIAL",
         src="Appeals Court · InsideASEAN", scene="court",
         lat=13.76, lon=100.50, label="Bangkok"),
]

# region, field, city, line, source
LIST = [
    ("Europe", "POLITICS", "Oslo", "Nobel chair ousted, a 1st in 125 yrs", "BBC"),
    ("Europe", "JUSTICE", "Strasbourg", "Russia liable for 10 lost kids", "Euronews"),
    ("Europe", "POLITICS", "Madrid", "police seek Sánchez probe", "Euronews"),
    ("Europe", "CLIMATE", "Paris", "hottest year; 8,000 heat deaths", "Euronews"),
    ("Europe", "SECURITY", "Brussels", "EU Commission IT, VPN down", "Euronews"),
    ("Europe", "ENERGY", "Berlin", "power nears €560 per MWh", "TVP World"),
    ("E. Europe", "WAR", "Nizhnekamsk", "drones hit giant refinery", "Kyiv Independent"),
    ("E. Europe", "DIPLOMACY", "Berlin", "Russian envoy summoned", "Reuters"),
    ("E. Europe", "POLITICS", "Brussels", "EU cuts Russian visas", "Euronews"),
    ("Middle East", "WAR", "Riyadh", "missile debris wounds 4", "AP"),
    ("Middle East", "WAR", "Gaza", "toll reaches 74,809 killed", "QNA"),
    ("Middle East", "DISASTER", "Gaza", "storm floods 20,000 tents", "CARE"),
    ("Middle East", "POLITICS", "Jerusalem", "6 allies break with Bennett", "Reuters"),
    ("Africa", "WAR", "Nyala", "drone hits aid guest house", "EEPA"),
    ("Africa", "CONFLICT", "Cueibet", "20 killed in clashes", "EEPA"),
    ("Africa", "ELECTIONS", "Banjul", "campaign ends, 7 candidates", "AU"),
    ("Africa", "DIPLOMACY", "Abu Dhabi", "UAE quits Sudan mediation", "EEPA"),
    ("South Asia", "MARKETS", "Karachi", "KSE-100 falls 1.65%", "Reuters"),
    ("South Asia", "POLLUTION", "Lahore", "air quality index hits 458", "Punjab govt"),
    ("East Asia", "DEFENCE", "Tokyo", "alert over 3 Chinese aircraft", "BusinessWorld"),
    ("East Asia", "TECH", "Beijing", "DeepSeek curbs open models", "Reuters"),
    ("SE Asia", "ECONOMY", "Manila", "World Bank: growth 2.5%", "World Bank"),
    ("SE Asia", "ECONOMY", "Phnom Penh", "ADB: $52.2M, 6 hospitals", "ADB"),
    ("Oceania", "SPORT", "Auckland", "Samoa beat Guam 128–91", "FIBA"),
    ("N. America", "INFRASTRUCTURE", "Washington", "Trump signs permits law", "Reuters"),
    ("N. America", "JUSTICE", "Washington", "court split on AR-15 bans", "SCOTUS"),
    ("Latin America", "ENERGY", "Caracas", "Exxon inspects Petromonagas", "Reuters"),
    ("Latin America", "CONFLICT", "Mexico City", "80+ lured to Ukraine war", "Reuters"),
    ("Global", "COMMODITIES", "New York", "gold up 2% to $3,733", "InvestingLive"),
]

NUMBERS = [
    ("6,162", "Ebola deaths in DR Congo"),
    ("74,809", "killed in Gaza since Oct 2023"),
    ("−13%", "Bitcoin's fall, to ~$51,000"),
    ("20,000", "Gaza tents flooded by storm"),
    ("+3°C", "seas in the record El Niño"),
]

TIMELINE = [
    ("AM", "Kyiv mall strike"),
    ("13:30", "Gaza toll 74,809"),
    ("16:31", "Gaza troop plan"),
    ("20:14", "Clipper flyby"),
    ("22:07", "Bitcoin 2-yr low"),
    ("~23:00", "González lands"),
]

DECK = ("Russian drones kill 6 at a Kyiv mall · Bitcoin crashes 13% · "
        "500 peacekeepers set for Gaza")

DATE_CHECK = ("Not Thursday's news, so left out: Tue 1 Dec — Senegal migrant "
              "boat capsizes; Wed 2 Dec — Nepal flood toll 5,379, Kenya's first "
              "oil, Chameleone dies, Epstein files bill, NATO missile split. "
              "Not yet happened: Fri 4 — FIBA U15 semis, Malaysia–Singapore "
              "retreat; Sat 5 — González–Machado rally in Guanare.")


# =================================================================== scenes
class Sc:
    """Scene canvas in local units (w x h), drawn SS-times larger."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new("RGB", (w * SS, h * SS), (0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def p(self, pts):
        return [(x * SS, y * SS) for x, y in pts]

    def grad(self, y0, y1, c0, c1, x0=0, x1=None):
        x1 = self.w if x1 is None else x1
        a, b = int(y0 * SS), int(y1 * SS)
        for yy in range(a, b):
            t = (yy - a) / max(1, b - a - 1)
            c = tuple(int(c0[i] + (c1[i] - c0[i]) * t) for i in range(3))
            self.d.line([(x0 * SS, yy), (x1 * SS, yy)], fill=c)

    def rect(self, x0, y0, x1, y1, fill, outline=None, width=1):
        x0, x1 = min(x0, x1), max(x0, x1)
        y0, y1 = min(y0, y1), max(y0, y1)
        self.d.rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], fill=fill,
                         outline=outline, width=width * SS)

    def rrect(self, x0, y0, x1, y1, r, fill, outline=None, width=1):
        self.d.rounded_rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS],
                                 radius=r * SS, fill=fill, outline=outline,
                                 width=width * SS)

    def poly(self, pts, fill, outline=None):
        self.d.polygon(self.p(pts), fill=fill, outline=outline)

    def ell(self, cx, cy, rx, ry, fill, outline=None, width=1):
        self.d.ellipse([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS,
                        (cy + ry) * SS], fill=fill, outline=outline,
                       width=width * SS)

    def line(self, pts, fill, width=1):
        self.d.line(self.p(pts), fill=fill, width=max(1, int(width * SS)))

    def arc(self, cx, cy, r, a0, a1, fill, width=1):
        self.d.arc([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS,
                    (cy + r) * SS], a0, a1, fill=fill, width=int(width * SS))

    def done(self):
        return self.im.resize((self.w, self.h), Image.LANCZOS)


def lcg(seed):
    s = seed
    while True:
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF
        yield s / 0x7FFFFFFF


def skyline(s, base, col, seed, lit=None, hmin=10, hmax=34):
    r = lcg(seed)
    x = 0
    while x < s.w:
        bw = 8 + int(next(r) * 14)
        bh = hmin + int(next(r) * (hmax - hmin))
        s.rect(x, base - bh, x + bw, base, col)
        if lit:
            for wy in range(int(base - bh + 3), int(base - 2), 4):
                for wx in range(int(x + 2), int(x + bw - 2), 4):
                    if next(r) > 0.55:
                        s.rect(wx, wy, wx + 1.4, wy + 1.6, lit)
        x += bw + 1


def flames(s, cx, base, wdt, hgt):
    s.poly([(cx - wdt, base), (cx - wdt * .6, base - hgt * .6),
            (cx - wdt * .25, base - hgt * .35), (cx, base - hgt),
            (cx + wdt * .3, base - hgt * .45), (cx + wdt * .6, base - hgt * .7),
            (cx + wdt, base)], (240, 96, 20))
    s.poly([(cx - wdt * .6, base), (cx - wdt * .3, base - hgt * .45),
            (cx, base - hgt * .7), (cx + wdt * .3, base - hgt * .4),
            (cx + wdt * .6, base)], (252, 186, 40))
    s.poly([(cx - wdt * .25, base), (cx, base - hgt * .35),
            (cx + wdt * .25, base)], (255, 240, 170))


def smoke(s, x, y, n, col=(70, 70, 78), step=(5, -6), r0=5):
    for i in range(n):
        rr = r0 + i * 1.6
        s.ell(x + step[0] * i, y + step[1] * i, rr * 1.2, rr, col)


def drone(s, x, y, k=1.0, col=(25, 25, 30)):
    s.poly([(x - 7 * k, y + 2 * k), (x + 7 * k, y), (x - 7 * k, y - 2 * k),
            (x - 4 * k, y)], col)
    s.line([(x - 4 * k, y - 4 * k), (x - 2 * k, y + 4 * k)], col, 1.2 * k)


def flag_tricolour(s, x, y, w, h, cols, vertical=False):
    n = len(cols)
    for i, c in enumerate(cols):
        if vertical:
            s.rect(x + w * i / n, y, x + w * (i + 1) / n, y + h, c)
        else:
            s.rect(x, y + h * i / n, x + w, y + h * (i + 1) / n, c)


def star(s, cx, cy, r, col, pts=5):
    out = []
    for i in range(pts * 2):
        a = -math.pi / 2 + i * math.pi / pts
        rr = r if i % 2 == 0 else r * 0.42
        out.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    s.poly(out, col)


def pole_flag(s, x, base, ph, drawflag, fw=26, fh=17):
    s.line([(x, base), (x, base - ph)], (90, 90, 96), 1.4)
    drawflag(s, x + 1, base - ph + 1, fw, fh)


def scene_kyiv(s):
    s.grad(0, s.h * .7, (26, 28, 70), (232, 120, 70))
    base = s.h * .72
    skyline(s, base, (40, 36, 60), 11, lit=(250, 214, 120), hmin=14, hmax=40)
    # the mall: wide low block, centre, burning
    mx0, mx1 = s.w * .34, s.w * .70
    s.rect(mx0, base - 26, mx1, base, (88, 80, 96))
    s.rect(mx0, base - 26, mx1, base - 22, (60, 54, 70))
    for i in range(7):
        gx = mx0 + 6 + i * (mx1 - mx0 - 12) / 7
        s.rect(gx, base - 18, gx + 8, base - 8, (250, 200, 110))
    smoke(s, s.w * .55, base - 34, 6, (54, 50, 58), (6, -5), 6)
    flames(s, s.w * .46, base - 22, 14, 26)
    flames(s, s.w * .60, base - 22, 10, 18)
    s.rect(0, base, s.w, s.h, (30, 28, 40))
    for i, (dx, dy, k) in enumerate([(.2, .36, 1.3), (.3, .2, 1.0),
                                     (.8, .34, 1.2), (.9, .5, .9)]):
        drone(s, s.w * dx, s.h * dy, k, (18, 16, 22))


def scene_bitcoin(s):
    s.grad(0, s.h, (16, 24, 44), (34, 20, 30))
    for gx in range(0, s.w, 18):
        s.line([(gx, 0), (gx, s.h)], (40, 52, 80), .5)
    for gy in range(6, s.h, 14):
        s.line([(0, gy), (s.w, gy)], (40, 52, 80), .5)
    # candles: rise then crash
    vals = [62, 58, 55, 57, 52, 50, 53, 48, 46, 49, 44, 40, 36, 24, 14]
    n = len(vals)
    cw = (s.w * .62) / n
    prev = 66
    top, bot = s.h * .12, s.h * .74
    def yv(v):
        return bot - (v / 70.0) * (bot - top)
    for i, v in enumerate(vals):
        x = s.w * .12 + i * cw
        up = v > prev
        col = (34, 197, 94) if up else (239, 68, 68)
        hi, lo = max(v, prev) + 3, min(v, prev) - 3
        s.line([(x + cw * .4, yv(hi)), (x + cw * .4, yv(lo))], col, 1)
        s.rect(x + cw * .1, yv(max(v, prev)), x + cw * .7, yv(min(v, prev)), col)
        prev = v
    # crash arrow
    ax0, ay0 = s.w * .48, s.h * .18
    ax1, ay1 = s.w * .70, s.h * .66
    s.line([(ax0, ay0), (ax1, ay1)], (255, 90, 90), 3)
    ang = math.atan2(ay1 - ay0, ax1 - ax0)
    L = 9
    s.poly([(ax1 + 4 * math.cos(ang), ay1 + 4 * math.sin(ang)),
            (ax1 - L * math.cos(ang - .5), ay1 - L * math.sin(ang - .5)),
            (ax1 - L * math.cos(ang + .5), ay1 - L * math.sin(ang + .5))],
           (255, 90, 90))
    # coin with a drawn B
    cx, cy, r = s.w * .86, s.h * .38, min(s.h * .28, 20)
    s.ell(cx, cy, r, r, (247, 147, 26), outline=(255, 205, 110), width=1)
    s.ell(cx, cy, r * .78, r * .78, None, outline=(255, 190, 90), width=1)
    bx, bh = cx - r * .28, r * .9
    s.rect(bx, cy - bh / 2, bx + r * .14, cy + bh / 2, WHITE)
    s.d.rounded_rectangle([bx * SS, (cy - bh / 2) * SS, (bx + r * .62) * SS,
                           cy * SS], radius=int(r * .24 * SS), outline=WHITE,
                          width=int(r * .14 * SS))
    s.d.rounded_rectangle([bx * SS, cy * SS, (bx + r * .72) * SS,
                           (cy + bh / 2) * SS], radius=int(r * .26 * SS),
                          outline=WHITE, width=int(r * .14 * SS))
    for ox in (.1, .36):
        s.rect(bx + r * ox, cy - bh / 2 - r * .16, bx + r * ox + r * .09,
               cy - bh / 2, WHITE)
        s.rect(bx + r * ox, cy + bh / 2, bx + r * ox + r * .09,
               cy + bh / 2 + r * .16, WHITE)


def soldier(s, x, base, k=1.0, body=(84, 96, 62), helm=(64, 78, 48)):
    s.rect(x - 3 * k, base - 14 * k, x + 3 * k, base - 5 * k, body)
    s.rect(x - 2.6 * k, base - 5 * k, x - .4 * k, base, (60, 60, 50))
    s.rect(x + .4 * k, base - 5 * k, x + 2.6 * k, base, (60, 60, 50))
    s.ell(x, base - 16.5 * k, 2.4 * k, 2.4 * k, (200, 160, 120))
    s.d.pieslice([(x - 3.2 * k) * SS, (base - 20.5 * k) * SS,
                  (x + 3.2 * k) * SS, (base - 14 * k) * SS], 180, 360,
                 fill=helm)


def scene_gaza(s):
    s.grad(0, s.h * .62, (120, 180, 230), (238, 214, 170))
    s.rect(0, s.h * .62, s.w, s.h, (222, 190, 136))
    s.poly([(0, s.h * .62), (s.w * .3, s.h * .55), (s.w * .6, s.h * .6),
            (s.w, s.h * .54), (s.w, s.h * .64), (0, s.h * .66)], (205, 170, 120))
    # ruined buildings at the horizon
    for i, (x, hh) in enumerate([(.05, 22), (.13, 30), (.2, 16), (.84, 26),
                                  (.92, 18)]):
        bx = s.w * x
        s.rect(bx, s.h * .62 - hh, bx + 16, s.h * .62, (176, 160, 140))
        s.poly([(bx, s.h * .62 - hh), (bx + 7, s.h * .62 - hh - 5),
                (bx + 16, s.h * .62 - hh)], (176, 160, 140))
        for wy in range(int(s.h * .62 - hh + 4), int(s.h * .62 - 3), 6):
            s.rect(bx + 3, wy, bx + 6, wy + 3, (90, 80, 70))
            s.rect(bx + 10, wy, bx + 13, wy + 3, (90, 80, 70))
    # armoured vehicle
    vx, vy = s.w * .62, s.h * .66
    s.rrect(vx, vy - 14, vx + 50, vy, 3, (110, 122, 84))
    s.rect(vx + 14, vy - 22, vx + 34, vy - 14, (96, 108, 72))
    s.line([(vx + 34, vy - 19), (vx + 52, vy - 21)], (80, 90, 60), 2)
    for wx in (vx + 9, vx + 25, vx + 41):
        s.ell(wx, vy, 5, 5, (40, 40, 40))
    # row of troops
    base = s.h * .76
    for i in range(9):
        soldier(s, s.w * .06 + i * 11, base, 1.05)
    # tent
    s.poly([(s.w * .86, s.h * .7), (s.w * .93, s.h * .6),
            (s.w * 1.0, s.h * .7)], (238, 238, 232))


def scene_tanker(s):
    s.grad(0, s.h * .5, (250, 176, 96), (250, 220, 170))
    s.poly([(0, s.h * .5), (s.w * .18, s.h * .36), (s.w * .3, s.h * .45),
            (s.w * .45, s.h * .34), (s.w * .62, s.h * .5)], (160, 120, 100))
    s.grad(s.h * .5, s.h, (40, 110, 150), (16, 52, 90))
    smoke(s, s.w * .58, s.h * .26, 7, (40, 38, 44), (7, -4), 6)
    # tanker hull
    y = s.h * .54
    s.poly([(s.w * .12, y), (s.w * .84, y), (s.w * .80, y + 15),
            (s.w * .16, y + 15)], (176, 30, 34))
    s.rect(s.w * .12, y - 4, s.w * .84, y, (40, 40, 48))
    s.rect(s.w * .70, y - 22, s.w * .80, y - 4, (236, 236, 236))
    s.rect(s.w * .73, y - 30, s.w * .76, y - 22, (60, 60, 66))
    for i in range(5):
        s.ell(s.w * (.2 + i * .09), y - 5, 6, 3, (200, 200, 205))
    flames(s, s.w * .52, y - 3, 16, 26)
    s.line([(s.w * .1, y + 16), (s.w * .9, y + 16)], (200, 230, 240), .8)
    # mine
    mx, my = s.w * .9, s.h * .66
    s.ell(mx, my, 7, 7, (30, 30, 34))
    for a in range(0, 360, 45):
        ra = math.radians(a)
        s.line([(mx + 6 * math.cos(ra), my + 6 * math.sin(ra)),
                (mx + 10 * math.cos(ra), my + 10 * math.sin(ra))],
               (30, 30, 34), 1.6)


def hazmat(s, x, base, k=1.0):
    s.rrect(x - 4 * k, base - 17 * k, x + 4 * k, base - 4 * k, 2 * k,
            (250, 214, 40))
    s.rect(x - 3.5 * k, base - 4 * k, x - .5 * k, base, (240, 200, 30))
    s.rect(x + .5 * k, base - 4 * k, x + 3.5 * k, base, (240, 200, 30))
    s.ell(x, base - 20 * k, 3.6 * k, 3.6 * k, (250, 220, 60))
    s.rrect(x - 2.4 * k, base - 22 * k, x + 2.4 * k, base - 18.5 * k, 1 * k,
            (60, 110, 150))


def scene_ebola(s):
    s.grad(0, s.h * .6, (150, 200, 230), (220, 236, 230))
    s.poly([(0, s.h * .6), (s.w * .25, s.h * .42), (s.w * .5, s.h * .56),
            (s.w * .75, s.h * .4), (s.w, s.h * .55), (s.w, s.h * .7),
            (0, s.h * .7)], (64, 140, 70))
    s.rect(0, s.h * .62, s.w, s.h, (176, 120, 70))
    for tx, tw_ in ((.05, .38), (.47, .32)):
        x0, x1 = s.w * tx, s.w * (tx + tw_)
        top = s.h * .22
        s.poly([(x0, s.h * .72), (x0 + 6, top + 10), ((x0 + x1) / 2, top),
                (x1 - 6, top + 10), (x1, s.h * .72)], (246, 246, 244))
        s.poly([((x0 + x1) / 2 - 7, s.h * .72), ((x0 + x1) / 2 - 5, s.h * .56),
                ((x0 + x1) / 2 + 5, s.h * .56), ((x0 + x1) / 2 + 7, s.h * .72)],
               (190, 190, 190))
        cx, cy = (x0 + x1) / 2, top + 14
        s.rect(cx - 7, cy - 2.5, cx + 7, cy + 2.5, (220, 30, 40))
        s.rect(cx - 2.5, cy - 7, cx + 2.5, cy + 7, (220, 30, 40))
    hazmat(s, s.w * .86, s.h * .74, 1.25)
    hazmat(s, s.w * .94, s.h * .76, 1.1)


def scene_clipper(s):
    s.grad(0, s.h, (4, 6, 22), (14, 20, 60))
    r = lcg(7)
    for _ in range(60):
        x, y = next(r) * s.w, next(r) * s.h * .7
        q = .4 + next(r) * .7
        s.ell(x, y, q * .5, q * .5, (230, 230, 255))
    # Earth limb
    R = s.w * 1.1
    cx, cy = s.w * .45, s.h + R * .82
    s.ell(cx, cy, R + 4, R + 4, (90, 160, 255))
    s.ell(cx, cy, R, R, (28, 92, 190))
    s.ell(cx - 20, cy - R * .02, R * .9, R * .985, (36, 120, 70))
    s.ell(cx + 40, cy + 6, R * .9, R, (28, 92, 190))
    # trajectory
    pts = [(s.w * (.02 + i * .05), s.h * (.78 - .55 * math.sin(i / 19 * math.pi * .9)))
           for i in range(20)]
    for i in range(0, len(pts) - 1, 2):
        s.line([pts[i], pts[i + 1]], (255, 220, 120), 1)
    # spacecraft with long solar arrays
    x, y = s.w * .58, s.h * .48
    s.rect(x - 4, y - 6, x + 4, y + 6, (230, 230, 230))
    s.ell(x, y - 9, 6, 3, (240, 240, 240))
    for side in (-1, 1):
        x0 = x + side * 6
        x1 = x + side * 40
        s.rect(min(x0, x1), y - 4, max(x0, x1), y + 4, (40, 60, 140))
        for k in range(1, 6):
            gx = x0 + (x1 - x0) * k / 6
            s.line([(gx, y - 4), (gx, y + 4)], (120, 140, 210), .6)
    s.line([(x, y + 6), (x, y + 14)], (200, 200, 200), 1)


def scene_elnino(s):
    s.grad(0, s.h * .35, (250, 200, 120), (250, 150, 80))
    s.ell(s.w * .2, s.h * .2, 11, 11, (255, 236, 150))
    bands = [(30, 80, 170), (40, 130, 200), (120, 200, 220), (250, 210, 90),
             (245, 140, 40), (220, 50, 30), (245, 140, 40), (250, 210, 90),
             (120, 200, 220), (40, 130, 200)]
    y0 = s.h * .35
    bh = (s.h - y0) / len(bands)
    for i, c in enumerate(bands):
        yy = y0 + i * bh
        pts = [(0, yy)]
        for k in range(0, 21):
            pts.append((s.w * k / 20, yy + 2 * math.sin(k * .9 + i)))
        pts += [(s.w, yy + bh + 2), (0, yy + bh + 2)]
        s.poly(pts, c)
    # thermometer
    tx, ty = s.w * .82, s.h * .1
    s.rrect(tx - 6, ty, tx + 6, ty + s.h * .48, 6, WHITE, outline=(60, 60, 60))
    s.rect(tx - 3, ty + s.h * .1, tx + 3, ty + s.h * .5, (220, 30, 30))
    s.ell(tx, ty + s.h * .54, 9, 9, (220, 30, 30), outline=(60, 60, 60))
    for k in range(5):
        s.line([(tx + 6, ty + 6 + k * 9), (tx + 10, ty + 6 + k * 9)],
               (60, 60, 60), .8)


def person(s, x, base, k, suit, head=(214, 170, 130)):
    s.rrect(x - 6 * k, base - 12 * k, x + 6 * k, base, 3 * k, suit)
    s.ell(x, base - 15.5 * k, 3.8 * k, 3.8 * k, head)


def scene_senate(s):
    s.grad(0, s.h, (60, 40, 50), (110, 70, 60))
    # back wall with columns + screen showing a chip
    for i in range(6):
        cx = s.w * (.06 + i * .18)
        s.rect(cx, 0, cx + 7, s.h * .5, (140, 100, 80))
    sx0, sx1, sy0, sy1 = s.w * .4, s.w * .6, s.h * .04, s.h * .3
    s.rect(sx0, sy0, sx1, sy1, (20, 30, 40), outline=(200, 200, 200))
    cx, cy = (sx0 + sx1) / 2, (sy0 + sy1) / 2
    cs = (sy1 - sy0) * .34
    s.rect(cx - cs, cy - cs, cx + cs, cy + cs, (118, 185, 0))
    s.rect(cx - cs * .55, cy - cs * .55, cx + cs * .55, cy + cs * .55,
           (40, 60, 20))
    for k in range(-2, 3):
        o = k * cs * .34
        for a, b in (((cx + o, cy - cs), (cx + o, cy - cs - 4)),
                     ((cx + o, cy + cs), (cx + o, cy + cs + 4)),
                     ((cx - cs, cy + o), (cx - cs - 4, cy + o)),
                     ((cx + cs, cy + o), (cx + cs + 4, cy + o))):
            s.line([a, b], (200, 220, 160), 1)
    # senators on a raised curved dais
    dais = s.h * .5
    for i in range(7):
        x = s.w * (.08 + i * .14)
        person(s, x, dais, 1.0, (40, 44, 60))
    s.poly([(0, dais), (s.w, dais), (s.w, dais + 14), (0, dais + 14)],
           (120, 70, 40))
    s.rect(0, dais, s.w, dais + 2, (170, 110, 60))
    # witness table and Huang in a black jacket
    ty = s.h * .76
    person(s, s.w * .5, ty, 1.5, (12, 12, 14), head=(222, 186, 150))
    s.rect(s.w * .5 - 3.5, ty - 25, s.w * .5 + 3.5, ty - 22.5, (90, 90, 90))
    s.rect(s.w * .28, ty - 2, s.w * .72, ty + 10, (96, 54, 30))
    s.line([(s.w * .54, ty - 2), (s.w * .58, ty - 14)], (30, 30, 30), 1.2)
    s.ell(s.w * .585, ty - 15, 1.8, 1.8, (30, 30, 30))
    s.rect(0, ty + 10, s.w, s.h, (70, 40, 34))


def flag_dk(s, x, y, w, h):
    s.rect(x, y, x + w, y + h, (198, 12, 48))
    s.rect(x + w * .3, y, x + w * .42, y + h, WHITE)
    s.rect(x, y + h * .42, x + w, y + h * .58, WHITE)


def flag_fr(s, x, y, w, h):
    flag_tricolour(s, x, y, w, h, [(0, 50, 150), WHITE, (230, 30, 50)], True)


def scene_shield(s):
    s.grad(0, s.h, (30, 50, 100), (90, 130, 190))
    cx, top = s.w * .5, s.h * .1
    sw, sh = s.h * .66, s.h * .84
    pts = [(cx - sw / 2, top), (cx + sw / 2, top), (cx + sw / 2, top + sh * .5),
           (cx, top + sh), (cx - sw / 2, top + sh * .5)]
    s.poly(pts, (220, 226, 240))
    inner = [(cx - sw / 2 + 5, top + 5), (cx + sw / 2 - 5, top + 5),
             (cx + sw / 2 - 5, top + sh * .5 - 2), (cx, top + sh - 8),
             (cx - sw / 2 + 5, top + sh * .5 - 2)]
    s.poly(inner, (36, 60, 120))
    # atom mark inside the shield
    ax, ay = cx, top + sh * .42
    for ang in (0, 60, 120):
        rad = math.radians(ang)
        pts2 = []
        for t in range(0, 37):
            u = t / 36 * 2 * math.pi
            px, py = 16 * math.cos(u), 6 * math.sin(u)
            pts2.append((ax + px * math.cos(rad) - py * math.sin(rad),
                         ay + px * math.sin(rad) + py * math.cos(rad)))
        s.line(pts2, (250, 214, 90), 1.3)
    s.ell(ax, ay, 3, 3, (250, 214, 90))
    base = s.h * .96
    pole_flag(s, s.w * .12, base, s.h * .6, flag_dk, 36, 24)
    pole_flag(s, s.w * .72, base, s.h * .6, flag_fr, 36, 24)
    s.rect(0, base, s.w, s.h, (40, 60, 90))


def flag_cn(s, x, y, w, h):
    s.rect(x, y, x + w, y + h, (222, 41, 16))
    star(s, x + w * .17, y + h * .27, h * .2, (255, 222, 0))
    for dx, dy in ((.34, .1), (.4, .2), (.4, .35), (.34, .45)):
        star(s, x + w * dx, y + h * dy, h * .07, (255, 222, 0))


def flag_kp(s, x, y, w, h):
    s.rect(x, y, x + w, y + h, (2, 79, 162))
    s.rect(x, y + h * .17, x + w, y + h * .83, WHITE)
    s.rect(x, y + h * .2, x + w, y + h * .8, (237, 28, 39))
    s.ell(x + w * .36, y + h * .5, h * .2, h * .2, WHITE)
    star(s, x + w * .36, y + h * .5, h * .19, (237, 28, 39))


def scene_kim(s):
    s.grad(0, s.h * .6, (150, 190, 230), (230, 220, 200))
    # Great Hall-style facade
    s.rect(s.w * .18, s.h * .2, s.w * .82, s.h * .66, (214, 196, 160))
    s.rect(s.w * .16, s.h * .16, s.w * .84, s.h * .22, (190, 168, 128))
    for i in range(10):
        x = s.w * (.21 + i * .064)
        s.rect(x, s.h * .24, x + 4, s.h * .66, (236, 224, 196))
    s.rect(0, s.h * .66, s.w, s.h, (170, 160, 150))
    # red carpet in perspective
    s.poly([(s.w * .44, s.h * .66), (s.w * .56, s.h * .66),
            (s.w * .7, s.h), (s.w * .3, s.h)], (200, 24, 40))
    # honour guard
    for i in range(4):
        for side in (-1, 1):
            x = s.w * .5 + side * (s.w * .16 + i * s.w * .045)
            b = s.h * (.82 + i * .045)
            s.rect(x - 2, b - 13, x + 2, b, (40, 70, 50))
            s.ell(x, b - 15, 2, 2, (214, 170, 130))
            s.line([(x + 3, b - 18), (x + 3, b - 4)], (60, 60, 60), .8)
    pole_flag(s, s.w * .05, s.h * .86, s.h * .52, flag_cn, 32, 21)
    pole_flag(s, s.w * .79, s.h * .86, s.h * .52, flag_kp, 32, 21)


def flag_ve(s, x, y, w, h):
    flag_tricolour(s, x, y, w, h, [(255, 205, 0), (0, 36, 125), (207, 20, 43)])
    for i in range(8):
        a = math.pi * (1.1 + .8 * i / 7)
        star(s, x + w / 2 + w * .22 * math.cos(a),
             y + h * .62 + h * .3 * math.sin(a), h * .05, WHITE)


def plane(s, x, y, k, body=(240, 240, 244), tail=(200, 30, 40), ang=0.0):
    def rot(px, py):
        ca, sa = math.cos(ang), math.sin(ang)
        return (x + (px * ca - py * sa) * k, y + (px * sa + py * ca) * k)
    s.poly([rot(-20, -2), rot(16, -2.5), rot(21, 0), rot(16, 2.5), rot(-20, 2)],
           body)
    s.poly([rot(-2, 0), rot(-10, 12), rot(-5, 12), rot(6, 0)], (200, 204, 212))
    s.poly([rot(-2, 0), rot(-10, -10), rot(-5, -10), rot(6, 0)], (210, 214, 222))
    s.poly([rot(-20, -2), rot(-24, -10), rot(-18, -10), rot(-13, -2)], tail)


def scene_gonzalez(s):
    s.grad(0, s.h * .7, (60, 50, 110), (250, 150, 90))
    s.ell(s.w * .72, s.h * .6, 16, 16, (255, 210, 130))
    s.poly([(0, s.h * .7), (s.w * .2, s.h * .52), (s.w * .38, s.h * .64),
            (s.w * .55, s.h * .5), (s.w * .8, s.h * .66), (s.w, s.h * .58),
            (s.w, s.h * .72), (0, s.h * .72)], (70, 60, 90))
    s.rect(0, s.h * .72, s.w, s.h, (60, 60, 70))
    for i in range(8):
        x = s.w * (.05 + i * .13)
        s.rect(x, s.h * .76, x + 12, s.h * .78, (250, 240, 200))
    plane(s, s.w * .6, s.h * .5, 1.5, tail=(0, 36, 125), ang=0.18)
    pole_flag(s, s.w * .08, s.h * .8, s.h * .62, flag_ve, 36, 24)


def scene_spicejet(s):
    s.grad(0, s.h * .55, (170, 200, 230), (226, 230, 236))
    # terminal + departures board, every row marked cancelled in red
    s.rect(s.w * .3, s.h * .14, s.w * .7, s.h * .55, (60, 66, 80))
    s.rect(s.w * .33, s.h * .2, s.w * .67, s.h * .5, (16, 20, 28))
    for k in range(4):
        yy = s.h * (.24 + k * .065)
        s.rect(s.w * .35, yy, s.w * .53, yy + s.h * .035, (240, 180, 40))
        s.rect(s.w * .55, yy, s.w * .65, yy + s.h * .035, (230, 40, 40))
    s.rect(0, s.h * .55, s.w, s.h, (150, 150, 154))
    for i in range(6):
        x = s.w * (.04 + i * .17)
        s.rect(x, s.h * .74, x + 14, s.h * .76, (250, 230, 120))
    plane(s, s.w * .2, s.h * .64, 1.4, tail=(220, 30, 30))
    plane(s, s.w * .8, s.h * .66, 1.4, tail=(220, 30, 30))
    for i in range(4):
        x = s.w * (.05 + i * .06)
        s.rect(x, s.h * .74, x + 8, s.h * .78,
               (230, 40, 40) if i % 2 == 0 else WHITE)


def flag_th(s, x, y, w, h):
    flag_tricolour(s, x, y, w, h, [(165, 25, 49), WHITE, (45, 42, 74),
                                   (45, 42, 74), WHITE, (165, 25, 49)])


def scene_court(s):
    s.grad(0, s.h * .7, (110, 160, 220), (220, 230, 240))
    # court building
    x0, x1 = s.w * .14, s.w * .74
    s.poly([(x0 - 6, s.h * .3), ((x0 + x1) / 2, s.h * .08), (x1 + 6, s.h * .3)],
           (236, 228, 210))
    s.rect(x0 - 6, s.h * .3, x1 + 6, s.h * .35, (214, 204, 182))
    for i in range(6):
        cx = x0 + 4 + i * (x1 - x0 - 8) / 5
        s.rect(cx - 3.5, s.h * .35, cx + 3.5, s.h * .74, (246, 240, 228))
    s.rect(x0 - 10, s.h * .74, x1 + 10, s.h * .8, (200, 190, 170))
    s.rect(0, s.h * .8, s.w, s.h, (120, 110, 100))
    # gavel and block
    gx, gy = s.w * .86, s.h * .76
    s.rrect(gx - 14, gy, gx + 14, gy + 6, 2, (110, 60, 30))
    s.line([(gx - 18, gy - 24), (gx + 4, gy - 6)], (130, 74, 36), 3)
    s.d.polygon(s.p([(gx - 26, gy - 26), (gx - 16, gy - 36), (gx - 8, gy - 28),
                     (gx - 18, gy - 18)]), fill=(150, 86, 40))
    pole_flag(s, s.w * .8, s.h * .8, s.h * .5, flag_th, 30, 20)


SCENES = {
    "kyiv": scene_kyiv, "bitcoin": scene_bitcoin, "gaza": scene_gaza,
    "tanker": scene_tanker, "ebola": scene_ebola, "clipper": scene_clipper,
    "elnino": scene_elnino, "senate": scene_senate, "shield": scene_shield,
    "kim": scene_kim, "gonzalez": scene_gonzalez, "spicejet": scene_spicejet,
    "court": scene_court,
}


def paint_scene(img, kind, x, y, w, h):
    s = Sc(int(w), int(h))
    SCENES[kind](s)
    img.paste(s.done(), (int(x), int(y)))


# =================================================================== layout
M = 8          # outer margin
GAP = 6        # gap between cards


def region_counts():
    cnt = {r: 0 for r in REGION_ORDER}
    for c in CARDS:
        cnt[c["region"]] += 1
    for it in LIST:
        cnt[it[0]] += 1
    return cnt


def all_fields():
    return sorted({c["field"] for c in CARDS} | {it[1] for it in LIST})


def badge(d, cx, cy, n, col, parent, r=11):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col, outline=WHITE,
              width=2)
    f = inter(12 if r >= 11 else 9, "Bold")
    text(d, (cx, cy + .5), str(n), f, WHITE, parent, anchor="mm")


def tag(d, x, y, label, parent, size=9, right=False):
    f = inter(size, "Bold")
    wdt = tw(label, f) + 10
    hgt = size + 7
    if right:
        x = x - wdt
    d.rounded_rectangle([x, y, x + wdt, y + hgt], radius=3, fill=CERT[label])
    text(d, (x + wdt / 2, y + hgt / 2 + .5), label, f, WHITE, parent,
         anchor="mm")
    return wdt


def fact_chip(d, x, y, label, parent, size=11):
    f = inter(size, "ExtraBold")
    wdt = tw(label, f) + 14
    hgt = size + 9
    d.rounded_rectangle([x, y - hgt, x + wdt, y], radius=4,
                        fill=(14, 20, 36), outline=GOLD, width=1)
    text(d, (x + 7, y - hgt / 2 + .5), label, f, WHITE, parent, anchor="lm")


def card_spec(c, lead, w):
    iw = w - 16
    if lead:
        kf, hf, bf, wf, sf = (inter(10, "Bold"), slab(19, "ExtraBold"),
                              inter(12), inter(11), inter(10))
        hl, bl, wl = 22, 15, 14
    else:
        kf, hf, bf, wf, sf = (inter(9, "Bold"), slab(15, "Bold"),
                              inter(11), inter(11), inter(9))
        hl, bl, wl = 18, 14, 14
    # shrink the headline one step at a time until it fits two lines
    hs = hf.size
    while len(wrap(c["head"], hf, iw)) > 2:
        hs -= 1
        hf = slab(hs, "ExtraBold" if lead else "Bold")
        hl = int(hs * 1.17) + 1
    hlines = wrap(c["head"], hf, iw)
    blines = wrap(c["body"], bf, iw)
    assert len(blines) <= 3, c["head"]
    wlines = []
    if lead:
        lab = "WHY IT MATTERS  "
        lw = tw(lab, inter(11, "Bold"))
        first = wrap(c["why"], wf, iw - lw)
        rest = " ".join(c["why"].split()[len(first[0].split()):]) if first else ""
        wlines = [first[0]] + (wrap(rest, wf, iw) if rest else [])
    h = 12 + len(hlines) * hl + len(blines) * bl + len(wlines) * wl + 11
    return dict(kf=kf, hf=hf, bf=bf, wf=wf, sf=sf, hl=hl, bl=bl, wl=wl,
                hlines=hlines, blines=blines, wlines=wlines, content=h)


def draw_card(img, d, c, x, y, w, h, scene_h, lead):
    name = f"card{c['n']}"
    panel(name, (x, y, x + w, y + h))
    rc = REGION_COL[c["region"]]
    d.rectangle([x, y, x + w, y + h], fill=(255, 253, 248), outline=RULE)
    band = 21 if lead else 18
    paint_scene(img, c["scene"], x + 1, y + 1, w - 1, scene_h)
    by0, by1 = y + 1 + scene_h - band, y + 1 + scene_h
    # translucent caption band over the bottom of the scene
    box = (x + 1, by0, x + w - 1, by1)
    region = img.crop(box)
    dark = Image.new("RGB", region.size, (12, 18, 34))
    img.paste(Image.blend(region, dark, 0.84), box)
    d.line([(x + 1, by0), (x + w - 1, by0)], fill=GOLD, width=1)
    cf = inter(13 if lead else 11, "ExtraBold")
    assert tw(c["chip"], cf) < w - 12, c["chip"]
    text(d, (x + w / 2, (by0 + by1) / 2 + 1), c["chip"], cf, WHITE, name,
         anchor="mm")
    d.rectangle([x + 1, y + 1 + scene_h, x + w - 1, y + scene_h + 3], fill=rc)
    badge(d, x + 15, y + 15, c["n"], rc, name, r=12 if lead else 11)
    tag(d, x + w - 6, y + 6, c["cert"], name, size=9, right=True)
    sp = card_spec(c, lead, w)
    # vertical balance: share the slack among the 4-5 gaps
    top = y + scene_h + 4
    avail = (y + h - 6) - top
    ngaps = 5 if lead else 4
    slack = avail - sp["content"]
    assert slack >= ngaps * 2, (c["head"], slack)
    g = slack / ngaps
    cy = top + g
    kick = f"{c['place']} · {c['field']}"
    text(d, (x + 8, cy), kick, sp["kf"], rc, name)
    cy += 12 + g * .6
    for ln in sp["hlines"]:
        text(d, (x + 8, cy), ln, sp["hf"], INK, name)
        cy += sp["hl"]
    cy += g * .7
    for ln in sp["blines"]:
        text(d, (x + 8, cy), ln, sp["bf"], BODY, name)
        cy += sp["bl"]
    if lead:
        cy += g * .7
        lab = "WHY IT MATTERS  "
        lf = inter(11, "Bold")
        lw = tw(lab, lf)
        text(d, (x + 8, cy), lab.strip(), lf, RED, name)
        for i, ln in enumerate(sp["wlines"]):
            text(d, (x + 8 + (lw if i == 0 else 0), cy), ln, sp["wf"], INK, name)
            cy += sp["wl"]
    # sources on the last baseline
    sy = y + h - 7
    text(d, (x + 8, sy), "Thu 3 Dec · " + c["src"], sp["sf"], MUTED, name,
         anchor="ls")
    last = d.textbbox((x + 8, sy), "Thu", font=sp["sf"], anchor="ls")[3]
    assert last + 2 <= y + h, c["head"]
    assert cy <= sy - 9, (c["head"], cy, sy)


def draw_numbers(d, x, y, w, h):
    panel("numbers", (x, y, x + w, y + h))
    d.rectangle([x, y, x + w, y + h], fill=NAVY)
    d.rectangle([x, y, x + w, y + 3], fill=GOLD)
    text(d, (x + 12, y + 11), "THE DAY IN NUMBERS", inter(12, "ExtraBold"),
         GOLD, "numbers")
    top = y + 32
    rowh = (y + h - 4 - top) / len(NUMBERS)
    nf, lf = slab(25, "Black"), inter(11, "Medium")
    numw = max(tw(n, nf) for n, _ in NUMBERS) + 10
    for i, (num, lab) in enumerate(NUMBERS):
        ry = top + i * rowh
        if i:
            d.line([(x + 12, ry), (x + w - 12, ry)], fill=(62, 80, 120), width=1)
        mid = ry + rowh / 2
        text(d, (x + 12, mid + 1), num, nf, GOLD if i == 0 else WHITE,
             "numbers", anchor="lm")
        lines = wrap(lab, lf, w - 24 - numw)
        assert len(lines) <= 2, lab
        ly = mid - (len(lines) * 13) / 2 + 6.5
        for ln in lines:
            text(d, (x + 12 + numw, ly), ln, lf, (204, 214, 232), "numbers",
                 anchor="lm")
            ly += 13


def draw_header(d):
    panel("strip", (0, 0, W, 22))
    d.rectangle([0, 0, W, 22], fill=NAVY)
    text(d, (M + 2, 11), "THE WORLD ON ONE PAGE", inter(11, "ExtraBold"), WHITE,
         "strip", anchor="lm")
    nf = len(all_fields())
    right = (f"{len(CARDS) + len(LIST)} DATED STORIES · {len(REGION_ORDER)} "
             f"REGIONS · {nf} FIELDS · ALL FROM THURSDAY 3 DEC 2026, UTC")
    text(d, (W - M - 2, 11), right, inter(11, "Bold"), GOLD, "strip",
         anchor="rm")
    panel("title", (0, 22, W, 103))
    tf = slab(58, "Black")
    text(d, (W / 2, 48), "Thursday 3 December 2026", tf, NAVY, "title",
         anchor="mm")
    df = font(ITAL, 17)
    assert tw(DECK, df) < W - 30
    text(d, (W / 2, 92), DECK, df, RED, "title", anchor="mm")


def draw_chips(d, y):
    panel("chips", (0, y, W, y + 20))
    cnt = region_counts()
    f = inter(10, "Bold")
    items = []
    for r in REGION_ORDER:
        lab = f"{REGION_CHIP.get(r, r.upper())} {cnt[r]}"
        items.append((r, lab, tw(lab, f) + 14))
    total = sum(i[2] for i in items) + 5 * (len(items) - 1)
    x = (W - total) / 2
    for r, lab, wd in items:
        d.rounded_rectangle([x, y + 2, x + wd, y + 18], radius=8,
                            fill=REGION_COL[r])
        text(d, (x + wd / 2, y + 10.5), lab, f, WHITE, "chips", anchor="mm")
        x += wd + 5


def draw_timeline(d, y, h=22):
    panel("timeline", (M, y, W - M, y + h))
    d.rectangle([M, y, W - M, y + h], fill=NAVY)
    lf = inter(10, "ExtraBold")
    lab = "THURSDAY IN UTC"
    lw = tw(lab, lf) + 16
    d.rectangle([M, y, M + lw, y + h], fill=RED)
    text(d, (M + 8, y + h / 2), lab, lf, WHITE, "timeline", anchor="lm")
    x0 = M + lw + 10
    slot = (W - M - 6 - x0) / len(TIMELINE)
    tf, nf = inter(12, "ExtraBold"), inter(11, "Medium")
    for i, (t, s) in enumerate(TIMELINE):
        x = x0 + i * slot
        b = text(d, (x, y + h / 2), t, tf, GOLD, "timeline", anchor="lm")
        b2 = text(d, (b[2] + 5, y + h / 2), s, nf, WHITE, "timeline",
                  anchor="lm")
        assert b2[2] < x + slot - 6, s


def load_land():
    with open(os.path.join(HERE, "land.geojson")) as f:
        gj = json.load(f)
    polys = []
    for feat in gj["features"]:
        g = feat["geometry"]
        if g["type"] == "Polygon":
            polys.append(g["coordinates"])
        elif g["type"] == "MultiPolygon":
            polys.extend(g["coordinates"])
    return polys


def draw_list(d, x, y, w, bottom):
    panel("list", (x, y, x + w, bottom))
    hf = slab(13, "ExtraBold")
    b = text(d, (x, y), "ALSO ON THURSDAY 3 DECEMBER:", hf, NAVY, "list")
    text(d, (b[2] + 6, y), f"{len(LIST)} MORE STORIES, BY REGION", hf, RED,
         "list")
    outlets = []
    for it in LIST:
        if it[4] not in outlets:
            outlets.append(it[4])
    ol = "Outlets: " + ", ".join(outlets)
    of = inter(9)
    while tw(ol, of) > w:
        outlets.pop()
        ol = "Outlets: " + ", ".join(outlets) + ", others"
    text(d, (x, y + 18), ol, of, MUTED, "list")
    d.line([(x, y + 31), (x + w, y + 31)], fill=RULE, width=1)
    ncol = 3
    per = math.ceil(len(LIST) / ncol)
    colw = w / ncol
    top = y + 36
    lh = min(14.5, (bottom - top) / per)
    cf, lf, sf = inter(11, "Bold"), inter(11), inter(9, "Medium")
    for i, (reg, fld, city, line, src) in enumerate(LIST):
        col, row = divmod(i, per)
        cx = x + col * colw
        cy = top + row * lh
        n = len(CARDS) + 1 + i
        limit = cx + colw - 12
        rc = REGION_COL[reg]
        d.ellipse([cx + .5, cy + .5, cx + 14, cy + 14], fill=rc)
        text(d, (cx + 7.25, cy + 7.6), str(n), inter(8, "Bold"), WHITE, "list",
             anchor="mm")
        base = cy + 12
        b1 = text(d, (cx + 19, base), city, cf, INK, "list", anchor="ls")
        b2 = text(d, (b1[2] + 4, base), line, lf, BODY, "list", anchor="ls")
        if b2[2] > limit:
            PROBLEMS.append(f"list line crosses column: {city} {line} "
                            f"{b2[2]:.0f}>{limit:.0f}")
    return top + per * lh


def draw_map(d, x, y, w, polys):
    mh = int(w * 142 / 360)
    hf = slab(13, "ExtraBold")
    legend_f, legend_b = inter(10, "Medium"), inter(10, "ExtraBold")
    # legend layout first, to know the panel height
    entries = [(c["n"], c["label"], REGION_COL[c["region"]]) for c in CARDS]
    lines, cur, cw = [], [], 0
    for e in entries:
        ew = tw(str(e[0]), legend_b) + 2 + tw(e[1], legend_f) + 7
        if cw + ew > w + 4 and cur:
            lines.append(cur)
            cur, cw = [], 0
        cur.append(e)
        cw += ew
    lines.append(cur)
    total_h = 20 + mh + 6 + len(lines) * 14
    panel("map", (x, y, x + w, y + total_h))
    text(d, (x, y), "WHERE IT HAPPENED", hf, NAVY, "map")
    text(d, (x + w - 2, y + 3), "pins = picture numbers", inter(9), MUTED, "map",
         anchor="ra")
    my = y + 20
    # land drawn on its own supersampled tile, so nothing spills outside
    tile = Image.new("RGB", (w * SS, mh * SS), (200, 222, 238))
    td = ImageDraw.Draw(tile)
    for gx in range(-150, 190, 30):
        xx = (gx + 170) / 360.0 * w * SS
        td.line([(xx, 0), (xx, mh * SS)], fill=(186, 210, 230), width=SS)
    for poly in polys:
        for ring in poly:
            pts = [((lon + 170) / 360.0 * w * SS, (84 - lat) / 142.0 * mh * SS)
                   for lon, lat in ring]
            if len(pts) > 2:
                td.polygon(pts, fill=(236, 220, 182), outline=(168, 146, 106))
    img_ref = d._image
    img_ref.paste(tile.resize((w, mh), Image.LANCZOS), (x, my))
    d.rectangle([x, my, x + w, my + mh], outline=(140, 160, 182))

    def proj(lon, lat):
        return (x + (lon + 170) / 360.0 * w, my + (84 - lat) / 142.0 * mh)

    # pins, pushed apart deterministically so none overlap
    true = [proj(c["lon"], c["lat"]) for c in CARDS]
    pos = [list(p) for p in true]
    R, MIN = 8, 18.0
    for _ in range(200):
        moved = False
        for i in range(len(pos)):
            for j in range(i + 1, len(pos)):
                dx = pos[j][0] - pos[i][0]
                dy = pos[j][1] - pos[i][1]
                dist = math.hypot(dx, dy)
                if dist < MIN:
                    if dist < 1e-6:
                        dx, dy, dist = 1.0, 0.0, 1.0
                    push = (MIN - dist) / 2 + .1
                    ux, uy = dx / dist, dy / dist
                    pos[i][0] -= ux * push
                    pos[i][1] -= uy * push
                    pos[j][0] += ux * push
                    pos[j][1] += uy * push
                    moved = True
        for p in pos:
            p[0] = min(max(p[0], x + R + 1), x + w - R - 1)
            p[1] = min(max(p[1], my + R + 1), my + mh - R - 1)
        if not moved:
            break
    for (tx, ty), (px, py), c in zip(true, pos, CARDS):
        if math.hypot(px - tx, py - ty) > 3:
            d.line([(tx, ty), (px, py)], fill=(60, 60, 60), width=1)
            d.ellipse([tx - 1.6, ty - 1.6, tx + 1.6, ty + 1.6], fill=INK)
    for (px, py), c in zip(pos, CARDS):
        col = REGION_COL[c["region"]]
        d.ellipse([px - R, py - R, px + R, py + R], fill=col, outline=WHITE,
                  width=1)
        text(d, (px, py + .5), str(c["n"]), inter(9, "ExtraBold"), WHITE,
             "map", anchor="mm")
    worst = min(math.hypot(pos[i][0] - pos[j][0], pos[i][1] - pos[j][1])
                for i in range(len(pos)) for j in range(i + 1, len(pos)))
    if worst < MIN - .5:
        PROBLEMS.append(f"map pins too close: {worst:.1f}px")
    ly = my + mh + 6
    for ln in lines:
        lx = x
        for n, lab, col in ln:
            b = text(d, (lx, ly), str(n), legend_b, col, "map")
            b2 = text(d, (b[2] + 2, ly), lab, legend_f, BODY, "map")
            lx = b2[2] + 7
        if lx - 9 > W - 8:
            PROBLEMS.append("map legend past right edge")
        ly += 14
    return y + total_h


def draw_datecheck(d, y):
    x0, x1 = M, W - M
    lf = inter(11, "ExtraBold")
    lab = "DATE CHECK"
    lw = tw(lab, lf) + 16
    bf = inter(11)
    lines = wrap(DATE_CHECK, bf, x1 - x0 - lw - 22)
    assert len(lines) <= 2, lines
    h = 12 + len(lines) * 15
    panel("datecheck", (x0, y, x1, y + h))
    d.rectangle([x0, y, x1, y + h], fill=(255, 246, 240), outline=RED, width=2)
    d.rounded_rectangle([x0 + 7, y + h / 2 - 10, x0 + 7 + lw, y + h / 2 + 10],
                        radius=3, fill=RED)
    text(d, (x0 + 7 + lw / 2, y + h / 2 + .5), lab, lf, WHITE, "datecheck",
         anchor="mm")
    ty = y + 6
    for ln in lines:
        text(d, (x0 + lw + 16, ty), ln, bf, INK, "datecheck")
        ty += 15
    return y + h


def draw_legend(d, y):
    panel("legend", (M, y, W - M, y + 20))
    f, fb = inter(10), inter(10, "ExtraBold")
    b = text(d, (M, y + 10), "HOW SURE:", fb, NAVY, "legend", anchor="lm")
    x = b[2] + 8
    for lab, meaning in CERT_MEANING:
        wdt = tag(d, x, y + 2, lab, "legend", size=9)
        b = text(d, (x + wdt + 4, y + 10), meaning, f, BODY, "legend",
                 anchor="lm")
        x = b[2] + 12
    foot = (f"All {len(CARDS) + len(LIST)} stories: Thu 3 Dec 2026, UTC. "
            "Drawn scenes, not photos.")
    b = text(d, (W - M, y + 10), foot, inter(10, "Bold"), RED, "legend",
             anchor="rm")
    if b[0] < x:
        PROBLEMS.append("legend and footer collide")
    return y + 20


def main():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    draw_header(d)
    draw_chips(d, 104)
    draw_timeline(d, 127)
    # row 1: three leads + numbers
    y1, h1 = 155, 232
    numw = 218
    lw_ = (W - 2 * M - numw - 3 * GAP) / 3
    specs = [card_spec(c, True, int(lw_)) for c in CARDS[:3]]
    sh1 = int(h1 - 4 - 6 - max(s["content"] for s in specs) - 5 * 3)
    for i, c in enumerate(CARDS[:3]):
        x = M + i * (lw_ + GAP)
        draw_card(img, d, c, int(x), y1, int(lw_), h1, sh1, True)
    draw_numbers(d, W - M - numw, y1, numw, h1)
    # rows 2-3: five cards each
    cw = (W - 2 * M - 4 * GAP) / 5
    y = y1 + h1 + GAP
    hr = 174
    for row in range(2):
        cards = CARDS[3 + row * 5: 8 + row * 5]
        specs = [card_spec(c, False, int(cw)) for c in cards]
        sh = int(hr - 4 - 6 - max(s["content"] for s in specs) - 4 * 3)
        for i, c in enumerate(cards):
            x = M + i * (cw + GAP)
            draw_card(img, d, c, int(x), y, int(cw), hr, sh, False)
        y += hr + GAP
    # bottom: list + map
    by = y + 4
    mapw = 270
    polys = load_land()
    map_bottom = draw_map(d, W - M - mapw, by, mapw, polys)
    need = by + 36 + math.ceil(len(LIST) / 3) * 14.5 + 3
    list_bottom = draw_list(d, M, by, W - 2 * M - mapw - 16,
                            max(map_bottom, need))
    yb = max(map_bottom, list_bottom) + 6
    yb = draw_datecheck(d, yb)
    yb = draw_legend(d, yb + 5)
    if yb > H - 4:
        PROBLEMS.append(f"page overflows: bottom at {yb}")
    print(f"page bottom at y={yb}")
    check_layout()
    out = os.path.join(HERE, "entry.png")
    img.save(out, optimize=True)
    size = os.path.getsize(out)
    print(f"stories={len(CARDS) + len(LIST)} regions={len(REGION_ORDER)} "
          f"fields={len(all_fields())} bytes={size}")
    print(f"layout check: {len(PROBLEMS)} problems")
    for p in PROBLEMS:
        print("  -", p)


if __name__ == "__main__":
    main()
