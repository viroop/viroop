#!/usr/bin/env python3
"""Render assets/journey.svg: the career road from Hyderabad to Barcelona.

The pictogram figure from the contribution animation walks past the company
signs in Hyderabad (with the Charminar on the skyline), packs his laptop and a
suitcase, flies to Barcelona and walks up to the Otto Group one.O sign in
front of the Sagrada Familia. Run once after editing; it uses no live data.
"""

from __future__ import annotations

import base64
import io
import math
from pathlib import Path
from xml.dom import minidom

from PIL import Image

import generate_blast as fig

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "assets" / "journey.svg"
# Career order: the Hyderabad logos as they appear on the LinkedIn banner, then Otto Group one.O.
HYDERABAD_LOGOS = sorted((ROOT / "logos").glob("1000000*.png"))
OTTO_LOGO = ROOT / "logos" / "OTTO1.png"
JOINED = [2015, 2017, 2020, 2022, 2023, 2024]

FPS = 24
WIDTH, HEIGHT, GROUND = 1000, 330, 262
PAPER, INK, SKYLINE, BUILDINGS = "#fbfcfb", fig.INK, "#d9e5e0", "#e6eeea"
MINT, LEAF, MUTED = "#79bea6", "#1d6959", "#7d918c"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

SPEED = 38.0
SIGN_X = [80, 155, 230, 305, 380]
PACK_X, AIRPORT_X, LAND_X, OTTO_X = 425, 468, 735, 905
PACK_TIME, FLIGHT_TIME = 2.0, 6.0
CARRY = (8, 82)
COMPANIES = [("Cognizant", ""), ("Wells Fargo", ""), ("Optum", "UnitedHealth Group"),
             ("QuidelOrtho", "a J&amp;J company"), ("Providence", ""), ("Otto Group one.O", "")]

# Take-off roll, climb, a full loop, cruise, a long approach and a flare onto the runway.
_G = GROUND - 7
_LX, _LY, _R = 590, 140, 30
_K = 0.5523 * _R
FLIGHT_START = (AIRPORT_X + 12, _G)
FLIGHT_SEGMENTS = [
    ((500, _G), (512, _G), (522, _G)),
    ((536, _G), (546, _G - 6), (556, _G - 18)),
    ((568, _G - 32), (574, _LY + _R), (_LX, _LY + _R)),
    ((_LX + _K, _LY + _R), (_LX + _R, _LY + _K), (_LX + _R, _LY)),
    ((_LX + _R, _LY - _K), (_LX + _K, _LY - _R), (_LX, _LY - _R)),
    ((_LX - _K, _LY - _R), (_LX - _R, _LY - _K), (_LX - _R, _LY)),
    ((_LX - _R, _LY + _K), (_LX - _K, _LY + _R), (_LX, _LY + _R)),
    ((_LX + 28, _LY + _R), (642, 152), (668, 152)),
    ((694, 152), (708, 212), (724, 240)),
    ((732, 252), (740, _G), (752, _G)),
    ((760, _G), (766, _G), (772, _G)),
]
FLIGHT_PATH = f"M{FLIGHT_START[0]} {FLIGHT_START[1]}" + "".join(
    f"C{a[0]} {a[1]} {b[0]} {b[1]} {c[0]} {c[1]}" for a, b, c in FLIGHT_SEGMENTS)


def fmt(value: float) -> str:
    return fig.fmt(value)


def key_times(times, total: float) -> str:
    fractions = [0.0, *(time / total for time in times), 1.0]
    if any(later < earlier for earlier, later in zip(fractions, fractions[1:])):
        raise ValueError("Keyframes must not go backwards in time")
    return ";".join(f"{value:.4f}".rstrip("0").rstrip(".") or "0" for value in fractions)


def logo_uri(path: Path, size: int = 96) -> tuple[str, float]:
    image = Image.open(path).convert("RGBA")
    image.thumbnail((size, size), Image.LANCZOS)
    buffer = io.BytesIO()
    image.save(buffer, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode(), image.width / image.height


class Hold:
    """Stand still at x (used to place the figure at the destination airport)."""

    def __init__(self, start: float, x: float):
        self.start = self.end = start
        self.x0 = x

    def x(self, time: float) -> float:
        return self.x0


def plan():
    walks, visits, clock, x = [], [], 0.6, 40.0
    for sign in SIGN_X:
        walks.append(fig.Walk(clock, x, sign - 20, SPEED))
        clock, x = walks[-1].end, sign - 20
        visits.append(clock + 0.1)
        clock += 0.8
    walks.append(fig.Walk(clock, x, PACK_X, SPEED))
    pack = walks[-1].end + 0.2
    walks.append(fig.Walk(pack + PACK_TIME + 0.2, PACK_X, AIRPORT_X, SPEED))
    board = walks[-1].end + 0.1
    takeoff = board + 0.45
    touchdown = takeoff + FLIGHT_TIME
    deplane = touchdown + 0.3
    walks.append(Hold(deplane, 772))
    walks.append(fig.Walk(deplane + 0.3, 772, OTTO_X - 20, SPEED))
    visits.append(walks[-1].end + 0.1)
    hold_end = visits[-1] + 3.0
    fade_end = hold_end + 0.7
    total = math.ceil((fade_end + 0.3) * FPS) / FPS
    return dict(walks=walks, visits=visits, pack=pack, board=board, takeoff=takeoff,
                touchdown=touchdown, deplane=deplane, hold_end=hold_end, fade_end=fade_end, total=total)


def keyed(time: float, keys) -> float:
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if time <= t1:
            return v0 + (v1 - v0) * fig.smooth((time - t0) / (t1 - t0))
    return keys[-1][1]


def animate_frames(timeline):
    walks, total = timeline["walks"], timeline["total"]

    def position(time: float) -> float:
        x = walks[0].x0
        for walk in walks:
            if time < walk.start:
                break
            x = walk.x(time)
        return x

    frames, phase, previous = [], math.pi / 2, position(0)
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

        # The laptop is carried in the near hand, then lifted over the shoulder into the backpack.
        stage = (time - timeline["pack"]) / PACK_TIME
        lean = 0.0
        swing = 26 * amount * math.sin(phase)
        near_arm, far_arm = (swing, 16 + 22 * amount), (-swing, 16 + 22 * amount)
        if stage < 0:
            near_arm = (CARRY[0] + 3 * amount * math.sin(phase), CARRY[1])
            lean = 3.0
        elif stage <= 1:
            # Close the lid (0-0.3), then lift the laptop over the shoulder into the backpack.
            lean = keyed(stage, [(0, 3), (0.3, 3), (0.55, -5), (0.7, 0), (1, 0)])
            near_arm = (keyed(stage, [(0, CARRY[0]), (0.3, CARRY[0]), (0.55, -150), (0.65, -150), (0.9, 0), (1, 0)]),
                        keyed(stage, [(0, CARRY[1]), (0.3, CARRY[1]), (0.55, 70), (0.65, 70), (0.9, 16), (1, 16)]))

        near = fig.leg_points(*fig.gait(phase, amount, 17))
        far = fig.leg_points(*fig.gait(phase + math.pi, amount, -13))
        hip_height = max(near[3], far[3]) + fig.LEG_WIDTH / 2
        hip = GROUND - hip_height
        _, hand = fig.arm_points(*near_arm)
        hand = fig.rotate(hand, lean)

        visible = fig.clamp((time - 0.3) / 0.4)
        if time >= timeline["board"]:
            visible = fig.clamp((timeline["board"] + 0.25 - time) / 0.25)
        if time >= timeline["deplane"]:
            visible = fig.clamp((time - timeline["deplane"]) / 0.25)
        visible *= fig.clamp((timeline["fade_end"] - time) / 0.6)

        frames.append({
            "x": x, "hip": hip, "upper": lean, "visible": visible, "stage": stage,
            "near_leg": fig.leg_path(near, hip_height), "far_leg": fig.leg_path(far, hip_height),
            "near_arm": fig.arm_path(*near_arm), "far_arm": fig.arm_path(*far_arm),
            "hand": (x + hand[0], hip + hand[1]),
        })
    return frames


def charminar(cx: float) -> str:
    """Flat skyline silhouette of the Charminar: arched base, gallery and four minarets."""
    base_top, gallery_top = GROUND - 62, GROUND - 78
    parts = [
        f'<rect x="{cx - 58}" y="{base_top}" width="116" height="62" fill="{SKYLINE}"/>',
        f'<path d="M{cx - 22} {GROUND}V{GROUND - 30}Q{cx} {GROUND - 58} {cx + 22} {GROUND - 30}V{GROUND}Z" fill="{PAPER}"/>',
        f'<rect x="{cx - 50}" y="{gallery_top}" width="100" height="16" fill="{SKYLINE}"/>',
        f'<path d="M{cx - 16} {gallery_top}Q{cx} {gallery_top - 22} {cx + 16} {gallery_top}Z" fill="{SKYLINE}"/>',
    ]
    for offset in (-1, 1):
        x = cx + offset * 53
        parts += [
            f'<rect x="{x - 6}" y="{GROUND - 150}" width="12" height="150" fill="{SKYLINE}"/>',
            f'<rect x="{x - 8.5}" y="{GROUND - 104}" width="17" height="4" fill="{SKYLINE}"/>',
            f'<rect x="{x - 8.5}" y="{GROUND - 128}" width="17" height="4" fill="{SKYLINE}"/>',
            f'<circle cx="{x}" cy="{GROUND - 155}" r="8" fill="{SKYLINE}"/>',
            f'<path d="M{x - 1.2} {GROUND - 162}L{x} {GROUND - 172}L{x + 1.2} {GROUND - 162}Z" fill="{SKYLINE}"/>',
        ]
    for offset in (-1, 1):
        x = cx + offset * 30
        parts.append(f'<rect x="{x - 4}" y="{GROUND - 122}" width="8" height="44" fill="{SKYLINE}"/>'
                     f'<circle cx="{x}" cy="{GROUND - 125}" r="5.5" fill="{SKYLINE}"/>')
    return "".join(parts)


def sagrada_familia(cx: float) -> str:
    """Flat skyline silhouette of the Sagrada Familia: nave plus a cluster of spires and a crane."""
    parts = [f'<path d="M{cx - 80} {GROUND}V{GROUND - 46}L{cx - 48} {GROUND - 66}H{cx + 48}L{cx + 80} {GROUND - 46}V{GROUND}Z" fill="{SKYLINE}"/>']
    # Completed basilica: Nativity and Passion bell towers, the four Evangelists,
    # the Tower of the Virgin Mary (star) and the central Tower of Jesus Christ (cross).
    towers = [(-74, 108, 6), (-63, 124, 6.5), (-52, 118, 6), (52, 118, 6), (63, 126, 6.5), (74, 110, 6),
              (-42, 146, 9), (-30, 160, 9.5), (30, 160, 9.5), (-16, 172, 10), (16, 172, 10), (0, 206, 12.5)]
    for offset, height, half in towers:
        x, top = cx + offset, GROUND - height
        shoulder = top + height * 0.4
        parts.append(
            f'<path d="M{x - half} {GROUND - 44}L{fmt(x - half * 0.85)} {fmt(shoulder)}Q{fmt(x - half * 0.5)} {fmt(top + 14)} {x} {top}'
            f'Q{fmt(x + half * 0.5)} {fmt(top + 14)} {fmt(x + half * 0.85)} {fmt(shoulder)}L{x + half} {GROUND - 44}Z" fill="{SKYLINE}"/>'
        )
        if offset == 0:
            parts.append(f'<path d="M{x} {top + 2}V{top - 16}M{x - 6} {top - 9}H{x + 6}" stroke="{SKYLINE}" stroke-width="3" stroke-linecap="round"/>')
        elif offset == -42:
            star = " ".join(f"{fmt(x + (6 if i % 2 == 0 else 2.6) * math.sin(i * math.pi / 6))},{fmt(top - 6 - (6 if i % 2 == 0 else 2.6) * math.cos(i * math.pi / 6))}" for i in range(12))
            parts.append(f'<polygon points="{star}" fill="{SKYLINE}"/>')
        else:
            parts.append(f'<circle cx="{x}" cy="{top}" r="{fmt(half * 0.4)}" fill="{SKYLINE}"/>')
    for offset in (-60, -20, 20, 60):
        parts.append(f'<path d="M{cx + offset - 7} {GROUND}V{GROUND - 22}Q{cx + offset} {GROUND - 32} {cx + offset + 7} {GROUND - 22}V{GROUND}Z" fill="{PAPER}" opacity=".7"/>')
    return "".join(parts)


def windows(x: float, y: float, w: float, h: float, columns: int) -> str:
    gap = w / (columns + 1)
    return "".join(f'<path d="M{fmt(x + gap * (i + 1))} {fmt(y + 6)}V{fmt(y + h - 4)}" stroke="{PAPER}" stroke-width="1.4" stroke-dasharray="3 3"/>' for i in range(columns))


def tower(x: float, w: float, h: float, slant: float = 0) -> str:
    top = GROUND - h
    return (f'<path d="M{x} {GROUND}V{fmt(top + slant)}L{x + w} {top}V{GROUND}Z" fill="{BUILDINGS}"/>'
            + windows(x, top + slant, w, h - slant, max(1, int(w // 7))))


def hyderabad_city() -> str:
    """Hyderabad skyline, kept below the Charminar's minarets.

    Left to right: the Buddha statue on its plinth, Cyber Towers, HITEC City high-rises,
    (Charminar), the domed High Court, more high-rises, a domed palace and Birla Mandir.
    """
    s, p = SKYLINE, PAPER
    parts = []

    # Buddha statue (Hussain Sagar) on a stepped plinth.
    bx = 44
    parts.append(
        f'<path d="M{bx - 16} {GROUND}V{GROUND - 6}H{bx - 12}V{GROUND - 12}H{bx - 8}V{GROUND - 18}H{bx + 8}V{GROUND - 12}H{bx + 12}V{GROUND - 6}H{bx + 16}V{GROUND}Z" fill="{s}"/>'
        f'<path d="M{bx - 5} {GROUND - 18}L{bx - 6} {GROUND - 58}Q{bx - 6} {GROUND - 66} {bx} {GROUND - 67}Q{bx + 6} {GROUND - 66} {bx + 6} {GROUND - 58}L{bx + 5} {GROUND - 18}Z" fill="{s}"/>'
        f'<circle cx="{bx}" cy="{GROUND - 71}" r="4" fill="{s}"/><circle cx="{bx}" cy="{GROUND - 76}" r="2" fill="{s}"/>'
    )

    # HITEC City high-rises behind Cyber Towers.
    parts.append(tower(62, 18, 128, 6) + tower(82, 24, 112) + tower(108, 14, 138, 4) + tower(124, 18, 96))

    # Cyber Towers: two curved glass wings with a lattice, joined by a lower block.
    for cx in (70, 118):
        parts.append(
            f'<path d="M{cx - 15} {GROUND}V{GROUND - 52}Q{cx} {GROUND - 62} {cx + 15} {GROUND - 52}V{GROUND}Z" fill="{s}"/>'
            + "".join(f'<path d="M{cx - 15 + i * 6} {GROUND - 2}L{cx - 9 + i * 6} {GROUND - 50}" stroke="{p}" stroke-width=".9"/>' for i in range(5))
            + "".join(f'<path d="M{cx + 15 - i * 6} {GROUND - 2}L{cx + 9 - i * 6} {GROUND - 50}" stroke="{p}" stroke-width=".9"/>' for i in range(5))
        )
    parts.append(f'<rect x="85" y="{GROUND - 34}" width="18" height="34" fill="{s}"/>' + windows(85, GROUND - 34, 18, 34, 2))

    # Domed colonial facade beside the Charminar.
    parts.append(
        f'<rect x="146" y="{GROUND - 30}" width="32" height="30" fill="{s}"/>'
        + "".join(f'<path d="M{150 + i * 8} {GROUND}V{GROUND - 14}Q{153 + i * 8} {GROUND - 20} {156 + i * 8} {GROUND - 14}V{GROUND}Z" fill="{p}" opacity=".8"/>' for i in range(4))
        + f'<path d="M154 {GROUND - 30}Q162 {GROUND - 50} 170 {GROUND - 30}Z" fill="{s}"/><path d="M162 {GROUND - 50}V{GROUND - 56}" stroke="{s}" stroke-width="1.5"/>'
    )

    # High Court style building: arcaded base, central tower and onion dome.
    hx = 318
    parts.append(
        f'<rect x="{hx - 30}" y="{GROUND - 34}" width="60" height="34" fill="{s}"/>'
        + "".join(f'<path d="M{hx - 26 + i * 9} {GROUND}V{GROUND - 16}Q{hx - 22.5 + i * 9} {GROUND - 23} {hx - 19 + i * 9} {GROUND - 16}V{GROUND}Z" fill="{p}" opacity=".8"/>' for i in range(6))
        + f'<rect x="{hx - 9}" y="{GROUND - 60}" width="18" height="26" fill="{s}"/>'
        + f'<path d="M{hx - 11} {GROUND - 60}Q{hx - 12} {GROUND - 80} {hx} {GROUND - 86}Q{hx + 12} {GROUND - 80} {hx + 11} {GROUND - 60}Z" fill="{s}"/>'
        + f'<path d="M{hx} {GROUND - 86}V{GROUND - 93}" stroke="{s}" stroke-width="1.5"/>'
        + "".join(f'<rect x="{hx + o - 2.5}" y="{GROUND - 46}" width="5" height="12" fill="{s}"/><circle cx="{hx + o}" cy="{GROUND - 47}" r="3.5" fill="{s}"/>' for o in (-26, 26))
    )

    # Financial District towers.
    parts.append(tower(352, 20, 120, 4) + tower(374, 16, 136) + tower(392, 18, 104, 6))

    # Palace with a large dome, then Birla Mandir's shikhara.
    parts.append(
        f'<rect x="412" y="{GROUND - 26}" width="30" height="26" fill="{s}"/>'
        f'<path d="M415 {GROUND - 26}Q427 {GROUND - 52} 439 {GROUND - 26}Z" fill="{s}"/><path d="M427 {GROUND - 51}V{GROUND - 57}" stroke="{s}" stroke-width="1.5"/>'
    )
    mx = 456
    parts.append(
        f'<rect x="{mx - 14}" y="{GROUND - 24}" width="28" height="24" fill="{s}"/>'
        f'<path d="M{mx - 9} {GROUND - 24}L{mx - 6} {GROUND - 62}Q{mx} {GROUND - 80} {mx + 6} {GROUND - 62}L{mx + 9} {GROUND - 24}Z" fill="{s}"/>'
        + "".join(f'<path d="M{mx - 8 + i * 0.4} {GROUND - 32 - i * 8}H{mx + 8 - i * 0.4}" stroke="{p}" stroke-width=".9"/>' for i in range(5))
        + f'<path d="M{mx} {GROUND - 78}V{GROUND - 86}" stroke="{s}" stroke-width="1.5"/>'
    )
    return "".join(parts)


def charminar_detail(cx: float) -> str:
    """Arches and balcony lines on the Charminar so it reads as a monument, not a block."""
    p = PAPER
    parts = [f'<path d="M{cx - 50} {GROUND - 70}H{cx + 50}" stroke="{p}" stroke-width="1.2" stroke-dasharray="4 3"/>']
    for offset in (-38, 38):
        parts.append(f'<path d="M{cx + offset - 7} {GROUND - 62}V{GROUND - 44}Q{cx + offset} {GROUND - 54} {cx + offset + 7} {GROUND - 44}V{GROUND - 62}" fill="{p}" opacity=".7"/>')
    for offset in (-53, 53):
        parts.append("".join(f'<path d="M{cx + offset - 3} {GROUND - y}H{cx + offset + 3}" stroke="{p}" stroke-width="1"/>' for y in (60, 82, 110, 140)))
    return "".join(parts)


def barcelona_city() -> str:
    """Torre Glòries and the W Hotel sail, kept well below the Sagrada Familia."""
    glories_x, glories_w, glories_h = 748, 28, 104
    glories = (
        f'<path d="M{glories_x} {GROUND}V{GROUND - glories_h * 0.62}C{glories_x} {GROUND - glories_h} {glories_x + glories_w} {GROUND - glories_h} '
        f'{glories_x + glories_w} {GROUND - glories_h * 0.62}V{GROUND}Z" fill="{BUILDINGS}"/>'
        + "".join(f'<path d="M{glories_x + 2} {GROUND - y}H{glories_x + glories_w - 2}" stroke="{PAPER}" stroke-width="1.2" stroke-dasharray="2 2"/>' for y in range(10, 66, 7))
    )
    sail_x = 950
    sail = f'<path d="M{sail_x} {GROUND}V{GROUND - 88}Q{sail_x + 26} {GROUND - 60} {sail_x + 24} {GROUND}Z" fill="{BUILDINGS}"/>'
    return tower(705, 20, 52) + tower(726, 18, 70, 6) + glories + tower(926, 20, 60) + sail


def path_length(points) -> float:
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def flight_points(samples=240):
    def cubic(p0, p1, p2, p3, t):
        return tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d for a, b, c, d in zip(p0, p1, p2, p3))

    points, start = [FLIGHT_START], FLIGHT_START
    for a, b, c in FLIGHT_SEGMENTS:
        points += [cubic(start, a, b, c, i / samples) for i in range(1, samples + 1)]
        start = c
    return points


def render() -> str:
    timeline = plan()
    frames = animate_frames(timeline)
    total = timeline["total"]
    duration = f'dur="{fmt(total)}s" repeatCount="indefinite"'

    def per_frame(render_frame) -> str:
        return ";".join(render_frame(frame) for frame in frames)

    def fade(values, times) -> str:
        return f'<animate attributeName="opacity" values="{values}" keyTimes="{key_times(times, total)}" {duration}/>'

    hold_end, fade_end = timeline["hold_end"], timeline["fade_end"]

    signs = []
    entries = [*zip(HYDERABAD_LOGOS, SIGN_X), (OTTO_LOGO, OTTO_X)]
    for (path, x), visit, year, (name, note) in zip(entries, timeline["visits"], JOINED, COMPANIES):
        uri, aspect = logo_uri(path)
        w, h = (34, 34 / aspect) if aspect >= 1 else (34 * aspect, 34)
        cy = GROUND - 89
        pop = key_times((visit, visit + 0.22, visit + 0.36, hold_end, fade_end), total)
        label_w = 14 + 6.4 * max(len(name), len(note.replace("&amp;", "&")))
        label_x = min(max(x, 24 + label_w / 2), WIDTH - 24 - label_w / 2)
        label_h = 34 if note else 22
        signs.append(
            f'<g transform="translate({x} {cy})"><g opacity="0">'
            f'<animate attributeName="opacity" values="0;0;1;1;1;0;0" keyTimes="{pop}" {duration}/>'
            f'<animateTransform attributeName="transform" type="scale" values=".2;.2;1.12;1;1;1;1" keyTimes="{pop}" {duration}/>'
            f'<path d="M0 23V89" stroke="#c9d8d2" stroke-width="2.5"/>'
            f'<rect x="-23" y="-23" width="46" height="46" rx="9" fill="#ffffff" stroke="{MINT}" stroke-width="2"/>'
            f'<image href="{uri}" x="{fmt(-w / 2)}" y="{fmt(-h / 2)}" width="{fmt(w)}" height="{fmt(h)}"/>'
            f'<text y="-31" text-anchor="middle" font-family="{MONO}" font-size="11" font-weight="700" letter-spacing=".5" fill="{LEAF}">{year}</text>'
            f'</g></g>'
            f'<g opacity="0">{fade("0;0;1;1;0;0", (visit + 0.15, visit + 0.45, visit + 2.4, visit + 2.9))}'
            f'<rect x="{fmt(label_x - label_w / 2)}" y="{cy - 48 - label_h}" width="{fmt(label_w)}" height="{label_h}" rx="6" fill="{INK}"/>'
            f'<text x="{fmt(label_x)}" y="{cy - 33 - label_h}" text-anchor="middle" font-family="Arial,sans-serif" font-size="11" font-weight="700" fill="#ffffff">{name}</text>'
            + (f'<text x="{fmt(label_x)}" y="{cy - 20 - label_h}" text-anchor="middle" font-family="Arial,sans-serif" font-size="9.5" fill="#bcd3cb">{note}</text>' if note else "")
            + '</g>'
        )

    pack = timeline["pack"]
    lid = key_times((pack, pack + PACK_TIME * 0.28), total)
    tip = key_times((pack + PACK_TIME * 0.3, pack + PACK_TIME * 0.5), total)
    # An open laptop resting on the forearm, hinge at the far end, screen facing him (about forearm length).
    laptop = (
        f'<g opacity="0">{fade("0;0;1;1;0;0", (0.3, 0.7, pack + PACK_TIME * 0.52, pack + PACK_TIME * 0.6))}'
        f'<animateMotion values="{per_frame(lambda f: f"{fmt(f["hand"][0])},{fmt(f["hand"][1])}")}" calcMode="linear" {duration}/>'
        f'<g transform="scale(.5)"><g><animateTransform attributeName="transform" type="rotate" values="0;0;-80;-80" keyTimes="{tip}" {duration}/>'
        f'<rect x="-12" y="0.4" width="22" height="3" rx="1.2" fill="#b9c6cc" stroke="{INK}" stroke-width="1.1"/>'
        f'<path d="M-9 1.8H6" stroke="#8a9aa1" stroke-width=".8" stroke-dasharray="1.4 1"/>'
        f'<g transform="translate(10 0.6)"><g><animateTransform attributeName="transform" type="rotate" values="104;104;0;0" keyTimes="{lid}" {duration}/>'
        f'<rect x="-22" y="-2.8" width="22" height="2.8" rx="1" fill="#b9c6cc" stroke="{INK}" stroke-width="1.1"/>'
        f'<rect x="-20.5" y="-.2" width="19" height="1.6" fill="#8fe3c6"/>'
        f'<path d="M-18 1.2H-6" stroke="#ffffff" stroke-width=".6" opacity=".8"/></g></g>'
        f'</g></g></g>'
    )

    suitcase_from = pack + PACK_TIME * 0.85
    suitcase = (
        f'<g opacity="0">{fade("0;0;1;1;0;0;1;1;0;0", (suitcase_from, suitcase_from + 0.2, timeline["board"], timeline["board"] + 0.25, timeline["deplane"], timeline["deplane"] + 0.25, hold_end, fade_end))}'
        f'<animateTransform attributeName="transform" type="translate" values="{per_frame(lambda f: f"{fmt(f["x"] - 21)} {GROUND}")}" {duration}/>'
        f'<path d="M3 -22V-30H8" fill="none" stroke="{INK}" stroke-width="2" stroke-linecap="round"/>'
        f'<rect x="-6" y="-22" width="14" height="18" rx="3" fill="#d9b47c" stroke="{INK}" stroke-width="1.6"/>'
        f'<path d="M-6 -14H8" stroke="{INK}" stroke-width="1.2"/>'
        f'<circle cx="-2" cy="-2" r="2" fill="{INK}"/><circle cx="4" cy="-2" r="2" fill="{INK}"/></g>'
    )

    takeoff, touchdown = timeline["takeoff"], timeline["touchdown"]
    points = flight_points()
    length = path_length(points)
    per_segment = 240
    cumulative = [0.0]
    for a, b in zip(points, points[1:]):
        cumulative.append(cumulative[-1] + math.dist(a, b))
    lift_off = cumulative[per_segment] / length
    landed = cumulative[(len(FLIGHT_SEGMENTS) - 1) * per_segment] / length
    roll_end, flare_end = takeoff + 0.9, touchdown - 0.55
    plane = (
        f'<g opacity="0">{fade("0;0;1;1;0;0", (timeline["board"], timeline["board"] + 0.3, touchdown + 0.1, touchdown + 0.4))}'
        f'<animateMotion path="{FLIGHT_PATH}" rotate="auto" keyPoints="0;0;{lift_off:.4f};{landed:.4f};1;1" '
        f'keyTimes="{key_times((takeoff, roll_end, flare_end, touchdown), total)}" '
        f'calcMode="spline" keySplines="0 0 1 1;.6 0 1 1;.3 .1 .7 .9;0 0 .4 1;0 0 1 1" {duration}/>'
        f'<g transform="translate(0 -3)" fill="{INK}">'
        f'<path d="M-18 0Q-18 -4.5 -12 -4.5H11Q19 -4.5 21 0Q19 4.5 11 4.5H-12Q-18 4.5 -18 0Z"/>'
        f'<path d="M-3 -2L-11 -15H-5L8 -2Z"/><path d="M-3 2L-11 15H-5L8 2Z" opacity=".55"/>'
        f'<path d="M-16 -3L-21 -12H-16L-10 -3Z"/>'
        f'<path d="M-8 -1.5H12" stroke="{PAPER}" stroke-width="1.2" stroke-dasharray="1.6 1.6"/>'
        f'<path d="M15 -1.8H18" stroke="{PAPER}" stroke-width="1.6"/></g></g>'
    )
    offsets = ";".join(fmt(length * (1 - p)) for p in (0, 0, lift_off, landed, 1, 1, 0))
    trail = (
        f'<mask id="reveal" maskUnits="userSpaceOnUse"><path d="{FLIGHT_PATH}" fill="none" stroke="#ffffff" stroke-width="6" '
        f'stroke-dasharray="{fmt(length)}" stroke-dashoffset="{fmt(length)}">'
        f'<animate attributeName="stroke-dashoffset" values="{offsets}" '
        f'keyTimes="{key_times((takeoff, roll_end, flare_end, touchdown, fade_end), total)}" calcMode="spline" '
        f'keySplines="0 0 1 1;.6 0 1 1;.3 .1 .7 .9;0 0 .4 1;0 0 1 1;0 0 1 1" {duration}/></path></mask>'
    )

    pack_svg = (
        f'<g transform="rotate({fmt(math.degrees(fig.LEAN))})"><rect x="-16.5" y="-20.5" width="11.8" height="18" rx="3.6" fill="{INK}" stroke="{PAPER}" stroke-width="2"/>'
        f'<path d="M-16 -15H-5.2" stroke="{PAPER}" stroke-width="1.2"/><rect x="-14.6" y="-10.5" width="7.4" height="5" rx="1.4" fill="none" stroke="{PAPER}" stroke-width="1"/>'
        f'<path d="M-13 -20.5Q-11 -23.5 -9 -20.5" fill="none" stroke="{INK}" stroke-width="1.6"/></g>'
    )
    rotation = per_frame(lambda f: fmt(f["upper"]))

    def limb(ref: str, width: float) -> str:
        return f'<use href="#{ref}" stroke="{PAPER}" stroke-width="{fmt(width + 3)}"/><use href="#{ref}" stroke="{INK}" stroke-width="{fmt(width)}"/>'

    limbs = "".join(
        f'<path id="{name}" d="{frames[0][key]}"><animate attributeName="d" values="{per_frame(lambda f, key=key: f[key])}" {duration}/></path>'
        for name, key in (("far-leg", "far_leg"), ("near-leg", "near_leg"), ("far-arm", "far_arm"), ("near-arm", "near_arm"))
    )
    neck_x, neck_y = fig.NECK
    head_x, head_y = fig.HEAD
    figure = f"""
  <g transform="translate({fmt(frames[0]['x'])} {fmt(frames[0]['hip'])})" fill="none" stroke-linecap="round" stroke-linejoin="round" opacity="0">
    <animateTransform attributeName="transform" type="translate" values="{per_frame(lambda f: f'{fmt(f["x"])} {fmt(f["hip"])}')}" {duration}/>
    <animate attributeName="opacity" values="{per_frame(lambda f: fmt(f['visible']))}" {duration}/>
    {limb("far-leg", fig.LEG_WIDTH)}
    <g><animateTransform attributeName="transform" type="rotate" values="{rotation}" {duration}/>
      {limb("far-arm", fig.ARM_WIDTH)}{pack_svg}
      <path d="M0 -1L{fmt(neck_x)} {fmt(neck_y)}" stroke="{PAPER}" stroke-width="{fmt(fig.TORSO_WIDTH + 3)}"/>
      <path d="M0 -1L{fmt(neck_x)} {fmt(neck_y)}" stroke="{INK}" stroke-width="{fmt(fig.TORSO_WIDTH)}"/>
      <circle cx="{fmt(head_x)}" cy="{fmt(head_y)}" r="{fig.HEAD_RADIUS}" fill="{INK}" stroke="{PAPER}" stroke-width="2.2"/>
    </g>
    {limb("near-leg", fig.LEG_WIDTH)}
    <g><animateTransform attributeName="transform" type="rotate" values="{rotation}" {duration}/>{limb("near-arm", fig.ARM_WIDTH)}</g>
  </g>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="title description">
  <title id="title">The road so far: from Hyderabad to Barcelona</title>
  <desc id="description">A pictogram figure carrying a laptop walks past the companies he joined in Hyderabad, with the Charminar on the skyline, packs the laptop into his backpack, flies to Barcelona and walks up to Otto Group one.O in front of the completed Sagrada Familia.</desc>
  <defs>
    <filter id="mute"><feColorMatrix type="saturate" values="0"/></filter>
    {trail}
    {limbs}
  </defs>
  <rect x="1" y="1" width="{WIDTH - 2}" height="{HEIGHT - 2}" rx="16" fill="{PAPER}" stroke="#dce5e2"/>
  <text x="32" y="36" font-family="{MONO}" font-size="11" fill="{MUTED}" letter-spacing="1.6">THE ROAD SO FAR</text>
  {hyderabad_city()}{barcelona_city()}
  {charminar(232)}{charminar_detail(232)}
  {sagrada_familia(842)}
  <path d="M30 {GROUND + 0.5}H{WIDTH - 30}" stroke="#cbd9d4" stroke-width="1.5"/>
  <path d="M{AIRPORT_X - 6} {GROUND + 0.5}H534M712 {GROUND + 0.5}H786" stroke="#9fb4ad" stroke-width="3" stroke-dasharray="7 5"/>
  <text x="200" y="{GROUND + 30}" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{MUTED}" letter-spacing="3">HYDERABAD</text>
  <text x="830" y="{GROUND + 30}" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{MUTED}" letter-spacing="3">BARCELONA</text>
  <path d="{FLIGHT_PATH}" fill="none" stroke="#9fb4ad" stroke-width="1.6" stroke-dasharray="2 6" stroke-linecap="round" mask="url(#reveal)"/>
  {"".join(signs)}
  {laptop}
  {suitcase}
  {figure}
  {plane}
</svg>
"""


def main() -> None:
    if len(HYDERABAD_LOGOS) != len(SIGN_X) or not OTTO_LOGO.exists():
        raise SystemExit(f"Expected {len(SIGN_X)} Hyderabad logos and OTTO1.png in logos/")
    svg = render()
    minidom.parseString(svg)
    OUTPUT.write_text(svg, encoding="utf-8", newline="\n")
    print(f"Wrote {OUTPUT.relative_to(ROOT)} ({len(svg) // 1024} KB)")


if __name__ == "__main__":
    main()
