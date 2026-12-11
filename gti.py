#!/usr/bin/env python3
"""gti.html: an unlisted view of the Governance Transparency Index (GTI).

Not in the nav, footer or sitemap, and marked noindex. The header search
offers it only when someone types "gti". The scores come from
ThatGuyLLC/governance-transparency-index: CATEGORIES and MONTHLY_SCORES are
read from its generate_governance_index.py as plain literals (parsed, never
executed), and the per-month points and evidence notes from its
data/months.json. If either fetch fails, the bundled copies in data/
(gti-scores.json, gti-months.json) are used instead.
"""

import ast
import html
import json
import os
import re
import urllib.request
from datetime import datetime

from fip_utils import html_escape as esc

REPO = 'ThatGuyLLC/governance-transparency-index'
REPO_URL = f'https://github.com/{REPO}'
SOURCE_URL = f'https://raw.githubusercontent.com/{REPO}/master/generate_governance_index.py'
MONTHS_URL = f'https://raw.githubusercontent.com/{REPO}/master/data/months.json'
FALLBACK = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'gti-scores.json')
MONTHS_FALLBACK = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'gti-months.json')


def _literals(source):
    """CATEGORIES and MONTHLY_SCORES from the generator's source, as plain data."""
    out = {}
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in ('CATEGORIES', 'MONTHLY_SCORES'):
                out[name] = ast.literal_eval(node.value)
    return out


def _valid(d):
    cats, scores = d.get('CATEGORIES'), d.get('MONTHLY_SCORES')
    if not cats or not scores:
        return False
    ids = {c['id'] for c in cats}
    return all(set(v) == ids for v in scores.values()) and abs(sum(c['weight'] for c in cats) - 1) < 1e-6


def load_scores():
    """(data, source label). Live repo first, bundled copy as the fallback."""
    try:
        req = urllib.request.Request(SOURCE_URL, headers={'User-Agent': 'fips-dashboard'})
        with urllib.request.urlopen(req, timeout=20) as r:
            d = _literals(r.read().decode('utf-8'))
        if _valid(d):
            return d, 'live'
        print('GTI: source file did not parse cleanly; using the bundled copy')
    except Exception as e:  # network or parse problem: the page still builds
        print(f'GTI: could not read {SOURCE_URL} ({e}); using the bundled copy')
    with open(FALLBACK, encoding='utf-8') as f:
        return json.load(f), 'bundled'


def load_months():
    """Per-month points, meeting line and evidence notes, keyed 'YYYY-MM'. {} if unavailable."""
    try:
        req = urllib.request.Request(MONTHS_URL, headers={'User-Agent': 'fips-dashboard'})
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.loads(r.read().decode('utf-8'))
        if isinstance(d, dict) and d:
            return d
    except Exception as e:
        print(f'GTI: could not read {MONTHS_URL} ({e}); using the bundled copy')
    try:
        with open(MONTHS_FALLBACK, encoding='utf-8') as f:
            return json.load(f)
    except OSError:
        return {}


def _text(s):
    """Plain text from a note in the source repo: tags dropped, entities decoded, then escaped here."""
    return esc(html.unescape(re.sub(r'<[^>]+>', '', str(s))).strip())


def _link(url):
    """Only plain https links from the source data are rendered as links."""
    return url if isinstance(url, str) and re.match(r'^https://[\w.-]+(/[^\s"<>]*)?$', url) else ''


def _items(d, cat, subs):
    """The linked public items behind one category's points, one collapsible list per sub-metric."""
    rows = []
    for key, c, cap, name in subs:
        if c != cat:
            continue
        its = d['items'].get(key, [])
        pts = (d.get('sub') or {}).get(key, min(len(its), cap))
        found = f' ({len(its)} found)' if len(its) > cap and pts == cap and not str(its[0].get('title', ''))[:1] in '✓✗' else ''
        head = f'{esc(name)}: {pts}/{cap}{found}'
        if not its:
            rows.append(f'<li class="note">{head}</li>')
            continue
        lis = ''.join(
            (f'<li><a href="{esc(_link(i.get("url")))}" target="_blank" rel="noopener">{_text(i.get("title", ""))}</a>'
             if _link(i.get('url')) else f'<li>{_text(i.get("title", ""))}')
            + f' <span class="note">{esc(str(i.get("date", ""))[:10])}</span></li>' for i in its[:15])
        more = f'<li class="note">… and {len(its) - 15} more</li>' if len(its) > 15 else ''
        rows.append(f'<li><details><summary>{head}</summary><ul>{lis}{more}</ul></details></li>')
    return f'<ul>{"".join(rows)}</ul>'


def _breakdown(months, cats, details):
    """Check-my-math cards: points per category, the formula and the evidence note for each month."""
    out = []
    subs = [tuple(x) for x in details.get('_submetrics', [])]
    for m in reversed(months):
        d = details.get(m['month'])
        if not d or 'points' not in d:
            continue
        pts = d['points']
        ex = d.get('excluded') or {}
        maxes = {c['id']: c.get('max') for c in cats}
        if any(not maxes[c['id']] or c['id'] not in pts for c in cats):
            continue
        inc = [c for c in cats if c['id'] not in ex]
        tags = ' · '.join(f'{esc(c["short"])} ' + ('excluded' if c['id'] in ex else f'{pts[c["id"]]}/{maxes[c["id"]]}') for c in cats)
        formula = ' + '.join(f'{c["weight"]:.2f}×({pts[c["id"]]}/{maxes[c["id"]]})' for c in inc)
        if ex:
            formula = f'({formula}) ÷ {sum(c["weight"] for c in inc):.2f}'
        meeting = d.get('meeting', {})
        meet = _text(meeting.get('html', '') if isinstance(meeting, dict) else meeting)
        issue = re.search(r'core-devs/issues/(\d+)', meeting.get('html', '') if isinstance(meeting, dict) else '')
        meet_html = meet + (f' · <a href="https://github.com/filecoin-project/core-devs/issues/{issue.group(1)}" '
                            f'target="_blank" rel="noopener">issue #{issue.group(1)}</a>' if issue else '')
        notes = ''.join(
            f'<li><strong style="color:{esc(c["color"])}">{esc(c["short"])}</strong> '
            + (f'excluded: {_text(ex[c["id"]])}' if c['id'] in ex
               else f'{pts[c["id"]]}/{maxes[c["id"]]}' + (_items(d, c['id'], subs) if d.get('items') else
                                                           f': {_text(d.get("notes", {}).get(c["id"], ""))}')) + '</li>' for c in cats)
        when = _month(m['month']) + (' (to date)' if d.get('partial') else '')
        out.append(f'<details class="call-notes compact"><summary>{esc(when)} — {_pct(m["index"])} '
                   f'<span class="hint" style="font-weight:400">({tags})</span></summary>'
                   f'<div class="note-group"><p class="note">Index = {formula} = {_pct(m["index"])}</p>'
                   f'<p class="note">{meet_html}' + (f' · {int(d["participants"])} people active in FIPs PRs, reviews and Discussions (context, not scored)' if isinstance(d.get('participants'), int) else '')
                   + f'</p><ul>{notes}</ul></div></details>')
    if not out:
        return ''
    return ('<section class="card" id="math"><div class="card-head"><h2>Check the math</h2>'
            '<span class="hint">Every point is a public item; open a month to see and follow the links. Each check is marked ✓ met, ~ partly met or ✗ missed.</span></div>'
            f'<div class="card-body">{"".join(out)}</div></section>')


def _month(key, fmt='%b %Y'):
    return datetime.strptime(key, '%Y-%m').strftime(fmt)


def _pct(x):
    return '—' if x is None else f'{x * 100:.1f}%'


def _avg(vals):
    vals = [v for v in vals if v is not None]
    return sum(vals) / len(vals) if vals else None


def _chart(months, cats):
    """Inline SVG: the index line over the months, with each category as a quiet line."""
    w, h, left, right, top, bottom = 760, 260, 44, 30, 16, 34
    n = len(months)
    if n < 2:
        return ''
    x = lambda i: left + i * (w - left - right) / (n - 1)
    y = lambda v: top + (1 - v) * (h - top - bottom)
    grid = ''.join(
        f'<line x1="{left}" x2="{w - right}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="var(--border)"/>'
        f'<text x="{left - 8}" y="{y(v) + 4:.1f}" text-anchor="end" font-size="11" fill="var(--muted)">{int(v * 100)}%</text>'
        for v in (0, .25, .5, .75, 1))
    step = max(1, -(-n // 12))  # at most about 12 month labels on the axis
    ticks = ''.join(
        f'<text x="{x(i):.1f}" y="{h - 12}" text-anchor="middle" font-size="11" fill="var(--muted)">{esc(_month(m["month"], "%b %y"))}</text>'
        for i, m in enumerate(months) if i % step == 0 or i == n - 1)

    def line(vals, color, width, dash=''):
        # A None (category excluded that month) breaks the line into separate runs.
        d = f' stroke-dasharray="{dash}"' if dash else ''
        runs, run = [], []
        for i, v in enumerate(vals):
            if v is None:
                runs.append(run)
                run = []
            else:
                run.append(f'{x(i):.1f},{y(v):.1f}')
        runs.append(run)
        return ''.join(f'<polyline points="{" ".join(r)}" fill="none" stroke="{color}" stroke-width="{width}"{d} stroke-linejoin="round"/>'
                       for r in runs if len(r) > 1)

    lines = ''.join(line([m['scores'][c['id']] for m in months], c['color'], 1.5, '4 3') for c in cats)
    idx = [m['index'] for m in months]
    dots = ''.join(f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="3.5" fill="var(--link)"><title>{esc(_month(months[i]["month"]))}: {_pct(v)}</title></circle>'
                   for i, v in enumerate(idx))
    legend = ('<p class="note" style="margin-top:8px"><span style="color:var(--link);font-weight:700">&#9679; Index</span>'
              + ''.join(f' &nbsp; <span style="color:{esc(c["color"])}">&#8212; {esc(c["short"])}</span>' for c in cats) + '</p>')
    return (f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Governance index by month">'
            f'{grid}{ticks}{lines}{line(idx, "var(--link)", 3)}{dots}</svg>{legend}')


def gti_page(page):
    data, source = load_scores()
    cats = data['CATEGORIES']
    weights = {c['id']: c['weight'] for c in cats}
    # Same rounding as the source site: ratios to 3 places, then the weighted sum. A None
    # score means the category was excluded that month; the other weights are rescaled.
    def index(v):
        inc = [c for c in v if v[c] is not None]
        return round(sum(round(v[c], 3) * weights[c] for c in inc) / sum(weights[c] for c in inc), 3)
    months = [{'month': k, 'scores': v, 'index': index(v)} for k, v in sorted(data['MONTHLY_SCORES'].items())]
    details = load_months()
    latest = months[-1]
    prev = months[-2] if len(months) > 1 else None

    quarters = {}
    for m in months:
        y, mo = m['month'].split('-')
        quarters.setdefault(f'Q{(int(mo) - 1) // 3 + 1} {y}', []).append(m)

    change = ''
    if prev:
        d = (latest['index'] - prev['index']) * 100
        change = f'{d:+.1f} pts'
    partial = (details.get(latest['month']) or {}).get('partial')
    rolling = sum(m['index'] for m in months[-3:]) / len(months[-3:])
    counts = [('Latest index', _pct(latest['index'])),
              ('3-month average', _pct(rolling)),
              ('Month scored', _month(latest['month']) + (' (to date)' if partial else '')),
              ('Change so far vs prior month' if partial else 'Change vs prior month', change or '—'),
]
    stats = '<section class="stats">' + ''.join(
        f'<div class="stat"><div class="label">{esc(lbl)}</div><div class="value">{esc(v)}</div></div>' for lbl, v in counts) + '</section>'

    intro = ('<section class="card"><div class="card-body" style="padding-top:18px">'
             '<p>The Governance Transparency Index scores how effectively Filecoin governance is run and shown in public each month, in four '
             'weighted categories: governance artifacts, Core Devs transparency, communications and GitHub activity. Every sub-metric measures '
             'timeliness, cadence, coverage or responsiveness rather than volume: decisions recorded correctly within a week, Core Devs held '
             'monthly with an early agenda and prompt notes, an update every week and an announcement for every decision, and new FIP PRs and '
             'Discussions answered within a week. More posts or PRs don\'t raise a score on their own. Each month&rsquo;s breakdown marks every check '
             '✓ met, ~ partly met or ✗ missed, with links, and the method lists what would raise each sub-metric. '
             f'Data, method and the team list come from <a href="{REPO_URL}" target="_blank" rel="noopener">{esc(REPO)}</a>.</p>'
             '<p class="note">This page is unlisted: it isn\'t in the menu and search engines are asked not to index it. '
             'Find it again by typing <strong>gti</strong> in the search box. Anyone with the link can still open it.'
             + (' Scores shown are the bundled copy, because the source repository could not be read during this build.' if source != 'live' else '')
             + '</p></div></section>')

    chart = ('<section class="card" id="trend"><div class="card-head"><h2>Index by month</h2>'
             '<span class="hint">Weighted index (solid) and each category score (dashed), 0 to 100%.</span></div>'
             f'<div class="card-body">{_chart(months, cats)}</div></section>')

    cat_rows = ''.join(
        f'<tr><td><span style="color:{esc(c["color"])};font-weight:700">&#9632;</span> {esc(c["name"])}</td>'
        f'<td>{int(round(c["weight"] * 100))}%</td>'
        f'<td>{"<br>".join(esc(x) for x in c.get("metrics", []))}</td>'
        f'<td>{esc(c.get("denominator", ""))}</td><td>{_pct(latest["scores"][c["id"]]) if latest["scores"][c["id"]] is not None else "excluded"}</td></tr>' for c in cats)
    categories = ('<section class="card" id="categories"><div class="card-head"><h2>Categories and weights</h2>'
                  f'<span class="hint">Latest column is {esc(_month(latest["month"]))}.</span></div>'
                  '<div class="card-body"><div class="table-scroll"><table class="data"><thead><tr>'
                  '<th>Category</th><th>Weight</th><th>What it measures</th><th>Points</th><th>Latest</th>'
                  f'</tr></thead><tbody>{cat_rows}</tbody></table></div></div></section>')

    head = ''.join(f'<th>{esc(c["short"])}</th>' for c in cats)
    mrows = ''.join(
        f'<tr><td>{esc(_month(m["month"]))}</td>' + ''.join(f'<td>{_pct(m["scores"][c["id"]])}</td>' for c in cats)
        + f'<td><strong>{_pct(m["index"])}</strong></td></tr>' for m in reversed(months))
    monthly = ('<section class="card" id="monthly"><div class="card-head"><h2>Monthly scores</h2>'
               '<span class="hint">Each category is the share of its points earned that month; the index is the weighted sum. A dash means the category was excluded that month (a cancelled Core Devs call) and the other weights are rescaled.</span></div>'
               f'<div class="card-body"><div class="table-scroll"><table class="data"><thead><tr><th>Month</th>{head}<th>Index</th></tr></thead>'
               f'<tbody>{mrows}</tbody></table></div></div></section>')

    qrows = ''.join(
        f'<tr><td>{esc(q)}</td>' + ''.join(f'<td>{_pct(_avg([m["scores"][c["id"]] for m in ms]))}</td>' for c in cats)
        + f'<td><strong>{_pct(sum(m["index"] for m in ms) / len(ms))}</strong></td><td>{len(ms)}</td></tr>'
        for q, ms in reversed(list(quarters.items())))
    quarterly = ('<section class="card" id="quarterly"><div class="card-head"><h2>Quarterly averages</h2></div>'
                 f'<div class="card-body"><div class="table-scroll"><table class="data"><thead><tr><th>Quarter</th>{head}<th>Index</th><th>Months</th></tr></thead>'
                 f'<tbody>{qrows}</tbody></table></div></div></section>')

    update = ('<section class="card" id="update"><div class="card-head"><h2>Adding a month</h2></div><div class="card-body">'
              f'<p>In <a href="{REPO_URL}" target="_blank" rel="noopener">{esc(REPO)}</a>, run <code>python3 collect.py</code>, add the team\'s '
              'new Slack posts, blog posts, Implementers calls and any cancelled calls to <code>data/manual.json</code>, then run '
              '<code>python3 generate_governance_index.py</code> and commit. '
              'This page picks up the change on its next rebuild (every 6 hours).</p></div></section>')

    body = '\n'.join(x for x in [stats, intro, chart, categories, monthly, quarterly, _breakdown(months, cats, details), update] if x)
    return page(title='Governance Transparency Index',
                description='Monthly scores for how effectively Filecoin governance is run and shown in public.',
                current='gti', subtitle='How effectively Filecoin governance is run and shown in public, scored monthly.',
                body_html=body, path='gti.html', noindex=True)
