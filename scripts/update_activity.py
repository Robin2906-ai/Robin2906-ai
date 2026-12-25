#!/usr/bin/env python3
"""Render an isometric calendar from GitHub's actual contribution collection."""
import datetime as dt
import html
import json
import math
import os
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
QUERY = '''query($login:String!, $from:DateTime!, $to:DateTime!) {
  user(login:$login) { contributionsCollection(from:$from,to:$to) {
    contributionCalendar { totalContributions weeks { contributionDays { date contributionCount weekday } } }
  } }
}'''


def fetch():
    now = dt.datetime.now(dt.timezone.utc)
    start = now - dt.timedelta(days=364)
    token = os.environ['GITHUB_TOKEN']
    payload = {'query': QUERY, 'variables': {'login': os.environ.get('PROFILE_LOGIN', 'Robin2906-ai'),
                  'from': start.replace(hour=0, minute=0, second=0, microsecond=0).isoformat(),
                  'to': now.isoformat()}}
    request = urllib.request.Request('https://api.github.com/graphql',
        data=json.dumps(payload).encode(), headers={'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json', 'User-Agent': 'profile-observatory'})
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get('errors') or not result.get('data', {}).get('user'):
        raise RuntimeError('GitHub contribution query failed: ' + str(result.get('errors', 'user missing')))
    return result['data']['user']['contributionsCollection']['contributionCalendar']


def render(calendar):
    days = [(week_index, day) for week_index, week in enumerate(calendar['weeks']) for day in week['contributionDays']]
    if not days:
        raise ValueError('GitHub returned an empty calendar; retaining previous image.')
    max_count = max(d['contributionCount'] for _, d in days)
    active = sum(d['contributionCount'] > 0 for _, d in days)
    total = calendar['totalContributions']
    esc = lambda s: html.escape(str(s))
    dates = sorted(d['date'] for _, d in days)
    date_range = f'{dates[0]} — {dates[-1]}'
    blocks = []
    for w, day in days:
        d = day['weekday']; n = day['contributionCount']
        x = 56 + w * 15.9 + d * 8.0
        y = 222 - w * 1.65 + d * 6.8
        h = 2 if not n else 6 + 49 * math.sqrt(n / max(max_count, 1))
        verts = [(x,y),(x+12.5,y-1.3),(x+18.7,y+3.8),(x+6.2,y+5.1)]
        a,b,c,e = verts
        A,B,C,E = [(px,py-h) for px,py in verts]
        if n == 0: top, front, right = '#20344e','#15253b','#182c45'
        elif n / max_count < .25: top, front, right = '#55badc','#28678f','#3556a3'
        elif n / max_count < .6: top, front, right = '#62d8ef','#2d8ab5','#5567be'
        else: top, front, right = '#b2a1ff','#5e55b5','#7260ca'
        def poly(points, fill):
            return f'<polygon points="{" ".join(f"{px:.1f},{py:.1f}" for px,py in points)}" fill="{fill}" stroke="#111c34" stroke-width=".45"/>'
        shape = f'<g><title>{esc(day["date"])}: {n} contributions</title>{poly([E,C,c,e],front)}{poly([B,C,c,b],right)}{poly([A,B,C,E],top)}</g>'
        blocks.append((y, x, shape))
    ordered = ''.join(v[2] for v in sorted(blocks))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="320" viewBox="0 0 1000 320" role="img" aria-labelledby="title desc">
<title id="title">Contribution observatory — {total} GitHub contributions across {active} active days</title><desc id="desc">Actual daily GitHub contributions rendered as an isometric skyline; taller columns mean more contributions.</desc>
<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#0a1426"/><stop offset="1" stop-color="#17142e"/></linearGradient></defs>
<rect x="1" y="1" width="998" height="318" rx="20" fill="url(#bg)" stroke="#34445f"/>
<g font-family="system-ui,-apple-system,Segoe UI,sans-serif"><text x="33" y="41" fill="#eff5ff" font-size="23" font-weight="650">Contribution observatory</text><text x="34" y="64" fill="#94a9c5" font-size="13">{esc(date_range)}</text>
<text x="642" y="39" fill="#b2a1ff" font-size="25" font-weight="700">{total:,}</text><text x="642" y="60" fill="#9fb2ca" font-size="12">contributions</text><text x="795" y="39" fill="#62d8ef" font-size="25" font-weight="700">{active}</text><text x="795" y="60" fill="#9fb2ca" font-size="12">active days</text><text x="908" y="39" fill="#e2d9ff" font-size="25" font-weight="700">{max_count}</text><text x="908" y="60" fill="#9fb2ca" font-size="12">peak day</text></g>
<path d="M43 222 886 135 956 184 112 273Z" fill="#101e34" stroke="#314866"/>
{ordered}
<path d="M112 278 956 191" stroke="#516481" stroke-dasharray="3 6" opacity=".55"/>
<g font-family="system-ui,sans-serif" font-size="12" fill="#a2b3c9"><text x="34" y="297">Earlier</text><text x="964" y="297" text-anchor="end">Recent</text><text x="363" y="297">Less</text><rect x="400" y="286" width="13" height="13" rx="2" fill="#20344e"/><rect x="418" y="286" width="13" height="13" rx="2" fill="#55badc"/><rect x="436" y="286" width="13" height="13" rx="2" fill="#62d8ef"/><rect x="454" y="286" width="13" height="13" rx="2" fill="#b2a1ff"/><text x="477" y="297">More</text></g>
</svg>'''


if __name__ == '__main__':
    svg = render(fetch())
    target = ROOT / 'assets' / 'activity.svg'
    target.write_text(svg, encoding='utf-8')
