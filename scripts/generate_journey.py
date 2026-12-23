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

FPS = 24
WIDTH, HEIGHT, GROUND = 1000, 330, 262
PAPER, INK, SKYLINE, BUILDINGS = "#fbfcfb", fig.INK, "#d9e5e0", "#e8efec"
MINT, MUTED = "#79bea6", "#7d918c"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

SPEED = 60.0
SIGN_X = [95, 185, 275, 365]
PACK_X, AIRPORT_X, LAND_X, OTTO_X = 418, 468, 735, 905
PACK_TIME, FLIGHT_TIME = 1.8, 3.2
FLIGHT_PATH = (
    f"M{AIRPORT_X + 12} {GROUND - 7}L506 {GROUND - 7}"
    f"C548 {GROUND - 7} 548 128 604 128C660 128 660 {GROUND - 7} 702 {GROUND - 7}L{LAND_X} {GROUND - 7}"
)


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
    deplane = touchdown + 0.25
    walks.append(Hold(deplane, LAND_X))
    walks.append(fig.Walk(deplane + 0.3, LAND_X, OTTO_X - 20, SPEED))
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

        # Packing: bend down for the laptop, lift it over the shoulder into the backpack.
        stage = (time - timeline["pack"]) / PACK_TIME
        lean = 0.0
        swing = 26 * amount * math.sin(phase)
        near_arm, far_arm = (swing, 16 + 22 * amount), (-swing, 16 + 22 * amount)
        if 0 <= stage <= 1:
            lean = keyed(stage, [(0, 0), (0.25, 34), (0.45, 34), (0.65, -4), (0.8, 0), (1, 0)])
            near_arm = (keyed(stage, [(0, 0), (0.25, 18), (0.45, 18), (0.68, -150), (0.8, -150), (1, 0)]),
                        keyed(stage, [(0, 16), (0.25, 4), (0.45, 4), (0.68, 70), (0.8, 70), (1, 16)]))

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
    parts = [f'<path d="M{cx - 70} {GROUND}V{GROUND - 44}L{cx - 40} {GROUND - 62}H{cx + 44}L{cx + 70} {GROUND - 44}V{GROUND}Z" fill="{SKYLINE}"/>']
    spires = [(-52, 108, 9), (-36, 132, 10), (-20, 150, 11), (-4, 172, 13), (14, 156, 11), (30, 138, 10), (46, 118, 9)]
    for offset, height, half in spires:
        x, top = cx + offset, GROUND - height
        shoulder = top + height * 0.38
        parts.append(
            f'<path d="M{x - half} {GROUND - 40}L{fmt(x - half * 0.85)} {fmt(shoulder)}Q{fmt(x - half * 0.5)} {fmt(top + 14)} {x} {top}'
            f'Q{fmt(x + half * 0.5)} {fmt(top + 14)} {fmt(x + half * 0.85)} {fmt(shoulder)}L{x + half} {GROUND - 40}Z" fill="{SKYLINE}"/>'
            f'<circle cx="{x}" cy="{top}" r="{fmt(half * 0.38)}" fill="{SKYLINE}"/>'
        )
    crane_x = cx + 92
    parts.append(
        f'<path d="M{crane_x} {GROUND}V{GROUND - 168}M{crane_x - 30} {GROUND - 162}H{crane_x + 34}M{crane_x - 26} {GROUND - 162}V{GROUND - 136}" '
        f'stroke="{SKYLINE}" stroke-width="3" fill="none"/>'
    )
    return "".join(parts)


def low_buildings(x0: float, x1: float, seed: int) -> str:
    parts, x = [], x0
    while x < x1:
        width = 18 + 14 * fig.noise(seed + x)
        height = 22 + 34 * fig.noise(seed * 3 + x)
        parts.append(f'<rect x="{fmt(x)}" y="{fmt(GROUND - height)}" width="{fmt(width - 3)}" height="{fmt(height)}" fill="{BUILDINGS}"/>')
        x += width
    return "".join(parts)


def path_length(points) -> float:
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def flight_points(samples=240):
    def cubic(p0, p1, p2, p3, t):
        return tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d for a, b, c, d in zip(p0, p1, p2, p3))

    g = GROUND - 7
    points = [(AIRPORT_X + 12, g), (506, g)]
    points += [cubic((506, g), (548, g), (548, 128), (604, 128), i / samples) for i in range(1, samples + 1)]
    points += [cubic((604, 128), (660, 128), (660, g), (702, g), i / samples) for i in range(1, samples + 1)]
    points.append((LAND_X, g))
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
    for (path, x), visit in zip([*zip(HYDERABAD_LOGOS, SIGN_X), (OTTO_LOGO, OTTO_X)], timeline["visits"]):
        uri, aspect = logo_uri(path)
        w, h = (34, 34 / aspect) if aspect >= 1 else (34 * aspect, 34)
        top = GROUND - 112
        image = f'href="{uri}" x="{fmt(x - w / 2)}" y="{fmt(top + 23 - h / 2)}" width="{fmt(w)}" height="{fmt(h)}"'
        signs.append(
            f'<path d="M{x} {top + 46}V{GROUND}" stroke="#c9d8d2" stroke-width="2.5"/>'
            f'<rect x="{x - 23}" y="{top}" width="46" height="46" rx="9" fill="#ffffff" stroke="#d6e1dd" stroke-width="1.5"/>'
            f'<image {image} filter="url(#mute)" opacity=".45"/>'
            f'<g opacity="0">{fade("0;0;1;1;0;0", (visit, visit + 0.3, hold_end, fade_end))}'
            f'<rect x="{x - 23}" y="{top}" width="46" height="46" rx="9" fill="#ffffff" stroke="{MINT}" stroke-width="2"/>'
            f'<image {image}/></g>'
        )

    pack = timeline["pack"]
    laptop = (
        f'<g opacity="0">{fade("0;0;1;1;0;0", (pack, pack + 0.15, pack + PACK_TIME * 0.72, pack + PACK_TIME * 0.82))}'
        f'<animateMotion values="{per_frame(lambda f: f"{fmt(laptop_position(f)[0])},{fmt(laptop_position(f)[1])}")}" {duration}/>'
        f'<path d="M-6 -4H6V3H-6Z" fill="#cfdcd7" stroke="{INK}" stroke-width="1.4"/><path d="M-8 3H8" stroke="{INK}" stroke-width="2" stroke-linecap="round"/></g>'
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
    plane = (
        f'<g opacity="0">{fade("0;0;1;1;0;0", (timeline["board"], timeline["board"] + 0.3, touchdown + 0.1, touchdown + 0.4))}'
        f'<animateMotion path="{FLIGHT_PATH}" rotate="auto" keyPoints="0;0;1;1" keyTimes="{key_times((takeoff, touchdown), total)}" '
        f'calcMode="spline" keySplines="0 0 1 1;.5 0 .5 1;0 0 1 1" {duration}/>'
        f'<g transform="translate(0 -3)" fill="{INK}">'
        f'<path d="M-17 0Q-17 -4 -12 -4H12Q19 -4 20 0Q19 4 12 4H-12Q-17 4 -17 0Z"/>'
        f'<path d="M-2 -3L-9 -16H-4L7 -3Z"/><path d="M-2 3L-9 16H-4L7 3Z"/>'
        f'<path d="M-16 -3L-20 -11H-16L-11 -3Z"/>'
        f'<path d="M14 -1.5H17" stroke="{PAPER}" stroke-width="1.6"/></g></g>'
    )
    trail = (
        f'<mask id="reveal" maskUnits="userSpaceOnUse"><path d="{FLIGHT_PATH}" fill="none" stroke="#ffffff" stroke-width="6" '
        f'stroke-dasharray="{fmt(length)}" stroke-dashoffset="{fmt(length)}">'
        f'<animate attributeName="stroke-dashoffset" values="{fmt(length)};{fmt(length)};0;0;{fmt(length)}" '
        f'keyTimes="{key_times((takeoff, touchdown, fade_end), total)}" calcMode="spline" keySplines="0 0 1 1;.5 0 .5 1;0 0 1 1;0 0 1 1" {duration}/></path></mask>'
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
  <desc id="description">A pictogram figure walks past the companies he worked for in Hyderabad, with the Charminar on the skyline, packs his laptop and a suitcase, flies to Barcelona and walks up to Otto Group one.O in front of the Sagrada Familia.</desc>
  <defs>
    <filter id="mute"><feColorMatrix type="saturate" values="0"/></filter>
    {trail}
    {limbs}
  </defs>
  <rect x="1" y="1" width="{WIDTH - 2}" height="{HEIGHT - 2}" rx="16" fill="{PAPER}" stroke="#dce5e2"/>
  <text x="32" y="36" font-family="{MONO}" font-size="11" fill="{MUTED}" letter-spacing="1.6">THE ROAD SO FAR</text>
  {low_buildings(30, 160, 3)}{low_buildings(350, 470, 5)}{low_buildings(700, 760, 7)}{low_buildings(920, 975, 11)}
  {charminar(255)}
  {sagrada_familia(830)}
  <path d="M30 {GROUND + 0.5}H{WIDTH - 30}" stroke="#cbd9d4" stroke-width="1.5"/>
  <path d="M{AIRPORT_X - 6} {GROUND + 0.5}H530M680 {GROUND + 0.5}H{LAND_X + 14}" stroke="#9fb4ad" stroke-width="3" stroke-dasharray="7 5"/>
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


def laptop_position(frame) -> tuple[float, float]:
    stage = frame["stage"]
    if stage < 0.25:
        return frame["x"] + 16, GROUND - 3
    return frame["hand"]


def main() -> None:
    if len(HYDERABAD_LOGOS) != len(SIGN_X) or not OTTO_LOGO.exists():
        raise SystemExit(f"Expected {len(SIGN_X)} Hyderabad logos and OTTO1.png in logos/")
    svg = render()
    minidom.parseString(svg)
    OUTPUT.write_text(svg, encoding="utf-8", newline="\n")
    print(f"Wrote {OUTPUT.relative_to(ROOT)} ({len(svg) // 1024} KB)")


if __name__ == "__main__":
    main()
