#!/usr/bin/env python3
"""Render the optional classic animation in assets/contributions-classic.svg.

A stick figure walks across the public GitHub contribution calendar with a sack
over his shoulder and tosses boxes onto every active day. Each day receives one
box per contribution level (1-4), and its cell darkens as each box lands.
The animation is computed frame by frame and baked into SMIL keyframes so it
plays inside a GitHub README without scripts.
"""

from __future__ import annotations

import html
import math
import re
import urllib.request
from dataclasses import dataclass
from pathlib import Path

USER = "viroop"
OUTPUT = Path(__file__).resolve().parent.parent / "assets" / "contributions-classic.svg"

FPS = 24
CELL, PITCH = 10, 14
GRID_X, GRID_Y = 92, 234
GROUND_Y = 214
COLORS = ("#e6ecef", "#b9ddd1", "#79bea6", "#3d987e", "#1d6959")
INK, FAR_INK = "#23333c", "#97a6ad"
CARDBOARD, CARDBOARD_EDGE, TAPE = "#d9b47c", "#a47c47", "#f1dfb9"

THIGH = SHIN = 20.0
LEG_SWING = math.radians(28)
ARM_SWING = math.radians(26)
STEP_LENGTH = 2 * (THIGH + SHIN) * math.sin(LEG_SWING)
MAX_SPEED = 104.0
RAMP = 0.55
LEAN = math.radians(6)

TOSS_SETTLE = 0.2
TOSS_FLIGHT = 0.5
THROW_GAP = 58


def fmt(value: float, digits: int = 1) -> str:
    text = f"{value:.{digits}f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def up(length: float, angle: float) -> tuple[float, float]:
    """Point at `length` from the hip, `angle` radians forward of straight up."""
    return length * math.sin(angle), -length * math.cos(angle)


SHOULDER = up(28, LEAN)
NECK = up(32, LEAN)
HEAD = up(41.5, LEAN)
BAG_HAND = (SHOULDER[0] + 9, SHOULDER[1] + 3)
BAG_ELBOW = (SHOULDER[0] - 1, SHOULDER[1] + 12)
BAG_PIVOT = (SHOULDER[0] + 0.5, SHOULDER[1] - 3.5)
BAG_MOUTH = (-6.5, -3.2)


@dataclass(frozen=True)
class Day:
    date: str
    week: int
    row: int
    level: int
    count: int

    @property
    def center(self) -> tuple[float, float]:
        return GRID_X + self.week * PITCH + CELL / 2, GRID_Y + self.row * PITCH + CELL / 2


def fetch_days() -> list[Day]:
    request = urllib.request.Request(
        f"https://github.com/users/{USER}/contributions",
        headers={"User-Agent": f"{USER}-profile-animation"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        page = response.read().decode("utf-8")

    counts: dict[str, int] = {}
    for target, text in re.findall(
        r'<tool-tip\b[^>]*\bfor="(contribution-day-component-\d+-\d+)"[^>]*>([^<]*)</tool-tip>', page
    ):
        text = html.unescape(text).strip()
        if text.startswith("No contributions"):
            counts[target] = 0
            continue
        number = re.match(r"([\d,]+) contributions?\b", text)
        if not number:
            raise ValueError(f"Unrecognized contribution tooltip: {text!r}")
        counts[target] = int(number.group(1).replace(",", ""))

    days = []
    for tag in re.findall(r"<td\b[^>]*>", page):
        attributes = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        identifier = attributes.get("id", "")
        if "data-date" not in attributes or not identifier.startswith("contribution-day-component-"):
            continue
        row, week = (int(part) for part in identifier.rsplit("-", 2)[1:])
        level = int(attributes["data-level"])
        count = counts[identifier]
        if (count == 0) != (level == 0) or not 0 <= level <= 4 or not 0 <= row <= 6:
            raise ValueError(f"Inconsistent contribution data for {attributes['data-date']}")
        days.append(Day(attributes["data-date"], week, row, level, count))

    if not 350 <= len(days) <= 371 or len({day.date for day in days}) != len(days):
        raise ValueError(f"Expected one full contribution year, found {len(days)} days")
    return sorted(days, key=lambda day: (day.week, day.row))


class Move:
    """Walk from x0 to x1 with eased acceleration and deceleration."""

    def __init__(self, start: float, x0: float, x1: float):
        distance = x1 - x0
        self.start, self.x0, self.x1 = start, x0, x1
        self.peak = min(MAX_SPEED, distance / RAMP)
        self.cruise = max(0.0, (distance - self.peak * RAMP) / self.peak)
        self.end = start + 2 * RAMP + self.cruise

    def _ramp(self, elapsed: float) -> float:
        return self.peak * (elapsed / 2 - RAMP / (2 * math.pi) * math.sin(math.pi * elapsed / RAMP))

    def x(self, time: float) -> float:
        elapsed = clamp(time - self.start, 0, self.end - self.start)
        ramp_distance = self._ramp(RAMP)
        if elapsed <= RAMP:
            covered = self._ramp(elapsed)
        elif elapsed <= RAMP + self.cruise:
            covered = ramp_distance + self.peak * (elapsed - RAMP)
        else:
            braking = elapsed - RAMP - self.cruise
            covered = ramp_distance + self.peak * self.cruise + ramp_distance - self._ramp(RAMP - braking)
        return self.x0 + covered


@dataclass(frozen=True)
class Toss:
    """One overarm delivery: reach into the sack, wind up, bowl, follow through."""

    day: Day
    layer: int
    start: float
    duration: float

    @property
    def grab(self) -> float:
        return snap(self.start + GRAB_AT * self.duration)

    @property
    def release(self) -> float:
        return snap(self.start + RELEASE_AT * self.duration)

    @property
    def landing(self) -> float:
        return self.release + TOSS_FLIGHT


def snap(time: float) -> float:
    return round(time * FPS) / FPS


def smooth(value: float) -> float:
    value = clamp(value)
    return value * value * (3 - 2 * value)


GRAB_AT, WIND_END = 0.3, 0.85
REACH_ANGLE, FOLLOW_ANGLE, RELEASE_ANGLE = -155.0, -320.0, -235.0


def _release_fraction() -> float:
    target = (RELEASE_ANGLE - REACH_ANGLE) / (FOLLOW_ANGLE - REACH_ANGLE)
    low, high = 0.0, 1.0
    for _ in range(40):
        middle = (low + high) / 2
        low, high = (middle, high) if smooth(middle) < target else (low, middle)
    return GRAB_AT + (WIND_END - GRAB_AT) * low


RELEASE_AT = _release_fraction()


def bowling_arm(progress: float) -> tuple[float, float]:
    """Shoulder angle and elbow bend in degrees, measured forward from hanging straight down."""
    if progress < GRAB_AT:
        ease = smooth(progress / GRAB_AT)
        return REACH_ANGLE * ease, 16 + (75 - 16) * ease
    if progress < WIND_END:
        stage = (progress - GRAB_AT) / (WIND_END - GRAB_AT)
        return REACH_ANGLE + (FOLLOW_ANGLE - REACH_ANGLE) * smooth(stage), 75 - 73 * smooth(stage * 2.2)
    ease = smooth((progress - WIND_END) / (1 - WIND_END))
    return FOLLOW_ANGLE - (360 + FOLLOW_ANGLE) * ease, 2 + 14 * ease


def plan(days: list[Day], last_week: int):
    start_x = GRID_X - 36
    exit_x = GRID_X + (last_week + 1) * PITCH + 26
    moves: list[Move] = []
    tosses: list[Toss] = []
    clock, x = 0.45, start_x

    for week in sorted({day.week for day in days if day.level}):
        target = GRID_X + week * PITCH + CELL / 2 - THROW_GAP
        if target > x:
            moves.append(Move(clock, x, target))
            clock, x = moves[-1].end, target
        clock += TOSS_SETTLE
        boxes = [(day, layer) for day in days if day.week == week for layer in range(1, day.level + 1)]
        bowl = clamp(4.2 / len(boxes), 0.46, 0.66)
        tosses.extend(Toss(day, layer, clock + index * bowl, bowl) for index, (day, layer) in enumerate(boxes))
        clock += len(boxes) * bowl + 0.15

    moves.append(Move(clock, x, exit_x))
    walk_end = moves[-1].end
    hold_end = max(walk_end, max((toss.landing for toss in tosses), default=0)) + 1.8
    fade_end = hold_end + 0.7
    total = math.ceil((fade_end + 0.3) * FPS) / FPS
    return start_x, moves, tosses, walk_end, hold_end, fade_end, total


def leg_points(phase: float, amount: float, stance: float) -> tuple[float, float, float, float]:
    planted = 1 - amount
    thigh = LEG_SWING * amount * math.sin(phase) + math.radians(stance) * planted
    flex = math.radians(5 + 58 * amount * max(0.0, math.cos(phase)) ** 2 + 6 * planted)
    shin = thigh - flex
    knee_x, knee_y = THIGH * math.sin(thigh), THIGH * math.cos(thigh)
    return knee_x, knee_y, knee_x + SHIN * math.sin(shin), knee_y + SHIN * math.cos(shin)


def leg_path(points: tuple[float, float, float, float], hip_height: float) -> str:
    knee_x, knee_y, ankle_x, ankle_y = points
    lift = clamp((hip_height - 1.6 - ankle_y) / 8)
    toe_angle = math.radians(28) * lift
    toe_x, toe_y = ankle_x + 4.6 * math.cos(toe_angle), ankle_y + 4.6 * math.sin(toe_angle)
    return f"M0 0L{fmt(knee_x)} {fmt(knee_y)}L{fmt(ankle_x)} {fmt(ankle_y)}L{fmt(toe_x)} {fmt(toe_y)}"


def arm_points(shoulder_degrees: float, bend_degrees: float) -> tuple[float, float, float, float]:
    sx, sy = SHOULDER
    upper = math.radians(shoulder_degrees)
    lower = math.radians(shoulder_degrees + bend_degrees)
    elbow_x, elbow_y = sx + 12 * math.sin(upper), sy + 12 * math.cos(upper)
    return elbow_x, elbow_y, elbow_x + 12 * math.sin(lower), elbow_y + 12 * math.cos(lower)


def rotate(point: tuple[float, float], degrees: float) -> tuple[float, float]:
    radians = math.radians(degrees)
    x, y = point
    return x * math.cos(radians) - y * math.sin(radians), x * math.sin(radians) + y * math.cos(radians)


def animate_frames(start_x, moves, tosses, walk_end, total):
    frame_count = round(total * FPS)

    def position(time: float) -> float:
        x = start_x
        for move in moves:
            if time < move.start:
                break
            x = move.x(time)
        return x

    frames = []
    phase, previous_x = math.pi / 2, start_x
    for index in range(frame_count + 1):
        time = index / FPS
        x = position(time)
        speed = (position(time + 0.02) - position(time - 0.02)) / 0.04
        amount = clamp(speed / MAX_SPEED)
        phase += math.pi * (x - previous_x) / (STEP_LENGTH * max(amount, 0.3))
        previous_x = x

        near, far = leg_points(phase, amount, 17), leg_points(phase + math.pi, amount, -13)
        hip_height = max(near[3], far[3]) + 1.6

        delivery = next((toss for toss in tosses if toss.start <= time < toss.start + toss.duration), None)
        if delivery:
            shoulder, bend = bowling_arm((time - delivery.start) / delivery.duration)
        else:
            shoulder = math.degrees(ARM_SWING) * amount * math.sin(phase)
            bend = 16 + 22 * amount
        elbow_x, elbow_y, hand_x, hand_y = arm_points(shoulder, bend)
        sx, sy = SHOULDER

        grab_jolt = sum(math.exp(-(((time - toss.grab) / 0.09) ** 2)) for toss in tosses)
        bag_angle = 5 * amount * math.sin(2 * phase + 0.8) - 9 * min(grab_jolt, 1.2)
        opacity = clamp(time / 0.4) * clamp((walk_end - time) / 0.5)
        frames.append(
            {
                "x": x,
                "hip": GROUND_Y - hip_height,
                "near": leg_path(near, hip_height),
                "far": leg_path(far, hip_height),
                "arm": f"M{fmt(sx)} {fmt(sy)}L{fmt(elbow_x)} {fmt(elbow_y)}L{fmt(hand_x)} {fmt(hand_y)}",
                "hand": (x + hand_x, GROUND_Y - hip_height + hand_y),
                "bag": bag_angle,
                "opacity": opacity,
            }
        )
    return frames


def frame_values(frames, key, render) -> str:
    return ";".join(render(frame[key]) for frame in frames)


def key_times(*times: float, total: float) -> str:
    fractions = [0.0, *(time / total for time in times), 1.0]
    for earlier, later in zip(fractions, fractions[1:]):
        if later <= earlier:
            raise ValueError("Animation keyframes must be strictly increasing")
    return ";".join(fmt(fraction, 5) for fraction in fractions)


def render(days: list[Day]) -> str:
    last_week = max(day.week for day in days)
    start_x, moves, tosses, walk_end, hold_end, fade_end, total = plan(days, last_week)
    frames = animate_frames(start_x, moves, tosses, walk_end, total)
    duration = f'dur="{fmt(total, 4)}s" repeatCount="indefinite"'
    blink = 0.02
    width = max(930, GRID_X + (last_week + 1) * PITCH + 70)
    contributions = sum(day.count for day in days)

    months, seen = [], set()
    for day in days:
        if day.row == 0 and day.date[5:7] not in seen and day.date[8:10] <= "07":
            seen.add(day.date[5:7])
            label = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")[int(day.date[5:7]) - 1]
            months.append(f'<text x="{GRID_X + day.week * PITCH}" y="229">{label}</text>')

    grid = [
        f'<rect x="{GRID_X + day.week * PITCH}" y="{GRID_Y + day.row * PITCH}" width="{CELL}" height="{CELL}" rx="2" fill="{COLORS[0]}"><title>{day.date}: {day.count} contributions</title></rect>'
        for day in days
    ]

    fills, flashes, boxes = [], [], []
    for toss in tosses:
        cx, cy = toss.day.center
        x, y = cx - CELL / 2, cy - CELL / 2
        fills.append(
            f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{CELL}" height="{CELL}" rx="2" fill="{COLORS[toss.layer]}" opacity="0">'
            f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="{key_times(toss.landing, toss.landing + blink, hold_end, fade_end, total=total)}" {duration}/></rect>'
        )
        flashes.append(
            f'<rect x="{fmt(x - 2)}" y="{fmt(y - 2)}" width="{CELL + 4}" height="{CELL + 4}" rx="3" fill="none" stroke="#ffffff" stroke-width="1.5" opacity="0">'
            f'<animate attributeName="opacity" values="0;0;.9;0;0" keyTimes="{key_times(toss.landing, toss.landing + 0.04, toss.landing + 0.3, total=total)}" {duration}/></rect>'
        )

        grab_frame, release_frame = round(toss.grab * FPS), round(toss.release * FPS)
        held = [frames[index]["hand"] for index in range(grab_frame, release_frame + 1)]
        held_times = [index / FPS for index in range(grab_frame, release_frame + 1)]
        x0, y0 = held[-1]
        rise, drop = 14.0, cy - y0
        gravity = ((math.sqrt(2 * rise) + math.sqrt(2 * (rise + drop))) / TOSS_FLIGHT) ** 2
        lift = -math.sqrt(2 * gravity * rise)
        samples = 12
        arc = [
            (x0 + (cx - x0) * step / samples, y0 + lift * (TOSS_FLIGHT * step / samples) + gravity * (TOSS_FLIGHT * step / samples) ** 2 / 2)
            for step in range(1, samples + 1)
        ]
        arc_times = [toss.release + TOSS_FLIGHT * step / samples for step in range(1, samples + 1)]
        path_values = ";".join(f"{fmt(px)},{fmt(py)}" for px, py in [held[0], *held, *arc, arc[-1]])
        timing = key_times(toss.release, toss.landing, total=total)
        spin = 270 if toss.layer % 2 else 180
        boxes.append(
            f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="{key_times(toss.grab, toss.grab + blink, toss.landing, toss.landing + blink, total=total)}" {duration}/>'
            f'<animateMotion values="{path_values}" keyTimes="{key_times(*held_times, *arc_times, total=total)}" calcMode="linear" {duration}/>'
            f'<g><animateTransform attributeName="transform" type="rotate" values="0;0;{spin};{spin}" keyTimes="{timing}" {duration}/>'
            f'<g><animateTransform attributeName="transform" type="scale" values=".4;.4;1;1" keyTimes="{key_times(toss.grab, toss.grab + 0.12, total=total)}" {duration}/>'
            f'<rect x="-4.5" y="-4.5" width="9" height="9" rx="1.2" fill="{CARDBOARD}" stroke="{CARDBOARD_EDGE}" stroke-width=".9"/>'
            f'<path d="M-4.5 -1H4.5" stroke="{TAPE}" stroke-width="1.6"/></g></g></g>'
        )

    strap_arm_path = f"M{fmt(SHOULDER[0])} {fmt(SHOULDER[1])}L{fmt(BAG_ELBOW[0])} {fmt(BAG_ELBOW[1])}L{fmt(BAG_HAND[0])} {fmt(BAG_HAND[1])}"
    neck_x, neck_y = NECK
    tie = f"M{fmt(neck_x + .2)} {fmt(neck_y + 1)}L{fmt(neck_x + 2.4)} {fmt(neck_y + 4)}L{fmt(neck_x + .4)} {fmt(neck_y + 12)}L{fmt(neck_x - 1.5)} {fmt(neck_y + 4)}Z"

    figure = f"""
  <g>
    <animateTransform attributeName="transform" type="translate" values="{frame_values(frames, 'x', lambda x: f'{fmt(x)} {GROUND_Y}')}" {duration}/>
    <animate attributeName="opacity" values="{frame_values(frames, 'opacity', lambda o: fmt(o, 2))}" {duration}/>
    <ellipse cx="3" cy="1.5" rx="16" ry="2.4" fill="#9fb4ad" opacity=".3"/>
  </g>
  <g transform="translate({fmt(start_x)} {fmt(frames[0]['hip'])})" fill="none" stroke-linecap="round" stroke-linejoin="round">
    <animateTransform attributeName="transform" type="translate" values="{";".join(f"{fmt(f['x'])} {fmt(f['hip'])}" for f in frames)}" {duration}/>
    <animate attributeName="opacity" values="{frame_values(frames, 'opacity', lambda o: fmt(o, 2))}" {duration}/>
    <path d="{frames[0]['far']}" stroke="{FAR_INK}" stroke-width="3.2"><animate attributeName="d" values="{frame_values(frames, 'far', str)}" {duration}/></path>
    <path d="{strap_arm_path}" stroke="{FAR_INK}" stroke-width="3"/>
    <g transform="translate({fmt(BAG_PIVOT[0])} {fmt(BAG_PIVOT[1])})">
      <g>
        <animateTransform attributeName="transform" type="rotate" values="{frame_values(frames, 'bag', lambda a: fmt(a))}" {duration}/>
        <path d="M-2.5 -3.4Q-6.5 -5.6 -10.5 -3.6C-20 0 -27.5 8 -26.5 18.5C-25.5 27.5 -13.5 30.5 -7 24.5C-1.8 19.5 -1.6 8.5 -4.6 2.2Z" fill="#c9a46d" stroke="#8d6a3f" stroke-width="1.3"/>
        <path d="M-21 9.5Q-16.5 13.5 -9.5 11M-20.5 19Q-15.5 22.5 -9 20" stroke="#a9844f" stroke-width="1"/>
        <ellipse cx="{BAG_MOUTH[0]}" cy="{BAG_MOUTH[1]}" rx="4.6" ry="1.9" fill="#6f5232"/>
        <rect x="-9.5" y="-8.6" width="5" height="5" rx="1" fill="{CARDBOARD}" stroke="{CARDBOARD_EDGE}" stroke-width=".7" transform="rotate(-14 -7 -6)"/>
        <path d="M-3 -3.6Q0 -1 0 0" stroke="#8d6a3f" stroke-width="1.6"/>
      </g>
    </g>
    <path d="M0 0L{fmt(neck_x)} {fmt(neck_y)}" stroke="{INK}" stroke-width="3.4"/>
    <path d="{tie}" fill="#2f8f72"/>
    <path d="M{fmt(BAG_PIVOT[0])} {fmt(BAG_PIVOT[1])}Q{fmt(BAG_HAND[0] - 1)} {fmt(BAG_PIVOT[1] - 1)} {fmt(BAG_HAND[0])} {fmt(BAG_HAND[1])}" stroke="#8d6a3f" stroke-width="1.6"/>
    <circle cx="{fmt(HEAD[0])}" cy="{fmt(HEAD[1])}" r="7.6" fill="#fbfcfb" stroke="{INK}" stroke-width="3.2"/>
    <path d="{frames[0]['near']}" stroke="{INK}" stroke-width="3.4"><animate attributeName="d" values="{frame_values(frames, 'near', str)}" {duration}/></path>
    <path d="{frames[0]['arm']}" stroke="{INK}" stroke-width="3.2"><animate attributeName="d" values="{frame_values(frames, 'arm', str)}" {duration}/></path>
  </g>"""

    legend = "".join(
        f'<rect x="{index * 14}" width="10" height="10" rx="2" fill="{color}"/>' for index, color in enumerate(COLORS)
    )
    labels = "".join(
        f'<text x="{GRID_X - 8}" y="{GRID_Y + row * PITCH + 8.5}" text-anchor="end">{name}</text>'
        for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri"))
    )

    newline = "\n    "
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="360" viewBox="0 0 {width} 360" role="img" aria-labelledby="title description">
  <title id="title">The work behind the work</title>
  <desc id="description">A stick figure carries a sack across the contribution calendar and tosses boxes onto every active day; busier days receive more boxes.</desc>
  <defs>
    <linearGradient id="card" x2="1" y2="1"><stop stop-color="#fbfcfb"/><stop offset="1" stop-color="#eef3f1"/></linearGradient>
  </defs>
  <rect x="1" y="1" width="{width - 2}" height="358" rx="16" fill="url(#card)" stroke="#dce5e2"/>
  <text x="32" y="38" fill="#22343d" font-family="Georgia,'Times New Roman',serif" font-size="22">The work behind the work</text>
  <text x="33" y="58" fill="#7d918c" font-family="Arial,sans-serif" font-size="10" letter-spacing="1.4">EVERY BOX IS SHIPPED WORK</text>
  <text x="{width - 32}" y="38" text-anchor="end" fill="#22343d" font-family="Georgia,'Times New Roman',serif" font-size="22">{contributions}</text>
  <text x="{width - 32}" y="58" text-anchor="end" fill="#7d918c" font-family="Arial,sans-serif" font-size="10" letter-spacing="1.4">CONTRIBUTIONS IN THE PAST 12 MONTHS</text>
  <path d="M32 {GROUND_Y + 0.5}H{width - 32}" stroke="#cbd9d4"/>
  <g fill="#9aaba6" font-family="Arial,sans-serif" font-size="8.5">
    {"".join(months)}{labels}
  </g>
  <g>
    {newline.join(grid)}
  </g>
  <g>
    {newline.join(fills)}
  </g>
  <g>
    {newline.join(flashes)}
  </g>{figure}
  <g>
    {newline.join(boxes)}
  </g>
  <text x="33" y="346" fill="#7d918c" font-family="Arial,sans-serif" font-size="9.5" letter-spacing=".6">MORE ACTIVITY, MORE BOXES</text>
  <text x="{width - 184}" y="346" fill="#7d918c" font-family="Arial,sans-serif" font-size="9.5">Less</text>
  <g transform="translate({width - 157} 337.5)">{legend}</g>
  <text x="{width - 85}" y="346" fill="#7d918c" font-family="Arial,sans-serif" font-size="9.5">More</text>
</svg>
"""


def main() -> None:
    days = fetch_days()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render(days), encoding="utf-8", newline="\n")
    boxes = sum(day.level for day in days)
    print(f"Updated {OUTPUT} with {len(days)} days and {boxes} boxes.")


if __name__ == "__main__":
    main()
