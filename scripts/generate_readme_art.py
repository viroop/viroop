#!/usr/bin/env python3
"""Render the static README artwork: hero banner, process flow and toolbelt.

The pictogram character reuses the proportions from generate_blast.py so the
whole profile shares one visual language. Run once after editing; the output
does not depend on contribution data.
"""

from __future__ import annotations

import math
from pathlib import Path

import generate_blast as figure

ASSETS = Path(__file__).resolve().parent.parent / "assets"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
SERIF = "Georgia,'Times New Roman',serif"
SANS = "Arial,Helvetica,sans-serif"
INK, DEEP, MINT, LEAF, PAPER = "#1f2d35", "#16232a", "#79bea6", "#1d6959", "#fbfcfb"


def fmt(value: float) -> str:
    return figure.fmt(value)


def key_times(*fractions: float) -> str:
    return ";".join(f"{value:.4f}".rstrip("0").rstrip(".") if value not in (0, 1) else str(int(value)) for value in fractions)


def pictogram(x: float, ground: float, ink: str, knockout: str, near_arm=(16, 16), far_arm=(-8, 16)) -> str:
    """A standing pictogram figure in the same style as the animation."""
    near = figure.leg_points(math.radians(9), math.radians(7))
    far = figure.leg_points(math.radians(-7), math.radians(7))
    hip = max(near[3], far[3]) + figure.LEG_WIDTH / 2
    pack = (
        f'<g transform="rotate({fmt(math.degrees(figure.LEAN))})"><rect x="-16.5" y="-20.5" width="11.8" height="18" rx="3.6" fill="{ink}" stroke="{knockout}" stroke-width="2"/>'
        f'<path d="M-16 -15H-5.2" stroke="{knockout}" stroke-width="1.2"/><rect x="-14.6" y="-10.5" width="7.4" height="5" rx="1.4" fill="none" stroke="{knockout}" stroke-width="1"/></g>'
    )

    def limb(path: str, width: float) -> str:
        return f'<path d="{path}" stroke="{knockout}" stroke-width="{fmt(width + 3)}"/><path d="{path}" stroke="{ink}" stroke-width="{fmt(width)}"/>'

    neck_x, neck_y = figure.NECK
    head_x, head_y = figure.HEAD
    return (
        f'<g transform="translate({fmt(x)} {fmt(ground - hip)})" fill="none" stroke-linecap="round" stroke-linejoin="round">'
        f'{limb(figure.leg_path(far, hip), figure.LEG_WIDTH)}'
        f'{limb(figure.arm_path(*far_arm), figure.ARM_WIDTH)}{pack}'
        f'<path d="M0 -1L{fmt(neck_x)} {fmt(neck_y)}" stroke="{knockout}" stroke-width="{fmt(figure.TORSO_WIDTH + 3)}"/>'
        f'<path d="M0 -1L{fmt(neck_x)} {fmt(neck_y)}" stroke="{ink}" stroke-width="{fmt(figure.TORSO_WIDTH)}"/>'
        f'<circle cx="{fmt(head_x)}" cy="{fmt(head_y)}" r="{figure.HEAD_RADIUS}" fill="{ink}" stroke="{knockout}" stroke-width="2.2"/>'
        f'{limb(figure.leg_path(near, hip), figure.LEG_WIDTH)}'
        f'{limb(figure.arm_path(*near_arm), figure.ARM_WIDTH)}'
        "</g>"
    )


def parcel(scale: float = 1.0) -> str:
    return (
        f'<g transform="scale({fmt(scale)})"><rect x="-6.5" y="-5" width="13" height="10" rx="1.6" fill="#d9b47c" stroke="#a47c47" stroke-width="1.2"/>'
        '<path d="M0 -5V5M-6.5 0H6.5" stroke="#8d6a3f" stroke-width="1.3"/></g>'
    )


def hero() -> str:
    width, height, cycle = 1000, 290, 22.0
    lines = [
        ("$", "run invoice-agent --rag", MINT),
        ("✓", "95%+ accuracy on multilingual invoices", "#cfe0da"),
        ("$", "run gemini-vision --classify", MINT),
        ("✓", "product photos labelled front and back", "#cfe0da"),
        ("$", "run invoice-price-validation", MINT),
        ("✓", "prices validated in under 5 s", "#cfe0da"),
        ("$", "run aws-cost-review", MINT),
        ("✓", "savings report ready in under 30 s", "#cfe0da"),
    ]
    reset_start, reset_end = cycle - 1.6, cycle - 1.0
    console_x, console_y, console_width, line_gap, char = 560, 46, 410, 21, 7.4
    figure_x = 523
    text_x = console_x + 18
    row = lambda index: console_y + 46 + index * line_gap
    clips, texts, cursor, clock = [], [], [(0.0, text_x, row(0))], 1.0
    for index, (prompt, text, color) in enumerate(lines):
        typed = (len(text) + 2) * char
        begin = clock
        # Commands are typed at a human pace; results print almost at once.
        end = begin + (len(text) * 0.075 if prompt == "$" else 0.35)
        clock = end + (0.6 if prompt == "$" else 1.1)
        times = key_times(0, begin / cycle, end / cycle, reset_start / cycle, reset_end / cycle, 1)
        clips.append(
            f'<clipPath id="line{index}"><rect x="{text_x - 2}" y="{row(index) - 13}" height="18" width="0">'
            f'<animate attributeName="width" values="0;0;{fmt(typed)};{fmt(typed)};{fmt(typed)};0" keyTimes="{times}" dur="{fmt(cycle)}s" repeatCount="indefinite"/></rect></clipPath>'
        )
        texts.append(
            f'<g clip-path="url(#line{index})"><text x="{text_x}" y="{row(index)}" font-family="{MONO}" font-size="12" fill="{color}">'
            f'<tspan fill="{MINT if prompt == "$" else "#5fd3a6"}">{prompt}</tspan> {text}</text></g>'
        )
        cursor += [(begin, text_x, row(index)), (end, text_x + typed, row(index)), (end + 0.02, text_x, row(index + 1))]
    if clock > reset_start:
        raise ValueError("Console lines must finish typing before the console resets")
    cursor += [(reset_start, text_x, row(len(lines))), (reset_end, text_x, row(0)), (cycle, text_x, row(0))]
    cursor_times = key_times(*[time / cycle for time, _, _ in cursor])
    cursor_x = ";".join(fmt(x) for _, x, _ in cursor)
    cursor_y = ";".join(fmt(y - 11) for _, _, y in cursor)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title description">
  <title id="title">Viroop Ramagiri: automation engineer</title>
  <desc id="description">Viroop helps enterprises scale with AI agents and automation on AWS, Azure and Google Cloud. A console types out results from his AI agents and automations while a pictogram figure points at it.</desc>
  <defs>
    <linearGradient id="hero" x2="1" y2="1"><stop stop-color="{INK}"/><stop offset="1" stop-color="{DEEP}"/></linearGradient>
    <pattern id="grid" width="14" height="14" patternUnits="userSpaceOnUse"><rect x="2" y="2" width="10" height="10" rx="2" fill="#ffffff" opacity=".025"/></pattern>
    {"".join(clips)}
  </defs>
  <rect width="{width}" height="{height}" rx="18" fill="url(#hero)"/>
  <rect width="{width}" height="{height}" rx="18" fill="url(#grid)"/>
  <text x="48" y="74" font-family="{MONO}" font-size="13" fill="{MINT}" letter-spacing="2">HELLO, I'M</text>
  <text x="46" y="122" font-family="{SERIF}" font-size="44" fill="#ffffff">Viroop Ramagiri</text>
  <text x="48" y="160" font-family="{SANS}" font-size="16.5" fill="#cfe0da">I help enterprises scale with AI agents and</text>
  <text x="48" y="183" font-family="{SANS}" font-size="16.5" fill="#cfe0da">automation on AWS, Azure and Google Cloud.</text>
  <text x="48" y="228" font-family="{SANS}" font-size="12.5" fill="#8fa7a0" letter-spacing=".6">AI AGENTS · RAG · LLMOPS · AUTOMATION · MULTI-CLOUD</text>
  <text x="48" y="249" font-family="{SANS}" font-size="12.5" fill="#8fa7a0" letter-spacing=".6">OTTO GROUP ONE.O · BARCELONA</text>
  <path d="M430 {height - 26}H{console_x - 8}" stroke="#2e434d" stroke-width="2" stroke-linecap="round"/>
  <g transform="translate({figure_x} {height - 27}) scale(1.6) translate(-{figure_x} {-(height - 27)})">{pictogram(figure_x, height - 27, "#e8f0ed", DEEP, near_arm=(100, 45), far_arm=(-10, 18))}</g>
  <g>
    <rect x="{console_x}" y="{console_y}" width="{console_width}" height="{len(lines) * line_gap + 62}" rx="12" fill="#101a1f" stroke="#2e434d"/>
    <circle cx="{console_x + 18}" cy="{console_y + 17}" r="4.5" fill="#ff6b5b"/><circle cx="{console_x + 33}" cy="{console_y + 17}" r="4.5" fill="#ffc94d"/><circle cx="{console_x + 48}" cy="{console_y + 17}" r="4.5" fill="#5fd3a6"/>
    <text x="{console_x + console_width - 18}" y="{console_y + 21}" text-anchor="end" font-family="{MONO}" font-size="11" fill="#5d7480">bots.log</text>
    {"".join(texts)}
    <rect x="{text_x}" y="{row(0) - 11}" width="7" height="14" fill="{MINT}">
      <animate attributeName="x" values="{cursor_x}" keyTimes="{cursor_times}" dur="{fmt(cycle)}s" repeatCount="indefinite"/>
      <animate attributeName="y" values="{cursor_y}" keyTimes="{cursor_times}" calcMode="discrete" dur="{fmt(cycle)}s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur=".9s" repeatCount="indefinite"/>
    </rect>
  </g>
</svg>
"""


def process() -> str:
    width, height, cycle = 1000, 230, 11.0
    steps = [
        ("Discover", "customer challenges"),
        ("Design", "processes · data · risks"),
        ("Build", "agents · bots · cloud"),
        ("Validate", "evals · guardrails · tests"),
        ("Deploy &amp; learn", "release · monitor · improve"),
    ]
    centers = [110 + index * 195 for index in range(len(steps))]
    track_y = 70
    dwell, travel = 1.0, 0.9
    times, positions, clock = [0.0], [centers[0] - 70], 0.0
    arrivals = []
    for center in centers:
        clock += travel
        times.append(clock)
        positions.append(center)
        arrivals.append(clock)
        clock += dwell
        times.append(clock)
        positions.append(center)
    clock += travel
    times.append(clock)
    positions.append(centers[-1] + 70)
    scale = cycle / (clock + 0.6)
    times = [value * scale for value in times] + [cycle]
    positions.append(positions[-1])
    fractions = key_times(*[value / cycle for value in times])
    opacity = ";".join(["0", *["1"] * (len(times) - 3), "0", "0"])

    nodes = []
    for index, ((title, detail), center) in enumerate(zip(steps, centers)):
        arrive = arrivals[index] * scale / cycle
        glow_times = key_times(0, arrive, min(arrive + 0.02, 0.99), min(arrive + dwell * scale / cycle, 0.995), 1)
        nodes.append(
            f'<circle cx="{center}" cy="{track_y}" r="7" fill="{PAPER}" stroke="#bcd3cb" stroke-width="2"/>'
            f'<circle cx="{center}" cy="{track_y}" r="7" fill="{LEAF}" opacity="0"><animate attributeName="opacity" values="0;0;1;.35;.35" keyTimes="{glow_times}" dur="{fmt(cycle)}s" repeatCount="indefinite"/></circle>'
            f'<rect x="{center - 84}" y="{track_y + 26}" width="168" height="94" rx="12" fill="#ffffff" stroke="#dce5e2"/>'
            f'<text x="{center - 68}" y="{track_y + 52}" font-family="{MONO}" font-size="11" fill="{MINT}">0{index + 1}</text>'
            f'<text x="{center - 68}" y="{track_y + 76}" font-family="{SERIF}" font-size="20" fill="#22343d">{title}</text>'
            f'<text x="{center - 68}" y="{track_y + 100}" font-family="{SANS}" font-size="11" fill="#7d918c">{detail}</text>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title description">
  <title id="title">From customer challenge to lasting impact</title>
  <desc id="description">A parcel travels through discovery, design, building, validation, and deployment with ongoing improvement.</desc>
  <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="16" fill="{PAPER}" stroke="#dce5e2"/>
  <text x="32" y="36" font-family="{MONO}" font-size="11" fill="#7d918c" letter-spacing="1.6">FROM CUSTOMER CHALLENGE TO LASTING IMPACT</text>
  <path d="M40 {track_y}H{width - 40}" stroke="#dce5e2" stroke-width="3" stroke-linecap="round" stroke-dasharray="1 9"/>
  {"".join(nodes)}
  <g opacity="0">
    <animate attributeName="opacity" values="{opacity}" keyTimes="{fractions}" dur="{fmt(cycle)}s" repeatCount="indefinite"/>
    <animateTransform attributeName="transform" type="translate" values="{';'.join(f'{fmt(x)} {track_y - 13}' for x in positions)}" keyTimes="{fractions}" dur="{fmt(cycle)}s" repeatCount="indefinite"/>
    {parcel(1.4)}
  </g>
</svg>
"""


def toolbelt() -> str:
    width = 1000
    groups = [
        ("INTELLIGENCE", ["GenAI", "RAG", "MCP", "Agentic systems", "Vector DBs", "Prompt engineering"]),
        ("AI OPERATIONS", ["Fine-tuning", "AI evals", "Guardrails", "Model routing", "Observability"]),
        ("AUTOMATION", ["UiPath", "Blue Prism", "Power Automate", "n8n", "SAP", "OCR", "Document Understanding"]),
        ("CLOUD", ["AWS", "Azure", "Google Cloud", "Lambda", "S3", "ECR", "EC2", "SQS", "SNS", "VPC"]),
        ("DELIVERY", ["Python", "Jenkins", "Terraform", "AWS CDK", "GitHub Actions", "Azure DevOps", "Docker"]),
    ]
    column, chips, bottom = (width - 64) / len(groups), [], 0
    for index, (title, tools) in enumerate(groups):
        left = 32 + index * column
        chips.append(f'<text x="{fmt(left + 8)}" y="44" font-family="{MONO}" font-size="11" fill="{LEAF}" letter-spacing="1.6">{title}</text>')
        x, y = left + 8, 60
        for tool in tools:
            chip = 18 + len(tool) * 6.6
            if chip > column - 20:
                raise ValueError(f"Tool name is too wide: {tool}")
            if x + chip > left + column - 12:
                x, y = left + 8, y + 34
            chips.append(
                f'<rect x="{fmt(x)}" y="{y}" width="{fmt(chip)}" height="26" rx="13" fill="#ffffff" stroke="#cfdcd7"/>'
                f'<text x="{fmt(x + chip / 2)}" y="{y + 17.5}" text-anchor="middle" font-family="{SANS}" font-size="12" fill="#22343d">{tool}</text>'
            )
            x += chip + 8
        bottom = max(bottom, y + 26)
    height = bottom + 28
    dividers = "".join(f'<path d="M{fmt(32 + index * column)} 30V{height - 22}" stroke="#e3ebe8"/>' for index in range(1, len(groups)))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title">
  <title id="title">Toolbelt: automation, cloud, intelligence and delivery tools</title>
  <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="16" fill="{PAPER}" stroke="#dce5e2"/>
  {dividers}
  {"".join(chips)}
</svg>
"""


def main() -> None:
    from xml.dom import minidom

    ASSETS.mkdir(exist_ok=True)
    for name, render in (("hero.svg", hero), ("process.svg", process), ("toolbelt.svg", toolbelt)):
        svg = render()
        minidom.parseString(svg)
        (ASSETS / name).write_text(svg, encoding="utf-8", newline="\n")
        print(f"Wrote assets/{name}")


if __name__ == "__main__":
    main()
