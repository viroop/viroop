#!/usr/bin/env python3
"""Render assets/contributions.svg.

A pictogram-style figure with a backpack walks along the contribution calendar
and stops short of every month that has public contributions. He bowls a
parcel into that month. Just before impact he turns away and sprints back.
When the parcel explodes, he drops into a kneeling brace while debris rains
down and the fragments fill the month's active days. Then he gets up, turns
around and walks on. Small seeded variations keep repeated deliveries from
looking identical.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import generate_contributions as base
from generate_contributions import (
    CARDBOARD,
    CARDBOARD_EDGE,
    CELL,
    COLORS,
    FPS,
    GRID_X,
    GRID_Y,
    GROUND_Y,
    PITCH,
    Day,
    clamp,
    fmt,
    key_times,
    rotate,
    smooth,
    snap,
)

OUTPUT = Path(__file__).resolve().parent.parent / "assets" / "contributions.svg"
MONTH_NAMES = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

INK = "#1f2d35"
PACK = INK
KNOCKOUT = "#f4f7f6"
TWINE = "#8d6a3f"

# Pictogram proportions: about 4.7 heads tall with thick, rounded limbs.
THIGH = SHIN = 13.0
UPPER_ARM = FOREARM = 10.0
LEG_WIDTH, ARM_WIDTH, TORSO_WIDTH = 5.2, 5.2, 10.5
LEG_SWING = math.radians(27)
STEP_LENGTH = 2 * (THIGH + SHIN) * math.sin(LEG_SWING)
LEAN = math.radians(5)

WALK_SPEED, WALK_RAMP = 52.0, 0.7
RUN_SPEED, RUN_RAMP = 130.0, 0.14
TURN_TIME = 0.14
THROW_TIME = 1.5
BRACE_LEAN = 50.0


def up(length: float) -> tuple[float, float]:
    return length * math.sin(LEAN), -length * math.cos(LEAN)


NECK = up(18.5)
SHOULDER = up(17.0)
HEAD = up(30.0)
TUCKED_HEAD = (10.0, -17.0)
HEAD_RADIUS = 6.4

# Overhand throw keyframes over the delivery (0..1): reach into the backpack,
# swing the parcel round to the chest, aim with the other arm, cock the arm
# behind the head, step in and whip it over, then follow through.
GRAB_U, RELEASE_U = 0.2, 0.8
THROW_KEYS = {
    "arm": [(0, 0), (0.2, -150), (0.38, 30), (0.5, 30), (0.68, -110), (0.74, -112), (0.8, -225), (0.88, -320), (1, -360)],
    "bend": [(0, 16), (0.2, 60), (0.38, 115), (0.5, 112), (0.68, -75), (0.74, -82), (0.8, -12), (0.88, 8), (1, 16)],
    "aim": [(0, 0), (0.4, 0), (0.55, 78), (0.74, 86), (0.82, -18), (0.95, -4), (1, 0)],
    "aim_bend": [(0, 16), (0.55, 8), (0.74, 8), (0.82, 55), (1, 16)],
    "lean": [(0, 0), (0.2, -5), (0.38, 3), (0.5, 0), (0.72, -12), (0.8, 15), (0.9, 7), (1, 0)],
    "front": [(0, 0), (0.6, -4), (0.74, -7), (0.82, 12), (0.92, 8), (1, 0)],
    "back": [(0, 0), (0.74, -7), (0.82, -3), (1, 0)],
    "knees": [(0, 0), (0.72, 16), (0.82, 7), (1, 0)],
}


def keyframe(channel: str, progress: float) -> float:
    keys = THROW_KEYS[channel]
    for (u0, v0), (u1, v1) in zip(keys, keys[1:]):
        if progress <= u1:
            stage = clamp((progress - u0) / (u1 - u0))
            if u0 == 0.74 and channel in ("arm", "bend"):
                stage = stage * stage
            elif u0 == 0.8 and channel in ("arm", "bend"):
                stage = 1 - (1 - stage) ** 2
            else:
                stage = smooth(stage)
            return v0 + (v1 - v0) * stage
    return keys[-1][1]


def noise(seed: float) -> float:
    value = math.sin(seed * 12.9898 + 78.233) * 43758.5453
    return value - math.floor(value)


def bump(value: float, center: float, width: float) -> float:
    return math.exp(-(((value - center) / width) ** 2))


def ease_out_cubic(value: float) -> float:
    return 1 - (1 - clamp(value)) ** 3


def lerp(start: float, end: float, amount: float) -> float:
    return start + (end - start) * amount


class Walk:
    """Travel from x0 to x1 (either direction), easing in and out."""

    def __init__(self, start: float, x0: float, x1: float, speed: float, ramp: float = WALK_RAMP):
        distance = abs(x1 - x0)
        self.start, self.x0, self.direction, self.ramp = start, x0, 1 if x1 >= x0 else -1, ramp
        self.peak = min(speed, distance / ramp) if distance else 0.0
        self.cruise = max(0.0, (distance - self.peak * ramp) / self.peak) if self.peak else 0.0
        self.end = start + 2 * ramp + self.cruise

    def _ramp(self, elapsed: float) -> float:
        return self.peak * (elapsed / 2 - self.ramp / (2 * math.pi) * math.sin(math.pi * elapsed / self.ramp))

    def x(self, time: float) -> float:
        elapsed = clamp(time - self.start, 0, self.end - self.start)
        ramp_distance = self._ramp(self.ramp)
        if elapsed <= self.ramp:
            covered = self._ramp(elapsed)
        elif elapsed <= self.ramp + self.cruise:
            covered = ramp_distance + self.peak * (elapsed - self.ramp)
        else:
            braking = elapsed - self.ramp - self.cruise
            covered = 2 * ramp_distance + self.peak * self.cruise - self._ramp(self.ramp - braking)
        return self.x0 + self.direction * covered


@dataclass
class Strike:
    """One delivery: bowl, turn and run, brace through the blast, recover."""

    month: str
    cells: tuple[Day, ...]
    impact: tuple[float, float]
    start: float
    seed: float
    flight: float
    rise: float
    run: Walk | None = None
    rise_start: float = 0.0

    @property
    def grab(self) -> float:
        return snap(self.start + GRAB_U * THROW_TIME)

    @property
    def release(self) -> float:
        return snap(self.start + RELEASE_U * THROW_TIME)

    @property
    def landing(self) -> float:
        return self.release + self.flight

    @property
    def turn_away(self) -> float:
        return self.release + 0.26

    @property
    def brace_start(self) -> float:
        return self.run.end - 0.05

    @property
    def brace_full(self) -> float:
        return self.brace_start + 0.24

    @property
    def rise_end(self) -> float:
        return self.rise_start + 0.45

    @property
    def turn_back(self) -> float:
        return self.rise_end + 0.04

    def fragments(self):
        """Yield (day, launch, arrival, rise) for each active day, nearest first."""
        ordered = sorted(self.cells, key=lambda day: math.dist(day.center, self.impact))
        for index, day in enumerate(ordered):
            launch = self.landing + 0.03 + 0.018 * index
            travel = 0.26 + math.dist(day.center, self.impact) / 380 + 0.08 * noise(self.seed * 7 + index)
            yield day, launch, launch + travel, 10 + 18 * noise(self.seed * 3 + index)

    @property
    def settled(self) -> float:
        return max(arrival + 0.07 * day.level for day, _, arrival, _ in self.fragments())


def plan(days: list[Day]):
    last_week = max(day.week for day in days)
    months: dict[str, list[Day]] = {}
    for day in days:
        if day.level:
            months.setdefault(day.date[:7], []).append(day)

    start_x = GRID_X - 36
    exit_x = GRID_X + (last_week + 1) * PITCH + 26
    walks: list[Walk] = []
    strikes: list[Strike] = []
    clock, x = 0.5, start_x

    for index, (month, cells) in enumerate(sorted(months.items())):
        seed = index + 1.37
        impact = (
            sum(day.center[0] for day in cells) / len(cells),
            sum(day.center[1] for day in cells) / len(cells),
        )
        target = impact[0] - (88 + 14 * noise(seed))
        if target > x + 1:
            walks.append(Walk(clock, x, target, WALK_SPEED * (0.9 + 0.2 * noise(seed + 0.3))))
            clock, x = walks[-1].end, target
        clock += 0.3 + 0.25 * noise(seed + 0.7)

        strike = Strike(month, tuple(cells), impact, clock, seed, 1.2 + 0.1 * noise(seed + 1.1), 42 + 10 * noise(seed + 1.9))
        retreat = min(x, max(x - (30 + 8 * noise(seed + 2.9)), 70.0))
        strike.run = Walk(strike.turn_away + 0.05, x, retreat, RUN_SPEED, RUN_RAMP)
        if strike.brace_full > strike.landing - 0.12:
            raise ValueError("The figure must be braced before the blast")
        strike.rise_start = strike.landing + 0.75 + 0.2 * noise(seed + 2.3)
        walks.append(strike.run)
        strikes.append(strike)
        x = retreat
        clock = strike.turn_back + TURN_TIME + 0.15 + 0.15 * noise(seed + 3.1)

    walks.append(Walk(clock, x, exit_x, WALK_SPEED))
    walk_end = walks[-1].end
    hold_end = max(walk_end, max((strike.settled for strike in strikes), default=0)) + 2.0
    fade_end = hold_end + 0.7
    total = math.ceil((fade_end + 0.3) * FPS) / FPS
    return start_x, walks, strikes, walk_end, hold_end, fade_end, total


def gait(phase: float, amount: float, stance: float) -> tuple[float, float]:
    """Thigh angle and knee flex (radians) for walking, running or standing."""
    stride = min(amount, 1.0)
    sprint = clamp(amount - 1)
    planted = clamp(1 - amount)
    thigh = LEG_SWING * stride * (1 + 0.35 * sprint) * math.sin(phase) + math.radians(stance) * planted
    flex = math.radians(5 + (58 + 45 * sprint) * stride * max(0.0, math.cos(phase)) ** 2 + 6 * planted)
    return thigh, flex


def leg_points(thigh: float, flex: float):
    shin = thigh - flex
    knee_x, knee_y = THIGH * math.sin(thigh), THIGH * math.cos(thigh)
    return knee_x, knee_y, knee_x + SHIN * math.sin(shin), knee_y + SHIN * math.cos(shin)


def leg_path(points, hip_height: float) -> str:
    knee_x, knee_y, ankle_x, ankle_y = points
    lift = clamp((hip_height - LEG_WIDTH / 2 - ankle_y) / 6)
    toe = math.radians(28) * lift
    return (
        f"M0 0L{fmt(knee_x)} {fmt(knee_y)}L{fmt(ankle_x)} {fmt(ankle_y)}"
        f"L{fmt(ankle_x + 3.4 * math.cos(toe))} {fmt(ankle_y + 3.4 * math.sin(toe))}"
    )


def arm_points(shoulder_degrees: float, bend_degrees: float):
    sx, sy = SHOULDER
    upper = math.radians(shoulder_degrees)
    lower = math.radians(shoulder_degrees + bend_degrees)
    elbow = (sx + UPPER_ARM * math.sin(upper), sy + UPPER_ARM * math.cos(upper))
    return elbow, (elbow[0] + FOREARM * math.sin(lower), elbow[1] + FOREARM * math.cos(lower))


def arm_path(shoulder_degrees: float, bend_degrees: float) -> str:
    (ex, ey), (hx, hy) = arm_points(shoulder_degrees, bend_degrees)
    return f"M{fmt(SHOULDER[0])} {fmt(SHOULDER[1])}L{fmt(ex)} {fmt(ey)}L{fmt(hx)} {fmt(hy)}"


def wrap(degrees: float) -> float:
    return (degrees + 180) % 360 - 180


def pivot(progress: float, start: float) -> float:
    """Horizontal scale for turning around: narrow towards the middle, then flip, never collapsing to a line."""
    progress = clamp(progress)
    width = 0.5 + 0.5 * abs(math.cos(math.pi * smooth(progress)))
    return start * width if progress < 0.5 else -start * width


def animate_frames(start_x, walks, strikes, walk_end, total):
    def position(time: float) -> float:
        x = start_x
        for walk in walks:
            if time < walk.start:
                break
            x = walk.x(time)
        return x

    frames = []
    phase, previous_x = math.pi / 2, start_x
    for index in range(round(total * FPS) + 1):
        time = index / FPS
        x = position(time)
        speed = abs(position(time + 0.02) - position(time - 0.02)) / 0.04
        amount = clamp(speed / WALK_SPEED, 0, 1.75)
        stride = max(min(amount, 1.0), 0.3) * (1 + 0.25 * clamp(amount - 1))
        phase += math.pi * abs(x - previous_x) / (STEP_LENGTH * stride)
        previous_x = x

        facing, brace, lean, shake_x, shake_y = 1.0, 0.0, 0.0, 0.0, 0.0
        throw = None
        for strike in strikes:
            seed = strike.seed
            if strike.turn_away <= time < strike.turn_back + TURN_TIME:
                if time >= strike.turn_back:
                    facing = pivot((time - strike.turn_back) / TURN_TIME, -1)
                else:
                    facing = pivot((time - strike.turn_away) / TURN_TIME, 1)

            if strike.brace_start <= time < strike.rise_end:
                if time < strike.brace_full:
                    brace = max(brace, ease_out_cubic((time - strike.brace_start) / (strike.brace_full - strike.brace_start)))
                elif time < strike.rise_start:
                    brace = 1.0
                else:
                    brace = max(brace, 1 - smooth((time - strike.rise_start) / (strike.rise_end - strike.rise_start)))

            since_blast = time - strike.landing
            if 0 <= since_blast < 0.5:
                lean += 5 * math.exp(-since_blast / 0.12) * math.sin(math.pi * clamp(since_blast / 0.12))
            if strike.brace_full <= time < strike.rise_start:
                calm = math.exp(-max(0.0, time - strike.landing) / 0.45) if time >= strike.landing else 0.25
                lean += 1.4 * calm * math.sin(time * 41 + seed) + 0.7 * calm * math.sin(time * 26 + 2 * seed)
            if 0 <= since_blast < 0.6:
                decay = math.exp(-since_blast / 0.13)
                shake_x += 3.4 * decay * math.sin(2 * math.pi * 19 * since_blast + seed)
                shake_y += 2.4 * decay * math.sin(2 * math.pi * 23 * since_blast + 1.7 + seed)

            settle = (time - strike.rise_end) / 0.7
            if 0 <= settle < 1:
                lean += 3 * math.sin(2 * math.pi * settle) * (1 - settle)

            progress = (time - strike.start) / THROW_TIME
            if 0 <= progress < 1:
                throw = {channel: keyframe(channel, progress) for channel in THROW_KEYS}
                lean += throw["lean"]

        sprint = clamp(amount - 1)
        swing = 26 * min(amount, 1) * (1 + 0.5 * sprint) * math.sin(phase)
        bend = 16 + 22 * min(amount, 1) + 55 * sprint
        near_arm, far_arm = (swing, bend), (-swing, bend)
        front, back, knees = 0.0, 0.0, 0.0
        if throw:
            near_arm, far_arm = (throw["arm"], throw["bend"]), (throw["aim"], throw["aim_bend"])
            front, back, knees = throw["front"], throw["back"], throw["knees"]
        cover = clamp(brace * 1.5)
        near_angle = lerp(wrap(near_arm[0]), 26, cover)
        near_bend = lerp(near_arm[1], 130, cover)
        far_angle = lerp(wrap(far_arm[0]), 16, cover)
        far_bend = lerp(far_arm[1], 136, cover)

        near_thigh, near_flex = gait(phase, amount, 17 + front)
        far_thigh, far_flex = gait(phase + math.pi, amount, -13 + back)
        near_flex += math.radians(knees)
        far_flex += math.radians(knees)
        near = leg_points(lerp(near_thigh, math.radians(78), brace), lerp(near_flex, math.radians(166), brace))
        far = leg_points(lerp(far_thigh, math.radians(71), brace), lerp(far_flex, math.radians(157), brace))
        hip_height = max(near[3], far[3]) + LEG_WIDTH / 2
        upper = BRACE_LEAN * brace + 13 * sprint + lean
        head = (lerp(HEAD[0], TUCKED_HEAD[0], brace), lerp(HEAD[1], TUCKED_HEAD[1], brace))
        _, hand = arm_points(near_angle, near_bend)
        hand = rotate(hand, upper)

        frames.append(
            {
                "x": x,
                "hip": GROUND_Y - hip_height,
                "facing": facing,
                "upper": upper,
                "head": head,
                "near_leg": leg_path(near, hip_height),
                "far_leg": leg_path(far, hip_height),
                "near_arm": arm_path(near_angle, near_bend),
                "far_arm": arm_path(far_angle, far_bend),
                "hand": (x + facing * hand[0] + shake_x, GROUND_Y - hip_height + hand[1] + shake_y),
                "shake": (shake_x, shake_y),
                "opacity": clamp(time / 0.4) * clamp((walk_end - time) / 0.5),
            }
        )
    return frames


def sampled_motion(points, times, total, duration) -> str:
    if len(points) != len(times):
        raise ValueError("Every motion sample needs a timestamp")
    values = ";".join(f"{fmt(px)},{fmt(py)}" for px, py in [points[0], *points, points[-1]])
    return f'<animateMotion values="{values}" keyTimes="{key_times(*times, total=total)}" calcMode="linear" {duration}/>'


def projectile(start, end, rise, flight, launch, samples=12):
    (x0, y0), (x1, y1) = start, end
    drop = y1 - y0
    gravity = ((math.sqrt(2 * rise) + math.sqrt(2 * max(rise + drop, 0.1))) / flight) ** 2
    lift = -math.sqrt(2 * gravity * rise)
    points, times = [], []
    for step in range(1, samples + 1):
        elapsed = flight * step / samples
        points.append((x0 + (x1 - x0) * step / samples, y0 + lift * elapsed + gravity * elapsed * elapsed / 2))
        times.append(launch + elapsed)
    return points, times


def fade(values: str, times, total, duration) -> str:
    return f'<animate attributeName="opacity" values="{values}" keyTimes="{key_times(*times, total=total)}" {duration}/>'


def scale(values: str, times, total, duration) -> str:
    return f'<animateTransform attributeName="transform" type="scale" values="{values}" keyTimes="{key_times(*times, total=total)}" {duration}/>'


def explosion(strike: Strike, total: float, duration: str) -> list[str]:
    ix, iy = strike.impact
    land, seed = strike.landing, strike.seed
    parts = [
        f'<g transform="translate({fmt(ix)} {fmt(iy)})">',
        f'<g opacity="0">{fade("0;0;1;0;0", (land, land + 0.04, land + 0.42), total, duration)}'
        f'<g>{scale(".15;.15;1.3;1.3", (land, land + 0.22), total, duration)}<circle r="30" fill="url(#flash)"/></g></g>',
        f'<g opacity="0">{fade("0;0;.95;0;0", (land, land + 0.03, land + 0.55), total, duration)}'
        f'<g>{scale(".3;.3;1;.8;.8", (land, land + 0.16, land + 0.55), total, duration)}'
        f'<circle r="15" fill="#ff7b3a"/><circle cx="-4" cy="-3" r="10" fill="#ffb347"/><circle cx="3" cy="-5" r="6" fill="#fff1b8"/></g></g>',
        f'<g opacity="0">{fade("0;0;.9;0;0", (land, land + 0.02, land + 0.5), total, duration)}'
        f'<g>{scale(".35;.35;3.6;3.6", (land, land + 0.5), total, duration)}<circle r="12" fill="none" stroke="#f6c46a" stroke-width="2.2"/></g></g>',
    ]

    for index in range(7):
        angle = math.pi * (1.05 + 0.9 * index / 6) + 0.25 * (noise(seed * 5 + index) - 0.5)
        reach = 10 + 10 * noise(seed * 9 + index)
        px, py = reach * math.cos(angle), reach * math.sin(angle) * 0.7
        drift_x, drift_y = 6 * (noise(seed * 2 + index) - 0.5), -16 - 12 * noise(seed * 4 + index)
        start, peak, end = land + 0.06 + 0.03 * index, land + 0.3 + 0.04 * index, land + 1.4 + 0.25 * noise(seed + index)
        radius = 6 + 5 * noise(seed * 6 + index)
        parts.append(
            f'<g transform="translate({fmt(px)} {fmt(py)})"><g opacity="0">{fade("0;0;.72;0;0", (start, peak, end), total, duration)}'
            f'<g><animateTransform attributeName="transform" type="translate" values="0 0;0 0;{fmt(drift_x)} {fmt(drift_y)};{fmt(drift_x)} {fmt(drift_y)}" keyTimes="{key_times(start, end, total=total)}" {duration}/>'
            f'<g>{scale(".4;.4;1.7;1.7", (start, end), total, duration)}<circle r="{fmt(radius)}" fill="#c3ccca"/></g></g></g></g>'
        )
    parts.append("</g>")

    for index in range(16):
        angle = math.radians(-165 + 150 * noise(seed * 11 + index))
        speed = 95 + 85 * noise(seed * 13 + index)
        life = 0.45 + 0.35 * noise(seed * 17 + index)
        points, times = [], []
        for step in range(1, 9):
            elapsed = life * step / 8
            points.append((ix + speed * math.cos(angle) * elapsed, iy + speed * math.sin(angle) * elapsed + 380 * elapsed * elapsed / 2))
            times.append(land + elapsed)
        color = ("#ffd25e", "#ff8a3d", CARDBOARD)[index % 3]
        size = 2.4 if index % 3 else 1.8
        parts.append(
            f'<g opacity="0">{fade("0;0;1;1;0;0", (land, land + 0.01, land + life * 0.6, land + life), total, duration)}'
            f'{sampled_motion([(ix, iy), *points], [land, *times], total, duration)}'
            f'<rect x="{fmt(-size / 2)}" y="{fmt(-size / 2)}" width="{fmt(size)}" height="{fmt(size)}" rx=".5" fill="{color}"/></g>'
        )

    for day, launch, arrival, rise in strike.fragments():
        points, times = projectile(strike.impact, day.center, rise, arrival - launch, launch, samples=10)
        parts.append(
            f'<g opacity="0">{fade("0;0;1;1;0;0", (launch, launch + 0.01, arrival - 0.01, arrival), total, duration)}'
            f'{sampled_motion([strike.impact, *points], [launch, *times], total, duration)}'
            f'<rect x="-3.5" y="-3.5" width="7" height="7" rx="1.2" fill="{COLORS[day.level]}" stroke="#ffffff" stroke-width=".6"/></g>'
        )
    return parts


def debris(strike: Strike, total: float, duration: str) -> list[str]:
    """Chunks thrown high by the blast that rain down around the braced figure."""
    ix, iy = strike.impact
    shelter = strike.run.x(strike.run.end)
    parts = []
    for index in range(11):
        n = lambda offset: noise(strike.seed * 23 + index * 3.1 + offset)
        launch = strike.landing + 0.02 + 0.05 * n(0.1)
        land_x = lerp(shelter - 34, ix + 36, n(0.2))
        flight = 0.85 + 0.55 * n(0.3)
        size = 2.6 + 3.4 * n(0.4)
        points, times = projectile((ix, iy), (land_x, GROUND_Y - size * 0.45), 70 + 60 * n(0.5), flight, launch, samples=14)
        rest = times[-1]
        spin = (180 + 360 * n(0.6)) * (1 if index % 2 else -1)
        shape = (
            f"M{fmt(-size)} {fmt(-size * .4)}L{fmt(-size * .2)} {fmt(-size * .9)}L{fmt(size)} {fmt(-size * .3)}"
            f"L{fmt(size * .6)} {fmt(size * .7)}L{fmt(-size * .7)} {fmt(size * .6)}Z"
        )
        color = INK if index % 3 else CARDBOARD_EDGE
        parts.append(
            f'<g opacity="0">{fade("0;0;1;1;0;0", (launch, launch + 0.01, rest + 0.5, rest + 0.9), total, duration)}'
            f'{sampled_motion([(ix, iy), *points], [launch, *times], total, duration)}'
            f'<g><animateTransform attributeName="transform" type="rotate" values="0;0;{fmt(spin)};{fmt(spin)}" keyTimes="{key_times(launch, rest, total=total)}" {duration}/>'
            f'<path d="{shape}" fill="{color}"/></g></g>'
        )
    return parts


def render(days: list[Day]) -> str:
    last_week = max(day.week for day in days)
    start_x, walks, strikes, walk_end, hold_end, fade_end, total = plan(days)
    frames = animate_frames(start_x, walks, strikes, walk_end, total)
    duration = f'dur="{fmt(total, 4)}s" repeatCount="indefinite"'
    width = max(930, GRID_X + (last_week + 1) * PITCH + 70)
    contributions = sum(day.count for day in days)

    def per_frame(render_frame) -> str:
        return ";".join(render_frame(frame) for frame in frames)

    month_labels: dict[str, float] = {}
    for day in days:
        if day.row == 0 and day.date[8:10] <= "07" and day.date[:7] not in month_labels:
            month_labels[day.date[:7]] = GRID_X + day.week * PITCH
    labels = [f'<text x="{fmt(x)}" y="229">{MONTH_NAMES[int(month[5:7]) - 1]}</text>' for month, x in month_labels.items()]
    labels += [
        f'<text x="{GRID_X - 8}" y="{GRID_Y + row * PITCH + 8.5}" text-anchor="end">{name}</text>'
        for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri"))
    ]
    grid = [
        f'<rect x="{GRID_X + day.week * PITCH}" y="{GRID_Y + day.row * PITCH}" width="{CELL}" height="{CELL}" rx="2" fill="{COLORS[0]}"><title>{day.date}: {day.count} contributions</title></rect>'
        for day in days
    ]

    fills, highlights, packages, blasts, rubble = [], [], [], [], []
    for strike in strikes:
        for day, _, arrival, _ in strike.fragments():
            x, y = day.center[0] - CELL / 2, day.center[1] - CELL / 2
            for layer in range(1, day.level + 1):
                shown = arrival + 0.07 * (layer - 1)
                fills.append(
                    f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{CELL}" height="{CELL}" rx="2" fill="{COLORS[layer]}" opacity="0">'
                    f'{fade("0;0;1;1;0;0", (shown, shown + 0.02, hold_end, fade_end), total, duration)}</rect>'
                )
            fills.append(
                f'<rect x="{fmt(x - 2)}" y="{fmt(y - 2)}" width="{CELL + 4}" height="{CELL + 4}" rx="3" fill="none" stroke="#ffffff" stroke-width="1.5" opacity="0">'
                f'{fade("0;0;.9;0;0", (arrival, arrival + 0.04, arrival + 0.32), total, duration)}</rect>'
            )

        if strike.month in month_labels:
            first = min(arrival for _, _, arrival, _ in strike.fragments())
            highlights.append(
                f'<text x="{fmt(month_labels[strike.month])}" y="229" fill="#1d6959" font-weight="700" opacity="0">'
                f'{fade("0;0;1;1;0;0", (first, first + 0.25, hold_end, fade_end), total, duration)}{MONTH_NAMES[int(strike.month[5:7]) - 1]}</text>'
            )

        grab_frame, release_frame = round(strike.grab * FPS), round(strike.release * FPS)
        held = [frames[index]["hand"] for index in range(grab_frame, release_frame + 1)]
        held_times = [index / FPS for index in range(grab_frame, release_frame + 1)]
        arc, arc_times = projectile(held[-1], strike.impact, strike.rise, strike.flight, strike.release)
        tumble = 300 + 120 * noise(strike.seed + 4.2)
        packages.append(
            f'<g opacity="0">{fade("0;0;1;1;0;0", (strike.grab, strike.grab + 0.02, strike.landing - 0.01, strike.landing), total, duration)}'
            f'{sampled_motion([*held, *arc], [*held_times, *arc_times], total, duration)}'
            f'<g><animateTransform attributeName="transform" type="rotate" values="0;0;{fmt(tumble)};{fmt(tumble)}" keyTimes="{key_times(strike.release, strike.landing, total=total)}" {duration}/>'
            f'<g>{scale(".4;.4;1;1", (strike.grab, strike.grab + 0.12), total, duration)}'
            f'<g transform="scale(.5)">'
            f'<rect x="-6.5" y="-5" width="13" height="10" rx="1.6" fill="{CARDBOARD}" stroke="{CARDBOARD_EDGE}" stroke-width="1.2"/>'
            f'<path d="M0 -5V5M-6.5 0H6.5" stroke="{TWINE}" stroke-width="1.3"/>'
            f'<path d="M1.5 -5Q2.5 -8.5 5.5 -9" fill="none" stroke="#5b4a3a" stroke-width="1.2"/>'
            f'<circle cx="5.8" cy="-9.2" r="1.8" fill="#ffcf4d"><animate attributeName="r" values="1.2;2.4;1.5;2.8;1.3" dur=".22s" repeatCount="indefinite"/></circle></g>'
            f'</g></g></g>'
        )
        blasts.extend(explosion(strike, total, duration))
        rubble.extend(debris(strike, total, duration))

    rotation = per_frame(lambda f: fmt(f["upper"]))
    opacity = per_frame(lambda f: fmt(f["opacity"], 2))
    pack = f'<g transform="rotate({fmt(math.degrees(LEAN))})"><rect x="-16.5" y="-20.5" width="11.8" height="18" rx="3.6" fill="{PACK}" stroke="{KNOCKOUT}" stroke-width="2"/><path d="M-16 -15H-5.2" stroke="{KNOCKOUT}" stroke-width="1.2"/><rect x="-14.6" y="-10.5" width="7.4" height="5" rx="1.4" fill="none" stroke="{KNOCKOUT}" stroke-width="1"/><path d="M-13 -20.5Q-11 -23.5 -9 -20.5" fill="none" stroke="{PACK}" stroke-width="1.6"/></g>'

    def limb(ref: str, width: float) -> str:
        return f'<use href="#{ref}" stroke="{KNOCKOUT}" stroke-width="{fmt(width + 3)}"/><use href="#{ref}" stroke="{INK}" stroke-width="{fmt(width)}"/>'

    figure = f"""
    <g>
      <animateTransform attributeName="transform" type="translate" values="{per_frame(lambda f: f'{fmt(f["x"])} {GROUND_Y}')}" {duration}/>
      <animate attributeName="opacity" values="{opacity}" {duration}/>
      <ellipse cy="1.5" rx="11" ry="2" fill="#9fb4ad" opacity=".32"/>
    </g>
    <g transform="translate({fmt(frames[0]['x'])} {fmt(frames[0]['hip'])})">
      <animateTransform attributeName="transform" type="translate" values="{per_frame(lambda f: f'{fmt(f["x"])} {fmt(f["hip"])}')}" {duration}/>
      <animate attributeName="opacity" values="{opacity}" {duration}/>
      <g fill="none" stroke-linecap="round" stroke-linejoin="round">
        <animateTransform attributeName="transform" type="scale" values="{per_frame(lambda f: '1 1' if f['facing'] >= 0 else '-1 1')}" calcMode="discrete" {duration}/>
        <g>
        <animateTransform attributeName="transform" type="scale" values="{per_frame(lambda f: f'{fmt(abs(f["facing"]), 2)} 1')}" {duration}/>
        {limb("far-leg", LEG_WIDTH)}
        <g>
          <animateTransform attributeName="transform" type="rotate" values="{rotation}" {duration}/>
          {limb("far-arm", ARM_WIDTH)}
          {pack}
          <path d="M0 -1L{fmt(NECK[0])} {fmt(NECK[1])}" stroke="{KNOCKOUT}" stroke-width="{fmt(TORSO_WIDTH + 3)}"/>
          <path d="M0 -1L{fmt(NECK[0])} {fmt(NECK[1])}" stroke="{INK}" stroke-width="{fmt(TORSO_WIDTH)}"/>
          <circle cx="{fmt(HEAD[0])}" cy="{fmt(HEAD[1])}" r="{HEAD_RADIUS}" fill="{INK}" stroke="{KNOCKOUT}" stroke-width="2.2"><animate attributeName="cx" values="{per_frame(lambda f: fmt(f['head'][0]))}" {duration}/><animate attributeName="cy" values="{per_frame(lambda f: fmt(f['head'][1]))}" {duration}/></circle>
        </g>
        {limb("near-leg", LEG_WIDTH)}
        <g>
          <animateTransform attributeName="transform" type="rotate" values="{rotation}" {duration}/>
          {limb("near-arm", ARM_WIDTH)}
        </g>
        </g>
      </g>
    </g>"""

    limb_paths = "".join(
        f'<path id="{name}" d="{frames[0][key]}"><animate attributeName="d" values="{per_frame(lambda f, key=key: f[key])}" {duration}/></path>'
        for name, key in (("far-leg", "far_leg"), ("near-leg", "near_leg"), ("far-arm", "far_arm"), ("near-arm", "near_arm"))
    )

    legend = "".join(f'<rect x="{index * 14}" width="10" height="10" rx="2" fill="{color}"/>' for index, color in enumerate(COLORS))
    newline = "\n    "
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="360" viewBox="0 0 {width} 360" role="img" aria-labelledby="title description">
  <title id="title">Blast through the backlog</title>
  <desc id="description">A stick figure bowls a parcel into every month with GitHub contributions visible on the public profile, turns and sprints away, and braces on his knees as it explodes and fills the month's active days. Then he gets up and moves on.</desc>
  <defs>
    <linearGradient id="card" x2="1" y2="1"><stop stop-color="#fbfcfb"/><stop offset="1" stop-color="#eef3f1"/></linearGradient>
    <radialGradient id="flash"><stop stop-color="#fffbe6"/><stop offset=".35" stop-color="#ffd66b" stop-opacity=".95"/><stop offset=".7" stop-color="#ff8a3d" stop-opacity=".45"/><stop offset="1" stop-color="#ff8a3d" stop-opacity="0"/></radialGradient>
    {limb_paths}
  </defs>
  <rect x="1" y="1" width="{width - 2}" height="358" rx="16" fill="url(#card)" stroke="#dce5e2"/>
  <text x="32" y="38" fill="#22343d" font-family="Georgia,'Times New Roman',serif" font-size="22">Blast through the backlog</text>
  <text x="{width - 32}" y="38" text-anchor="end" fill="#22343d" font-family="Georgia,'Times New Roman',serif" font-size="22">{contributions}</text>
  <text x="{width - 32}" y="58" text-anchor="end" fill="#7d918c" font-family="Arial,sans-serif" font-size="10" letter-spacing="1.4">CONTRIBUTIONS IN THE PAST 12 MONTHS</text>
  <g>
    <animateTransform attributeName="transform" type="translate" values="{per_frame(lambda f: f'{fmt(f["shake"][0])} {fmt(f["shake"][1])}')}" {duration}/>
    <path d="M32 {GROUND_Y + 0.5}H{width - 32}" stroke="#cbd9d4"/>
    <g fill="#9aaba6" font-family="Arial,sans-serif" font-size="8.5">
      {"".join(labels)}{"".join(highlights)}
    </g>
    <g>
    {newline.join(grid)}
    </g>
    <g>
    {newline.join(fills)}
    </g>{figure}
    <g>
    {newline.join(packages)}
    </g>
    <g>
    {newline.join(blasts)}
    </g>
    <g>
    {newline.join(rubble)}
    </g>
  </g>
  <text x="{width - 184}" y="346" fill="#7d918c" font-family="Arial,sans-serif" font-size="9.5">Less</text>
  <g transform="translate({width - 157} 337.5)">{legend}</g>
  <text x="{width - 85}" y="346" fill="#7d918c" font-family="Arial,sans-serif" font-size="9.5">More</text>
</svg>
"""


def main() -> None:
    days = base.fetch_days()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render(days), encoding="utf-8", newline="\n")
    months = len({day.date[:7] for day in days if day.level})
    print(f"Updated {OUTPUT} with {months} contributed month(s).")


if __name__ == "__main__":
    main()
