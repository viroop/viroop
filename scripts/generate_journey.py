#!/usr/bin/env python3
"""Render assets/journey.svg: the career road from Hyderabad to Barcelona.

The pictogram figure from the contribution animation walks out of his 2014
graduation, throwing his cap in the air. The cap lands in his hand as a bag;
he takes his laptop out, slings the bag on as a backpack and walks through
Hyderabad past every company he worked for while a story card tells what he
did there. The camera follows him, so the line-art skylines (the user-supplied
drawings in logos/, see SKYLINES) slide past with parallax. Each logo he leaves behind settles on a shelf in the corner. He
packs the laptop, climbs the airstair and flies a loop through the night over
desert, pyramids and sea, lands at daybreak and walks up to Otto Group one.O
in front of the Sagrada Familia. Run once after editing; it uses no live
data, but the "2024–<year> · present" label takes the year of generation.
"""

from __future__ import annotations

import base64
import html
import io
import math
import re
from bisect import bisect_left
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from xml.dom import minidom

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import generate_blast as fig

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "assets" / "journey.svg"
LOGO_DIR = ROOT / "logos"
# Logos are numbered in career order, e.g. "1.Cognizant.png"; anything else in the folder is ignored.
LOGO_PATTERN = re.compile(r"(\d+)\.(.+)\.png", re.IGNORECASE)
COMPANIES = ["Cognizant", "Wells Fargo", "Optum", "QuidelOrtho", "Providence", "Otto Group one.O"]
JOINED = [2015, 2017, 2020, 2022, 2023, 2024]
OUTAGE_DATE = "2019"
CURRENT_YEAR = date.today().year
HYDERABAD_LATLON, BARCELONA_LATLON = (17.3850, 78.4867), (41.3874, 2.1686)

FPS = 24
WIDTH, HEIGHT, GROUND = 1000, 360, 284
PAPER, INK = "#fbfcfb", fig.INK
LINE, HAZE, FRAME = "#a9bcb5", "#e9f0ed", "#dce5e2"
MINT, LEAF, MUTED, SOFT, ALERT = "#79bea6", "#1d6959", "#7d918c", "#50635e", "#c8503f"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
SANS = "Arial,Helvetica,sans-serif"

SPEED = 54.0
SCREEN_X = 380                  # where the camera keeps the walking figure
FLIGHT_LEAD = 170               # the camera trails the fast plane, so aim it further ahead
CAMERA_TAU = 0.42               # two cascaded low-pass filters: smooth, never overshoots
LANDMARK_DEPTH, HAZE_DEPTH = 0.8, 0.45

WALK_IN = 0.2
GRAD_X, GRAD_START, GRAD_TIME = 40.0, WALK_IN, 5.35   # he walks in from GRAD_X and graduates on the move
PACK_X, AIRPORT_X = 1520.0, 1590.0
LAND_END, PACK_TIME, FLIGHT_TIME = 3580.0, 2.0, 10.5
CARRY = (8, 82)
SIGN_OFFSET, SIGN_Y = 20, GROUND - 92
FLY_TIME = 0.9

# Side-view airliner, drawn at PLANE_SCALE around the fuselage centre. He climbs the rear airstair to board in
# Hyderabad and walks down the front airstair in Barcelona, so he never crosses the plane.
PLANE_SCALE = 0.8
REAR_DOOR, FRONT_DOOR, DOOR_SILL, WHEEL_DROP = -22.75 * PLANE_SCALE, 19.75 * PLANE_SCALE, 3.5 * PLANE_SCALE, 14.2 * PLANE_SCALE
STAIR_RUN = 30.0
APPROACH = 90.0                            # he starts shrinking this far before the stair foot (perspective)
FLIGHT_START = AIRPORT_X + 52              # parked plane centre; the rear airstair foot sits just ahead of the figure
BOARD_FOOT = FLIGHT_START + REAR_DOOR - STAIR_RUN
SHRINK = 0.16                              # figure scale when he disappears into (or emerges from) a door


@dataclass(frozen=True)
class Milestone:
    key: str
    x: float          # where the figure stops (world coordinates)
    pause: float
    tag: str
    title: str
    detail: str
    icon: str
    year: float
    company: int | None = None


GRADUATION = Milestone("graduation", GRAD_X, 0, "2014 · HYDERABAD", "Where the road begins",
                       "Graduated in Hyderabad, eager to learn and to build software that takes on real work.", "cap", 2014)
STOPS = [
    Milestone("cognizant", 380, 2.4, "2015 · COGNIZANT", "Learning the craft",
              "Java and .NET foundations, then hands-on web automation, extended to Windows and mainframe apps.", "gear", 2015, 0),
    Milestone("wells-fargo", 640, 2.4, "2017 · WELLS FARGO", "From code to digital workers",
              "Worked on Brexit ledger and balance-sheet reconciliation; built RPA skills in Blue Prism and UiPath.", "bot", 2017, 1),
    Milestone("outage", 780, 3.8, f"{OUTAGE_DATE} · WELLS FARGO", "Resilience by design",
              "A data-centre outage led to disaster-recovery work, proven through BCP simulations.", "bolt", 2019.2),
    Milestone("covid", 920, 2.8, "2020 · WELLS FARGO · COVID-19", "Delivering when it mattered",
              "US pandemic relief automation: 350,000+ transactions in four weeks with a team of six.", "mask", 2020.2),
    Milestone("optum", 1080, 2.6, "2020 · OPTUM · UNITEDHEALTH GROUP", "Stepping up to lead",
              "Healthcare and pharma through COVID: led the RPA DevOps team supporting 120+ automations.", "cross", 2020.6, 2),
    Milestone("quidelortho", 1260, 2.4, "2022 · QUIDELORTHO", "Bringing AI into automation",
              "Led Document Understanding and AI Center delivery, turning documents into structured data.", "doc", 2022, 3),
    Milestone("providence", 1440, 2.6, "2023 · PROVIDENCE", "Preserving healthcare history",
              "Led legacy healthcare document extraction and archival during hospital mergers.", "merge", 2023, 4),
]
# The role is ongoing: the tag reads "2024–<year of generation> · PRESENT", so the year moves on whenever the SVG is regenerated.
OTTO_SPAN = f"2024–{CURRENT_YEAR}" if CURRENT_YEAR > 2024 else "2024"
OTTO = Milestone("otto", 3760, 4.6, f"{OTTO_SPAN} · PRESENT · OTTO GROUP ONE.O · BARCELONA", "Still learning, still building",
                 "Automation on AWS and GCP with AI agents and skills, and the journey continues.", "pin", 2024, 5)
FLIGHT_CARD_TITLE = "Taking the leap"
CAM_MAX = OTTO.x - SCREEN_X
WORLD_W = CAM_MAX + WIDTH
LAST_STOP = {company: max(i for i, stop in enumerate(STOPS) if stop.company == company or
                          (company == 1 and stop.key in ("outage", "covid"))) for company in range(5)}

# Pictogram graduation: throw the cap, catch it as a bag, take the laptop out, sling the bag on.
RELEASE, CATCH, LAPTOP_OUT, LID_OPEN, ON_BACK = 0.72, 2.25, 3.15, 3.8, 4.8
GRAD_KEYS = {
    "near_a": [(0, 0), (0.4, -35), (0.75, 165), (1.25, 165), (1.75, 0), (2.85, 0), (3.1, 24), (3.3, 24), (3.75, CARRY[0])],
    "near_b": [(0, 16), (0.4, 50), (0.75, 8), (1.25, 8), (1.75, 16), (2.85, 16), (3.1, 10), (3.3, 10), (3.75, CARRY[1])],
    "far_a": [(0, 0), (1.7, 0), (2.1, 40), (2.3, 40), (2.6, 22), (4.2, 22), (4.75, -160), (4.95, -160), (5.35, 0)],
    "far_b": [(0, 16), (1.7, 16), (2.1, 30), (2.3, 30), (2.6, 14), (4.2, 14), (4.75, 70), (4.95, 70), (5.35, 16)],
    "lean": [(0, 0), (0.4, 2), (0.75, -5), (1.25, -5), (1.75, 0), (2.85, 0), (3.1, 7), (3.3, 7), (3.75, 3), (5.35, 3)],
}

# Flight: take-off roll, cosine climb, a looping manoeuvre, cruise, cosine descent and roll-out.
ROLL_END, CLIMB_END, LOOP_X, DESCENT_X, TOUCHDOWN_X = 1770.0, 2010.0, 2420.0, 3180.0, 3470.0
Y_RUNWAY, Y_CRUISE, LOOP_R, LOOP_DRIFT = GROUND - WHEEL_DROP, 196.0, 46.0, 12.0
LAND_FOOT = LAND_END + FRONT_DOOR + STAIR_RUN


def fmt(value: float) -> str:
    return fig.fmt(value)


f = fmt


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def key_times(times, total: float) -> str:
    fractions = [0.0, *(time / total for time in times), 1.0]
    if any(later < earlier for earlier, later in zip(fractions, fractions[1:])):
        raise ValueError("Keyframes must not go backwards in time")
    return ";".join(f"{value:.5f}".rstrip("0").rstrip(".") or "0" for value in fractions)


def discover_logos(folder: Path = LOGO_DIR) -> list[Path]:
    """Numbered logos in career order, checked against COMPANIES so a renamed file cannot slip in silently."""
    found = sorted(((int(m.group(1)), path) for path in folder.glob("*.png") if (m := LOGO_PATTERN.fullmatch(path.name))))
    paths = [path for _, path in found]
    if len(paths) != len(COMPANIES):
        raise ValueError(f"Expected {len(COMPANIES)} numbered logos (e.g. 1.Cognizant.png) in {folder}, found {len(paths)}")

    def squash(text: str) -> str:
        return re.sub(r"[^a-z0-9]", "", text.lower())

    for path, company in zip(paths, COMPANIES):
        stem = squash(LOGO_PATTERN.fullmatch(path.name).group(2))
        if not stem or (stem not in squash(company) and squash(company) not in stem):
            raise ValueError(f"Logo {path.name} does not match {company}; check the numbering in {folder}")
    return paths


def logo_uri(path: Path, size: int = 96) -> tuple[str, float]:
    image = Image.open(path).convert("RGBA")
    image.thumbnail((size, size), Image.LANCZOS)
    buffer = io.BytesIO()
    image.save(buffer, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode(), image.width / image.height


@dataclass(frozen=True)
class Skyline:
    """A user-supplied line-art skyline in logos/, placed in the landmark layer with its ground line on GROUND."""
    file: str
    box: tuple[int, int, int, int]   # left, top, right and ground row of the drawing in the source image (captions excluded)
    x: float                         # left edge in landmark-layer coordinates
    scale: float


# Hyderabad evolves as he walks: the heritage city (Golconda Fort, Mecca Masjid, Charminar, Birla Mandir, the Hussain Sagar
# Buddha) gives way to the modern one (Secretariat, HITEC City towers, Durgam Cheruvu bridge, a smaller Ambedkar statue,
# glass towers), so the two statues stand well apart. Barcelona waits at the end of the flight as one continuous skyline
# from the three supplied drawings: Gothic Quarter to Montjuïc, Gaudí's houses, a larger Sagrada Família, Sant Pau and
# the modern waterfront.
SKYLINES = [
    Skyline("Hyderabad Skyline_old.jpeg", (25, 237, 1310, 504), 10, 0.6),
    Skyline("Hyderbad Skyline_old.jpeg", (163, 287, 406, 467), 790, 0.75),
    Skyline("Hyderbad Skyline_old.jpeg", (406, 287, 968, 467), 982, 0.75),
    Skyline("Hyderbad Skyline_old.jpeg", (50, 287, 163, 467), 1412, 0.55),
    Skyline("Hyderbad Skyline_old.jpeg", (968, 287, 1293, 467), 1482, 0.75),
    Skyline("Barcelona Skyline 2.jpeg", (252, 214, 1310, 535), 2566, 0.33),
    Skyline("Barcelona Skyline 1.jpeg", (36, 312, 732, 553), 2921, 0.36),
    Skyline("Barcelona Skyline 1.jpeg", (735, 146, 1004, 553), 3176, 0.46),
    Skyline("Barcelona Skyline 1.jpeg", (1014, 312, 1308, 553), 3305, 0.36),
    Skyline("Barcelona Skyline 3.jpeg", (562, 216, 1294, 509), 3416, 0.36),
]
SKETCH = (0x8a, 0xa0, 0x98)


def skyline_image(path: Path, box) -> Image.Image:
    """Tint the drawing's lines to the palette; the paper around it turns transparent, inside the buildings stays opaque."""
    left, top, right, ground = box
    grey = Image.open(path).convert("L").crop((left, top, right, ground + 2))
    ink = grey.point(lambda v: max(0, min(255, round((235 - v) * 255 / 165))))
    # Flood the open paper from the edges; thickening the lines first stops the fill leaking into the buildings.
    paper = grey.filter(ImageFilter.MinFilter(3)).point(lambda v: 255 if v > 200 else 0)
    w, h = paper.size
    for seed in [(x, 0) for x in range(0, w, 4)] + [(x, y) for y in range(0, h, 4) for x in (0, w - 1)]:
        if paper.getpixel(seed) == 255:
            ImageDraw.floodfill(paper, seed, 128)
    inside = paper.point(lambda v: 0 if v == 128 else 255)
    paper_rgb = tuple(int(PAPER[i:i + 2], 16) for i in (1, 3, 5))
    shaded = Image.composite(Image.new("RGB", grey.size, SKETCH), Image.new("RGB", grey.size, paper_rgb), ink)
    image = Image.composite(shaded, Image.new("RGB", grey.size, SKETCH), inside)
    image.putalpha(ImageChops.lighter(ink, inside))
    return image


def skyline_art(folder: Path = LOGO_DIR) -> str:
    missing = [sky.file for sky in SKYLINES if not (folder / sky.file).is_file()]
    if missing:
        raise ValueError(f"Missing skyline image(s) in {folder}: {', '.join(missing)}")
    parts = []
    for sky in SKYLINES:
        image = skyline_image(folder / sky.file, sky.box)
        buffer = io.BytesIO()
        image.quantize(32, method=Image.Quantize.FASTOCTREE).save(buffer, "PNG", optimize=True)
        uri = "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()
        _, top, _, ground = sky.box
        parts.append(f'<image href="{uri}" x="{fmt(sky.x)}" y="{fmt(GROUND - (ground - top) * sky.scale)}" '
                     f'width="{fmt(image.width * sky.scale)}" height="{fmt(image.height * sky.scale)}"/>')
    return "".join(parts)


def distance_km(a, b) -> float:
    (lat1, lon1), (lat2, lon2) = (tuple(map(math.radians, p)) for p in (a, b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


# ---------------------------------------------------------------- line art

def P(d: str, **attrs) -> str:
    extra = "".join(f' {key.rstrip("_").replace("_", "-")}="{value}"' for key, value in attrs.items())
    return f'<path d="{d}"{extra}/>'


def detail(*parts: str) -> str:
    return f'<g fill="none" stroke-width=".6">{"".join(parts)}</g>'


def rect(x: float, y: float, w: float, h: float) -> str:
    return f"M{f(x)} {f(y)}H{f(x + w)}V{f(y + h)}H{f(x)}Z"


def hlines(x0: float, x1: float, ys, dash: str | None = None) -> str:
    extra = {"stroke_dasharray": dash} if dash else {}
    return P("".join(f"M{f(x0)} {f(y)}H{f(x1)}" for y in ys), **extra)


def vlines(xs, y0: float, y1: float, dash: str | None = None) -> str:
    extra = {"stroke_dasharray": dash} if dash else {}
    return P("".join(f"M{f(x)} {f(y0)}V{f(y1)}" for x in xs), **extra)


def waves(x0: float, x1: float, y: float, step: float = 8, amp: float = 1.6) -> str:
    count = max(1, int((x1 - x0) // step))
    return P(f"M{f(x0)} {f(y)}q{f(step / 4)} {f(-amp)} {f(step / 2)} 0" + f"t{f(step / 2)} 0" * (2 * count - 1), fill="none")


# Hyderabad -------------------------------------------------------------

def boulders(x0: float, x1: float, height: float) -> str:
    """Hyderabad's balancing granite boulders on low hills (far haze layer)."""
    g, mid = GROUND, (x0 + x1) / 2
    parts = [P(f"M{f(x0)} {g}Q{f(mid)} {f(g - height * 2)} {f(x1)} {g}Z")]
    peak = g - height
    for dx, dy, rx, ry in ((-18, 4, 14, 9), (6, 2, 12, 10), (-4, -14, 10, 8), (16, -10, 8, 6), (0, -27, 7, 6)):
        parts.append(f'<ellipse cx="{f(mid + dx)}" cy="{f(peak + dy)}" rx="{rx}" ry="{ry}"/>')
    return "".join(parts)


def hyderabad_haze() -> str:
    return boulders(20, 260, 34) + boulders(330, 560, 26) + boulders(640, 900, 38) + boulders(960, 1180, 30) + boulders(1220, 1400, 22)


# Barcelona -------------------------------------------------------------

def barcelona_haze() -> str:
    """Collserola ridge and Montjuïc hill with its castle."""
    g = GROUND
    ridge = P(f"M1560 {g}C1620 {g - 40} 1700 {g - 46} 1760 {g - 40}C1860 {g - 30} 1960 {g - 70} 2080 {g - 92}"
              f"C2180 {g - 110} 2260 {g - 96} 2340 {g - 78}C2420 {g - 62} 2470 {g - 66} 2521 {g - 60}V{g}Z")
    castle = P(f"M1650 {g - 38}V{g - 52}H1656V{g - 48}H1662V{g - 52}H1668V{g - 48}H1674V{g - 52}H1680V{g - 38}Z")
    return ridge + castle


def barcelona_city() -> str:
    """The shoreline the plane comes in over, just before the supplied skyline begins."""
    g = GROUND
    return detail(waves(2520, 2562, g - 3), waves(2526, 2560, g - 8, 10, 1.2), waves(2532, 2558, g - 13, 12, 1))


# The route between the cities ---------------------------------------------

def pyramid(cx: float, w: float, h: float) -> str:
    """A stepped-limestone pyramid, lit from the left: a sharp arris and dashed courses."""
    g, ax, ay = GROUND, cx + w * 0.06, GROUND - h
    edge = cx + w * 0.2
    courses = []
    for k in range(1, int(h // 4)):
        y = g - k * 4
        t = (g - y) / h
        courses.append(f"M{f(cx - w / 2 + (ax - cx + w / 2) * t)} {f(y)}H{f(cx + w / 2 - (cx + w / 2 - ax) * t)}")
    return (P(f"M{f(cx - w / 2)} {g}L{f(ax)} {f(ay)}L{f(cx + w / 2)} {g}Z") + detail(P("".join(courses), stroke_dasharray="3 1.6"))
            + P(f"M{f(ax)} {f(ay)}L{f(edge)} {g}", fill="none") + detail(P("".join(
                f"M{f(ax + (edge - ax) * t + 2)} {f(ay + h * t)}L{f(ax + (cx + w / 2 - ax) * t - 1)} {f(ay + h * t)}" for t in (0.35, 0.55, 0.75, 0.9)))))


def dunes(x0: float, x1: float) -> str:
    """Rolling sand dunes with wind ripples."""
    g, d, x = GROUND, [f"M{x0} {GROUND}"], x0
    heights = (8, 15, 6, 17, 10, 14, 7, 12)
    step = (x1 - x0) / len(heights)
    ripples = []
    for i, h in enumerate(heights):
        nx = x0 + step * (i + 1)
        d.append(f"Q{f(x + step * 0.35)} {f(g - h * 2)} {f(nx)} {g}")
        ripples.append(f"M{f(x + step * 0.28)} {f(g - h * 0.55)}q{f(step * 0.12)} -3 {f(step * 0.24)} 0M{f(x + step * 0.42)} {f(g - h * 0.3)}q{f(step * 0.1)} -2 {f(step * 0.2)} 0")
        x = nx
    return P("".join(d) + "Z") + detail(P("".join(ripples)))


def container_ship(x: float) -> str:
    """A container ship under way: raked bow, stacked boxes, bridge and funnel."""
    w = GROUND - 4
    boxes = "".join(rect(x + 18 + c * 11, w - 13 - r * 6, 10, 6) for r in range(2) for c in range(6) if not (r == 1 and c in (0, 5)))
    return (P(f"M{x} {w - 9}H{x + 118}L{x + 128} {w - 14}L{x + 116} {w}H{x + 6}Z") + detail(hlines(x + 4, x + 118, [w - 5]), P(boxes),
            vlines([x + 23 + c * 11 for c in range(6)], w - 12, w - 8))
            + P(rect(x + 88, w - 31, 16, 22)) + detail(hlines(x + 89, x + 103, [w - 26, w - 20, w - 14]))
            + P(rect(x + 94, w - 39, 6, 8)) + P(f"M{x + 104} {w - 31}L{x + 110} {w - 35}V{w - 31}Z")
            + detail(waves(x - 18, x + 4, w + 2, 6, 1.2), waves(x + 120, x + 146, w + 1, 6, 1.2)))


def sailboat(x: float) -> str:
    w = GROUND - 4
    return (P(f"M{x - 16} {w - 5}H{x + 18}Q{x + 12} {w + 1} {x + 2} {w + 1}H{x - 10}Z") + P(f"M{x} {w - 5}V{w - 52}", fill="none")
            + P(f"M{x - 2} {w - 49}Q{x - 20} {w - 26} {x - 18} {w - 8}H{x - 2}Z") + P(f"M{x + 2} {w - 46}Q{x + 18} {w - 26} {x + 15} {w - 8}H{x + 2}Z")
            + detail(P(f"M{x - 4} {w - 40}Q{x - 12} {w - 28} {x - 12} {w - 14}M{x + 4} {w - 38}Q{x + 11} {w - 28} {x + 10} {w - 14}")))


def scaled(x: float, s: float, content: str) -> str:
    """Shrink a waterline-anchored drawing about (x, GROUND), keeping its line weights."""
    content = content.replace('stroke-width=".6"', f'stroke-width="{f(0.6 / s)}"')
    return f'<g transform="translate({f(x)} {GROUND}) scale({f(s)}) translate({f(-x)} {-GROUND})" stroke-width="{f(1 / s)}">{content}</g>'


def route_scenery() -> str:
    """What the flight passes over, small with distance: desert and the pyramids, then open sea with shipping."""
    g = GROUND
    sea = detail(*(waves(2170 + i * 6, 2520 - i * 4, g - 3 - i * 5, 9 + i, 1.3) for i in range(4)))
    return (dunes(1770, 2180) + pyramid(1930, 34, 22) + pyramid(1962, 26, 16) + pyramid(1986, 16, 10)
            + sea + scaled(2250, 0.4, container_ship(2250)) + scaled(2440, 0.45, sailboat(2440)))


def cloud(x: float, y: float, scale: float = 1.0) -> str:
    s = scale
    return P(f"M{f(x - 26 * s)} {f(y)}Q{f(x - 26 * s)} {f(y - 9 * s)} {f(x - 15 * s)} {f(y - 9 * s)}Q{f(x - 10 * s)} {f(y - 20 * s)} {f(x + 2 * s)} {f(y - 17 * s)}"
             f"Q{f(x + 12 * s)} {f(y - 24 * s)} {f(x + 18 * s)} {f(y - 11 * s)}Q{f(x + 28 * s)} {f(y - 10 * s)} {f(x + 28 * s)} {f(y)}Z")


# ---------------------------------------------------------------- timeline

def plan():
    walks, stops = [], []
    clock, x = WALK_IN, GRAD_X
    for stop in STOPS:
        walks.append(fig.Walk(clock, x, stop.x, SPEED))
        arrival = walks[-1].end
        stops.append((stop, arrival, arrival + stop.pause))
        clock, x = arrival + stop.pause, stop.x
    walks.append(fig.Walk(clock, x, PACK_X, SPEED))
    pack = walks[-1].end + 0.2
    walks.append(fig.Walk(pack + PACK_TIME + 0.2, PACK_X, FLIGHT_START + REAR_DOOR, SPEED))
    board = walks[-1].end
    takeoff = board + 0.7
    parked = takeoff + FLIGHT_TIME
    deplane = parked + 0.5
    walks.append(fig.Walk(deplane, LAND_END + FRONT_DOOR, OTTO.x, SPEED))
    otto_arrival = walks[-1].end
    stops.append((OTTO, otto_arrival, otto_arrival + OTTO.pause))
    hold_end = otto_arrival + OTTO.pause
    fade_end = hold_end + 0.8
    total = math.ceil((fade_end + 0.2) * FPS) / FPS
    return dict(walks=walks, stops=stops, pack=pack, board=board, takeoff=takeoff, parked=parked, deplane=deplane,
                hold_end=hold_end, fade_end=fade_end, total=total)


def covid_window(timeline) -> tuple[float, float]:
    """From the moment the pandemic-relief story appears until he leaves Optum, where he worked through COVID."""
    times = {stop.key: (arrival, departure) for stop, arrival, departure in timeline["stops"]}
    return times["covid"][0] - 0.6, times["optum"][1]


def stair_progress(x: float, time: float, timeline, approach: float = 0.0) -> float:
    """0 on the ground, 1 at an aircraft door: up the rear airstair in Hyderabad, down the front one in Barcelona.

    A non-zero approach starts the ramp that many pixels before the stair foot, so he recedes towards the
    small parked plane as if walking into the distance instead of towering over it.
    """
    if time >= timeline["deplane"]:
        return fig.clamp((LAND_FOOT + approach - x) / (STAIR_RUN + approach))
    if time >= timeline["pack"]:
        return fig.clamp((x - BOARD_FOOT + approach) / (STAIR_RUN + approach))
    return 0.0


def keyed(time: float, keys) -> float:
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if time <= t1:
            return v0 + (v1 - v0) * fig.smooth((time - t0) / (t1 - t0))
    return keys[-1][1]


def flight_path():
    """Dense (x, y) samples of the whole flight; the loop is a prolate cycloid so it enters and leaves level."""
    points = [(x, Y_RUNWAY) for x in range(int(FLIGHT_START), int(ROLL_END))]
    steps = 160
    for i in range(steps):
        u = i / steps
        points.append((ROLL_END + u * (CLIMB_END - ROLL_END), Y_RUNWAY + (Y_CRUISE - Y_RUNWAY) * (1 - math.cos(math.pi * u)) / 2))
    points += [(float(x), Y_CRUISE) for x in range(int(CLIMB_END), int(LOOP_X))]
    for i in range(360):
        theta = 2 * math.pi * i / 360
        points.append((LOOP_X + LOOP_DRIFT * theta + LOOP_R * math.sin(theta), Y_CRUISE - LOOP_R * (1 - math.cos(theta))))
    after_loop = LOOP_X + LOOP_DRIFT * 2 * math.pi
    points += [(float(x), Y_CRUISE) for x in range(int(after_loop) + 1, int(DESCENT_X))]
    for i in range(steps):
        u = i / steps
        points.append((DESCENT_X + u * (TOUCHDOWN_X - DESCENT_X), Y_CRUISE + (Y_RUNWAY - Y_CRUISE) * (1 - math.cos(math.pi * u)) / 2))
    points += [(float(x), Y_RUNWAY) for x in range(int(TOUCHDOWN_X), int(LAND_END) + 1)]
    return points


def flight_profile(points):
    """Arc length and time for each sample: accelerate on the roll, trade speed for height in the loop, brake on landing."""
    lengths = [0.0]
    for a, b in zip(points, points[1:]):
        lengths.append(lengths[-1] + math.dist(a, b))
    total_length = lengths[-1]
    roll = ROLL_END - FLIGHT_START
    rollout = LAND_END - TOUCHDOWN_X
    times = [0.0]
    for (a, b), s in zip(zip(points, points[1:]), lengths[1:]):
        y = (a[1] + b[1]) / 2
        speed = math.sqrt(max(s / roll, 0.004)) if s < roll else 1.0
        speed *= math.sqrt(max((total_length - s) / rollout, 0.02)) if total_length - s < rollout else 1.0
        if y < Y_CRUISE:
            speed *= math.sqrt(1 - 0.62 * (Y_CRUISE - y) / (2 * LOOP_R))
        times.append(times[-1] + math.dist(a, b) / speed)
    scale = FLIGHT_TIME / times[-1]
    return lengths, [t * scale for t in times]


def plane_state(time: float, takeoff: float, points, lengths, times):
    """Position, heading and distance travelled along the flight path at an absolute time."""
    elapsed = time - takeoff
    if elapsed <= 0:
        index, frac = 0, 0.0
    elif elapsed >= times[-1]:
        index, frac = len(points) - 2, 1.0
    else:
        index = max(0, bisect_left(times, elapsed) - 1)
        frac = (elapsed - times[index]) / (times[index + 1] - times[index])
    (x0, y0), (x1, y1) = points[index], points[index + 1]
    a, b = points[max(0, index - 3)], points[min(len(points) - 1, index + 4)]
    heading = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    return x0 + (x1 - x0) * frac, y0 + (y1 - y0) * frac, heading, lengths[index] + (lengths[index + 1] - lengths[index]) * frac


def animate_frames(timeline, flight):
    walks, total = timeline["walks"], timeline["total"]
    points, lengths, times = flight

    def position(time: float) -> float:
        x = walks[0].x0
        for walk in walks:
            if time < walk.start:
                break
            x = walk.x(time)
        return x

    frames, phase, previous, heading_prev, unwrap = [], math.pi / 2, position(0), 0.0, 0.0
    for index in range(round(total * FPS) + 1):
        time = index / FPS
        x = position(time)
        if abs(x - previous) < 20:
            speed = abs(position(time + 0.02) - position(time - 0.02)) / 0.04
            amount = fig.clamp(speed / SPEED)
            phase += math.pi * abs(x - previous) / (fig.STEP_LENGTH * max(amount, 0.3))
        else:
            amount = 0.0
        previous = x

        stage = (time - timeline["pack"]) / PACK_TIME
        lean = 0.0
        swing = 26 * amount * math.sin(phase)
        near_arm, far_arm = (swing, 16 + 22 * amount), (-swing, 16 + 22 * amount)
        grad = max(0.0, time - GRAD_START)
        if grad <= GRAD_TIME:
            # The graduation plays out on the move: arms ease from their walking swing into the keyed gestures.
            free_near = 1 - fig.smooth(fig.clamp(grad / 0.4))
            free_far = 1 - fig.smooth(fig.clamp((grad - 1.2) / 0.5))
            near_arm = (keyed(grad, GRAD_KEYS["near_a"]) + swing * free_near, keyed(grad, GRAD_KEYS["near_b"]) + 22 * amount * free_near)
            far_arm = (keyed(grad, GRAD_KEYS["far_a"]) - swing * free_far, keyed(grad, GRAD_KEYS["far_b"]) + 22 * amount * free_far)
            lean = keyed(grad, GRAD_KEYS["lean"])
        else:
            settle = fig.smooth(fig.clamp((grad - GRAD_TIME) / 0.6))
            far_arm = (-swing * settle, 16 + 22 * amount * settle)
        if grad > GRAD_TIME and stage < 0:
            near_arm = (CARRY[0] + 3 * amount * math.sin(phase), CARRY[1])
            lean = 3.0
        elif grad > GRAD_TIME and stage <= 1:
            # Close the lid (0-0.3), then lift the laptop over the shoulder into the backpack.
            lean = keyed(stage, [(0, 3), (0.3, 3), (0.55, -5), (0.7, 0), (1, 0)])
            near_arm = (keyed(stage, [(0, CARRY[0]), (0.3, CARRY[0]), (0.55, -150), (0.65, -150), (0.9, 0), (1, 0)]),
                        keyed(stage, [(0, CARRY[1]), (0.3, CARRY[1]), (0.55, 70), (0.65, 70), (0.9, 16), (1, 16)]))

        near = fig.leg_points(*fig.gait(phase, amount, 17))
        far = fig.leg_points(*fig.gait(phase + math.pi, amount, -13))
        hip_height = max(near[3], far[3]) + fig.LEG_WIDTH / 2
        # On an airstair he rises towards the door sill and shrinks into (or grows out of) the doorway.
        climb = stair_progress(x, time, timeline)
        scale = 1 - (1 - SHRINK) * fig.smooth(stair_progress(x, time, timeline, APPROACH))
        feet = GROUND - (GROUND - Y_RUNWAY - DOOR_SILL) * climb
        hip = feet - scale * hip_height
        hand = fig.rotate(fig.arm_points(*near_arm)[1], lean)
        far_hand = fig.rotate(fig.arm_points(*far_arm)[1], lean)
        head = fig.rotate(fig.HEAD, lean)
        visible = fig.clamp((1 - climb) / 0.35)

        px, py, heading, travelled = plane_state(time, timeline["takeoff"], points, lengths, times)
        delta = (heading - heading_prev + 180) % 360 - 180
        unwrap += delta
        heading_prev = heading

        frames.append({
            "time": time, "x": x, "hip": hip, "feet": feet, "scale": scale, "upper": lean, "visible": visible, "climb": climb,
            "near_leg": fig.leg_path(near, hip_height), "far_leg": fig.leg_path(far, hip_height),
            "near_arm": fig.arm_path(*near_arm), "far_arm": fig.arm_path(*far_arm),
            "hand": (x + scale * hand[0], hip + scale * hand[1]), "far_hand": (x + scale * far_hand[0], hip + scale * far_hand[1]),
            "head": (x + scale * head[0], hip + scale * head[1]), "plane": (px, py, unwrap), "travelled": travelled,
        })

    # Camera: follow the figure, or lead the plane while flying; two cascaded low-pass filters. The target never moves
    # backwards (the parked plane is led further ahead than the figure stepping off it), so the backdrop never rocks back.
    def target(frame) -> float:
        flying = timeline["takeoff"] <= frame["time"] < timeline["deplane"]
        anchor = frame["plane"][0] - FLIGHT_LEAD if flying else frame["x"] - SCREEN_X
        return fig.clamp(anchor, 0, CAM_MAX)

    first = second = aim = target(frames[0])
    alpha = 1 - math.exp(-1 / (FPS * CAMERA_TAU))
    for frame in frames:
        aim = max(aim, target(frame))
        first += (aim - first) * alpha
        second += (first - second) * alpha
        frame["cam"] = fig.clamp(second, 0, CAM_MAX)
    return frames


# ---------------------------------------------------------------- SMIL helpers

def kept(values, tolerance: float):
    """Indices of keyframes to keep: drop frames that linear interpolation already reproduces."""
    numeric = not isinstance(values[0], str)
    keep, anchor = [0], 0
    for index in range(1, len(values) - 1):
        nxt = values[index + 1]
        if numeric:
            span = index + 1 - anchor
            ok = all(all(abs(a + (b - a) * (j - anchor) / span - c) <= tolerance for a, b, c in zip(values[anchor], nxt, values[j]))
                     for j in range(anchor + 1, index + 1))
        else:
            ok = values[index] == values[anchor] == nxt
        if not ok:
            keep.append(index)
            anchor = index
    keep.append(len(values) - 1)
    return keep


def track(values, kind: str, total: float, tolerance: float = 0.04, attr: str = "") -> str:
    """Per-frame animation compressed to the keyframes that matter."""
    indices = kept(values, tolerance)
    last = len(values) - 1
    times = ";".join(f"{index / last:.5f}".rstrip("0").rstrip(".") or "0" for index in indices)
    text = [values[i] if isinstance(values[i], str) else " ".join(fmt(v) for v in values[i]) for i in indices]
    timing = f'keyTimes="{times}" dur="{fmt(total)}s" repeatCount="indefinite"'
    if kind == "attr":
        return f'<animate attributeName="{attr}" values="{";".join(text)}" {timing}/>'
    return f'<animateTransform attributeName="transform" type="{kind}" values="{";".join(text)}" {timing}/>'


def events(points, kind: str, total: float, attr: str = "opacity") -> str:
    """Animate between (time, value) points; holds the first value from 0 and the last value to the end."""
    times = [min(max(t, 0.0), total) for t, _ in points]
    values = [points[0][1], *(value for _, value in points), points[-1][1]]
    timing = f'keyTimes="{key_times(times, total)}" dur="{fmt(total)}s" repeatCount="indefinite"'
    if kind == "attr":
        return f'<animate attributeName="{attr}" values="{";".join(values)}" {timing}/>'
    return f'<animateTransform attributeName="transform" type="{kind}" values="{";".join(values)}" {timing}/>'


def fade(on: float, off: float | None, total: float, ramp: float = 0.3) -> str:
    points = [(on, "0"), (on + ramp, "1")]
    if off is not None:
        points += [(off, "1"), (off + ramp, "0")]
    return events(points, "attr", total)


# ---------------------------------------------------------------- icons

def icon(name: str) -> str:
    """24px story-card icons drawn around (0, 0)."""
    s = f'fill="none" stroke="{LEAF}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"'
    shapes = {
        "cap": f'<path d="M-11 -3L0 -8L11 -3L0 2Z"/><path d="M-6 -0.5V5Q0 8.5 6 5V-0.5"/><path d="M0 -3L8 -1V6"/>',
        "gear": "".join(f'<path d="M{f(7 * math.cos(a))} {f(7 * math.sin(a))}L{f(10 * math.cos(a))} {f(10 * math.sin(a))}"/>'
                        for a in (i * math.pi / 4 for i in range(8))) + '<circle r="7"/><circle r="2.6"/>',
        "bot": '<rect x="-8" y="-6" width="16" height="13" rx="3"/><circle cx="-3.2" cy="0" r="1.3"/><circle cx="3.2" cy="0" r="1.3"/>'
               '<path d="M0 -6V-10M-10 0H-8M8 0H10M-3 4H3"/>',
        "bolt": '<path d="M2 -11L-6 1H0L-2 11L7 -2H1Z"/>',
        "mask": '<path d="M-9 -4Q0 -8 9 -4V2Q0 9 -9 2Z"/><path d="M-9 -2L-12 -5M9 -2L12 -5M-5 -1H5M-4 2H4"/>',
        "cross": '<path d="M-3 -10H3V-3H10V3H3V10H-3V3H-10V-3H-3Z"/>',
        "doc": '<path d="M-7 -10H3L8 -5V10H-7Z"/><path d="M3 -10V-5H8M-4 -2H5M-4 2H5M-4 6H2"/>',
        "merge": '<path d="M-10 -8Q-2 -8 0 0M-10 8Q-2 8 0 0M0 0H6"/><rect x="6" y="-4" width="6" height="8" rx="1"/>',
        "pin": '<path d="M0 11Q-8 1 -8 -3A8 8 0 0 1 8 -3Q8 1 0 11Z"/><circle cy="-3" r="3"/>',
        "plane": '<path d="M-11 1H7Q11 1 11 -1.5Q11 -4 7 -4H-7L-10 -9H-12.5L-10.5 1Z"/><path d="M-1 -1L-6 7H-3L5 -1"/>',
    }
    return f"<g {s}>{shapes[name]}</g>"


# ---------------------------------------------------------------- render

def render() -> str:
    logos = discover_logos()
    timeline = plan()
    points = flight_path()
    lengths, times = flight_profile(points)
    frames = animate_frames(timeline, (points, lengths, times))
    total = timeline["total"]
    pack, board, takeoff, deplane = timeline["pack"], timeline["board"], timeline["takeoff"], timeline["deplane"]
    hold_end, fade_end = timeline["hold_end"], timeline["fade_end"]
    by_key = {stop.key: (arrival, departure) for stop, arrival, departure in timeline["stops"]}

    def cam_at(time: float) -> float:
        return frames[min(len(frames) - 1, max(0, round(time * FPS)))]["cam"]

    def per_frame(pick):
        return [pick(frame) for frame in frames]

    # Logos, embedded once and reused.
    logo_defs, logo_size = [], []
    for index, path in enumerate(logos):
        uri, aspect = logo_uri(path)
        w, h = (34, 34 / aspect) if aspect >= 1 else (34 * aspect, 34)
        logo_defs.append(f'<image id="logo{index}" href="{uri}" x="{fmt(-w / 2)}" y="{fmt(-h / 2)}" width="{fmt(w)}" height="{fmt(h)}"/>')

    def tile(index: int) -> str:
        return (f'<rect x="-23" y="-23" width="46" height="46" rx="9" fill="#ffffff" stroke="{MINT}" stroke-width="2"/>'
                f'<use href="#logo{index}"/>')

    # Company signs in the world, and the pile of past logos in the corner.
    signs, pile = [], []
    # Past logos settle side by side on a shelf in the corner, so none hides another.
    slots = [(40 + 31 * i, 334, rot) for i, rot in enumerate((-4, 3, -2, 4, -3))]
    for stop, arrival, departure in timeline["stops"]:
        if stop.company is None:
            continue
        index, sx = stop.company, stop.x + SIGN_OFFSET
        pop = arrival - 1.0
        leave = None
        if index < 5:
            leave = timeline["stops"][LAST_STOP[index]][2] + 0.25
        scale_points = [(pop, ".2"), (pop + 0.22, "1.12"), (pop + 0.36, "1")]
        signs.append(
            f'<g transform="translate({fmt(sx)} {SIGN_Y})"><g opacity="0">{fade(pop, leave, total, 0.2)}'
            f'{events(scale_points, "scale", total)}'
            f'<path d="M0 23V{GROUND - SIGN_Y}" stroke="#c9d8d2" stroke-width="2.5"/>{tile(index)}'
            f'<text y="-31" text-anchor="middle" font-family="{MONO}" font-size="11" font-weight="700" letter-spacing=".5" fill="{LEAF}">{JOINED[index]}</text>'
            f'</g></g>')
        if leave is None:
            continue
        px, py, rot = slots[index]
        start = (sx - cam_at(leave), SIGN_Y)
        path_points = []
        for frame in frames:
            u = fig.clamp((frame["time"] - leave) / FLY_TIME)
            e = fig.smooth(u)
            path_points.append((start[0] + (px - start[0]) * e, start[1] + (py - start[1]) * e - 70 * math.sin(math.pi * u)))
        pile.append(
            f'<g opacity="0">{fade(leave, None, total, 0.05)}<g>{track(path_points, "translate", total, 0.3)}'
            f'<g>{events([(leave, "0"), (leave + FLY_TIME, str(rot))], "rotate", total)}'
            f'<g>{events([(leave, "1"), (leave + FLY_TIME, ".58")], "scale", total)}{tile(index)}</g></g></g></g>')

    # Graduation cap: on the head, thrown, caught as a bag.
    release, catch = GRAD_START + RELEASE, GRAD_START + CATCH
    head0 = frames[round(release * FPS)]["head"]
    cap_from = (head0[0] + 0.5, head0[1] - 7)
    hand_at_catch = frames[round(catch * FPS)]["far_hand"]
    cap_to = (hand_at_catch[0], hand_at_catch[1] + 7)
    cap_track, spin_track = [], []
    for frame in frames:
        u = fig.clamp((frame["time"] - release) / (catch - release))
        cap_track.append((cap_from[0] + (cap_to[0] - cap_from[0]) * u, cap_from[1] + (cap_to[1] - cap_from[1]) * u - 4 * 100 * u * (1 - u)))
        spin_track.append((-540 * fig.smooth(u),))
    cap_shape = (f'<path d="M-10 -1L0 -4.2L10 -1L0 2.2Z" fill="{INK}" stroke="{PAPER}" stroke-width="1"/>'
                 f'<path d="M-5.5 1V5Q0 7 5.5 5V1" fill="{INK}" stroke="{PAPER}" stroke-width="1"/>'
                 f'<path d="M0 -1L7 .5V6" fill="none" stroke="{MINT}" stroke-width="1.1"/><circle cx="7" cy="6.5" r="1.1" fill="{MINT}"/>')
    thrown_cap = (f'<g opacity="0">{events([(release - 0.02, "0"), (release, "1"), (catch - 0.1, "1"), (catch + 0.12, "0")], "attr", total)}'
                  f'<g>{track(cap_track, "translate", total, 0.25)}<g>{track(spin_track, "rotate", total, 1.0)}{cap_shape}</g></g></g>')
    sparkle = "".join(f'<path d="M{f(7 * math.cos(a))} {f(7 * math.sin(a))}L{f(12 * math.cos(a))} {f(12 * math.sin(a))}"/>' for a in (i * math.pi / 4 for i in range(8)))
    sparkle = (f'<g transform="translate({fmt(cap_to[0])} {fmt(cap_to[1])})"><g opacity="0" stroke="{MINT}" stroke-width="1.6" stroke-linecap="round">'
               f'{events([(catch - 0.05, "0"), (catch + 0.08, "1"), (catch + 0.5, "0")], "attr", total)}'
               f'{events([(catch - 0.05, ".4"), (catch + 0.5, "1.5")], "scale", total)}{sparkle}</g></g>')
    on_back = GRAD_START + ON_BACK
    bag = (f'<g opacity="0">{events([(catch - 0.08, "0"), (catch + 0.12, "1"), (on_back - 0.05, "1"), (on_back + 0.15, "0")], "attr", total)}'
           f'<g>{track(per_frame(lambda fr: fr["far_hand"]), "translate", total, 0.2)}'
           f'<path d="M-3.5 4Q0 -1.5 3.5 4" fill="none" stroke="{INK}" stroke-width="1.5"/>'
           f'<rect x="-7" y="3" width="14" height="11" rx="2.6" fill="{INK}" stroke="{PAPER}" stroke-width="1.2"/>'
           f'<path d="M-6.5 7H6.5" stroke="{PAPER}" stroke-width="1"/><rect x="-1.6" y="6" width="3.2" height="3" fill="{MINT}"/></g></g>')

    # Laptop: comes out of the bag closed, opens, rides on the forearm, is packed before the airport.
    outage_arrival, outage_departure = by_key["outage"]
    laptop_out = GRAD_START + LAPTOP_OUT
    lid_open = GRAD_START + LID_OPEN
    screen_points = [(outage_arrival + 0.2, "#8fe3c6"), (outage_arrival + 0.3, "#33444c"), (outage_arrival + 1.9, "#33444c"), (outage_arrival + 2.1, "#8fe3c6")]
    laptop = (
        f'<g opacity="0">{events([(laptop_out, "0"), (laptop_out + 0.2, "1"), (pack + PACK_TIME * 0.52, "1"), (pack + PACK_TIME * 0.6, "0")], "attr", total)}'
        f'<g>{track(per_frame(lambda fr: fr["hand"]), "translate", total, 0.2)}'
        f'<g transform="scale(.5)"><g>{events([(pack + PACK_TIME * 0.3, "0"), (pack + PACK_TIME * 0.5, "-80")], "rotate", total)}'
        f'<rect x="-12" y="0.4" width="22" height="3" rx="1.2" fill="#b9c6cc" stroke="{INK}" stroke-width="1.1"/>'
        f'<path d="M-9 1.8H6" stroke="#8a9aa1" stroke-width=".8" stroke-dasharray="1.4 1"/>'
        f'<g transform="translate(10 0.6)"><g>{events([(lid_open, "0"), (lid_open + 0.35, "104"), (pack, "104"), (pack + PACK_TIME * 0.28, "0")], "rotate", total)}'
        f'<rect x="-22" y="-2.8" width="22" height="2.8" rx="1" fill="#b9c6cc" stroke="{INK}" stroke-width="1.1"/>'
        f'<rect x="-20.5" y="-.2" width="19" height="1.6" fill="#8fe3c6">{events(screen_points, "attr", total, "fill")}</rect>'
        f'<path d="M-18 1.2H-6" stroke="#ffffff" stroke-width=".6" opacity=".8"/></g></g>'
        f'</g></g></g></g>'
    )

    suitcase_from = pack + PACK_TIME * 0.85

    def suitcase_opacity(fr) -> tuple[float]:
        shown = 1.0 if fr["time"] >= deplane else fig.clamp((fr["time"] - suitcase_from) / 0.2)
        return (shown * fig.clamp((0.35 - fr["climb"]) / 0.3),)

    suitcase = (
        f'<g opacity="0">{track(per_frame(suitcase_opacity), "attr", total, 0.02, "opacity")}'
        f'<g>{track(per_frame(lambda fr: (fr["x"] - 21 * fr["scale"], fr["feet"])), "translate", total, 0.2)}'
        f'<g>{track(per_frame(lambda fr: (fr["scale"],)), "scale", total, 0.004)}'
        f'<path d="M3 -22V-30H8" fill="none" stroke="{INK}" stroke-width="2" stroke-linecap="round"/>'
        f'<rect x="-6" y="-22" width="14" height="18" rx="3" fill="#d9b47c" stroke="{INK}" stroke-width="1.6"/>'
        f'<path d="M-6 -14H8" stroke="{INK}" stroke-width="1.2"/>'
        f'<circle cx="-2" cy="-2" r="2" fill="{INK}"/><circle cx="4" cy="-2" r="2" fill="{INK}"/></g></g></g>'
    )

    # Plane, its airstairs and its dotted trail.
    trail_points = points[::3] + [points[-1]]
    trail_d = "M" + "L".join(f"{fmt(x)} {fmt(y)}" for x, y in trail_points)
    trail_length = sum(math.dist(a, b) for a, b in zip(trail_points, trail_points[1:]))
    scale_trail = trail_length / lengths[-1]
    offsets = per_frame(lambda fr: (trail_length - fr["travelled"] * scale_trail,))
    trail = (f'<mask id="reveal" maskUnits="userSpaceOnUse" x="0" y="0" width="{fmt(WORLD_W)}" height="{HEIGHT}">'
             f'<path d="{trail_d}" fill="none" stroke="#ffffff" stroke-width="6" stroke-dasharray="{fmt(trail_length)}" stroke-dashoffset="{fmt(trail_length)}">'
             f'{track(offsets, "attr", total, 0.5, "stroke-dashoffset")}</path></mask>')
    airborne = [fr["time"] for fr in frames if takeoff <= fr["time"] <= timeline["parked"] and fr["plane"][1] < Y_RUNWAY - 18]
    gear_up, gear_down = airborne[0] + 0.4, airborne[-1] - 0.9
    plane_gone = deplane + STAIR_RUN / SPEED + 1.6
    s = PLANE_SCALE
    plane = (
        f'<g opacity="0">{events([(pack, "0"), (pack + 0.4, "1"), (plane_gone, "1"), (plane_gone + 0.5, "0")], "attr", total)}'
        f'<g>{track(per_frame(lambda fr: fr["plane"][:2]), "translate", total, 0.15)}'
        f'<g>{track(per_frame(lambda fr: (fr["plane"][2],)), "rotate", total, 0.6)}'
        f'<g transform="scale({fmt(s)})" fill="{INK}">'
        f'<g stroke="{INK}" stroke-width="1.4">{events([(gear_up, "1"), (gear_up + 0.4, "0"), (gear_down, "0"), (gear_down + 0.4, "1")], "attr", total, "opacity")}'
        f'<path d="M-8 4V11.5M20 4V11.5"/><circle cx="-8" cy="12" r="2.2"/><circle cx="20" cy="12" r="2.2"/></g>'
        f'<path d="M-26 -5.5L-37 -21H-31L-16 -5.5Z"/>'
        f'<path d="M-37 -4.5L-30 -5.5H24Q33 -5 37.5 0.5Q33 5.5 24 5.5H-22Q-31 5 -37 -1Z"/>'
        f'<path d="M-29 -0.5L-39 2.5H-34L-24 0.5Z" fill="#53646c"/>'
        f'<path d="M-4 1.5L-16 11H-10.5L7 2.5Z" fill="#53646c" stroke="{PAPER}" stroke-width=".8"/>'
        f'<rect x="-11.5" y="4.6" width="10" height="4.2" rx="2.1" fill="#53646c" stroke="{PAPER}" stroke-width=".8"/>'
        f'<path d="M-18 -1.6H15" stroke="{PAPER}" stroke-width="1.6" stroke-dasharray="1.8 1.6"/>'
        f'<path d="M27 -2.2Q30 -2.6 33 -1" fill="none" stroke="{PAPER}" stroke-width="1.6"/>'
        f'<path d="M-24.5 -4V3.4H-21V-4ZM18 -4V3.4H21.5V-4Z" fill="none" stroke="{PAPER}" stroke-width=".8"/>'
        f'<path d="M-37 -2H-29" stroke="{MINT}" stroke-width="1.4"/></g></g></g></g>'
    )

    def airstair(door_x: float, foot_x: float, on: float, off: float) -> str:
        sill = Y_RUNWAY + DOOR_SILL
        run = foot_x - door_x
        steps = "".join(f"M{fmt(door_x + run * k / 6)} {fmt(sill + (GROUND - sill) * k / 6)}h{fmt(run / 6)}" for k in range(1, 6))
        return (f'<g opacity="0" fill="none" stroke="{SOFT}" stroke-linecap="round">{fade(on, off, total, 0.3)}'
                f'<path d="M{fmt(door_x)} {fmt(sill)}L{fmt(foot_x)} {GROUND}" stroke-width="2"/>'
                f'<path d="{steps}" stroke-width="1.2"/>'
                f'<path d="M{fmt(door_x)} {fmt(sill - 9)}L{fmt(foot_x)} {GROUND - 9}M{fmt(foot_x)} {GROUND}V{GROUND - 9}" stroke-width="1"/></g>')

    stairs = (airstair(FLIGHT_START + REAR_DOOR, BOARD_FOOT, pack + 0.4, takeoff - 0.35)
              + airstair(LAND_END + FRONT_DOOR, LAND_FOOT, timeline["parked"] + 0.1, plane_gone))

    # The figure, with a graduation cap, a face mask in 2020 and a backpack once the bag is slung on.
    hx, hy = fig.HEAD
    covid_arrival = by_key["covid"][0]
    optum_departure = by_key["optum"][1]
    head_cap = (f'<g transform="translate({fmt(hx + 0.5)} {fmt(hy - 6.5)})">{events([(release - 0.02, "1"), (release, "0")], "attr", total)}{cap_shape}</g>')
    face_mask = (f'<g opacity="0">{events([(covid_arrival + 0.2, "0"), (covid_arrival + 0.5, "1"), (optum_departure, "1"), (optum_departure + 0.3, "0")], "attr", total)}'
                 f'<path d="M{fmt(hx + 0.6)} {fmt(hy + 1.2)}L{fmt(hx - 5.6)} {fmt(hy - 0.8)}" stroke="#dff3ec" stroke-width=".9"/>'
                 f'<path d="M{fmt(hx + 0.5)} {fmt(hy + 0.4)}H{fmt(hx + 6.5)}Q{fmt(hx + 6.8)} {fmt(hy + 4.4)} {fmt(hx + 3.2)} {fmt(hy + 5.8)}Q{fmt(hx + 0.8)} {fmt(hy + 5.4)} {fmt(hx + 0.5)} {fmt(hy + 3.2)}Z" '
                 f'fill="#dff3ec" stroke="{LEAF}" stroke-width=".6"/></g>')
    pack_svg = (
        f'<g opacity="0">{events([(on_back - 0.05, "0"), (on_back + 0.15, "1")], "attr", total)}'
        f'<g transform="rotate({fmt(math.degrees(fig.LEAN))})"><rect x="-16.5" y="-20.5" width="11.8" height="18" rx="3.6" fill="{INK}" stroke="{PAPER}" stroke-width="2"/>'
        f'<path d="M-16 -15H-5.2" stroke="{PAPER}" stroke-width="1.2"/><rect x="-14.6" y="-10.5" width="7.4" height="5" rx="1.4" fill="none" stroke="{PAPER}" stroke-width="1"/>'
        f'<path d="M-13 -20.5Q-11 -23.5 -9 -20.5" fill="none" stroke="{INK}" stroke-width="1.6"/></g></g>'
    )
    rotation = track(per_frame(lambda fr: (fr["upper"],)), "rotate", total, 0.05)

    def limb(ref: str, width: float) -> str:
        return f'<use href="#{ref}" stroke="{PAPER}" stroke-width="{fmt(width + 3)}"/><use href="#{ref}" stroke="{INK}" stroke-width="{fmt(width)}"/>'

    limbs = "".join(
        f'<path id="{name}" d="{frames[0][key]}">{track(per_frame(lambda fr, key=key: fr[key]), "attr", total, attr="d")}</path>'
        for name, key in (("far-leg", "far_leg"), ("near-leg", "near_leg"), ("far-arm", "far_arm"), ("near-arm", "near_arm"))
    )
    neck_x, neck_y = fig.NECK
    head_x, head_y = fig.HEAD
    figure = f"""
    <g fill="none" stroke-linecap="round" stroke-linejoin="round">
      {track(per_frame(lambda fr: (fr["x"], fr["hip"])), "translate", total, 0.05)}
      {track(per_frame(lambda fr: (fr["visible"],)), "attr", total, 0.02, "opacity")}
      <g>{track(per_frame(lambda fr: (fr["scale"],)), "scale", total, 0.004)}
      {limb("far-leg", fig.LEG_WIDTH)}
      <g>{rotation}
        {limb("far-arm", fig.ARM_WIDTH)}{pack_svg}
        <path d="M0 -1L{fmt(neck_x)} {fmt(neck_y)}" stroke="{PAPER}" stroke-width="{fmt(fig.TORSO_WIDTH + 3)}"/>
        <path d="M0 -1L{fmt(neck_x)} {fmt(neck_y)}" stroke="{INK}" stroke-width="{fmt(fig.TORSO_WIDTH)}"/>
        <circle cx="{fmt(head_x)}" cy="{fmt(head_y)}" r="{fig.HEAD_RADIUS}" fill="{INK}" stroke="{PAPER}" stroke-width="2.2"/>
        {face_mask}{head_cap}
      </g>
      {limb("near-leg", fig.LEG_WIDTH)}
      <g>{rotation}{limb("near-arm", fig.ARM_WIDTH)}</g>
      </g>
    </g>"""

    # Outage: the lights flicker out, then the BCP drill brings everything back.
    o = outage_arrival
    flicker = [(o + 0.2, "0"), (o + 0.3, ".3"), (o + 0.4, ".06"), (o + 0.5, ".34"), (o + 0.62, ".1"), (o + 0.74, ".38"), (o + 1.7, ".38"), (o + 2.0, "0")]
    outage_x = STOPS[2].x + 6

    def chip(text: str, colour: str, on: float, off: float) -> str:
        w = 16 + 6.6 * len(text)
        return (f'<g opacity="0">{fade(on, off, total, 0.2)}<rect x="{fmt(outage_x - w / 2)}" y="{GROUND - 104}" width="{fmt(w)}" height="20" rx="10" fill="{colour}"/>'
                f'<text x="{fmt(outage_x)}" y="{GROUND - 90}" text-anchor="middle" font-family="{MONO}" font-size="10.5" font-weight="700" fill="#ffffff">{esc(text)}</text></g>')

    chips = chip("⚠ OUTAGE", ALERT, o + 0.35, o + 1.8) + chip("BCP SIMULATION ✓", LEAF, o + 2.0, outage_departure + 0.2)

    # COVID-19: virus particles drift across the sky while the pandemic stories are told, and only then.
    covid_on, covid_off = covid_window(timeline)
    spikes = "".join(f'<path d="M{f(5 * math.cos(a))} {f(5 * math.sin(a))}L{f(8 * math.cos(a))} {f(8 * math.sin(a))}"/>'
                     f'<circle cx="{f(9 * math.cos(a))}" cy="{f(9 * math.sin(a))}" r="1.3"/>' for a in (i * math.pi / 4 + 0.3 for i in range(8)))
    virus = f'<circle r="5"/><circle cx="-1.5" cy="-1" r="1.1"/><circle cx="1.8" cy="1.5" r=".9"/>{spikes}'
    particles = []
    for x, y, s, dx, dy, turn in ((110, 150, 0.9, 60, -24, 120), (230, 214, 0.7, 46, -30, -90), (520, 116, 1.1, 70, 18, 140),
                                  (640, 196, 0.8, -40, -26, -120), (760, 132, 1.0, 54, 22, 100), (880, 226, 0.75, -50, -30, 150),
                                  (470, 246, 0.6, 40, -34, -140)):
        particles.append(f'<g>{events([(covid_on, f"{x} {y}"), (covid_off, f"{x + dx} {y + dy}")], "translate", total)}'
                         f'<g>{events([(covid_on, "0"), (covid_off, str(turn))], "rotate", total)}'
                         f'<g transform="scale({f(s)})">{virus}</g></g></g>')
    covid = (f'<g id="covid-drift" opacity="0" fill="#f1d3cc" stroke="#c8705f" stroke-width="1.1">'
             f'{events([(covid_on, "0"), (covid_on + 0.4, ".75"), (covid_off - 0.4, ".75"), (covid_off, "0")], "attr", total)}'
             f'{"".join(particles)}</g>')

    # Story cards with a year ruler.
    flight_card = Milestone("flight", 0, 0, "2024 · HYDERABAD → BARCELONA", FLIGHT_CARD_TITLE,
                            f"≈{distance_km(HYDERABAD_LATLON, BARCELONA_LATLON):,.0f} km from Hyderabad to Barcelona: a new country, a new chapter.", "plane", 2024)
    cards = [(GRADUATION, 0.3)] + [(stop, arrival - 0.6) for stop, arrival, _ in timeline["stops"][:-1]] + [(flight_card, pack)] + [(OTTO, timeline["stops"][-1][1] - 0.8)]
    card_svg = []
    for index, (stop, start) in enumerate(cards):
        end = cards[index + 1][1] if index + 1 < len(cards) else None
        card_svg.append(
            f'<g opacity="0">{fade(start, end, total, 0.35)}<g transform="translate(326 45)">{icon(stop.icon)}</g>'
            f'<text x="352" y="32" font-family="{MONO}" font-size="10" font-weight="700" letter-spacing="1" fill="{LEAF}">{esc(stop.tag)}</text>'
            f'<text x="352" y="50" font-family="{SANS}" font-size="14.5" font-weight="700" fill="{INK}">{esc(stop.title)}</text>'
            f'<text x="352" y="67" font-family="{SANS}" font-size="11.5" fill="{SOFT}">{esc(stop.detail)}</text></g>')
    ruler_x0, ruler_x1 = 32, 262
    last_year = max(CURRENT_YEAR, 2024)

    def year_x(year: float) -> float:
        return ruler_x0 + (ruler_x1 - ruler_x0) * (year - 2014) / (last_year - 2014)

    ruler_points = []
    for stop, start in cards:
        ruler_points += [(start, None), (start + 0.6, fmt(year_x(stop.year)))]
    # Otto Group is ongoing: after arriving, the marker keeps moving on to the year the SVG was generated.
    otto_arrival = timeline["stops"][-1][1]
    ruler_points += [(otto_arrival + 0.3, None), (hold_end - 0.6, fmt(year_x(last_year)))]
    filled, previous = [], fmt(year_x(2014))
    for t, value in ruler_points:
        filled.append((t, previous if value is None else value))
        previous = value or previous
    ticks = "".join(f'<circle cx="{fmt(year_x(y))}" cy="58" r="2" fill="{PAPER}" stroke="{MUTED}"/>' for y in sorted({int(s.year) for s, _ in cards} | {last_year}))
    ruler = (f'<path d="M{ruler_x0} 58H{ruler_x1}" stroke="{FRAME}" stroke-width="3" stroke-linecap="round"/>'
             f'<line x1="{ruler_x0}" y1="58" x2="{ruler_x0}" y2="58" stroke="{MINT}" stroke-width="3" stroke-linecap="round">{events(filled, "attr", total, "x2")}</line>'
             f'{ticks}<circle cx="{ruler_x0}" cy="58" r="4" fill="{LEAF}">{events(filled, "attr", total, "cx")}</circle>'
             f'<text x="{ruler_x0}" y="76" font-family="{MONO}" font-size="9" fill="{MUTED}">2014</text>'
             f'<text x="{ruler_x1}" y="76" text-anchor="end" font-family="{MONO}" font-size="9" fill="{MUTED}">{last_year}</text>')

    cam = per_frame(lambda fr: fr["cam"])
    haze_track = track([(-c * HAZE_DEPTH, 0) for c in cam], "translate", total, 0.3)
    city_track = track([(-c * LANDMARK_DEPTH, 0) for c in cam], "translate", total, 0.15)
    world_track = track([(-c, 0) for c in cam], "translate", total, 0.1)
    art = f'fill="{PAPER}" stroke="{LINE}" stroke-width="1" stroke-linejoin="round" stroke-linecap="round"'
    clouds = "".join(cloud(x, y, s) for x, y, s in ((1840, 128, 1.0), (2010, 214, 0.8), (2190, 112, 1.2), (2380, 236, 0.9), (2620, 126, 1.1),
                                                   (2840, 206, 0.8), (3020, 118, 1.0), (3200, 228, 0.9)))
    sky_clouds = "".join(cloud(x, y, s) for x, y, s in ((120, 120, 0.7), (520, 104, 0.9), (980, 130, 0.6), (1700, 110, 0.8), (2260, 128, 0.7)))
    distance = f"HYDERABAD → BARCELONA · ≈{distance_km(HYDERABAD_LATLON, BARCELONA_LATLON):,.0f} KM"
    curtain = events([(0.45, "0"), (hold_end, "0"), (fade_end, "1")], "attr", total)
    curtain = curtain.replace('values="0;', 'values="1;', 1)

    # Night falls after take-off; dawn breaks over the Mediterranean and it is full day by landing.
    descent = next(fr["time"] for fr in frames if fr["time"] >= takeoff and fr["plane"][0] >= DESCENT_X)
    night_on, night_full, dawn, day = takeoff + 0.6, takeoff + 2.6, descent - 1.6, timeline["parked"] - 0.6
    sky = (f'<rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" fill="#1c2b45" opacity="0">'
           f'{events([(night_on, "#1c2b45"), (dawn, "#1c2b45"), (dawn + 1.2, "#e8a77a")], "attr", total, "fill")}'
           f'{events([(night_on, "0"), (night_full, ".62"), (dawn, ".62"), (dawn + 1.2, ".22"), (day, "0")], "attr", total)}</rect>')
    star_xy = [(84, 104), (156, 142), (214, 98), (298, 176), (352, 116), (430, 150), (486, 96), (548, 188), (604, 124), (668, 162),
               (712, 102), (776, 140), (842, 190), (884, 112), (946, 156), (118, 214), (390, 222), (640, 230), (918, 226)]
    stars = (f'<g opacity="0" fill="#fffbe8">{events([(night_on + 0.6, "0"), (night_full, ".9"), (dawn, ".9"), (dawn + 0.9, "0")], "attr", total)}'
             + "".join(f'<circle cx="{x}" cy="{y}" r="{".9" if i % 3 else "1.4"}"/>' for i, (x, y) in enumerate(star_xy))
             + f'<path d="M868 104A13 13 0 1 0 884 124A10 10 0 1 1 868 104Z"/></g>')

    # Where we are: pinned to the bottom centre, so Hyderabad stays put until the plane leaves.
    def place(text: str, on: float | None, off: float | None, spacing: str = "3", fill: str = MUTED) -> str:
        points = ([(on, "0"), (on + 0.4, "1")] if on is not None else [(0, "1")]) + ([(off, "1"), (off + 0.4, "0")] if off is not None else [])
        return (f'<text x="{WIDTH / 2}" y="{GROUND + 32}" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{fill}" '
                f'letter-spacing="{spacing}" opacity="{1 if on is None else 0}">{events(points, "attr", total)}{esc(text)}</text>')

    places = (place("HYDERABAD", None, takeoff + 0.3) + place(distance, takeoff + 0.7, timeline["parked"], "2", "#e4ebf2")
              + place("BARCELONA", timeline["parked"] + 0.4, None))
    # Keeps the ruler legible while the night sky darkens the scene.
    ruler_panel = (f'<rect x="18" y="18" width="262" height="66" rx="12" fill="#ffffff" stroke="{FRAME}" opacity="0">'
                   f'{events([(night_on, "0"), (night_full, ".92"), (dawn + 0.6, ".92"), (day, "0")], "attr", total)}</rect>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="title description">
  <title id="title">The road so far: from Hyderabad to Barcelona</title>
  <desc id="description">A pictogram figure walks out of his 2014 graduation in Hyderabad: he throws his cap, which turns into a bag, takes out a laptop and walks on with a backpack. The camera follows him through line-art Hyderabad, from heritage landmarks such as the Charminar and the Hussain Sagar Buddha to the modern skyline, past the companies he worked for: Cognizant, with Java and .NET foundations and web automation extended to Windows and mainframe apps; Wells Fargo, with Brexit ledger and balance-sheet reconciliation, RPA skills in Blue Prism and UiPath, disaster-recovery work after a {OUTAGE_DATE} data-centre outage, and US pandemic relief automation of more than 350,000 transactions, while virus particles drift through the sky; Optum, in healthcare and pharma through COVID, leading the RPA DevOps team behind 120+ automations; QuidelOrtho, leading Document Understanding and AI Center delivery; and Providence, leading legacy healthcare document extraction and archival during hospital mergers. Past logos settle side by side in the corner. He packs the laptop, climbs the airstair and flies a loop through the night over desert, pyramids and sea, landing in Barcelona at daybreak. He walks down to Otto Group one.O in front of the Sagrada Familia, where he has worked since 2024 and still does ({OTTO_SPAN}, present), building automation on AWS and GCP with AI agents and skills.</desc>
  <defs>
    <clipPath id="frame"><rect x="1" y="1" width="{WIDTH - 2}" height="{HEIGHT - 2}" rx="16"/></clipPath>
    {"".join(logo_defs)}
    {trail}
    {limbs}
  </defs>
  <rect x="1" y="1" width="{WIDTH - 2}" height="{HEIGHT - 2}" rx="16" fill="{PAPER}" stroke="{FRAME}"/>
  <g clip-path="url(#frame)">
    <g fill="{HAZE}">{haze_track}{hyderabad_haze()}{barcelona_haze()}<g fill="#ffffff" stroke="{FRAME}">{sky_clouds}</g></g>
    <g {art}>{city_track}{skyline_art()}{route_scenery()}{barcelona_city()}</g>
    {sky}{stars}
    <g>{world_track}
      <path d="M20 {GROUND + 0.5}H1800M3260 {GROUND + 0.5}H{fmt(WORLD_W - 20)}" stroke="#cbd9d4" stroke-width="1.5"/>
      <path d="M1800 {GROUND + 0.5}H3260" stroke="#cbd9d4" stroke-width="1.5" stroke-dasharray="2 6"/>
      <path d="M{fmt(AIRPORT_X - 6)} {GROUND + 0.5}H{fmt(ROLL_END + 30)}M3420 {GROUND + 0.5}H{fmt(LAND_FOOT + 16)}" stroke="#9fb4ad" stroke-width="3" stroke-dasharray="7 5"/>
      <g fill="#ffffff" stroke="{FRAME}" stroke-width="1.2">{events([(night_on, "1"), (night_full, ".35"), (dawn, ".35"), (day, "1")], "attr", total)}{clouds}</g>
      <path d="{trail_d}" fill="none" stroke="#9fb4ad" stroke-width="1.6" stroke-dasharray="2 6" stroke-linecap="round" mask="url(#reveal)"/>
      {"".join(signs)}
      {plane}{stairs}
      {bag}{sparkle}
      {suitcase}
      <g>{figure}</g>
      {laptop}{thrown_cap}
      {chips}
    </g>
    {covid}
    <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" fill="{INK}" opacity="0">{events(flicker, "attr", total)}</rect>
    {places}
    {"".join(pile)}
    <rect x="300" y="14" width="676" height="64" rx="12" fill="#ffffff" stroke="{FRAME}"/>
    {"".join(card_svg)}
    {ruler_panel}{ruler}
    <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" fill="{PAPER}">{curtain}</rect>
  </g>
  <text x="32" y="38" font-family="{MONO}" font-size="11" fill="{MUTED}" letter-spacing="1.6">THE ROAD SO FAR</text>
</svg>
"""


def main() -> None:
    try:
        svg = render()
    except ValueError as error:
        raise SystemExit(str(error)) from error
    minidom.parseString(svg)
    OUTPUT.write_text(svg, encoding="utf-8", newline="\n")
    print(f"Wrote {OUTPUT.relative_to(ROOT)} ({len(svg) // 1024} KB)")


if __name__ == "__main__":
    main()
