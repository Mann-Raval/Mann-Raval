"""Render repository-owned cards with explicit scopes and no synthetic ranks."""
from collections import Counter

from html import escape

COLORS = ['#876b97', '#99654e', '#b87552', '#5e7772', '#a4747f', '#59475d']
LANGUAGE_COLORS = {'Jupyter Notebook': '#876b97', 'JavaScript': '#c79d48', 'Python': '#788046',
                   'TypeScript': '#b87552', 'CSS': '#5e7772', 'HTML': '#a4747f'}


def text(x, y, value, size=16, color='#e9decd', anchor='start', weight=400):
    return f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}">{escape(str(value))}</text>'


def card(x, y, w, h, fill='#352a40', border='#59475d'):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{fill}" stroke="{border}"/>'


def top_values(values, limit=5):
    items = sorted(values.items(), key=lambda item: (-item[1], item[0]))
    if len(items) > limit:
        items = items[:limit] + [('Other', sum(value for _, value in items[limit:]))]
    return items


def render_stats_dashboard(config, stats, assets):
    s = stats or {}
    a = s.get('contributions', {})
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="652" viewBox="0 0 960 652" role="img" aria-labelledby="title desc">',
             '<title id="title">GitHub activity dashboard</title>',
             '<desc id="desc">Public repository statistics, languages by code size, contribution streaks, monthly contributions and languages by repository count. Streaks and activity cover the displayed calendar period.</desc>',
             '<style>text{font-family:Segoe UI,Arial,sans-serif}</style>']
    parts += [card(1, 1, 958, 202),
              text(32, 38, 'CONTRIBUTIONS', 15, '#e5cdee', weight=600),
              text(32, 108, a.get('total', '—'), 57, '#fff4df', weight=700),
              text(32, 146, f"{a.get('start','—')}   /   {a.get('end','—')}", 15),
              text(32, 177, f"{s.get('repos','—')} public repos    ·    {s.get('followers','—')} followers    ·    {s.get('stars','—')} stars", 14),
              '<path d="M414 35V169 M708 35V169" stroke="#705b71"/>',
              '<g transform="translate(80 -215)">',
              '<circle cx="480" cy="302" r="44" fill="none" stroke="#e9a571" stroke-width="5"/>',
              '<rect x="464" y="242" width="32" height="27" fill="#352a40"/>',
              '<path d="M480 242 C484 249 479 251 483 255 C486 253 487 250 487 248 C494 255 491 266 481 267 C470 268 467 257 474 250 C473 255 476 257 478 254 C481 250 478 247 480 242 Z" fill="none" stroke="#e9a571" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>',
              text(480, 314, a.get('current', '—'), 34, '#fff4df', 'middle', 700),
              text(480, 383, 'Current streak · days', 17, '#f1ba86', 'middle', 600),
              '</g>', text(833, 108, a.get('longest', '—'), 49, '#cbd39b', 'middle', 700),
              text(833, 168, 'Best in period · days', 17, '#e5dbca', 'middle'),
              card(485, 217, 474, 206, '#f8efdd', '#ddcfb7'), '<g transform="translate(0 216)">']
    parts.append(text(509, 33, 'Languages by code size', 21, '#47364e', weight=600))
    langs = top_values(s.get('language_bytes', {}))
    total = sum(n for _, n in langs)
    x = 509
    for i, (name, count) in enumerate(langs):
        color = LANGUAGE_COLORS.get(name, COLORS[i])
        percentage = '<0.1%' if 0 < count/total < .001 else f'{count/total:.1%}'
        width = 426 * count / total
        parts.append(f'<rect x="{x:.2f}" y="55" width="{width:.2f}" height="9" fill="{color}"/>')
        x += width
        px, py = 509 + (i % 2)*219, 91 + (i//2)*30
        parts += [f'<circle cx="{px+4}" cy="{py-5}" r="4" fill="{color}"/>',
                  text(px+15, py, f'{name} {percentage}', 14, '#423640')]
    parts.append(text(509, 189, 'GitHub Linguist · original public repos', 13, '#675448'))
    if not langs:
        parts.append(text(509, 105, 'Refresh to load language data.', 16))

    parts += ['</g>', card(1, 217, 474, 206, '#f8efdd', '#ddcfb7'), '<g transform="translate(0 -473)">',
              text(25, 724, 'Languages by repository', 21, '#47364e', weight=600)]
    counts = top_values(s.get('languages', {}))
    count_total = sum(n for _, n in counts)
    offset = 0
    for i, (name, count) in enumerate(counts):
        color = LANGUAGE_COLORS.get(name, COLORS[i])
        portion = count/count_total*100
        parts += [f'<circle cx="365" cy="805" r="49" pathLength="100" fill="none" stroke="{color}" stroke-width="23" stroke-dasharray="{portion:.4f} {100-portion:.4f}" stroke-dashoffset="{-offset:.4f}" transform="rotate(-90 365 805)"/>',
                  f'<rect x="25" y="{746+i*20}" width="10" height="10" fill="{color}"/>',
                  text(43, 756+i*20, f'{name} · {count}', 15, '#423640')]
        offset += portion
    parts += ['</g>', card(1, 437, 958, 214, '#40332e', '#59453b'),
              text(25, 473, 'Monthly contributions', 21, '#fff4df', weight=600)]
    days = a.get('days', [])
    monthly = Counter()
    for day in days:
        monthly[day['date'][:7]] += day['count']
    months = sorted(monthly)
    peak = max(monthly.values(), default=0) or 1
    points = [(40 + i*870/max(len(months)-1, 1), 607-monthly[m]*125/peak) for i, m in enumerate(months)]
    for fraction in [0, .5, 1]:
        y = 607 - fraction*125
        parts += [f'<path d="M40 {y}H910" stroke="#65564c"/>', text(918, y+4, round(peak*fraction), 12, '#e9decd')]
    if points:
        path = ' '.join(f'{x:.2f},{y:.2f}' for x, y in points)
        parts += [f'<polygon points="40,607 {path} {points[-1][0]:.2f},607" fill="#bbc180" fill-opacity="0.78"/>',
                  f'<polyline points="{path}" fill="none" stroke="#d5db9b" stroke-width="2"/>']
        for i, month in enumerate(months):
            if i % 3 == 0 or i == len(months)-1:
                parts.append(text(points[i][0], 632, month[2:], 13, '#e9decd', 'middle'))
    else:
        parts.append(text(405, 550, 'Refresh to load contribution history.', 16))

    parts.append('</svg>')
    (assets / 'dashboard.svg').write_text('\n'.join(parts), encoding='utf-8')
