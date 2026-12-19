#!/usr/bin/env python3
"""Render the Spider-Verse themed profile cards.

Everything on the profile README is a hand-rendered, animated SVG built from
data/profile.json (who I am) and data/contributions.json (my GitHub
activity, refreshed by scripts/fetch_contributions.py). No third-party card
services: nothing can rate-limit, go down or drift from the palette.

Palette: Spidey red + Spidey blue on a night-city navy, with a touch of
Doctor Doom: riveted steel and mystic Latverian green. Three more Avengers
each own a section: Iron Man (web), Thor (software engineering) and
Captain America (projects).
"""
import datetime as dt
import hashlib
import json
import math
import re
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'cards'
PROFILE = json.loads((ROOT / 'data/profile.json').read_text())

# ---------------------------------------------------------------- palette --
BG = '#070b1a'
PANEL = '#0d1430'
LINE = '#1c2550'
RED = '#e3262f'
RED_D = '#9b0f16'
BLUE = '#2156d9'
BLUE_L = '#5aa2ff'
INK = '#eef1fb'
MUTED = '#8a94bd'
WHITE_ = '#f5f7fb'
DOOM = '#2fd26b'      # mystic green
DOOM_D = '#0e5a2c'
STEEL = '#9aa3b5'
STEEL_D = '#2b313d'

SANS = "'Segoe UI',Ubuntu,'Helvetica Neue',Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Consolas,'Liberation Mono',Menlo,monospace"

STYLE = f"""
text{{font-family:{SANS}}}
text:where(:not([fill])){{fill:{INK}}}
.mono{{font-family:{MONO}}}
.muted{{fill:{MUTED}}}
.red{{fill:{RED}}}
.blue{{fill:{BLUE_L}}}
.b{{font-weight:800}}
.fade{{opacity:0;animation:fade .7s ease forwards}}
.draw{{stroke-dasharray:var(--len,1200);stroke-dashoffset:var(--len,1200);animation:draw 2.4s ease forwards}}
.bob{{animation:bob 3.6s ease-in-out infinite}}
.pulse{{animation:pulse 2.2s ease-in-out infinite}}
.blink{{animation:blink 1s steps(1) infinite}}
@keyframes fade{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}
@keyframes draw{{to{{stroke-dashoffset:0}}}}
@keyframes bob{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(14px)}}}}
@keyframes pulse{{0%,100%{{opacity:.35}}50%{{opacity:1}}}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
@keyframes blink{{50%{{opacity:0}}}}
@keyframes grow{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important;opacity:1!important;stroke-dashoffset:0!important}}}}
"""


def esc(v):
    return escape(str(v), {'"': '&quot;'})


def svg(name, w, h, body, title, extra_defs=''):
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
           f'role="img" aria-label="{esc(title)}"><title>{esc(title)}</title>'
           f'<defs><style>{STYLE}</style>{DEFS}{extra_defs}</defs>{body}</svg>\n')
    (OUT / f'{name}.svg').write_text(doc)


DEFS = f"""
<linearGradient id="suit" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{RED}"/><stop offset=".5" stop-color="{RED_D}"/><stop offset="1" stop-color="{BLUE}"/></linearGradient>
<linearGradient id="bar" x1="0" x2="1"><stop offset="0" stop-color="{RED}"/><stop offset="1" stop-color="{BLUE_L}"/></linearGradient>
<linearGradient id="night" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b1233"/><stop offset="1" stop-color="{BG}"/></linearGradient>
<pattern id="dots" width="8" height="8" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.1" fill="{BLUE}" opacity=".22"/></pattern>
<linearGradient id="steel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4a5262"/><stop offset="1" stop-color="#171b24"/></linearGradient>
<radialGradient id="portalglow"><stop offset=".7" stop-color="#ff8a1f" stop-opacity=".45"/><stop offset="1" stop-color="#ff8a1f" stop-opacity="0"/></radialGradient>
<radialGradient id="glow"><stop offset="0" stop-color="{DOOM}" stop-opacity=".55"/><stop offset="1" stop-color="{DOOM}" stop-opacity="0"/></radialGradient>
<pattern id="rdots" width="9" height="9" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.3" fill="{RED}" opacity=".25"/></pattern>
"""


def t(x, y, s, size=14, cls='', anchor='start', extra=''):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" class="{cls}" text-anchor="{anchor}" {extra}>{esc(s)}</text>'


def frame(w, h, accent=RED):
    """Card background: night panel, halftone, comic-style offset border."""
    return (f'<rect x="6" y="6" width="{w-8}" height="{h-8}" rx="14" fill="{accent}" opacity=".9"/>'
            f'<rect x="1" y="1" width="{w-8}" height="{h-8}" rx="14" fill="url(#night)" stroke="{INK}" stroke-opacity=".12"/>'
            f'<rect x="1" y="1" width="{w-8}" height="{h-8}" rx="14" fill="url(#dots)"/>' + rivets(w, h))


def rivets(w, h):
    """Doom-armor rivets in the four corners."""
    pts = [(14, 14), (w - 21, 14), (14, h - 21), (w - 21, h - 21)]
    return ''.join(f'<circle cx="{x}" cy="{y}" r="2.6" fill="{STEEL}" fill-opacity=".55" stroke="#000" stroke-opacity=".4"/>'
                   for x, y in pts)


def sigil(cx, cy, r, dur=24):
    """Rotating mystic-green arcane circle: rings, runic ticks and a hexagram."""
    ticks = ''.join(
        f'<line x1="{r * .86 * math.cos(a):.1f}" y1="{r * .86 * math.sin(a):.1f}" '
        f'x2="{r * math.cos(a):.1f}" y2="{r * math.sin(a):.1f}"/>'
        for a in (2 * math.pi * i / 24 for i in range(24)))
    tri = lambda off: ' '.join(f'{r * .72 * math.cos(off + 2 * math.pi * k / 3):.1f},'
                               f'{r * .72 * math.sin(off + 2 * math.pi * k / 3):.1f}' for k in range(3))
    return (f'<g transform="translate({cx} {cy})"><circle r="{r * 1.25:.0f}" fill="url(#glow)" class="pulse"/>'
            f'<g fill="none" stroke="{DOOM}" stroke-opacity=".75" stroke-width="1.3">'
            f'<animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="{dur}s" repeatCount="indefinite"/>'
            f'<circle r="{r}"/><circle r="{r * .86:.1f}" stroke-dasharray="3 5"/>{ticks}'
            f'<polygon points="{tri(-math.pi / 2)}"/><rect x="{-r * .5:.1f}" y="{-r * .5:.1f}" width="{r:.1f}" height="{r:.1f}" transform="rotate(45)"/>'
            f'<circle r="{r * .36:.1f}"/></g></g>')


def web(cx, cy, r, spokes=12, rings=6, a0=0.0, a1=2 * math.pi, color=INK, opacity=.35, delay=0.0, width=1.1):
    """A spider web: straight radial spokes + rings that sag between spokes."""
    out = []
    angles = [a0 + (a1 - a0) * i / spokes for i in range(spokes + (0 if a1 - a0 >= 2 * math.pi - 1e-6 else 1))]
    for i, a in enumerate(angles):
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        out.append(f'<path class="draw" style="--len:{r:.0f};animation-delay:{delay + i * .05:.2f}s" '
                   f'd="M{cx:.1f} {cy:.1f}L{x:.1f} {y:.1f}"/>')
    closed = len(angles) == spokes and a1 - a0 >= 2 * math.pi - 1e-6
    for k in range(1, rings + 1):
        rr = r * k / rings
        pts = angles + ([angles[0] + 2 * math.pi] if closed else [])
        d = f'M{cx + rr * math.cos(pts[0]):.1f} {cy + rr * math.sin(pts[0]):.1f}'
        for a, b in zip(pts, pts[1:]):
            m = (a + b) / 2
            sag = rr * .82  # pull the midpoint toward the centre: the classic droop
            d += (f'Q{cx + sag * math.cos(m):.1f} {cy + sag * math.sin(m):.1f} '
                  f'{cx + rr * math.cos(b):.1f} {cy + rr * math.sin(b):.1f}')
        length = rr * (a1 - a0) * 1.1
        out.append(f'<path class="draw" style="--len:{length:.0f};animation-delay:{delay + .6 + k * .12:.2f}s" d="{d}"/>')
    return f'<g fill="none" stroke="{color}" stroke-opacity="{opacity}" stroke-width="{width}">{"".join(out)}</g>'


def spider(x, y, s=1.0, color=INK):
    legs = []
    for side in (-1, 1):
        for i, (a, b) in enumerate([(-38, -70), (-14, -30), (10, 20), (32, 60)]):
            legs.append(f'M0 {-2 + i * 3}L{side * 16} {a * .45 + i}L{side * 24} {b * .4 + i * 2}')
    return (f'<g transform="translate({x} {y}) scale({s})" fill="{color}" stroke="{color}" stroke-width="1.8" '
            f'stroke-linecap="round" fill-rule="evenodd"><path fill="none" d="{" ".join(legs)}"/>'
            f'<ellipse cx="0" cy="-6" rx="4.5" ry="5"/><ellipse cx="0" cy="7" rx="6.5" ry="9"/></g>')


def chip(x, y, label, color, size=12):
    w = len(label) * size * .62 + 22
    return (f'<g><rect x="{x}" y="{y}" width="{w:.0f}" height="{size + 14}" rx="{(size + 14) / 2}" fill="{color}" '
            f'fill-opacity=".14" stroke="{color}" stroke-opacity=".8"/>'
            f'{t(x + w / 2, y + size + 6, label, size, "mono", "middle")}</g>', w)


def wrap(text, width):
    lines, cur = [], ''
    for word in text.split():
        if len(cur) + len(word) + 1 > width and cur:
            lines.append(cur)
            cur = word
        else:
            cur = f'{cur} {word}'.strip()
    return lines + [cur] if cur else lines


# ------------------------------------------------------------------ cards --
# 19x22 sprite drawn from my GitHub photo: curly hair, dark shades, moustache and
# goatee, brown polo with a cream collar and cuffs, backpack straps, khakis.
# Letters map to colours (see avatar()); K = outline, '.' = transparent.
SPRITE = [r.ljust(19, '.') for r in [
    '.....KKKKKKK......',
    '...KKHhHHhHHKK....',
    '..KHHhHHHhHHhHK...',
    '.KHhHHhHHhHHHhHK..',
    '.KHHHhHHHHHhHHHK..',
    '.KHHSSSSSSSSSHHK..',
    '..KGGGGGSGGGGGK...',
    '..KSGGgGSGGgGSK...',
    '..KSSSSSSSSSSSK...',
    '..KSSSMMMMMSSSK...',
    '..KSSSSmmmSSSSK...',
    '...KSSSMMMSSSK....',
    '....KKKSSSKKK.....',
    '...KCCCPSPCCCK....',
    '..KPPAPPPPPPAPPK..',
    '.KPKPAPPPPPPAPK...',
    '.KCKPAPPPPPPAPK...',
    '.KSKPPPPPPPPPPK...',
    '..K.KTTTTTTTTK....',
    '....KTTTKKTTTK....',
    '....KTTTKKTTTK....',
    '...KNNNNKKNNNNK...',
]]
# waving arm, two frames: (x, y, colour letter)
ARM = [
    [(15, 14, 'P'), (16, 13, 'P'), (16, 12, 'C'), (16, 11, 'S'), (17, 11, 'S'), (16, 10, 'S'), (17, 10, 'S')],
    [(15, 14, 'P'), (16, 13, 'P'), (17, 12, 'C'), (17, 11, 'S'), (18, 11, 'S'), (17, 10, 'S'), (18, 10, 'S')],
]


def avatar(x, y, look, px=6, loop=None):
    """A small 8-bit me: idle bounce, blink-free shades, and a two-frame wave."""
    pal = {'K': '#05060c', 'H': look['hair'], 'h': look.get('curl', '#3b2b20'), 'S': look['skin'],
           'G': '#0b0b10', 'g': '#6f8196', 'M': look.get('beard', '#2a1d14'), 'm': '#8a4a3a',
           'C': look.get('collar', '#efe2c4'), 'P': look['shirt'], 'A': '#151515',
           'T': look.get('pants', '#c9b38a'), 'N': '#2a2a2a'}
    width = len(SPRITE[0])

    def cell(cx, cy, c):
        return f'<rect x="{cx * px}" y="{cy * px}" width="{px}" height="{px}" fill="{pal[c]}"/>'

    def outline(pts):
        """Pixel outline around arm cells wherever the body sprite is empty."""
        own = {(a, b) for a, b, _ in pts}
        ring = set()
        for a, b, _ in pts:
            for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (a + da, b + db)
                if n not in own and 0 <= n[1] < len(SPRITE) and 0 <= n[0] <= width and \
                        (n[0] >= width or SPRITE[n[1]][n[0]] == '.'):
                    ring.add(n)
        return ''.join(cell(a, b, 'K') for a, b in ring) + ''.join(cell(a, b, c) for a, b, c in pts)

    body = ''.join(cell(cx, cy, c) for cy, row in enumerate(SPRITE) for cx, c in enumerate(row) if c != '.')
    frames = ''.join(
        f'<g visibility="{"visible" if i == 0 else "hidden"}"><animate attributeName="visibility" '
        f'values="{"visible;hidden" if i == 0 else "hidden;visible"}" dur=".9s" calcMode="discrete" repeatCount="indefinite"/>'
        f'{outline(f)}</g>' for i, f in enumerate(ARM))
    return (f'<g transform="translate({x} {y})"><g shape-rendering="crispEdges">'
            f'<animateTransform attributeName="transform" type="translate" values="0 0;0 -{px}" dur="1.2s" '
            f'calcMode="discrete" repeatCount="indefinite"/>{body}{frames}</g></g>')


def portal(cx, cy, r, dur, opens):
    """Sling-ring portal: counter-rotating rings of orange sparks that open, hold and close."""
    vals, keys = opens
    rings = []
    for k, (rr, dash, width, colour, spin) in enumerate((
            (r, '2 7', 5, '#ff8a1f', 3), (r - 7, '1 5', 3, '#ffd166', -4.5),
            (r + 6, '10 16', 2, '#ff5a1f', 6), (r - 14, '3 11', 2, '#ffb347', -8))):
        rings.append(f'<circle r="{rr}" fill="none" stroke="{colour}" stroke-width="{width}" stroke-dasharray="{dash}" '
                     f'stroke-linecap="round"><animateTransform attributeName="transform" type="rotate" '
                     f'from="0" to="{360 if spin > 0 else -360}" dur="{abs(spin)}s" repeatCount="indefinite"/></circle>')
    sparks = ''.join(
        f'<circle r="2" fill="#ffd166"><animateMotion dur="{1.4 + (i % 3) * .3:.1f}s" repeatCount="indefinite" begin="{i * .17:.2f}s" '
        f'path="M{r * math.cos(a):.1f} {r * math.sin(a):.1f}l{24 * math.cos(a + 1.2):.1f} {24 * math.sin(a + 1.2):.1f}"/>'
        f'<animate attributeName="opacity" values="1;0" dur="{1.4 + (i % 3) * .3:.1f}s" begin="{i * .17:.2f}s" repeatCount="indefinite"/></circle>'
        for i, a in enumerate(2 * math.pi * j / 14 for j in range(14)))
    return (f'<g transform="translate({cx} {cy})"><g>'
            f'<animateTransform attributeName="transform" type="scale" values="{vals}" keyTimes="{keys}" dur="{dur}s" repeatCount="indefinite"/>'
            f'<circle r="{r + 18}" fill="url(#portalglow)"/><circle r="{r - 4}" fill="#120a1e" opacity=".85"/>'
            f'{"".join(rings)}{sparks}</g></g>')


def speech_bubble(x, y, text, tail_to, px=5):
    """Pixel-art speech bubble that pops in comic-style, holds, then pops again."""
    w = len(text) * 17 + 34
    h = 46
    x0, y0 = -w / 2, -h / 2
    ink, paper = '#05060c', '#fff3b0'
    # stepped (pixel) corners: outline then fill, both as unions of rectangles
    shape = lambda inset, fill: (
        f'<rect x="{x0 + px + inset}" y="{y0 + inset}" width="{w - 2 * px - 2 * inset}" height="{h - 2 * inset}" fill="{fill}"/>'
        f'<rect x="{x0 + inset}" y="{y0 + px + inset}" width="{w - 2 * inset}" height="{h - 2 * px - 2 * inset}" fill="{fill}"/>')
    tx, ty = tail_to[0] - x, tail_to[1] - y
    steps = 4
    tail = ''.join(
        f'<rect x="{12 + (tx - 12) * k / steps - px:.0f}" y="{h / 2 - px + (ty - h / 2) * k / steps:.0f}" '
        f'width="{px * 2}" height="{px * 2}" fill="{ink}"/>'
        f'<rect x="{12 + (tx - 12) * k / steps - px + 2:.0f}" y="{h / 2 - px + (ty - h / 2) * k / steps + 2:.0f}" '
        f'width="{px * 2 - 4}" height="{px * 2 - 4}" fill="{paper}"/>' for k in range(steps))
    return (f'<g transform="translate({x} {y})"><g shape-rendering="crispEdges">'
            f'<animateTransform attributeName="transform" type="scale" values="0;0;1.25;.92;1.05;1;1;0" '
            f'keyTimes="0;.22;.26;.28;.3;.32;.79;.81" dur="8s" repeatCount="indefinite"/>'
            f'{tail}{shape(0, ink)}{shape(3, paper)}'
            f'<rect x="{x0 + 6}" y="{y0 + h - 9}" width="{w - 12}" height="3" fill="#f2c94c"/>'
            f'<text y="9" font-size="24" text-anchor="middle" class="mono b" fill="{RED}" letter-spacing="1">{esc(text)}</text>'
            f'</g></g>')


def hero():
    w, h = 900, 330
    p = PROFILE
    body = [frame(w, h, RED)]
    body.append(web(w - 8, 0, 300, spokes=9, rings=7, a0=math.pi / 2, a1=math.pi, opacity=.3))
    body.append(web(0, h, 170, spokes=6, rings=5, a0=-math.pi / 2, a1=0, color=BLUE_L, opacity=.25, delay=.8))
    # small spider dropping in from the corner
    body.append(f'<g class="bob"><line x1="866" y1="0" x2="866" y2="70" stroke="{INK}" stroke-opacity=".5"/>'
                f'{spider(866, 80, .8, RED)}</g>')
    # me, standing in front of a Doom sigil, saying hello
    # me, stepping out of a sling-ring portal to say hello; everything runs on one 8s loop
    px, loop = 6, 8
    sw, sh = len(SPRITE[0]) * px, len(SPRITE) * px
    pcx, pcy, pr = 762, 150, 90
    body.append(portal(pcx, pcy, pr, loop, ('0;0;1.12;1;1;1.1;0', '0;.02;.1;.13;.86;.9;1')))
    ax, ay = pcx - sw / 2 + 6, pcy - sh / 2 + 4
    body.append(f'<clipPath id="ring"><circle cx="{pcx}" cy="{pcy}" r="{pr - 3}"/></clipPath>'
                f'<g clip-path="url(#ring)"><g>'
                f'<animateTransform attributeName="transform" type="translate" '
                f'values="0 {sh + 40};0 {sh + 40};0 -10;0 0;0 0;0 {sh + 40};0 {sh + 40}" '
                f'keyTimes="0;.12;.19;.22;.82;.87;1" dur="{loop}s" repeatCount="indefinite"/>'
                f'{avatar(ax, ay, p["avatar"], px)}</g></g>')
    bubble = speech_bubble(pcx - 110, 52, p['avatar'].get('says', 'HELLO!'), (pcx - 40, pcy - 40))
    body.append(f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;.22;.23;.8;.81;1" '
                f'dur="{loop}s" repeatCount="indefinite"/>{bubble}</g>')
    body.append(t(40, 62, "// hi there, I'm", 15, 'mono muted'))
    first, last = p['name'].split(' ', 1)
    body.append(f'<g class="fade" style="animation-delay:.3s"><text x="40" y="118" font-size="46" class="b" '
                f'letter-spacing="-1"><tspan fill="{INK}">{esc(first.upper())} </tspan>'
                f'<tspan fill="{RED}">{esc(last.upper())}</tspan></text></g>')
    # role rotator: each role owns an equal slot of the cycle
    n = len(p['roles'])
    anim = []
    for i, role in enumerate(p['roles']):
        anim.append(f'<text x="40" y="160" font-size="22" class="mono blue" opacity="0">&gt; {esc(role)}'
                    f'<animate attributeName="opacity" dur="{n * 3}s" repeatCount="indefinite" '
                    f'values="0;1;1;0;0" keyTimes="0;{.1 / n:.3f};{.9 / n:.3f};{1 / n:.3f};1" begin="{i * 3}s"/></text>')
    body.append(''.join(anim))
    body.append(t(40, 198, f'“{p["tagline"]}”', 16, 'muted', extra='font-style="italic"'))
    x = 40
    for label, c in ((p['location'], RED), (p['status'], DOOM), (f'{len(p["projects"])} projects shipped', BLUE_L)):
        g, cw = chip(x, 222, label, c, 12)
        body.append(g)
        x += cw + 10
    # bottom ticker
    ticker = '   '.join(f'◆ {r}' for r in [p['location']] + p['roles'] + [p['status'], f'github.com/{p["username"]}']) + '   '
    body.append(f'<rect x="1" y="{h - 52}" width="{w - 8}" height="36" fill="{RED}" opacity=".92"/>'
                f'<clipPath id="tk"><rect x="1" y="{h - 52}" width="{w - 8}" height="36"/></clipPath>'
                f'<g clip-path="url(#tk)"><g>'
                f'<animateTransform attributeName="transform" type="translate" from="0 0" to="-{len(ticker) * 8.4:.0f} 0" dur="30s" repeatCount="indefinite"/>'
                + ''.join(t(20 + j * len(ticker) * 8.4, h - 29, ticker, 14, 'mono b') for j in range(3))
                + '</g></g>')
    svg('hero', w, h, ''.join(body), f'{p["name"]}, drawn as a comic character waving hello. {", ".join(p["roles"])}. {p["location"]}.')


def about():
    w, h = 900, 250
    body = [frame(w, h, BLUE)]
    body.append(f'<circle cx="34" cy="30" r="6" fill="{RED}"/><circle cx="54" cy="30" r="6" fill="#f2b632"/>'
                f'<circle cx="74" cy="30" r="6" fill="{BLUE_L}"/>')
    body.append(t(450, 35, f'~/{PROFILE["username"]} — spider-sense --whoami', 13, 'mono muted', 'middle'))
    body.append(f'<line x1="1" y1="50" x2="{w - 7}" y2="50" stroke="{INK}" stroke-opacity=".1"/>')
    for i, line in enumerate(PROFILE['about']):
        y = 84 + i * 30
        d = .3 + i * .55
        color = RED if i % 2 == 0 else BLUE_L
        body.append(f'<g class="fade" style="animation-delay:{d:.2f}s">'
                    f'{t(30, y, "›", 16, "mono b", extra=f"fill=\"{color}\"")}{t(52, y, line, 15, "mono")}</g>')
    y = 84 + len(PROFILE['about']) * 30
    body.append(f'<rect class="blink" x="30" y="{y - 14}" width="10" height="18" fill="{RED}"/>')
    body.append(web(w - 8, h - 8, 120, spokes=5, rings=4, a0=math.pi, a1=1.5 * math.pi, opacity=.25, delay=.4))
    svg('about', w, h, ''.join(body), 'About: ' + ' '.join(PROFILE['about']))


def sense():
    """Spider-sense radar: skills plotted as blips, offense in red, defense in blue."""
    w, h = 900, 360
    items = PROFILE['sense']
    body = [frame(w, h, RED)]
    cx, cy, R = 190, 186, 140
    body.append(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="{BG}" fill-opacity=".6"/>')
    body.append(web(cx, cy, R, spokes=len(items), rings=4, color=BLUE_L, opacity=.35))
    # sweep
    body.append(f'<g transform="translate({cx} {cy})"><g><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="4s" repeatCount="indefinite"/>'
                f'<path d="M0 0L{R} 0A{R} {R} 0 0 0 {R * math.cos(-.6):.1f} {R * math.sin(-.6):.1f}Z" fill="{RED}" fill-opacity=".28"/>'
                f'<line x1="0" y1="0" x2="{R}" y2="0" stroke="{RED}" stroke-width="2"/></g></g>')
    # radar polygon
    pts = []
    for i, s in enumerate(items):
        a = -math.pi / 2 + 2 * math.pi * i / len(items)
        r = R * s['level']
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a), s, a))
    poly = ' '.join(f'{x:.1f},{y:.1f}' for x, y, *_ in pts)
    body.append(f'<polygon class="fade" style="animation-delay:1.2s" points="{poly}" fill="url(#suit)" '
                f'fill-opacity=".35" stroke="{INK}" stroke-opacity=".7"/>')
    for i, (x, y, s, a) in enumerate(pts):
        c = RED if s['side'] == 'offense' else BLUE_L
        body.append(f'<circle class="pulse" style="animation-delay:{i * .27:.2f}s" cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{c}"/>')
    body.append(spider(cx, cy, .7, INK))
    # legend bars
    x0 = 380
    body.append(t(x0, 52, 'SPIDER-SENSE', 13, 'mono muted', extra='letter-spacing="3"'))
    body.append(t(x0, 80, 'Threat radar', 24, 'b'))
    for i, s in enumerate(items):
        y = 112 + i * 28
        c = RED if s['side'] == 'offense' else BLUE_L
        tag = 'ATK' if s['side'] == 'offense' else 'DEF'
        body.append(f'<g class="fade" style="animation-delay:{.4 + i * .12:.2f}s">'
                    f'{t(x0, y + 5, tag, 11, "mono b", extra=f"fill=\"{c}\"")}{t(x0 + 38, y + 5, s["name"], 14)}'
                    f'<rect x="{x0 + 230}" y="{y - 5}" width="250" height="8" rx="4" fill="{LINE}"/>'
                    f'<rect x="{x0 + 230}" y="{y - 5}" width="{250 * s["level"]:.0f}" height="8" rx="4" fill="{c}" '
                    f'style="transform-origin:{x0 + 230}px 0;animation:grow 1.2s {.6 + i * .12:.2f}s ease both"/></g>')
    svg('spider-sense', w, h, ''.join(body),
        'Spider-sense skill radar: ' + ', '.join(f'{s["name"]} ({s["side"]})' for s in items))


def stack():
    groups = PROFILE['stack']
    w = 900
    body = []
    y = 70
    rows = []
    for gi, (group, tools) in enumerate(groups.items()):
        color = RED if gi % 2 == 0 else BLUE_L
        rows.append(f'<g class="fade" style="animation-delay:{gi * .25:.2f}s">'
                    f'{t(30, y + 18, f"[ {group.upper()} ]", 13, "mono b", extra=f"fill=\"{color}\"")}')
        x = 190
        for tool in tools:
            c, cw = chip(x, y, tool, color)
            if x + cw > w - 40:
                x, y = 190, y + 36
                c, cw = chip(x, y, tool, color)
            rows.append(c)
            x += cw + 10
        rows.append('</g>')
        y += 52
    h = y + 10
    body.append(frame(w, h, BLUE))
    body.append(web(w - 8, 0, 110, spokes=5, rings=4, a0=math.pi / 2, a1=math.pi, opacity=.25))
    body.append(t(30, 44, 'SPIDER-SENSE ARSENAL  ·  SECURITY', 13, 'mono muted', extra='letter-spacing="3"'))
    body += rows
    svg('stack', w, h, ''.join(body), 'Security toolkit: ' + '; '.join(f'{g}: {", ".join(v)}' for g, v in groups.items()))


def load_days():
    path = ROOT / 'data/contributions.json'
    if not path.exists():
        return None
    return json.loads(path.read_text()).get('days') or None


def streaks(days):
    cur = best = run = 0
    for d in days:
        run = run + 1 if d['count'] > 0 else 0
        best = max(best, run)
    for d in reversed(days):
        if d['count'] > 0:
            cur += 1
        elif cur or d is not days[-1]:  # today may still be empty
            break
    return cur, best


def web_calendar():
    """365 days of contributions woven into a web: 53 week-spokes, 7 weekday rings."""
    w, h = 900, 420
    days = load_days()
    body = [frame(w, h, RED)]
    cx, cy, R0, R1 = 225, 212, 48, 178
    body.append(web(cx, cy, R1 + 12, spokes=12, rings=7, color=BLUE_L, opacity=.18, width=1, delay=-.6))
    body.append(t(470, 56, 'THE WEB I SPUN THIS YEAR', 13, 'mono muted', extra='letter-spacing="3"'))
    if not days:
        body.append(t(470, 92, 'Weaving…', 26, 'b'))
        body.append(t(470, 124, 'Contribution data syncs on the next workflow run.', 14, 'muted'))
        body.append(spider(cx, cy, 1.2, RED))
        svg('web-calendar', w, h, ''.join(body), 'Contribution web: awaiting first data sync.')
        return
    first = dt.date.fromisoformat(days[0]['date'])
    offset = (first.weekday() + 1) % 7  # GitHub weeks start on Sunday
    weeks = (len(days) + offset + 6) // 7
    top = max(d['count'] for d in days) or 1
    palette = [LINE, '#3b2a6b', BLUE, RED_D, RED]
    dots = []
    for i, d in enumerate(days):
        k = i + offset
        wk, wd = divmod(k, 7)
        a = -math.pi / 2 + 2 * math.pi * wk / weeks
        r = R0 + (R1 - R0) * wd / 6
        lvl = d.get('level', 0)
        size = 2.2 + 3.6 * math.sqrt(d['count'] / top) if d['count'] else 1.6
        dots.append(f'<circle cx="{cx + r * math.cos(a):.1f}" cy="{cy + r * math.sin(a):.1f}" r="{size:.1f}" '
                    f'fill="{palette[min(lvl, 4)]}"><title>{d["date"]}: {d["count"]}</title></circle>')
    body.append(f'<g class="fade" style="animation-delay:.05s">{"".join(dots)}</g>')
    # month labels around the rim
    seen = set()
    for i, d in enumerate(days):
        date = dt.date.fromisoformat(d['date'])
        if date.day == 1 and date.month not in seen:
            seen.add(date.month)
            wk = (i + offset) // 7
            a = -math.pi / 2 + 2 * math.pi * wk / weeks
            body.append(t(cx + (R1 + 17) * math.cos(a), cy + (R1 + 17) * math.sin(a) + 4,
                          date.strftime('%b').upper(), 10, 'mono muted', 'middle'))
    total = sum(d['count'] for d in days)
    active = sum(1 for d in days if d['count'])
    cur, best = streaks(days)
    busiest = max(days, key=lambda d: d['count'])
    body.append(spider(cx, cy, .9, RED))
    stats = [('Contributions', f'{total:,}', RED), ('Active days', f'{active}', BLUE_L),
             ('Current streak', f'{cur}d', RED), ('Longest streak', f'{best}d', BLUE_L)]
    for i, (label, value, c) in enumerate(stats):
        x = 470 + (i % 2) * 200
        y = 110 + (i // 2) * 96
        body.append(f'<g class="fade" style="animation-delay:{.05 + i * .08:.2f}s">'
                    f'<rect x="{x}" y="{y - 30}" width="185" height="80" rx="10" fill="{PANEL}" stroke="{c}" stroke-opacity=".6"/>'
                    f'{t(x + 16, y + 10, value, 30, "b", extra=f"fill=\"{c}\"")}{t(x + 16, y + 34, label.upper(), 11, "mono muted")}</g>')
    bdate = dt.date.fromisoformat(busiest['date']).strftime('%d %b %Y')
    body.append(t(470, 330, f'Busiest day  ·  {bdate}  ·  {busiest["count"]} contributions', 13, 'mono'))
    legend = ''.join(f'<circle cx="{470 + i * 22}" cy="362" r="6" fill="{c}"/>' for i, c in enumerate(palette))
    body.append(legend + t(590, 366, 'less → more   ·   rings = Sun→Sat, spokes = weeks', 11, 'mono muted'))
    svg('web-calendar', w, h, ''.join(body),
        f'Contribution web for the last {len(days)} days: {total} contributions, {active} active days, '
        f'current streak {cur} days, longest streak {best} days.')


# ------------------------------------------------------------- avengers --
GOLD = '#f4c430'
HOTROD = '#b3121b'
ARC = '#8ff3ff'
STORM = '#7fd4ff'
SILVER = '#c9d2e3'
CAP_NAVY = '#0b2a5b'
CAP_RED = '#d21f3c'
WHITE = '#f5f7fb'
KIND = {'web': ('WEB', GOLD), 'software': ('SOFTWARE', STORM), 'security': ('SECURITY', RED),
        'data': ('DATA / ML', '#b58cff'), 'hardware': ('HARDWARE', SILVER)}


def shell(w, h, fill, accent, edge=INK):
    """Offset comic border + custom background, shared by the Avengers cards."""
    return (f'<rect x="6" y="6" width="{w - 8}" height="{h - 8}" rx="14" fill="{accent}" opacity=".9"/>'
            f'<rect x="1" y="1" width="{w - 8}" height="{h - 8}" rx="14" fill="{fill}" stroke="{edge}" stroke-opacity=".14"/>')


def chip_groups(groups, colors, x0, y0, w, label_w=170, label_fill=None):
    rows, y = [], y0
    for gi, (group, tools) in enumerate(groups.items()):
        color = colors[gi % len(colors)]
        rows.append(f'<g class="fade" style="animation-delay:{.3 + gi * .22:.2f}s">'
                    + t(x0, y + 18, group.upper(), 12, 'mono b', extra=f'fill="{label_fill or color}" letter-spacing="1.5"'))
        x = x0 + label_w
        for tool in tools:
            c, cw = chip(x, y, tool, color)
            if x + cw > w - 34:
                x, y = x0 + label_w, y + 36
                c, cw = chip(x, y, tool, color)
            rows.append(c)
            x += cw + 9
        rows.append('</g>')
        y += 50
    return ''.join(rows), y


def arc_reactor(cx, cy, r):
    segs = ''.join(
        f'<path d="M{r * .62 * math.cos(a):.1f} {r * .62 * math.sin(a):.1f}'
        f'L{r * .9 * math.cos(a):.1f} {r * .9 * math.sin(a):.1f}" />'
        for a in (2 * math.pi * i / 10 for i in range(10)))
    return (f'<g transform="translate({cx} {cy})">'
            f'<circle r="{r * 1.6:.0f}" fill="url(#arcglow)" class="pulse"/>'
            f'<circle r="{r}" fill="#1a1d26" stroke="{SILVER}" stroke-width="3"/>'
            f'<g stroke="{ARC}" stroke-width="7" stroke-linecap="round" opacity=".9">{segs}'
            f'<animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="14s" repeatCount="indefinite"/></g>'
            f'<circle r="{r * .42:.1f}" fill="{WHITE}"/><circle r="{r * .42:.1f}" fill="{ARC}" class="pulse"/>'
            f'<circle r="{r * .2:.1f}" fill="{WHITE}"/></g>')


def ironman_web():
    """Iron Man owns the web stack: hot-rod red and gold armour, arc reactor, HUD."""
    w = 900
    defs = (f'<linearGradient id="armor" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2a0507"/>'
            f'<stop offset=".55" stop-color="#14070a"/><stop offset="1" stop-color="#2b1f05"/></linearGradient>'
            f'<radialGradient id="arcglow"><stop offset="0" stop-color="{ARC}" stop-opacity=".6"/>'
            f'<stop offset="1" stop-color="{ARC}" stop-opacity="0"/></radialGradient>')
    rows, y = chip_groups(PROFILE['web'], [GOLD, '#ff6b5e', GOLD, '#ff6b5e'], 210, 86, w, label_w=120)
    h = max(y + 16, 300)
    body = [shell(w, h, 'url(#armor)', HOTROD)]
    # HUD: corner brackets and a scan line
    for (x, y0, dx, dy) in ((18, 18, 1, 1), (w - 26, 18, -1, 1), (18, h - 26, 1, -1), (w - 26, h - 26, -1, -1)):
        body.append(f'<path d="M{x} {y0 + 22 * dy}V{y0}H{x + 22 * dx}" fill="none" stroke="{GOLD}" stroke-width="2"/>')
    body.append(f'<rect x="10" y="20" width="{w - 26}" height="2" fill="{ARC}" opacity=".35">'
                f'<animate attributeName="y" values="20;{h - 28};20" dur="7s" repeatCount="indefinite"/></rect>')
    body.append(arc_reactor(105, h / 2 + 8, 44))
    body.append(t(105, h / 2 + 86, 'ARC: 100%', 11, 'mono b', 'middle', extra=f'fill="{ARC}"'))
    body.append(t(210, 44, 'MARK-WEB ARMOR  ·  FULL-STACK WEB', 13, 'mono b', extra=f'fill="{GOLD}" letter-spacing="3"'))
    body.append(t(210, 66, 'Suited up from the browser to the database, read straight from my repos.', 13, 'muted'))
    body.append(rows)
    svg('ironman-web', w, h, ''.join(body),
        'Web skills: ' + '; '.join(f'{g}: {", ".join(v)}' for g, v in PROFILE['web'].items()), defs)


def bolt(x, y, s, delay):
    return (f'<path d="M{x} {y}l{-14 * s:.0f} {40 * s:.0f}h{12 * s:.0f}l{-10 * s:.0f} {38 * s:.0f}l{30 * s:.0f} {-50 * s:.0f}'
            f'h{-13 * s:.0f}l{11 * s:.0f} {-28 * s:.0f}z" fill="{STORM}" opacity="0">'
            f'<animate attributeName="opacity" values="0;0;1;.2;1;0;0" keyTimes="0;.7;.72;.74;.76;.8;1" dur="5s" '
            f'begin="{delay}s" repeatCount="indefinite"/></path>')


def thor_software():
    """Thor owns software engineering: storm clouds, lightning and a forge of languages."""
    w = 900
    defs = ('<linearGradient id="storm" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1d2437"/>'
            '<stop offset="1" stop-color="#090c16"/></linearGradient>'
            '<filter id="blur"><feGaussianBlur stdDeviation="9"/></filter>')
    rows, y = chip_groups(PROFILE['software'], [STORM, SILVER, STORM, SILVER, '#ffd66b'], 30, 92, w, label_w=190)
    h = y + 16
    body = [shell(w, h, 'url(#storm)', '#3b6fd6')]
    clouds = ''.join(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="26" fill="#2b3550"/>'
                     for cx, cy, rx in ((560, 18, 140), (700, 8, 120), (820, 22, 110), (430, 6, 90)))
    body.append(f'<g filter="url(#blur)" opacity=".9">{clouds}</g>')
    body.append(bolt(700, 14, 1.0, 0) + bolt(820, 20, .7, 1.7) + bolt(590, 16, .6, 3.1))
    # screen flash on strike
    body.append(f'<rect x="1" y="1" width="{w - 8}" height="{h - 8}" rx="14" fill="{STORM}" opacity="0">'
                f'<animate attributeName="opacity" values="0;0;.12;0;0" keyTimes="0;.7;.72;.78;1" dur="5s" repeatCount="indefinite"/></rect>')
    # a cape-red stripe down the left edge
    body.append(f'<rect x="1" y="30" width="5" height="{h - 68}" fill="{CAP_RED}"/>')
    body.append(t(30, 44, 'THUNDER FORGE  ·  SOFTWARE ENGINEERING', 13, 'mono b', extra=f'fill="{STORM}" letter-spacing="3"'))
    body.append(t(30, 66, 'Languages, systems and craft, forged across Java, C, Python and hardware.', 13, 'muted'))
    body.append(rows)
    svg('thor-software', w, h, ''.join(body),
        'Software engineering skills: ' + '; '.join(f'{g}: {", ".join(v)}' for g, v in PROFILE['software'].items()), defs)


def star(cx, cy, r, fill):
    pts = ' '.join(f'{cx + (r if k % 2 == 0 else r * .4) * math.cos(-math.pi / 2 + k * math.pi / 5):.1f},'
                   f'{cy + (r if k % 2 == 0 else r * .4) * math.sin(-math.pi / 2 + k * math.pi / 5):.1f}' for k in range(10))
    return f'<polygon points="{pts}" fill="{fill}"/>'


def shield(cx, cy, r, spin=True):
    rings = ''.join(f'<circle cx="{cx}" cy="{cy}" r="{r * f:.1f}" fill="{c}"/>'
                    for f, c in ((1, CAP_RED), (.8, WHITE), (.6, CAP_RED), (.4, '#1f4fb4')))
    anim = (f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" '
            f'dur="10s" repeatCount="indefinite"/>' if spin else '')
    return f'<g>{rings}<g>{star(cx, cy, r * .36, WHITE)}{anim}</g></g>'


CAP_DEFS = (f'<linearGradient id="capbg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0f2f66"/>'
            f'<stop offset="1" stop-color="#071735"/></linearGradient>'
            f'<pattern id="stars" width="34" height="34" patternUnits="userSpaceOnUse">'
            f'{star(8, 8, 2.6, WHITE)}</pattern>')


def mission_board():
    """Captain America leads the projects: a mission board header."""
    w, h = 900, 170
    projects = PROFILE['projects']
    kinds = {}
    for p in projects:
        kinds[p['kind']] = kinds.get(p['kind'], 0) + 1
    body = [shell(w, h, 'url(#capbg)', CAP_RED, WHITE),
            f'<rect x="1" y="1" width="{w - 8}" height="{h - 8}" rx="14" fill="url(#stars)" opacity=".12"/>']
    for k in range(5):  # stripes
        body.append(f'<rect x="{w - 210 + k * 26}" y="1" width="13" height="{h - 8}" fill="{CAP_RED if k % 2 == 0 else WHITE}" opacity=".85"/>')
    body.append(shield(92, h / 2 - 4, 58))
    body.append(t(180, 52, 'MISSION FILES  ·  PROJECTS', 13, 'mono b', extra=f'fill="{WHITE}" letter-spacing="3"'))
    body.append(t(180, 92, f'{len(projects)} missions shipped', 32, 'b'))
    lives = sum(1 for p in projects if p.get('live'))
    body.append(t(180, 118, f'{lives} live demos  ·  web, systems, security, data and hardware', 13, 'muted'))
    x = 180
    for kind, n in kinds.items():
        label, c = KIND[kind]
        g, cw = chip(x, 132, f'{label} {n}', c, 11)
        body.append(g)
        x += cw + 8
    svg('mission-board', w, h, ''.join(body), f'{len(projects)} projects across web, software, security, data and hardware.', CAP_DEFS)


def project_cards():
    for i, p in enumerate(PROFILE['projects']):
        w, h = 440, 176
        label, kc = KIND[p['kind']]
        body = [shell(w, h, 'url(#capbg)', CAP_RED if i % 2 == 0 else '#1f4fb4', WHITE),
                f'<rect x="1" y="1" width="{w - 8}" height="{h - 8}" rx="14" fill="url(#stars)" opacity=".08"/>']
        # red-white stripe on the left edge, like a field file tab
        for k in range(3):
            body.append(f'<rect x="{1 + k * 5}" y="24" width="5" height="{h - 56}" fill="{CAP_RED if k % 2 == 0 else WHITE}"/>')
        body.append(shield(w - 44, 38, 20, spin=False))
        body.append(t(30, 36, f'MISSION {i + 1:02d}', 11, 'mono b', extra=f'fill="{WHITE}" letter-spacing="2"'))
        body.append(t(30 + 104, 36, f'·  {label}', 11, 'mono b', extra=f'fill="{kc}"'))
        body.append(t(30, 64, p['name'], 19, 'b'))
        for j, line in enumerate(wrap(p['desc'], 50)[:2]):
            body.append(t(30, 90 + j * 19, line, 13, 'muted', extra=f'fill="#b9c6e4"'))
        x = 30
        for s_ in p['stack']:
            c, cw = chip(x, 128, s_, kc, 11)
            body.append(c)
            x += cw + 7
        tag = 'LIVE ↗' if p.get('live') else 'CODE ↗'
        body.append(t(w - 26, h - 20, tag, 11, 'mono b', 'end', extra=f'fill="{WHITE}"'))
        svg(f'project-{i + 1:02d}', w, h, ''.join(body), f'{p["name"]}: {p["desc"]}', CAP_DEFS)


def timeline():
    """The saga so far: four comic panels, one per phase, each with its hero.

    Pixel-me runs along the bottom from phase to phase on a 12s loop; the
    panel he stands under lights up and its caption pops in.
    """
    items = sorted(PROFILE['timeline'], key=lambda i: dt.datetime.strptime(i['when'], '%b %Y'))
    items = items + [PROFILE['timeline_next']]
    n, loop = len(items), 12
    w, h = 900, 418
    pw, gap, x0, top = 200, 12, 26, 62
    defs = (f'<radialGradient id="arcglow"><stop offset="0" stop-color="{ARC}" stop-opacity=".6"/>'
            f'<stop offset="1" stop-color="{ARC}" stop-opacity="0"/></radialGradient>')
    body = [frame(w, h, BLUE)]
    body.append(t(26, 40, 'THE SAGA SO FAR  ·  EXPERIENCE', 13, 'mono b', extra=f'fill="{INK}" letter-spacing="3"'))
    body.append(t(w - 30, 40, 'phase by phase', 12, 'mono muted', 'end'))
    hero_colour = {'spidey': RED, 'cap': CAP_RED, 'stark': GOLD, 'strange': '#ff8a1f'}
    centres = []
    for i, it in enumerate(items):
        x = x0 + i * (pw + gap)
        cx = x + pw / 2
        centres.append(cx)
        c = hero_colour[it['hero']]
        on, off = i / n, (i + 1) / n
        # panel lights up while I'm standing under it
        glow = (f'<animate attributeName="stroke-opacity" values=".25;.25;1;1;.25;.25" '
                f'keyTimes="0;{max(on, .001):.3f};{on + .02:.3f};{off - .02:.3f};{off:.3f};1" dur="{loop}s" repeatCount="indefinite"/>')
        body.append(f'<g class="fade" style="animation-delay:{.05 + i * .1:.2f}s">'
                    f'<rect x="{x}" y="{top}" width="{pw}" height="268" rx="6" fill="{PANEL}" stroke="{c}" stroke-width="2.5" stroke-opacity=".25">{glow}</rect>'
                    f'<rect x="{x}" y="{top}" width="{pw}" height="24" rx="6" fill="{c}" opacity=".9"/>'
                    + t(x + 10, top + 17, f'PHASE {i + 1}' if it['when'] != 'Next' else 'PHASE 4', 11, 'mono b', extra='fill="#05060c" letter-spacing="2"')
                    + t(x + pw - 10, top + 17, it['when'].upper(), 11, 'mono b', 'end', extra='fill="#05060c"'))
        # emblem
        ey = top + 72
        if it['hero'] == 'spidey':
            body.append(f'<circle cx="{cx}" cy="{ey}" r="30" fill="#05060c" stroke="{RED}" stroke-width="2"/>'
                        + web(cx, ey, 28, spokes=8, rings=3, color=INK, opacity=.35, delay=.3) + spider(cx, ey + 2, .8, RED))
        elif it['hero'] == 'cap':
            body.append(shield(cx, ey, 30))
        elif it['hero'] == 'stark':
            body.append(arc_reactor(cx, ey, 24))
        else:
            body.append(portal(cx, ey, 26, 4, ('1;1', '0;1')))
        body.append(t(cx, top + 128, it['chapter'].upper(), 12, 'mono b', 'middle', extra=f'fill="{c}" letter-spacing="1"'))
        for j, line in enumerate(wrap(it['title'], 24)[:2]):
            body.append(t(x + 12, top + 152 + j * 18, line, 14, 'b'))
        body.append(t(x + 12, top + 190, wrap(it['org'], 32)[0], 11, 'muted'))
        body.append('</g>')
        # comic narration caption pops in when I arrive
        lines = wrap(it['story'], 31)[:4]
        cy0 = top + 202
        cap = (f'<rect x="{x + 8}" y="{cy0}" width="{pw - 16}" height="{14 + 14 * len(lines)}" fill="#ffe14d" stroke="#05060c" stroke-width="2"/>'
               + ''.join(t(x + 15, cy0 + 16 + k * 14, ln, 11, '', extra='fill="#05060c" font-style="italic"') for k, ln in enumerate(lines)))
        body.append(f'<g opacity=".35"><animate attributeName="opacity" values=".35;.35;1;1;.35;.35" '
                    f'keyTimes="0;{max(on, .001):.3f};{on + .03:.3f};{off - .02:.3f};{off:.3f};1" dur="{loop}s" repeatCount="indefinite"/>{cap}</g>')
    # the road: a web line from phase to phase
    gy = top + 268 + 62
    body.append(f'<path class="draw" style="--len:900" d="M{x0} {gy}H{w - 34}" stroke="{INK}" stroke-opacity=".45" stroke-width="2" stroke-dasharray="6 5"/>')
    for i, cx in enumerate(centres):
        body.append(f'<circle cx="{cx}" cy="{gy}" r="6" fill="{BG}" stroke="{hero_colour[items[i]["hero"]]}" stroke-width="3"/>')
    # pixel me running along the line, pausing under each panel
    px = 3
    sw, sh = len(SPRITE[0]) * px, len(SPRITE) * px
    path = f'M{centres[0]} {gy}H{centres[-1]}'
    pts, times = [], []
    for i in range(n):
        p_ = i / (n - 1)
        a, b = i / n, (i + 1) / n
        pts += [p_, p_]
        times += [a + (.04 if i else 0), b - .04 if i < n - 1 else 1]
    pts, times = pts[:], times[:]
    times[0] = 0
    body.append(f'<g><animateMotion path="{path}" dur="{loop}s" repeatCount="indefinite" calcMode="linear" '
                f'keyPoints="{";".join(f"{v:.3f}" for v in pts)}" keyTimes="{";".join(f"{v:.3f}" for v in times)}"/>'
                f'{avatar(-sw / 2, -sh - 3, PROFILE["avatar"], px)}</g>')
    svg('timeline', w, h, ''.join(body),
        'Experience as a four-phase saga: ' + '; '.join(f'Phase {i + 1}, {it["chapter"]}: {it["title"]}, {it["org"]} ({it["when"]})'
                                                       for i, it in enumerate(items)), defs)


def certs():
    w = 900
    rows, x, y = [], 30, 70
    for i, c in enumerate(PROFILE['certs']):
        color = (RED, BLUE_L, DOOM)[i % 3]
        g, cw = chip(x, y, c, color, 12)
        if x + cw > w - 30:
            x, y = 30, y + 38
            g, cw = chip(x, y, c, color, 12)
        rows.append(f'<g class="fade" style="animation-delay:{i * .06:.2f}s">{g}</g>')
        x += cw + 10
    h = y + 52
    body = [frame(w, h, RED), t(30, 44, 'BADGES EARNED', 13, 'mono muted', extra='letter-spacing="3"')] + rows
    svg('certs', w, h, ''.join(body), 'Certifications: ' + ', '.join(PROFILE['certs']))


def contact_cards():
    items = [('portfolio', 'Portfolio', 'see the full suit'), ('linkedin', 'LinkedIn', 'connect'),
             ('email', 'Email', 'send a signal'), ('cv', 'Resume / CV', 'download')]
    for i, (key, label, sub) in enumerate(items):
        w, h = 215, 78
        c = RED if i % 2 == 0 else BLUE
        cl = RED if i % 2 == 0 else BLUE_L
        body = [frame(w, h, c),
                f'<g class="pulse"><circle cx="34" cy="38" r="13" fill="{cl}" fill-opacity=".2" stroke="{cl}"/></g>',
                spider(34, 37, .45, cl), t(58, 36, label, 15, 'b'), t(58, 54, sub + ' ↗', 11, 'mono muted')]
        svg(f'link-{key}', w, h, ''.join(body), f'{label}: {sub}')


def footer():
    w, h = 900, 170
    body = [f'<rect width="{w}" height="{h}" fill="url(#night)"/>',
            f'<circle cx="720" cy="60" r="38" fill="{RED}" opacity=".85"/>',
            f'<circle cx="720" cy="60" r="38" fill="url(#rdots)"/>']
    # skyline silhouette, deterministic
    x, bld = 0, []
    heights = [60, 95, 70, 120, 80, 140, 65, 100, 150, 75, 110, 85, 130, 60, 90, 115, 70, 105, 80, 125]
    widths = [40, 55, 35, 50, 45, 60, 38, 52, 44, 58]
    i = 0
    while x < w:
        bw, bh = widths[i % len(widths)], heights[i % len(heights)]
        bld.append(f'<rect x="{x}" y="{h - bh}" width="{bw}" height="{bh}"/>')
        for wy in range(h - bh + 12, h - 8, 16):
            for wx in range(x + 8, x + bw - 8, 12):
                if (wx * 7 + wy * 3 + i) % 5 == 0:
                    bld.append(f'<rect class="pulse" style="animation-delay:{(wx + wy) % 17 / 7:.2f}s" x="{wx}" y="{wy}" '
                               f'width="4" height="6" fill="{BLUE_L}" opacity=".7"/>')
        x += bw + 2
        i += 1
    body.append(f'<g fill="#050816">{"".join(bld)}</g>')
    # Latverian castle on the horizon, lit in mystic green
    castle = [(770, 70, 26), (800, 105, 34), (838, 80, 28), (870, 58, 30)]
    parts = []
    for cx, ch, cw in castle:
        top = h - ch
        merlons = ''.join(f'<rect x="{cx + k * 8}" y="{top - 7}" width="5" height="7"/>' for k in range(cw // 8))
        parts.append(f'<rect x="{cx}" y="{top}" width="{cw}" height="{ch}"/>{merlons}')
        parts.append(f'<rect class="pulse" x="{cx + cw / 2 - 3:.0f}" y="{top + 14}" width="6" height="10" rx="3" fill="{DOOM}"/>')
    body.append(f'<circle cx="835" cy="{h - 60}" r="70" fill="url(#glow)" opacity=".6"/>'
                f'<g fill="url(#steel)" stroke="#000" stroke-opacity=".5">{"".join(parts)}</g>')
    # web-line swing across the skyline
    body.append(f'<path class="draw" style="--len:1100" d="M0 80Q300 150 560 40T900 30" fill="none" stroke="{INK}" stroke-opacity=".55" stroke-width="1.5"/>')
    body.append(spider(560, 52, .9, RED))
    body.append(t(30, 40, f'// {PROFILE["username"]} · {PROFILE["location"]}', 12, 'mono muted'))
    stamp = dt.date.today().strftime('%d %b %Y')
    body.append(t(30, 60, f'cards re-spun daily · last {stamp}', 11, 'mono muted'))
    svg('footer', w, h, ''.join(body), 'Night-city skyline with a web line and a green-lit castle. Cards refresh daily.')


def doom_protocol():
    """Hero vs villain: the red-team / blue-team split, Spidey on one side, Doom on the other."""
    w, h = 900, 300
    d = PROFILE['doom']
    body = [frame(w, h, DOOM_D)]
    mid = w / 2 - 4
    # villain half: riveted steel plates
    plates = f'<line x1="{mid}" y1="64" x2="{w - 7}" y2="64"/>'
    plates += ''.join(f'<circle cx="{x}" cy="{y}" r="2.2" fill="{STEEL}" stroke="none"/>'
                      for y in (72, h - 56) for x in range(int(mid) + 40, w - 20, 48))
    body.append(f'<clipPath id="vh"><rect x="{mid}" y="1" width="{w - 7 - mid}" height="{h - 8}" rx="14"/></clipPath>'
                f'<g clip-path="url(#vh)"><rect x="{mid}" y="1" width="{w}" height="{h}" fill="url(#steel)" opacity=".55"/>'
                f'<g stroke="#000" stroke-opacity=".45">{plates}</g></g>')
    body.append(sigil(w - 92, 168, 56, 30))
    body.append(web(1, h - 7, 220, spokes=6, rings=6, a0=-math.pi / 2, a1=0, color=BLUE_L, opacity=.25))
    # the split: a web strand meets a crackle of green energy
    body.append(f'<path class="draw" style="--len:320" d="M{mid} 20L{mid - 10} 90L{mid + 8} 150L{mid - 6} 210L{mid + 4} {h - 50}" '
                f'fill="none" stroke="{DOOM}" stroke-width="2.5"/>')
    body.append(t(30, 46, 'HERO DUTY', 13, 'mono b', extra=f'fill="{BLUE_L}" letter-spacing="3"'))
    body.append(t(mid + 26, 46, 'VILLAIN MINDSET', 13, 'mono b', extra=f'fill="{DOOM}" letter-spacing="3"'))
    for side, x0, items, c in (('hero', 30, d['hero'], BLUE_L), ('villain', mid + 26, d['villain'], DOOM)):
        for i, it in enumerate(items):
            y = 90 + i * 52
            body.append(f'<g class="fade" style="animation-delay:{.4 + i * .3 + (.15 if side == "villain" else 0):.2f}s">'
                        f'{t(x0, y, it["name"], 20, "b")}{t(x0, y + 20, it["desc"], 13, "muted")}</g>')
    body.append(f'<rect x="1" y="{h - 46}" width="{w - 8}" height="30" fill="#000" opacity=".35"/>')
    body.append(t(w / 2, h - 26, d['motto'], 14, 'mono b', 'middle', extra=f'fill="{INK}"'))
    svg('doom-protocol', w, h, ''.join(body),
        'Doom protocol: hero duty (' + ', '.join(i['name'] for i in d['hero']) + ') versus villain mindset ('
        + ', '.join(i['name'] for i in d['villain']) + '). ' + d['motto'])


def github_stats():
    """Avengers assemble: GitHub numbers, one hero colour per tile, plus a language bar."""
    w, h = 900, 268
    path = ROOT / 'data/stats.json'
    st = json.loads(path.read_text()) if path.exists() else {}
    days = load_days() or []
    cur, best = streaks(days) if days else (0, 0)
    langs = st.get('languages') or {}
    tiles = [
        ('PUBLIC REPOS', st.get('public_repos', '—'), CAP_RED, 'CAP'),
        ('CONTRIBUTIONS · 1Y', f'{sum(d["count"] for d in days):,}', RED, 'SPIDEY'),
        ('ACTIVE DAYS', sum(1 for d in days if d['count']), STORM, 'THOR'),
        ('LONGEST STREAK', f'{best}d', GOLD, 'STARK'),
        ('STARS' if st.get('stars') is not None else 'PROJECTS',
         st['stars'] if st.get('stars') is not None else len(PROFILE['projects']), '#ff8a1f', 'STRANGE'),
        ('LANGUAGES', len(langs), DOOM, 'DOOM'),
    ]
    body = [frame(w, h, BLUE)]
    body.append(t(26, 42, 'AVENGERS ASSEMBLE  ·  GITHUB STATS', 13, 'mono b', extra=f'fill="{INK}" letter-spacing="3"'))
    if st.get('followers') is not None:
        body.append(t(w - 30, 42, f'{st["followers"]} followers', 12, 'mono muted', 'end'))
    tw, gap, x0, y0 = 136, 8, 24, 62
    for i, (label, value, c, hero_) in enumerate(tiles):
        x = x0 + i * (tw + gap)
        body.append(f'<g class="fade" style="animation-delay:{.05 + i * .07:.2f}s">'
                    f'<rect x="{x}" y="{y0}" width="{tw}" height="94" rx="10" fill="{PANEL}" stroke="{c}" stroke-opacity=".7"/>'
                    f'<rect x="{x}" y="{y0}" width="{tw}" height="4" rx="2" fill="{c}"/>'
                    f'{t(x + 14, y0 + 26, hero_, 10, "mono b", extra=f"fill=\"{c}\" letter-spacing=\"2\"")}'
                    f'{t(x + 14, y0 + 62, value, 30, "b", extra=f"fill=\"{INK}\"")}'
                    f'{t(x + 14, y0 + 82, label, 10, "mono muted")}</g>')
    # language bar, small languages folded into "Other"
    total = sum(langs.values()) or 1
    palette = {'Java': RED, 'JavaScript': GOLD, 'Python': STORM, 'CSS': '#b58cff', 'HTML': '#ff8a1f',
               'TypeScript': BLUE_L, 'Verilog': DOOM, 'C': SILVER}
    parts, other = [], 0
    for lang, size in sorted(langs.items(), key=lambda kv: -kv[1]):
        if size / total >= .015 and len(parts) < 7:
            parts.append((lang, size))
        else:
            other += size
    if other:
        parts.append(('Other', other))
    bx, by, bw = 24, 194, w - 56
    body.append(t(bx, by - 12, 'TOP LANGUAGES  ·  by code size across my own repos', 11, 'mono muted'))
    body.append(f'<clipPath id="lb"><rect x="{bx}" y="{by}" width="{bw}" height="14" rx="7"/></clipPath>'
                f'<g clip-path="url(#lb)" style="transform-origin:{bx}px 0;animation:grow 1s .2s ease both">')
    x = bx
    for lang, size in parts:
        seg = bw * size / total
        body.append(f'<rect x="{x:.1f}" y="{by}" width="{seg + .5:.1f}" height="14" fill="{palette.get(lang, "#5b6487")}"/>')
        x += seg
    body.append('</g>')
    lx, ly = bx, by + 44
    for lang, size in parts:
        label = f'{lang} {100 * size / total:.1f}%'
        cw = len(label) * 7.4 + 30
        if lx + cw > w - 30:
            lx, ly = bx, ly + 24
        body.append(f'<circle cx="{lx + 6}" cy="{ly - 4}" r="5" fill="{palette.get(lang, "#5b6487")}"/>'
                    + t(lx + 16, ly, label, 12, 'mono'))
        lx += cw
    svg('github-stats', w, h, ''.join(body),
        'GitHub stats: ' + ', '.join(f'{lbl.lower()} {v}' for lbl, v, *_ in tiles) + '. Top languages: '
        + ', '.join(f'{l} {100 * s_ / total:.0f}%' for l, s_ in parts))


def main():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob('*.svg'):
        old.unlink()
    for fn in (hero, about, sense, stack, ironman_web, thor_software, mission_board, web_calendar, project_cards, timeline, certs, contact_cards, footer, doom_protocol, github_stats):
        fn()
    bust_readme_cache()
    print('rendered', len(list(OUT.glob('*.svg'))), 'cards')


def bust_readme_cache():
    """Stamp every card link in the README with a hash of the card's contents.

    GitHub and browsers cache README images by URL, so an updated card can keep
    showing its old version for a while. A ?v=<hash> that changes with the file
    makes each new version a new URL.
    """
    readme = ROOT / 'README.md'
    text = readme.read_text()

    def stamp(m):
        card = OUT / f'{m.group(1)}.svg'
        if not card.exists():
            return m.group(0)
        digest = hashlib.sha1(card.read_bytes()).hexdigest()[:8]
        return f'./cards/{m.group(1)}.svg?v={digest}'

    readme.write_text(re.sub(r'\./cards/([\w-]+)\.svg(?:\?v=\w+)?', stamp, text))


if __name__ == '__main__':
    main()
