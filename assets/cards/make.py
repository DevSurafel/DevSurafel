"""Draws the project cards in the profile README.

Edit CARDS (and BADGES for a new technology), then run:  pip install playwright && python assets/cards/make.py
Needs Google Chrome. Each picture's name ends in a code made from its content, and the README is
updated to match, so browsers never show an old saved card beside a new one.
Cards that sit side by side get the same height. Badge logos are from simple-icons (CC0), tech icons from devicon (MIT).
"""
import base64
import hashlib
import json
import re
from html import escape
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent

# name, icon (an emoji, or a file in icons/), title, tagline, description, technologies, link label
CARDS = [
    ("baitline", "🎣", "Baitline", "Let AI answer the scammers",
     "Self-hosted AI characters that keep scammers talking and write down the websites, wallets and numbers they give away. Never makes first contact. Early version, not yet tried on real scammers.",
     ["Python", "FastAPI", "React", "PostgreSQL", "Voice AI", "Telegram"], "Code"),
    ("reallyyou", "reallyyou.svg", "ReallyYou", "Confirm the request, not the voice",
     "An open protocol and app against deepfake scams. When a caller asks for money, it asks the real person, on their own phone, to confirm that exact request. Early version, not yet audited.",
     ["TypeScript", "React Native", "FastAPI", "End-to-end encryption", "ProVerif"], "Code"),
    ("slopshield", "🔎", "SlopShield", "Verify before you read",
     "Open-source triage for security bug reports. Checks each claim against the actual code, reproduces the crash in a sandbox and finds the commit that caused it. Early version.",
     ["Python", "FastAPI", "Docker sandbox", "GitHub App", "git bisect"], "Code"),
    ("qee", "📍", "QEE", "Location-based help marketplace",
     "Ask about any place in Ethiopia, such as “Is this shop open?”. Someone nearby checks and answers with a voice note and a GPS-verified photo, for a small reward.",
     ["React Native", "Next.js", "FastAPI", "PostGIS", "Escrow ledger", "3 languages"], "In development · private repo"),
    ("defilance", "🔗", "DeFiLance", "Decentralized freelance marketplace",
     "Freelance jobs with smart-contract escrow, bidding, milestones, real-time chat, dispute resolution with evidence, and on-chain reputation.",
     ["React", "TypeScript", "Solidity", "Hardhat", "Polygon", "Supabase", "IPFS"], "Code"),
    ("deepfake", "👁️", "Deepfake detection", "Research",
     "CNN-based deepfake detection using eye-blink patterns (eye-aspect-ratio features) with depthwise separable convolutions, evaluated on FaceForensics++.",
     ["Python", "TensorFlow", "OpenCV", "Computer vision"], "Code"),
    ("fakenews", "📰", "Fake news detection", "Built on mihail911/fake-news",
     "I ported it to current libraries, fixed the prediction API and added a Telegram bot client, batch and health endpoints, confidence scores and a 29-test CI suite.",
     ["Python", "scikit-learn", "RoBERTa", "FastAPI"], "Code"),
    ("codetogether", "👥", "CodeTogether", "Collaborative editor, built on CodeBoard",
     "I rebuilt the real-time server (room state, host role, server-enforced lock), moved code execution server-side and fixed sync, join and Docker issues.",
     ["Real-time web", "WebSockets", "Code execution"], "Code"),
    ("birr", "🪙", "BIRR", "Tap-to-earn game, built on a TapSwap clone",
     "I added server-validated taps and task claims, Firestore security rules, a real leaderboard and stats, and fixed a dozen game bugs.",
     ["Telegram Mini Apps", "React", "Real-time backend"], "Code"),
    ("cpu", "⚙️", "CPU scheduling simulator", "Built on a Birzeit University course project",
     "I fixed its context-switch and exponential-averaging logic and added a comparison engine, CSV CLI, Maven builds and 33 tests.",
     ["Java", "JavaFX", "Operating systems"], "Code"),
    ("bots", "🤖", "Automation & bots", "Built to run unattended in production",
     "Telegram bots and listeners, content and post automation, and scraping APIs.",
     ["Python", "Node.js", "Telegram Bot API", "MongoDB"], "Portfolio"),
]

# The "Tech I work with" panel: group, icons in tech/
TECH = [
    ("Languages", "typescript javascript python java c cplusplus solidity"),
    ("Frameworks", "react nextjs nodejs express fastapi flask angular flutter tailwindcss"),
    ("Data & cloud", "postgresql supabase mongodb mysql firebase amazonwebservices docker linux githubactions"),
    ("ML & tools", "tensorflow opencv git postman"),
]

# technology: background, logo in logos.json, text colour. Anything not listed is a plain grey badge.
BADGES = {
    "TypeScript": ("#3178C6", "typescript", "#fff"), "React": ("#20232A", "react", "#fff"),
    "React Native": ("#000020", "expo", "#fff"), "Next.js": ("#000", "nextdotjs", "#fff"),
    "Python": ("#3776AB", "python", "#fff"), "FastAPI": ("#009688", "fastapi", "#fff"),
    "PostgreSQL": ("#4169E1", "postgresql", "#fff"), "PostGIS": ("#4169E1", "postgresql", "#fff"),
    "Telegram": ("#26A5E4", "telegram", "#fff"), "Telegram Mini Apps": ("#26A5E4", "telegram", "#fff"),
    "Telegram Bot API": ("#26A5E4", "telegram", "#fff"), "Docker sandbox": ("#2496ED", "docker", "#fff"),
    "GitHub App": ("#181717", "github", "#fff"), "Solidity": ("#363636", "solidity", "#fff"),
    "Hardhat": ("#FFF100", None, "#000"), "Polygon": ("#7B3FE4", "polygon", "#fff"),
    "Supabase": ("#3FCF8E", "supabase", "#000"), "IPFS": ("#65C2CB", "ipfs", "#000"),
    "TensorFlow": ("#FF6F00", "tensorflow", "#fff"), "OpenCV": ("#5C3EE8", "opencv", "#fff"),
    "scikit-learn": ("#F7931E", "scikitlearn", "#fff"), "RoBERTa": ("#FFD21E", "huggingface", "#000"),
    "WebSockets": ("#010101", "socketdotio", "#fff"), "Java": ("#ED8B00", "openjdk", "#fff"),
    "Node.js": ("#339933", "nodedotjs", "#fff"), "MongoDB": ("#47A248", "mongodb", "#fff"),
}
LOGOS = json.loads((HERE / "logos.json").read_text())

CSS = """
*{box-sizing:border-box;margin:0}
body{background:transparent;font-family:Inter,"Segoe UI",Helvetica,Arial,"Noto Color Emoji",sans-serif;-webkit-font-smoothing:antialiased}
#c{--bg:#fff;--ink:#1f2328;--muted:#59636e;--line:#d1d9e0;--accent:#0d6e67;--chip:#eef6f4;--edge:transparent;
 width:410px;padding:4px;color:var(--ink);display:flex}
#c.dark{--bg:#0f1a20;--ink:#f0f6fc;--muted:#a3b0ba;--line:#2b3a42;--accent:#4fd1bd;--chip:#17302f;--edge:#ffffff26}
.card{width:100%;background:var(--bg);border:1px solid var(--line);border-radius:10px;padding:14px 16px;display:flex;flex-direction:column}
.top{display:flex;gap:10px;align-items:center}
.icon{width:36px;height:36px;flex:none;border-radius:8px;background:var(--chip);display:grid;place-items:center;font-size:19px}
.icon img{width:36px;height:36px;border-radius:8px;display:block}
.name{flex:1;min-width:0}
.line{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
h2{font-size:17.5px;line-height:1.25;font-weight:700}
.tag{font-size:13px;line-height:1.3;color:var(--accent);font-weight:600}
.go{font-size:13px;font-weight:600;color:var(--accent);white-space:nowrap}
p{font-size:14px;line-height:1.43;color:var(--muted);margin:9px 0 11px}
.chips{display:flex;flex-wrap:wrap;gap:5px;margin-top:auto}
.chips span{display:flex;align-items:center;gap:5px;height:21px;padding:0 7px;border-radius:3px;font-size:11.5px;font-weight:500;background:#30363d;color:#fff;box-shadow:inset 0 0 0 1px var(--edge)}
.chips svg{width:12px;height:12px;fill:currentColor}
"""


def badge(tech):
    back, logo, ink = BADGES.get(tech, ("#30363D", None, "#fff"))
    svg = f'<svg viewBox="0 0 24 24"><path d="{LOGOS[logo]}"/></svg>' if logo else ""
    return f'<span style="background:{back};color:{ink}">{svg}{escape(tech)}</span>'


def picture(icon):
    if not icon.endswith(".svg"):
        return icon
    data = base64.b64encode((HERE / "icons" / icon).read_bytes()).decode()
    return f'<img src="data:image/svg+xml;base64,{data}">'


def page(card, theme, height=None):
    _, icon, title, tag, text, tech, go = card
    size = f"height:{height}px" if height else ""
    arrow = "" if "private" in go else " →"
    return f"""<meta charset=utf-8><style>{CSS}</style><div id=c class={theme} style="{size}"><div class=card>
<div class=top><div class=icon>{picture(icon)}</div><div class=name><div class=line><h2>{escape(title)}</h2><div class=go>{go}{arrow}</div></div>
<div class=tag>{escape(tag)}</div></div></div><p>{escape(text)}</p><div class=chips>{"".join(map(badge, tech))}</div></div></div>"""


TECH_CSS = """
.tech .card{padding:0 20px;border-radius:12px}
.group{display:flex;align-items:center;flex:1}
.group+.group{border-top:1px solid var(--line)}
.label{width:104px;font-size:13.5px;font-weight:600;color:var(--accent)}
.icons{display:flex;gap:8px}
.icons i{width:32px;height:32px;border-radius:8px;background:#f6f8fa;border:1px solid var(--line);display:grid;place-items:center}
.dark .icons i{background:#e9eff1;border-color:transparent}
.icons img{width:21px;height:21px;display:block}
.wide{width:510px!important;height:285px;padding:0 8px 0 0!important}
.narrow .group{display:block;padding:12px 0 14px}
.narrow .label{margin-bottom:8px}
.narrow .icons{gap:6.5px}
"""


def tech_page(theme, shape):
    def icon(name):
        data = base64.b64encode((HERE / "tech" / f"{name}.svg").read_bytes()).decode()
        return f'<i><img src="data:image/svg+xml;base64,{data}"></i>'
    groups = "".join(f"<div class=group><div class=label>{escape(label)}</div><div class=icons>{''.join(map(icon, names.split()))}</div></div>"
                     for label, names in TECH)
    return f"""<meta charset=utf-8><style>{CSS}{TECH_CSS}</style><div id=c class="{theme} tech {shape}"><div class=card>{groups}</div></div>"""


def save(tab, name, html):
    """Draw one picture, delete its older version and point the README at the new one."""
    tab.set_content(html)
    data = tab.locator("#c").screenshot(omit_background=True)
    new = f"{name}-{hashlib.sha256(data).hexdigest()[:8]}.png"
    pattern = re.compile(re.escape(name) + r"(-[0-9a-f]{8})?\.png")
    for old in HERE.glob(f"{name}*.png"):
        if pattern.fullmatch(old.name):
            old.unlink()
    (HERE / new).write_bytes(data)
    readme = HERE.parent.parent / "README.md"
    text, count = re.subn(r"(?<=assets/cards/)" + pattern.pattern, new, readme.read_text())
    if not count:
        raise SystemExit(f"README.md does not use assets/cards/{name}.png yet, add it first")
    readme.write_text(text)


with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome")
    tab = browser.new_page(device_scale_factor=2.5)

    def natural(card):
        tab.set_content(page(card, "light"))
        return tab.evaluate("Math.ceil(document.querySelector('#c').getBoundingClientRect().height / 2) * 2")

    for i in range(0, len(CARDS), 2):
        pair = CARDS[i:i + 2]
        height = max(map(natural, pair))
        for card in pair:
            for theme in ("light", "dark"):
                save(tab, f"{card[0]}-{theme}", page(card, theme, height))
    for theme in ("light", "dark"):
        for shape in ("wide", "narrow"):
            save(tab, f"tech-{shape}-{theme}", tech_page(theme, shape))
    browser.close()
