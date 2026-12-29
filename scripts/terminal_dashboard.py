"""Code-native SVG terminal animation; the portrait is a grid of text glyphs."""
import html
import json
from itertools import groupby
from pathlib import Path


def typing_roles(roles):
    """Synchronized reveal, hold, erase, and cursor motion inside an SVG image."""
    if not roles:
        return ''
    duration = len(roles) * 5
    active_end = 100 / len(roles)
    styles = [f'''
    .role-line {{opacity:0; animation:role-window {duration}s step-end infinite}}
    .role-mask {{width:0; animation:role-type {duration}s steps(var(--letters),end) infinite}}
    .role-travel {{animation:role-travel {duration}s steps(var(--letters),end) infinite}}
    @keyframes role-window {{0% {{opacity:1}} {active_end:.6f}%,100% {{opacity:0}}}}
    @keyframes role-type {{0% {{width:0}} {active_end*.40:.6f}%,{active_end*.70:.6f}% {{width:var(--extent)}} {active_end*.92:.6f}%,100% {{width:0}}}}
    @keyframes role-travel {{0% {{transform:translateX(0)}} {active_end*.40:.6f}%,{active_end*.70:.6f}% {{transform:translateX(var(--extent))}} {active_end*.92:.6f}%,100% {{transform:translateX(0)}}}}
''']
    groups = []
    for i, role in enumerate(roles):
        size = min(23, 460 / max(len(role)*.6, 1))
        width = len(role)*size*.6
        styles.append(f'.role-{i}, .role-{i} .role-mask, .role-{i} .role-travel {{animation-delay:{i*5-2.1}s}}')
        groups.append(f'''<g class="role-line role-{i}" style="--extent:{width:.2f}px;--letters:{max(len(role),1)}">
          <defs><clipPath id="role-clip-{i}"><rect class="role-mask" x="435" y="39" width="{width:.2f}" height="35"/></clipPath></defs>
          <text x="435" y="65" fill="#75f4d5" font-size="{size:.2f}" textLength="{width:.2f}" lengthAdjust="spacingAndGlyphs" clip-path="url(#role-clip-{i})">{html.escape(role)}</text>
          <g class="role-travel"><rect class="caret" x="438" y="45" width="10" height="24" fill="#52efc6"/></g>
        </g>''')
    styles.append('''@media(prefers-reduced-motion:reduce){
      .role-line,.role-mask,.role-travel{animation:none!important}
      .role-line{opacity:0}.role-0{opacity:1}
      .role-mask{width:var(--extent)}
      .role-travel{transform:translateX(var(--extent))}
    }''')
    return ('<style>' + ''.join(styles) + '</style>'
            + '<text x="400" y="65" fill="#52efc6" font-size="23">&gt;</text>'
            + ''.join(groups))


def render(config, stats, assets):

    name = html.escape(config['name'])
    handle = html.escape(config['username'])
    lines = (assets / 'portrait.txt').read_text().splitlines() if config.get('photo') else []
    parts = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 328" width="960" height="328" role="img">
    <defs>
      <radialGradient id="sky" cx="79%" cy="48%" r="76%">
        <stop stop-color="#10463f"/><stop offset=".45" stop-color="#0c2331"/><stop offset="1" stop-color="#080f1c"/>
      </radialGradient>
      <pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="#8ad8f5" opacity=".2"/></pattern>
      <clipPath id="frame"><rect width="960" height="328" rx="20"/></clipPath>
      <clipPath id="portrait"><rect class="reveal" x="30" y="154" width="288" height="272"/></clipPath>
      <clipPath id="disc"><circle cx="760" cy="164" r="136"/></clipPath>
    </defs>
    <style>
      text{font-family:Consolas,monospace}
      .caret{animation:blink 1s steps(2,start) infinite}
      @keyframes blink{to{opacity:0}}
      .reveal{animation:scan 12s steps(112) infinite}
      @keyframes scan{0%,72%,100%{height:272px}73%{height:0}}
      @media(prefers-reduced-motion:reduce){.caret,.reveal{animation:none}}
    </style>
    <g clip-path="url(#frame)">
    <rect width="960" height="328" fill="url(#sky)"/>
    <rect x="480" width="480" height="328" fill="url(#grid)"/>
    <g fill="none" stroke="#68f5dd">
      <circle cx="760" cy="164" r="195" opacity=".15"/>
      <circle cx="760" cy="164" r="154" opacity=".4" stroke-dasharray="1 6" stroke-width="3"/>
      <circle cx="760" cy="164" r="137" opacity=".65" fill="#06121d"/>
      <path d="M606 164a154 154 0 0 1 70-129M914 164a154 154 0 0 1-70 129" stroke-width="2"/>
    </g>
    <g fill="#72fadc"><circle cx="606" cy="164" r="4"/><circle cx="914" cy="164" r="4"/><circle cx="55" cy="56" r="5"/></g>
''', f'<text x="72" y="62" fill="#a9c3d7" font-size="17">@{handle}</text>',
    f'<text x="46" y="152" style="font-family:Segoe UI,Arial,sans-serif" font-weight="700" font-size="{min(78,850/max(len(name),1))}" letter-spacing="-3" fill="#f5faff">{name}</text>',
    '<g transform="translate(-350 141)">', typing_roles(config['roles']), '</g>',
    '<path d="M51 244H519" stroke="#244055"/>',
    f'<text x="51" y="282" fill="#a9c3d7" font-size="17">{html.escape(config["focus"])}</text>',
    '<g clip-path="url(#disc)"><g transform="translate(572 -143) scale(1.08)">']
    tone_path = assets / 'portrait-tones.json'
    tones = json.loads(tone_path.read_text()) if tone_path.exists() else []
    cell_width = 286 / max((len(line) for line in lines), default=144)
    line_height = 264 / max(len(lines), 1)
    parts.append(f'<g clip-path="url(#portrait)" font-size="{cell_width/0.6:.3f}" xml:space="preserve">')
    for i, line in enumerate(lines):
        shades = tones[i] if i < len(tones) and len(tones[i]) == len(line) else 'f' * len(line)
        for shade, run in groupby(enumerate(shades), key=lambda item: item[1]):
            indexes = [index for index, _ in run]
            segment = line[indexes[0]:indexes[-1]+1]
            if not segment.strip():
                continue
            brightness = int(shade, 16) / 15
            color = '#%02x%02x%02x' % (int(18+105*brightness), int(94+161*brightness), int(85+150*brightness))
            parts.append(f'<text x="{30+indexes[0]*cell_width:.3f}" y="{158+i*line_height:.3f}" fill="{color}" textLength="{len(segment)*cell_width:.3f}" lengthAdjust="spacingAndGlyphs">{html.escape(segment)}</text>')
    parts.append('</g>')
    parts.append('</g></g></g></svg>')
    (assets / 'terminal.svg').write_text('\n'.join(parts), encoding='utf-8')
