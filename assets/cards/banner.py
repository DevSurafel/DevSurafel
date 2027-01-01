"""Draws the animated banner at the top of the profile README.

Run:  pip install fonttools uharfbuzz && python assets/cards/banner.py
It is an animated SVG: sharp at any size and a few kilobytes, unlike a GIF. Letters are drawn as
shapes, so they look the same on every computer. Needs the Inter and DejaVu Sans Mono fonts.
Three things get checked in turn, and the whole story repeats every LOOP seconds.
"""
import uharfbuzz as hb

from common import store

W, H, LOOP, SLOT = 1200, 420, 12, 4
TEAL, RED, BLUE, AMBER, INK, MUTED, LINE = "#4fd1bd", "#ff7a6b", "#7fa8ff", "#ffd166", "#f3f8fa", "#a4b5bf", "#2b4450"
SX, SY = 930, 205  # middle of the shield
INTER, MONO = "/usr/share/fonts/opentype/inter/", "/usr/share/fonts/truetype/dejavu/"
FONTS = {"bold": INTER + "InterDisplay-Bold.otf", "semi": INTER + "Inter-SemiBold.otf", "text": INTER + "Inter-Medium.otf", "mono": MONO + "DejaVuSansMono.ttf"}
# what arrives, card position, what the terminal types, the answer, is it genuine
CASES = [
    ("Voice call", "“Send money now”", 772, 88, 'verify("voice call")', "deepfake", False),
    ("Bug report", "heap overflow", 1074, 96, 'verify("bug report")', "confirmed", True),
    ("Message", "“You won a prize!”", 968, 358, 'verify("message")', "scam", False),
]
_fonts = {}


def text(s, x, y, size, fill, font="text", anchor="start"):
    if font not in _fonts:
        face = hb.Face(hb.Blob.from_file_path(FONTS[font]))
        _fonts[font] = (hb.Font(face), face.upem)
    f, upem = _fonts[font]
    buf = hb.Buffer()
    buf.add_str(s)
    buf.guess_segment_properties()
    hb.shape(f, buf)
    k, pen, parts = size / upem, 0, []

    def put(op, *v):
        parts.append(op + " ".join(f"{(pen + a if i % 2 == 0 else -a) * k:.1f}" for i, a in enumerate(v)))

    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        funcs = hb.DrawFuncs()
        funcs.set_move_to_func(lambda a, b, d: put("M", a, b))
        funcs.set_line_to_func(lambda a, b, d: put("L", a, b))
        funcs.set_quadratic_to_func(lambda a, b, c, e, d: put("Q", a, b, c, e))
        funcs.set_cubic_to_func(lambda a, b, c, e, g, h, d: put("C", a, b, c, e, g, h))
        funcs.set_close_path_func(lambda d: parts.append("Z"))
        f.draw_glyph(info.codepoint, funcs)
        pen += pos.x_advance
    x -= pen * k * {"start": 0, "middle": .5, "end": 1}[anchor]
    return f'<path transform="translate({x:.1f} {y})" fill="{fill}" d="{"".join(parts)}"/>'


def anim(attr, frames, dur=LOOP, steps=False, kind=None):
    """frames: (second, value). Values hold before the first and after the last one."""
    frames = [(0, frames[0][1])] * (frames[0][0] > 0) + frames + [(dur, frames[-1][1])] * (frames[-1][0] < dur)
    times = ";".join(f"{t / dur:.4f}".rstrip("0").rstrip(".") or "0" for t, _ in frames)
    values = ";".join(str(v) for _, v in frames)
    tag = f'animateTransform type="{kind}"' if kind else "animate"
    return f'<{tag} attributeName="{attr}" dur="{dur}s" repeatCount="indefinite" keyTimes="{times}" values="{values}"{" calcMode=" + chr(34) + "discrete" + chr(34) if steps else ""}/>'


def window(a, b, on=1, off=0, fade=.25):
    return [(a, off), (a + fade, on), (b - fade, on), (b, off)]


def icon(case, colour):
    line = f'fill="none" stroke="{colour}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"'
    if case == 0:  # a voice, with moving bars
        bars = ""
        for i, h in enumerate((8, 16, 24, 14, 20, 9)):
            x = -15 + i * 6
            bars += f'<line x1="{x}" x2="{x}" y1="{-h / 2}" y2="{h / 2}">' + "".join(
                anim(a, [(0, s * h / 2), (.3, s * h / 5), (.6, s * h / 2), (.9, s * h / 3), (1.2, s * h / 2)], 1.2) for a, s in (("y1", -1), ("y2", 1))) + "</line>"
        return f"<g {line}>{bars}</g>"
    if case == 1:  # a bug
        return f'<g {line}><ellipse cx="0" cy="3" rx="7" ry="9.500"/><path d="M-4-6a4.500 4.500 0 0 1 8 0M0-6V12M-7 0l-6-4M7 0l6-4M-7 5h-7M7 5h7M-6 10l-5 4M6 10l5 4"/></g>'
    return f'<g {line}><path d="M-14-10H14V8H-2L-9 14V8H-14Z"/><path d="M-7-3H7M-7 2H2"/></g>'


def card(n, case):
    title, sub, x, y, _, _, real = case
    t, good = n * SLOT, TEAL if real else RED
    w, h = 206, 74
    dy = f'<animateTransform attributeName="transform" type="translate" dur="{5 + n}s" repeatCount="indefinite" values="0 0;0 {-5 - n};0 0" calcMode="spline" keyTimes="0;.5;1" keySplines=".4 0 .6 1;.4 0 .6 1"/>'
    mark = "M-5 0l4 4 7-8" if real else "M-5-5L5 5M5-5L-5 5"
    return (f'<g>{dy}<g transform="translate({x - w / 2} {y - h / 2})" opacity=".7">' + anim("opacity", window(t, t + SLOT, 1, .7))
            + f'<rect width="{w}" height="{h}" rx="14" fill="#12232c" stroke="{LINE}" stroke-width="2">' + anim("stroke", [(t, LINE), (t + .25, AMBER), (t + 2.3, AMBER), (t + 2.5, good), (t + 3.75, good), (t + SLOT - .001, LINE)]) + "</rect>"
            + f'<rect x="12" y="13" width="48" height="48" rx="11" fill="#1c3540"/><g transform="translate(36 37)">{icon(n, (BLUE, AMBER, "#c3a1ff")[n])}</g>'
            + text(title, 72, 33, 18, INK, "semi") + text(sub, 72, 55, 14, MUTED)
            + f'<g transform="translate({w - 4} 4)"><g opacity="0">' + anim("opacity", window(t + 2.4, t + SLOT, fade=.2)) + anim("transform", [(t + 2.4, .2), (t + 2.65, 1.25), (t + 2.8, 1)], kind="scale")
            + f'<circle r="15" fill="{good}" stroke="#0f1a20" stroke-width="3"/><path d="{mark}" fill="none" stroke="#0b1418" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></g></g></g></g>')


def cable(n, case):
    x, y, good = case[2], case[3], TEAL if case[6] else RED
    t = n * SLOT
    out = f'<path d="M{x} {y}L{SX} {SY}" stroke="{LINE}" stroke-width="2" stroke-dasharray="3 7"/>'
    for k in range(3):
        a = t + 1.0 + k * .16
        out += f'<circle r="{5 - k}" cx="{x}" cy="{y}" fill="{AMBER}" opacity="0">' + anim("cx", [(a, x), (a + .8, SX)]) + anim("cy", [(a, y), (a + .8, SY)]) + anim("opacity", [(a, 0), (a + .15, 1 - k * .25), (a + .7, 1 - k * .25), (a + .8, 0)]) + "</circle>"
    return out


def shield():
    shape = "M0-66L54-46V-4C54 32 32 56 0 70C-32 56-54 32-54-4V-46Z"
    glow, stroke, out = [(0, .25)], [(0, TEAL)], ""
    for n, case in enumerate(CASES):
        t, good = n * SLOT, TEAL if case[6] else RED
        glow += [(t + 2.3, .25), (t + 2.5, 1), (t + 3.7, .6), (t + 3.9, .25)]
        stroke += [(t + 2.3, TEAL), (t + 2.5, good), (t + 3.7, good), (t + 3.9, TEAL)]
        out += f'<circle r="60" fill="none" stroke="{good}" stroke-width="3" opacity="0">' + anim("r", [(t + 2.4, 60), (t + 3.5, 150)]) + anim("opacity", [(t + 2.39, 0), (t + 2.4, .8), (t + 3.5, 0)]) + "</circle>"
    rings = ""
    for r, dash, secs, way in ((96, "2 12", 24, 1), (124, "40 18 6 18", 36, -1)):
        rings += f'<circle r="{r}" fill="none" stroke="{TEAL}" stroke-opacity=".45" stroke-width="2" stroke-linecap="round" stroke-dasharray="{dash}"><animateTransform attributeName="transform" type="rotate" from="0" to="{360 * way}" dur="{secs}s" repeatCount="indefinite"/></circle>'
    for r, secs, start, c in ((96, 9, 40, BLUE), (124, 14, 200, AMBER)):
        rings += f'<g><animateTransform attributeName="transform" type="rotate" from="{start}" to="{start + 360}" dur="{secs}s" repeatCount="indefinite"/><circle cx="{r}" r="4.500" fill="{c}"/></g>'
    body = f'<circle r="115" fill="url(#halo)" opacity=".25">{anim("opacity", glow)}</circle>{rings}{out}<path d="{shape}" fill="url(#steel)" stroke="{TEAL}" stroke-width="4" stroke-linejoin="round">{anim("stroke", stroke)}</path><g clip-path="url(#inside)">'
    marks = ""
    for n, case in enumerate(CASES):
        t, good = n * SLOT, TEAL if case[6] else RED
        a = t + 1.7
        body += f'<g opacity="0">{anim("opacity", window(a, a + .75, fade=.08))}{anim("transform", [(a, "0 -80"), (a + .75, "0 80")], kind="translate")}<rect x="-60" y="-34" width="120" height="34" fill="url(#beam)"/><rect x="-60" width="120" height="3" fill="{TEAL}"/></g>'
        mark = "M-22 2l15 15 30-33" if case[6] else "M-19-19L19 19M19-19L-19 19"
        marks += f'<g opacity="0">{anim("opacity", window(t + 2.4, t + SLOT, fade=.15))}{anim("transform", [(t + 2.4, .4), (t + 2.65, 1.15), (t + 2.8, 1)], kind="scale")}<path d="{mark}" fill="none" stroke="{good}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/></g>'
    wait = [(0, 1)]
    for n in range(3):
        wait += [(n * SLOT + 2.25, 1), (n * SLOT + 2.4, 0), (n * SLOT + 3.9, 0), (n * SLOT + SLOT, 1)]
    lens = f'<g>{anim("opacity", wait)}<circle cx="-4" cy="-5" r="17" fill="none" stroke="{INK}" stroke-width="6"/><path d="M9 8L23 22" stroke="{INK}" stroke-width="7" stroke-linecap="round"/></g>'
    return f'<g transform="translate({SX} {SY})">{body}</g>{lens}{marks}</g>'


def terminal():
    x, y, w, h, size = 64, 292, 520, 56, 20
    step = size * 1233 / 2048
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#0a1318" stroke="{LINE}" stroke-width="2"/>' + text("›", x + 20, y + 35, 22, TEAL, "mono")
    x0, clips, cursor = x + 46, "", []
    for n, (*_, code, answer, real) in enumerate(CASES):
        t, good = n * SLOT, TEAL if real else RED
        typing = [(t + .2 + i * .045, round(i * step, 1)) for i in range(len(code) + 1)]
        clips += f'<clipPath id="t{n}"><rect x="{x0}" y="{y}" width="0" height="{h}">{anim("width", [(0, 0)] * (t > 0) + typing + [(t + 3.85, 0)], steps=True)}</rect></clipPath>'
        cursor += [(s, round(x0 + v + 3, 1)) for s, v in typing] + [(t + 3.85, x0 + 3)]
        name, arg = code.split("(")
        arg = arg[:-1]
        line = text(name, x0, y + 35, size, BLUE, "mono") + text("(", x0 + step * len(name), y + 35, size, MUTED, "mono") + text(arg, x0 + step * (len(name) + 1), y + 35, size, "#c3e88d", "mono") + text(")", x0 + step * (len(code) - 1), y + 35, size, MUTED, "mono")
        out += f'<g clip-path="url(#t{n})">{line}</g>'
        out += f'<g opacity="0">{anim("opacity", window(t + 2.4, t + 3.85, fade=.12))}' + text(f"→ {answer}", x0 + step * (len(code) + 1.5), y + 35, size, good, "mono") + "</g>"
    out += f'<rect x="{x0 + 3}" y="{y + 18}" width="3" height="22" fill="{TEAL}">{anim("x", cursor, steps=True)}{anim("opacity", [(0, 1), (.4, 0)], .8, steps=True)}</rect>'
    return f"<defs>{clips}</defs>{out}"


def main():
    dots = ""
    for i in range(22):
        x, y, secs = (i * 173 + 40) % W, 420 - (i * 67) % 400, 7 + i % 5
        dots += f'<circle cx="{x}" cy="{y}" r="{1.4 + i % 3 * .6}" fill="{TEAL}" opacity="0">{anim("cy", [(0, y), (secs, y - 70)], secs)}{anim("opacity", [(0, 0), (secs / 2, .5), (secs, 0)], secs)}</circle>'
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img"><title>Surafel Diriba, software engineer. I build tools that catch scams, deepfakes and fake bug reports.</title><defs>'
           f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0c151b"/><stop offset=".55" stop-color="#0f2028"/><stop offset="1" stop-color="#0c1a20"/></linearGradient>'
           f'<radialGradient id="glow" cx="{SX}" cy="{SY}" r="430" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#1f6f68" stop-opacity=".55"/><stop offset="1" stop-color="#1f6f68" stop-opacity="0"/></radialGradient>'
           f'<radialGradient id="halo"><stop offset=".3" stop-color="{TEAL}" stop-opacity=".5"/><stop offset="1" stop-color="{TEAL}" stop-opacity="0"/></radialGradient>'
           f'<linearGradient id="steel" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1d3b46"/><stop offset="1" stop-color="#0d1c23"/></linearGradient>'
           f'<linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{TEAL}" stop-opacity="0"/><stop offset="1" stop-color="{TEAL}" stop-opacity=".45"/></linearGradient>'
           f'<linearGradient id="bar"><stop offset="0" stop-color="{TEAL}"/><stop offset=".5" stop-color="{BLUE}"/><stop offset="1" stop-color="{TEAL}"/></linearGradient>'
           f'<pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="{TEAL}" stroke-opacity=".07"/></pattern>'
           f'<clipPath id="inside"><path d="M0-64L52-45V-4C52 31 31 54 0 68C-31 54-52 31-52-4V-45Z"/></clipPath><clipPath id="page"><rect width="{W}" height="{H}" rx="16"/></clipPath></defs>'
           f'<g clip-path="url(#page)"><rect width="{W}" height="{H}" fill="url(#bg)"/><rect width="{W}" height="{H}" fill="url(#grid)"/><rect width="{W}" height="{H}" fill="url(#glow)"/>{dots}'
           + "".join(cable(n, c) for n, c in enumerate(CASES)) + shield() + "".join(card(n, c) for n, c in enumerate(CASES))
           + text("Surafel Diriba", 60, 150, 82, INK, "bold") + text("Software Engineer · Security & anti-scam tools", 64, 200, 25, TEAL, "semi")
           + text("I build tools that catch scams, deepfakes and fake bug reports.", 64, 240, 19, MUTED) + terminal()
           + f'<rect y="{H - 4}" width="{W}" height="4" fill="url(#bar)" opacity=".8"/></g></svg>')
    store("banner", svg.encode(), "svg")


if __name__ == "__main__":
    main()
