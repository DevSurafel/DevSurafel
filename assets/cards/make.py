"""Draws the project cards in the profile README.

Edit CARDS, then run:  pip install playwright && python assets/cards/make.py
Needs Google Chrome. Writes <name>-light.png and <name>-dark.png next to this file.
"""
from html import escape
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent

# name, icon, title, tagline, description, technologies, link label
CARDS = [
    ("baitline", "🎣", "Baitline", "Let AI answer the scammers",
     "Self-hosted AI characters that keep scammers talking and write down the websites, wallets and numbers they give away. Never makes first contact. Early version, not yet tried on real scammers.",
     ["Python", "FastAPI", "React", "PostgreSQL", "Voice AI", "Telegram"], "View code"),
    ("reallyyou", "✅", "ReallyYou", "Confirm the request, not the voice",
     "An open protocol and app against deepfake scams. When a caller asks for money, it asks the real person, on their own phone, to confirm that exact request. Early version, not yet audited.",
     ["TypeScript", "React Native", "FastAPI", "End-to-end encryption", "ProVerif"], "View code"),
    ("slopshield", "🔎", "SlopShield", "Verify before you read",
     "Open-source triage for security bug reports. Checks each claim against the actual code, reproduces the crash in a sandbox and finds the commit that caused it. Early version.",
     ["Python", "FastAPI", "Docker sandbox", "GitHub App", "git bisect"], "View code"),
    ("qee", "📍", "QEE", "Location-based help marketplace",
     "Ask about any place in Ethiopia, such as “Is this shop open?”. Someone nearby checks and answers with a voice note and a GPS-verified photo, for a small reward.",
     ["React Native", "Next.js", "FastAPI", "PostGIS", "Escrow ledger", "3 languages"], "In development · private repo"),
    ("defilance", "🔗", "DeFiLance", "Decentralized freelance marketplace",
     "Freelance jobs with smart-contract escrow, bidding, milestones, real-time chat, dispute resolution with evidence, and on-chain reputation.",
     ["React", "TypeScript", "Solidity", "Hardhat", "Polygon", "Supabase", "IPFS"], "View code"),
    ("deepfake", "👁️", "Deepfake detection", "Research",
     "CNN-based deepfake detection using eye-blink patterns (eye-aspect-ratio features) with depthwise separable convolutions, evaluated on FaceForensics++.",
     ["Python", "TensorFlow", "OpenCV", "Computer vision"], "View code"),
    ("fakenews", "📰", "Fake news detection", "Built on mihail911/fake-news",
     "I ported it to current libraries, fixed the prediction API and added a Telegram bot client, batch and health endpoints, confidence scores and a 29-test CI suite.",
     ["Python", "scikit-learn", "RoBERTa", "FastAPI"], "View code"),
    ("codetogether", "👥", "CodeTogether", "Collaborative code editor, built on CodeBoard",
     "I rebuilt the real-time server (room state, host role, server-enforced lock), moved code execution server-side and fixed sync, join and Docker issues.",
     ["Real-time web", "WebSockets", "Code execution"], "View code"),
    ("birr", "🪙", "BIRR", "Telegram tap-to-earn game, built on a TapSwap clone",
     "I added server-validated taps and task claims, Firestore security rules, a real leaderboard and stats, and fixed a dozen game bugs.",
     ["Telegram Mini Apps", "React", "Real-time backend"], "View code"),
    ("cpu", "⚙️", "CPU scheduling simulator", "Built on a Birzeit University course project",
     "I fixed its context-switch and exponential-averaging logic and added a comparison engine, CSV CLI, Maven builds and 33 tests.",
     ["Java", "JavaFX", "Operating systems"], "View code"),
    ("bots", "🤖", "Automation & bots", "Built to run unattended in production",
     "Telegram bots and listeners, content and post automation, and scraping APIs.",
     ["Python", "Node.js", "Telegram Bot API", "MongoDB"], "See my portfolio"),
]

CSS = """
*{box-sizing:border-box;margin:0}
body{background:transparent;font-family:Inter,"Segoe UI",Helvetica,Arial,"Noto Color Emoji",sans-serif;-webkit-font-smoothing:antialiased}
#c{--bg:#fff;--ink:#1f2328;--muted:#59636e;--line:#d1d9e0;--accent:#0d6e67;--chip:#eef6f4;
 width:400px;height:344px;padding:5px;color:var(--ink)}
#c.dark{--bg:#0f1a20;--ink:#f0f6fc;--muted:#a3b0ba;--line:#2b3a42;--accent:#4fd1bd;--chip:#17302f}
.card{height:100%;background:var(--bg);border:1px solid var(--line);border-radius:12px;padding:20px;display:flex;flex-direction:column}
.top{display:flex;gap:12px;align-items:center}
.icon{width:44px;height:44px;flex:none;border-radius:10px;background:var(--chip);display:grid;place-items:center;font-size:23px}
h2{font-size:20px;line-height:1.25;font-weight:700}
.tag{font-size:14px;line-height:1.3;color:var(--accent);font-weight:600;margin-top:2px}
p{font-size:15.5px;line-height:1.48;color:var(--muted);margin:14px 0}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:auto}
.chips span{font-size:13px;line-height:1;padding:6px 9px;border-radius:6px;background:var(--chip)}
.go{font-size:14.5px;font-weight:600;color:var(--accent);margin-top:13px}
"""


def page(card, theme):
    _, icon, title, tag, text, tech, go = card
    chips = "".join(f"<span>{escape(t)}</span>" for t in tech)
    arrow = "" if "private" in go else " →"
    return f"""<meta charset=utf-8><style>{CSS}</style><div id=c class={theme}><div class=card>
<div class=top><div class=icon>{icon}</div><div><h2>{escape(title)}</h2><div class=tag>{escape(tag)}</div></div></div>
<p>{escape(text)}</p><div class=chips>{chips}</div><div class=go>{go}{arrow}</div></div></div>"""


with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome")
    tab = browser.new_page(device_scale_factor=2.5)
    for card in CARDS:
        for theme in ("light", "dark"):
            tab.set_content(page(card, theme))
            over = tab.evaluate("(()=>{const e=document.querySelector('.card');return e.scrollHeight-e.clientHeight})()")
            if over > 0:
                raise SystemExit(f"{card[0]}: text is {over}px too tall, shorten it")
            tab.locator("#c").screenshot(path=HERE / f"{card[0]}-{theme}.png", omit_background=True)
    browser.close()
