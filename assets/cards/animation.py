"""Draws the workspace animation beside the tech icons in the profile README.

Run:  python assets/cards/animation.py     (needs playwright, Google Chrome and ffmpeg)
Everything is a function of t, which goes from 0 to 1 and repeats, so the loop has no jump.
"""
import base64
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

from common import HERE, store

W, H = 410, 346
FRAMES, FPS = 96, 16
C, S = math.cos(math.pi / 6), 0.5
OX, OY = 200, 226  # where the middle of the floor sits

THEMES = {
    "dark": dict(page="#0d1117", bg="#0f1a20", line="#2b3a42", floor="#16303a", floorL="#0e2129", floorR="#0b1b22", grid="#234651",
                 case="#31505c", caseL="#1f3741", caseR="#182c35", screen="#0b1418", bar="#1b3039", dim="#3c5560", key="#45697a",
                 accent="#4fd1bd", tile="#eef4f5", tileR="#a9bcc2", shade="#0a161b", panel="#13272f", text="#dce8ea"),
    "light": dict(page="#ffffff", bg="#ffffff", line="#d1d9e0", floor="#e3f1ee", floorL="#bfdcd6", floorR="#a9cec6", grid="#cbe3de",
                  case="#dbe5ea", caseL="#a9bac3", caseR="#8fa3ae", screen="#10222a", bar="#21404b", dim="#4a6672", key="#ffffff",
                  accent="#0d8c7f", tile="#ffffff", tileR="#b9c9ce", shade="#c6dfd9", panel="#173039", text="#dce8ea"),
}
AMBER, BLUE, VIOLET, GREEN, CORAL = "#f6b94b", "#5aa9f8", "#b18cf5", "#4fd18b", "#f4826a"

# code on the screen: indent, then (width, colour) pieces
CODE = [
    (0, [(20, VIOLET), (34, BLUE), (12, None)]), (8, [(26, None), (18, AMBER)]), (8, [(16, VIOLET), (40, None), (14, GREEN)]),
    (16, [(30, BLUE), (22, None)]), (16, [(18, VIOLET), (28, AMBER)]), (8, [(36, None), (16, CORAL)]), (0, [(14, VIOLET), (30, GREEN)]),
]
# floating logo tiles: x, y on the picture, phase, logos it shows in turn
TILES = [
    (34, 92, 0.0, ["python", "fastapi"]), (82, 42, 0.3, ["react", "flutter"]), (296, 42, 0.55, ["typescript", "nodejs"]),
    (358, 84, 0.15, ["docker", "postgresql"]), (366, 158, 0.75, ["tensorflow", "solidity"]),
]


def iso(x, y, z=0):
    return OX + (x - y) * C, OY + (x + y) * S - z


def pts(*points):
    return " ".join(f"{a:.2f},{b:.2f}" for a, b in (iso(*p) for p in points))


def box(x, y, z, w, d, h, top, left, right):
    X, Y, Z = x + w, y + d, z + h
    return (f'<polygon points="{pts((x, y, Z), (X, y, Z), (X, Y, Z), (x, Y, Z))}" fill="{top}"/>'
            f'<polygon points="{pts((x, Y, Z), (X, Y, Z), (X, Y, z), (x, Y, z))}" fill="{left}"/>'
            f'<polygon points="{pts((X, Y, Z), (X, y, Z), (X, y, z), (X, Y, z))}" fill="{right}"/>')


def front(x, y, z, inner):
    """Draw flat artwork on an upright surface that faces the left corner. (0,0) is its top left."""
    a, b = iso(x, y, z)
    return f'<g transform="matrix({C:.4f},{S},0,1,{a:.2f},{b:.2f})">{inner}</g>'


def flat(x, y, z, inner):
    a, b = iso(x, y, z)
    return f'<g transform="matrix({C:.4f},{S},{-C:.4f},{S},{a:.2f},{b:.2f})">{inner}</g>'


def rect(x, y, w, h, fill, r=0.0, extra=""):
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{max(w, 0):.2f}" height="{h:.2f}" rx="{r}" fill="{fill}" {extra}/>'


def wave(t, phase=0.0, times=1):
    return math.sin(2 * math.pi * (t * times + phase))


def ease(v):
    v = min(1, max(0, v))
    return v * v * (3 - 2 * v)


def logo(name):
    return "data:image/svg+xml;base64," + base64.b64encode((HERE / "tech" / f"{name}.svg").read_bytes()).decode()


def monitor(t, c):
    w, h = 158, 106
    out = box(-14, -62, 0, 46, 34, 4, c["case"], c["caseL"], c["caseR"]) + box(1, -52, 4, 16, 8, 30, c["case"], c["caseL"], c["caseR"])
    out += box(-70, -56, 30, w, 8, h, c["case"], c["caseL"], c["caseR"])
    art = rect(4, 4, w - 8, h - 8, c["screen"], 3) + rect(4, 4, w - 8, 11, c["bar"], 3)
    art += "".join(f'<circle cx="{11 + i * 7}" cy="9.5" r="2" fill="{k}"/>' for i, k in enumerate((CORAL, AMBER, GREEN)))
    fade = 1 - ease((t - 0.93) / 0.06)
    total = sum(sum(p[0] for p in parts) for _, parts in CODE)
    typed = total * min(1, max(0, (t - 0.03) / 0.62))
    cursor = None
    for i, (indent, parts) in enumerate(CODE):
        y = 21 + i * 9.4
        art += rect(10, y + 1, 5, 2.6, c["dim"], 1.3)
        x = 22 + indent
        for width, colour in parts:
            shown = min(width, max(0, typed))
            if shown > 0:
                art += rect(x, y, max(shown - 3, 1), 4.6, colour or c["text"], 2.3, f'opacity="{fade:.2f}"')
                cursor = (x + shown, y)
            typed -= width
            x += width
    if cursor and (t < 0.66 or int(t * 24) % 2):
        art += rect(cursor[0], cursor[1] - 2, 1.8, 8.6, c["accent"])
    done = ease((t - 0.68) / 0.05) * fade
    art += f'<g opacity="{done:.2f}" transform="translate(0,{(1 - done) * 5:.2f})">' + rect(22, 87, 50, 12, GREEN, 3)
    art += '<path d="M28 93l3 3 5-6" stroke="#0b1418" stroke-width="2" fill="none"/>' + rect(40, 91, 26, 4, "#0b1418", 2) + "</g>"
    return out + front(-70, -48, 30 + h, art)


def chart(t, c):
    """Small window that floats in front of the monitor."""
    lift = wave(t, 0.2) * 3
    w, h = 62, 50
    art = rect(0, 0, w, h, c["panel"], 4, f'stroke="{c["accent"]}" stroke-width="1"') + rect(6, 6, 22, 4, c["text"], 2)
    for i in range(6):
        tall = 14 + 9 * wave(t, i * 0.17) + i * 1.4
        art += rect(7 + i * 8.6, h - 6 - tall, 5.6, tall, (c["accent"], BLUE)[i % 2], 1.5)
    return front(70, -14, 140 + lift, art)


def keyboard(t, c):
    out = box(-74, 10, 0, 104, 40, 5, c["case"], c["caseL"], c["caseR"])
    art, step = "", int(t * FRAMES / 3)
    for row in range(4):
        for col in range(11):
            lit = t < 0.66 and (row * 11 + col) == (step * 17 + 5) % 44
            wide = row == 3 and 3 <= col <= 7
            if row == 3 and 4 <= col <= 7:
                continue
            art += rect(4 + col * 8.8, 4 + row * 8.4, 43 if wide else 7.2, 6.6, c["accent"] if lit else c["key"], 1.4)
    out += flat(-74, 10, 5, art)
    return out + box(44, 22, 0, 13, 20, 5, c["key"], c["caseL"], c["caseR"])


def server(t, c):
    out = ""
    for level in range(3):
        z = level * 22
        out += box(104, -78, z, 34, 40, 19, c["case"], c["caseL"], c["caseR"])
        art = ""
        for i in range(3):
            on = wave(t, level * 0.21 + i * 0.33, 3 + i) > -0.1
            art += f'<circle cx="{6 + i * 6}" cy="9.5" r="1.9" fill="{(GREEN, c["accent"], AMBER)[i] if on else c["dim"]}"/>'
        out += front(104, -38, z + 19, art + rect(24, 7.5, 6, 4, c["dim"], 1))
    return out


def phone(t, c):
    lift = 9 + wave(t, 0.6) * 3
    w, h = 36, 64
    x, y = 84, 50
    out = box(x, y - 5, lift, w, 5, h, c["case"], c["caseL"], c["caseR"])
    art = rect(2.5, 3, w - 5, h - 6, c["screen"], 3) + rect(13, 5, 10, 2, c["dim"], 1)
    ring = (t * 3) % 1
    art += f'<circle cx="18" cy="25" r="{5 + ring * 9:.2f}" fill="none" stroke="{c["accent"]}" stroke-width="1.3" opacity="{1 - ring:.2f}"/>'
    art += f'<path d="M18 33c-5-6-7-8-7-11.500a7 7 0 0 1 14 0c0 3.500-2 5.500-7 11.500z" fill="{c["accent"]}"/><circle cx="18" cy="21.500" r="2.600" fill="{c["screen"]}"/>'
    art += rect(7, 42, 22, 3.4, c["text"], 1.7) + rect(7, 48, 14, 3.4, c["dim"], 1.7)
    return out + front(x, y, lift + h, art)


def floor(t, c):
    out = f'<polygon points="{pts((-116, -96, -24), (146, -96, -24), (146, 76, -24), (-116, 76, -24))}" fill="{c["shade"]}" opacity=".8"/>'
    out += box(-112, -92, -10, 254, 164, 10, c["floor"], c["floorL"], c["floorR"])
    grid = "".join(f'<path d="M{x} 0V164" stroke="{c["grid"]}"/>' for x in range(18, 254, 18))
    grid += "".join(f'<path d="M0 {y}H254" stroke="{c["grid"]}"/>' for y in range(16, 164, 18))
    out += flat(-112, -92, 0, grid)
    # cables, with packets of data running along them
    for path, colour, phase in (([(30, -40), (70, -40), (70, -30), (106, -30)], c["accent"], 0), ([(102, 46), (102, 0), (121, 0), (121, -38)], AMBER, 0.4),
                                ([(-22, 10), (-22, -20), (8, -20), (8, -30)], BLUE, 0.7)):
        out += f'<polyline points="{pts(*path)}" fill="none" stroke="{colour}" stroke-width="2" opacity=".4"/>'
        lengths = [math.dist(a, b) for a, b in zip(path, path[1:])]
        for k in range(2):
            go = ((t * 3 + phase + k / 2) % 1) * sum(lengths)
            for a, b, length in zip(path, path[1:], lengths):
                if go <= length:
                    px, py = iso(a[0] + (b[0] - a[0]) * go / length, a[1] + (b[1] - a[1]) * go / length)
                    out += f'<ellipse cx="{px:.2f}" cy="{py:.2f}" rx="3.600" ry="2.400" fill="{colour}"/>'
                    break
                go -= length
    return out


def tile(t, c, x, y, phase, logos):
    """A logo tile that bobs, and turns over halfway through to show its second logo."""
    y += wave(t, phase) * 5
    turn = (t + phase) % 1
    squeeze, which = 1.0, 0 if turn < 0.5 else 1
    for edge in (0, 0.5, 1):
        gap = abs(turn - edge)
        if gap < 0.05:
            squeeze = max(0.04, math.sin(gap / 0.05 * math.pi / 2))
    size, skew = 36, S
    card = (f'<g transform="translate({x},{y:.2f}) scale({squeeze:.3f},1)">'
            f'<g transform="matrix({C:.4f},{skew},0,1,0,0)">'
            + rect(-size / 2 + 5, -size / 2 - 3, size, size, c["tileR"], 8) + rect(-size / 2, -size / 2, size, size, c["tile"], 8, f'stroke="{c["line"]}" stroke-width=".7"')
            + f'<image href="{logo(logos[which])}" x="-12" y="-12" width="24" height="24"/></g></g>')
    return card


def frame(t, theme):
    c = THEMES[theme]
    dots = ""
    for i in range(12):
        up = (t + i * 0.381) % 1
        dots += f'<circle cx="{28 + (i * 97) % 356}" cy="{300 - up * 250:.2f}" r="{1 + i % 2 * .7}" fill="{c["accent"]}" opacity="{math.sin(up * math.pi) * .55:.2f}"/>'
    return (f'<svg id="c" xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" style="display:block">'
            f'<defs><clipPath id="k"><rect x="4.500" y="4.500" width="{W - 9}" height="{H - 9}" rx="10"/></clipPath></defs>'
            f'<g clip-path="url(#k)"><rect width="{W}" height="{H}" fill="{c["bg"]}"/>{dots}<g transform="translate(16,24) scale(.91)">{floor(t, c)}{server(t, c)}{monitor(t, c)}{chart(t, c)}{keyboard(t, c)}{phone(t, c)}</g>'
            f'{"".join(tile(t, c, *spec) for spec in TILES)}</g>'
            f'<rect x="4.500" y="4.500" width="{W - 9}" height="{H - 9}" rx="10" fill="none" stroke="{c["line"]}"/></svg>')


def main():
    preview = sys.argv[1:] and Path(sys.argv[1])  # a folder: only draw a few still frames there
    with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
        browser = p.chromium.launch(channel="chrome")
        tab = browser.new_page(device_scale_factor=2, viewport={"width": W, "height": H})
        for theme, c in THEMES.items():
            for n in ([20, 50, 74] if preview else range(FRAMES)):
                tab.set_content(f'<style>body{{margin:0;background:{c["page"]}}}</style>' + frame(n / FRAMES, theme))
                tab.evaluate("Promise.all([...document.querySelectorAll('image')].map(i => i.decode ? i.decode().catch(() => 0) : 0))")
                tab.screenshot(path=(preview / f"{theme}-{n}.png") if preview else f"{tmp}/{theme}-{n:03}.png")
            if not preview:
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{tmp}/{theme}-%03d.png", "-filter_complex",
                                "split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle",
                                "-loop", "0", f"{tmp}/{theme}.gif"], check=True)
                store(f"workspace-{theme}", Path(f"{tmp}/{theme}.gif").read_bytes(), "gif")
        browser.close()


if __name__ == "__main__":
    main()
