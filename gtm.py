#!/usr/bin/env python3
"""gtm.html: an unlisted view of Service Orchestrator performance under Solstice (FIP-0118).

Not in the nav, footer or sitemap, and marked noindex. The header search offers
it only when someone types "gtm" (or "orchestrator" / "solstice").

Read-only. Every source is a public GET; nothing is ever sent to a chain, a
contract, an indexer or a repository:

- the Solstice watchtower's public record (FilOzone/solstice-watchtower, `data`
  branch): SRA, SWA and f02 events, claims and wallet balances;
- the FPV reference indexer (fidlabs/fpv-indexer public instance): quarters,
  payments on registered pairs, quarterly volume, postings and the gate target;
- the Solstice governance repository (filecoin-project/solstice-governance,
  `launch` branch, the post-activation default): the Orchestrator registry,
  the quarterly report index and each filed report.

FIP-0118's fixed values are written here with their section numbers. If the
indexer can't be read during a build, the bundled copy in data/gtm-sources.json
is used and the page says so; a GitHub source that can't be read leaves its
section empty, also noted on the page.
"""

import html
import json
import os
import re
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from fip_utils import html_escape as esc

HERE = os.path.dirname(os.path.abspath(__file__))
FALLBACK = os.path.join(HERE, 'data', 'gtm-sources.json')
WATCH_REPO = 'FilOzone/solstice-watchtower'
WATCH = f'https://raw.githubusercontent.com/{WATCH_REPO}/data/mainnet/'
WATCH_CONFIG = f'https://raw.githubusercontent.com/{WATCH_REPO}/main/config/mainnet.json'
GOV_REPO = 'filecoin-project/solstice-governance'
GOV_BRANCH = 'launch'
GOV = f'https://raw.githubusercontent.com/{GOV_REPO}/{GOV_BRANCH}/'
GOV_URL = f'https://github.com/{GOV_REPO}/blob/{GOV_BRANCH}/'
INDEXER = 'https://fpvindexer.fidl.tech'
FIP = 'https://github.com/filecoin-project/FIPs/blob/master/FIPS/fip-0118.md'
FILFOX_TX = 'https://filfox.info/en/message/'
UA = {'User-Agent': 'fips-dashboard (read-only)'}

# FIP-0118 fixed values (Sections 3.1.1 and 3.2); mainnet deployment.
GENESIS = 1598306400
EPOCH_S = 30
ACTIVATION = 6470280            # §3.2, 2026-10-19 13:00 UTC
EPOCHS_PER_QUARTER = 262974     # §3.2
POST_PERIOD = 8640              # §3.2, 3 days
VERIFICATION_WINDOW = 20160     # §3.2, 7 days
REPORT_DAYS = 7                 # governance repo §4.1: report due 7 days after the window closes
RESPONSE_DAYS = 7               # governance repo §3: response window
GATE_ENTRY, GATE_RATIO = 3500, 2.7   # §3.1.1: ComputeTarget(steps) = 3,500 x 2.7^steps
ADDR = re.compile(r'0x[0-9a-fA-F]{40}')


def _get(url, as_json=True, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read().decode('utf-8')
    return json.loads(body) if as_json else body


def _slim(records):
    """Events, messages and the payout-wallet balance reads; the rest of the record isn't used."""
    keep = []
    for r in records:
        if r.get('kind') in ('event', 'message') or 'initialOrchestrator' in r.get('name', ''):
            keep.append({k: v for k, v in r.items() if k != 'raw'})
    return keep


def fetch_sources():
    """Every source, keyed; anything that fails comes from the bundled copy."""
    try:
        with open(FALLBACK, encoding='utf-8') as f:
            bundled = json.load(f)
    except (OSError, ValueError):
        bundled = {}
    out, missed = {}, []

    def take(key, fn):
        try:
            out[key] = fn()
        except Exception as e:  # network or parse problem: the page still builds
            print(f'GTM: could not read {key} ({e}); using the bundled copy')
            missed.append(key)
            out[key] = bundled.get(key)

    take('watch_status', lambda: _get(WATCH + 'status.json'))
    take('watch_records', lambda: _slim([json.loads(l) for l in _get(WATCH + 'records.jsonl', False).splitlines() if l.strip()]))
    take('watch_config', lambda: _get(WATCH_CONFIG))
    take('gov_registry', lambda: _get(GOV + 'docs/05-orchestrator-registry.md', False))
    take('gov_reports', lambda: _get(GOV + 'docs/06-quarterly-reports.md', False))
    take('idx_quarters', lambda: _get(INDEXER + '/quarters'))
    take('idx_orchestrators', lambda: _get(INDEXER + '/service-orchestrators'))
    take('idx_gate', lambda: _get(INDEXER + '/gate/target'))
    take('idx_status', lambda: _get(INDEXER + '/status'))

    def per_orch():
        res = {}
        quarters = out.get('idx_quarters') or []
        for o in out.get('idx_orchestrators') or []:
            oid = o['id']
            pays, page, pages = [], 1, 1
            while page <= pages and page <= 50:
                j = _get(f'{INDEXER}/payments?serviceOrchestrator={oid}&limit=100&page={page}&sort=epoch')
                pays += [{k: p.get(k) for k in ('epoch', 'transactionHash', 'railId', 'payer', 'payee', 'operator',
                                                 'tokenSymbol', 'totalAmount', 'filecoinPayContractWhitelisted',
                                                 'tokenWhitelisted', 'serviceOrchestrator')}
                         | {'q': (p.get('quarter') or {}).get('q')} for p in j['data']]
                pages, page = int(j['pagination']['pagesCount']), page + 1
            vols = {str(q['q']): {k: v for k, v in _get(f'{INDEXER}/volume/{q["q"]}/{oid}').items() if k != 'pricingPeriods'}
                    for q in quarters}
            res[oid] = {'payments': pays, 'volume': vols}
        return res

    take('idx_per_orch', per_orch)
    take('idx_postings', lambda: {str(q['q']): _get(f'{INDEXER}/quarters/{q["q"]}/postings') for q in out.get('idx_quarters') or []})

    def reports():
        res = {}
        for name, href in re.findall(r'\[([^\]]+)\]\((quarterly-reports/[^)]+\.md)\)', out.get('gov_reports') or ''):
            res[href] = _get(GOV + 'docs/' + href, False)
        return res

    take('gov_report_texts', reports)
    out['_fetched'] = datetime.now(timezone.utc).isoformat(timespec='minutes')
    return out, missed


# ----------------------------------------------------------------------------- time

def epoch_dt(e):
    return datetime.fromtimestamp(GENESIS + int(e) * EPOCH_S, tz=timezone.utc)


def qstart(q):
    return ACTIVATION + (q - 1) * EPOCHS_PER_QUARTER


def fmt_d(dt):
    return dt.strftime('%b %-d, %Y')


def fmt_usd(x):
    return f'${x:,.0f}' if abs(x) >= 100 else f'${x:,.2f}'


def fmt_fil(x):
    return f'{x:,.0f} FIL' if abs(x) >= 100 else f'{x:,.2f} FIL'


def short(a):
    return a[:6] + '…' + a[-4:] if a and len(a) > 12 else (a or '')


# ----------------------------------------------------------------------------- model

def build(src):
    status = src.get('watch_status') or {}
    records = src.get('watch_records') or []
    config = src.get('watch_config') or {}
    now_epoch = int(status.get('lastEpoch') or (src.get('idx_status') or {}).get('indexedUpTo') or ACTIVATION)
    now = epoch_dt(now_epoch)
    q_now = (now_epoch - ACTIVATION) // EPOCHS_PER_QUARTER + 1
    owners = {v.lower() for v in (config.get('owners') or {}).values()}

    # Registry rows from the governance repo (the human-readable view).
    reg = {}
    for line in (src.get('gov_registry') or '').splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) >= 8 and ADDR.fullmatch(cells[2] or ''):
            pairs = re.findall(r'\((0x[0-9a-fA-F]{40}),\s*(0x[0-9a-fA-F]{40})\)', cells[7])
            reg[cells[2].lower()] = {'name': cells[1], 'wallet': cells[3], 'status': cells[4],
                                     'pairs': {(p.lower(), o.lower()) for p, o in pairs}}
    # Report index rows.
    filed = []
    for line in (src.get('gov_reports') or '').splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        m = re.search(r'\((quarterly-reports/[^)]+)\)', line)
        if len(cells) >= 6 and m:
            filed.append({'quarter': cells[0], 'orch': cells[1], 'href': m.group(1), 'date': cells[4], 'status': cells[5]})

    # On-chain events from the watchtower record.
    ev = [r for r in records if r.get('kind') in ('event', 'message')]
    bindings, binding_log = {}, []
    for r in sorted(ev, key=lambda r: r['epoch']):
        f = r.get('fields') or {}
        if r['source'] == 'SRA' and r['kind'] == 'event' and r['name'] in ('BindingDeclared', 'BindingCanceled', 'BindingReassigned'):
            key = (f['payer'].lower(), f['operator'].lower())
            if r['name'] == 'BindingCanceled':
                bindings.pop(key, None)
            else:
                bindings[key] = f['orchestrator'].lower()
            binding_log.append({'when': r['time'][:10], 'epoch': r['epoch'], 'name': r['name'], 'payer': key[0],
                                'operator': key[1], 'orch': f['orchestrator'].lower(), 'tx': r.get('tx') or ''})
    claims = [r for r in ev if r['source'] == 'f02' and r['kind'] == 'event' and r['name'] == 'claim-payout']
    claim_msgs = [r for r in ev if r['source'] == 'f02' and r['kind'] == 'message' and r['name'] == 'Claim']
    gov_actions = [r for r in ev if r['source'] in ('SRA', 'SWA') and r['kind'] == 'message'
                   and r['name'] not in ('registerPairs', 'postVolume', 'cancelBinding', 'submitShares', 'quarterlyGateCheck')]
    balances = [(r['epoch'], int(r['fields']['attoFil']) / 1e18) for r in records
                if r.get('source') == 'balance' and 'initialOrchestrator' in r.get('name', '')]
    streams = {}
    try:
        streams = json.loads((status.get('reads') or {}).get('f02 streams', '{}'))
    except ValueError:
        pass
    w2 = None
    for s in streams.get('streams', []):
        if s.get('id') == 2:
            w = s['weight']
            v = int(w['vStart']) + int(w['slope']) * (now_epoch - int(w['tStart']))
            w2 = max(int(w['floor']), min(int(w['cap']), v)) / 1e18

    orchs = []
    for o in src.get('idx_orchestrators') or []:
        oid = o['id'].lower()
        per = (src.get('idx_per_orch') or {}).get(o['id']) or (src.get('idx_per_orch') or {}).get(oid) or {}
        period = (o.get('admissionPeriods') or [{}])[-1]
        wallet = (period.get('wallet') or oid).lower()
        r = reg.get(oid, {})
        name = r.get('name') or short(oid)
        report_rows = [f for f in filed if f['href'] and (src.get('gov_report_texts') or {}).get(f['href'], '').lower().count(oid)]
        texts = ' '.join((src.get('gov_report_texts') or {}).get(f['href'], '') for f in report_rows) + ' ' + (src.get('gov_registry') or '')
        nm = re.search(r'Service Orchestrator(?: Name)?\s*\|\s*([^|\n]+)', texts)
        if nm:
            name = nm.group(1).strip().strip('*')
        pays = per.get('payments') or []
        on_chain = {k for k, v in bindings.items() if v == oid}
        orchs.append({'id': oid, 'wallet': wallet, 'name': name, 'registry': r, 'reports': report_rows, 'texts': texts,
                      'payments': pays, 'volume': per.get('volume') or {}, 'bindings': on_chain,
                      'admitted_epoch': period.get('admissionEpoch'), 'removed': period.get('removalEpoch')})

    return {'now_epoch': now_epoch, 'now': now, 'q_now': q_now, 'owners': owners, 'orchs': orchs,
            'binding_log': binding_log, 'claims': claims, 'claim_msgs': claim_msgs, 'gov_actions': gov_actions,
            'balances': balances, 'w2': w2, 'gate': src.get('idx_gate') or {}, 'postings': src.get('idx_postings') or {},
            'config': config, 'fetched': src.get('_fetched')}


# ----------------------------------------------------------------------------- checks

OK, WARN, MISS, NEXT = 'ok', 'warn', 'miss', 'next'
PILL = {OK: ('approved', 'Met'), WARN: ('waiting', 'Review'), MISS: ('changes', 'Missing'), NEXT: ('est', 'Upcoming')}


def _gov(path, anchor=''):
    return f'{GOV_URL}{path}' + (f'#{anchor}' if anchor else '')


def checks(m, o):
    out = []
    add = lambda state, title, ref, ref_url, detail: out.append(
        {'state': state, 'title': title, 'ref': ref, 'ref_url': ref_url, 'detail': detail})
    act = fmt_d(epoch_dt(ACTIVATION))
    # 1. Activation disclosure
    rep = next((r for r in o['reports'] if 'activation' in r['quarter'].lower()), None)
    seated = o['admitted_epoch'] and int(o['admitted_epoch']) < ACTIVATION
    if seated:
        add(OK if rep else MISS, 'Activation disclosure published', 'FIP-0118 §4.2; governance §5.4',
            f'{FIP}#42-governance-tiers-and-powers',
            f'Filed {esc(rep["date"])}: <a href="{esc(_gov("docs/" + rep["href"]))}" target="_blank" rel="noopener">report</a>'
            if rep else f'No activation disclosure found in the report index (due on activation, {act}).')
    # 2. Contact, recovery contact, claim keeper
    t = o['texts']
    email = re.search(r'[\w.+-]+@[\w-]+\.[\w.]+', t)
    add(OK if email else MISS, 'Contact in the declaration', 'Governance §3.1 policy 6, §5.3',
        _gov('docs/05-orchestrator-registry.md', '53-per-orchestrator-entry-template'),
        f'{esc(email.group(0))}' if email else 'No role contact address found.')
    rec = next((x for x in re.findall(r'recovery contact\s*[|:*]+\s*([^|\n]+)', t, re.I) if '@' in x), None)
    add(OK if rec else MISS, 'Recovery contact in the declaration', 'Governance §5.3',
        _gov('docs/05-orchestrator-registry.md', '53-per-orchestrator-entry-template'),
        esc(rec.strip()) if rec else 'Not found in the registry entry or the filed reports. The template asks for a second role address.')
    if o['wallet'].startswith('0x'):
        keeper = re.search(r'claim keeper[^|\n]*\|\s*`?(f1[a-z0-9]+)', t, re.I)
        senders = sorted({c.get('from') for c in m['claim_msgs'] if c.get('from')})
        labels = {v: k for k, v in (m['config'].get('wallets') or {}).items()}
        who = ', '.join(f'{esc(s)}' + (f' ({esc(labels[s])})' if s in labels else '') for s in senders) or 'none yet'
        add(OK if keeper else MISS, 'f1 claim keeper named (payout wallet is an EVM address)', 'Governance §3.2.4, §5.3',
            _gov('docs/03-orchestrator-operational-guidelines.md', '32-orchestrators-tasks-and-actions'),
            (f'Named: {esc(keeper.group(1))}. ' if keeper else 'Not named. ')
            + f'{len(m["claim_msgs"])} Claim messages so far, sent by {who}.')
    # 3. Registry matches the chain
    listed = o['registry'].get('pairs') or set()
    extra, missing = listed - o['bindings'], o['bindings'] - listed
    fmt = lambda ps: ', '.join(f'({short(p)}, {short(q)})' for p, q in sorted(ps))
    add(OK if not extra and not missing else MISS, 'Registered pairs in the registry match the chain', 'Governance §3.1 policy 6, §5.1',
        _gov('docs/05-orchestrator-registry.md', '51-admitted-orchestrators'),
        'Registry and on-chain bindings agree.' if not extra and not missing else
        (f'Listed but not bound on chain: {fmt(extra)}. ' if extra else '') + (f'Bound on chain but not listed: {fmt(missing)}.' if missing else ''))
    # 4. Pair independence
    selfp = [p for p in o['bindings'] if p[0] == p[1]]
    add(WARN if selfp else OK, 'Pairs reviewed for common control', 'Governance §3.4.1 checklist',
        _gov('docs/03-orchestrator-operational-guidelines.md', '341--every-new-client--deal'),
        (f'{fmt(selfp)}: payer and operator are the same address. Allowed, but the checklist asks for a common-control check; '
         'a note in the declaration would settle it.') if selfp else 'No pair has the same payer and operator.')
    # 5. Separation from governance
    clash = {o['id'], o['wallet']} & m['owners']
    add(MISS if clash else OK, 'Not a governance multisig or key holder', 'FIP-0118 §4.2; governance §3.1 policy 8',
        f'{FIP}#42-governance-tiers-and-powers',
        'Identity and payout wallet are not among the four SWA and SRA multisigs.' if not clash else f'Overlap: {esc(", ".join(clash))}')
    # 6. Admitted rails only
    off = [p for p in o['payments'] if not (p.get('filecoinPayContractWhitelisted') and p.get('tokenWhitelisted'))]
    add(OK if not off else WARN, 'Volume settles on admitted rails and tokens', 'FIP-0118 §2.3; governance §3.1 policy 2',
        _gov('docs/03-orchestrator-operational-guidelines.md', '31-policies'),
        f'All {len(o["payments"])} settlements on registered pairs used an admitted Filecoin Pay contract and token.' if not off
        else f'{len(off)} settlements used a non-admitted contract or token and count for nothing.')
    # 7. Quarterly cycle: posting and report for each ended quarter, next one upcoming
    for q in range(1, m['q_now'] + 1):
        end = qstart(q + 1)
        post_open, post_close = end, end + POST_PERIOD
        window_close = post_close + VERIFICATION_WINDOW
        report_due = epoch_dt(window_close) + timedelta(days=REPORT_DAYS)
        postings = ((m['postings'].get(str(q)) or {}).get('postings') or [])
        mine = [p for p in postings if str(p.get('serviceOrchestrator', p.get('orchestrator', ''))).lower() == o['id']]
        fpv = (o['volume'].get(str(q)) or {}).get('volumeUsd') or 0
        if m['now_epoch'] < post_open:
            add(NEXT, f'Q{q}: post volume (PostVolume)', 'FIP-0118 §2.2; governance §3.2.6',
                _gov('docs/03-orchestrator-operational-guidelines.md', '32-orchestrators-tasks-and-actions'),
                f'Posting period {fmt_d(epoch_dt(post_open))} – {fmt_d(epoch_dt(post_close))}. '
                f'The reference indexer shows {fmt_usd(fpv)} so far, so a post will be due.')
            add(NEXT, f'Q{q}: quarterly report filed', 'FIP-0118 §4.2; governance §4.1',
                _gov('docs/04-quarterly-review-and-runbook.md', '41-community-reporting-and-disclosure'),
                f'Due by {fmt_d(report_due)}, 7 days after the verification window closes ({fmt_d(epoch_dt(window_close))}). '
                'Failure to file is a removal trigger.')
        else:
            due = fpv > 0
            state = OK if mine else (MISS if due and m['now_epoch'] >= post_close else NEXT if due else OK)
            add(state, f'Q{q}: post volume (PostVolume)', 'FIP-0118 §2.2', f'{FIP}#22-quarterly-cycle',
                f'Posted {fmt_usd(int(mine[0].get("volumeAttoUsd", 0)) / 1e18)}.' if mine else
                ('No post needed: zero volume binds at zero.' if not due else f'Not posted; the indexer shows {fmt_usd(fpv)}.'))
            rep_q = [r for r in o['reports'] if re.search(rf'\bQ{q}\b|quarter {q}\b', r['quarter'], re.I)]
            late = datetime.now(timezone.utc) > report_due
            add(OK if rep_q else MISS if late else NEXT, f'Q{q}: quarterly report filed', 'FIP-0118 §4.2; governance §4.1',
                _gov('docs/04-quarterly-review-and-runbook.md', '41-community-reporting-and-disclosure'),
                f'Filed {esc(rep_q[0]["date"])}.' if rep_q else f'Due by {fmt_d(report_due)}.')
    return out


# ----------------------------------------------------------------------------- charts

def bars(series, fmt, label, color='var(--link)', target=None, target_label=''):
    """Weekly bars as inline SVG, with an optional cumulative line against a target."""
    w, h, left, right, top, bottom = 760, 220, 56, 20, 14, 36
    n = len(series)
    if not n:
        return '<p class="note">No data yet.</p>'
    vals = [v for _, v in series]
    cum, run = [], 0
    for v in vals:
        run += v
        cum.append(run)
    top_val = max(max(vals), (max(cum) if target else 0), target or 0) or 1
    bw = (w - left - right) / n
    y = lambda v: top + (1 - v / top_val) * (h - top - bottom)
    grid = ''.join(f'<line x1="{left}" x2="{w - right}" y1="{y(top_val * f):.1f}" y2="{y(top_val * f):.1f}" stroke="var(--border)"/>'
                   f'<text x="{left - 6}" y="{y(top_val * f) + 4:.1f}" text-anchor="end" font-size="10" fill="var(--muted)">{esc(fmt(top_val * f))}</text>'
                   for f in (0, .5, 1))
    rects = ''.join(f'<rect x="{left + i * bw + 2:.1f}" y="{y(v):.1f}" width="{max(bw - 4, 1):.1f}" height="{y(0) - y(v):.1f}" fill="{color}" rx="2">'
                    f'<title>{esc(d)}: {esc(fmt(v))}</title></rect>' for i, (d, v) in enumerate(series))
    step = max(1, -(-n // 10))
    ticks = ''.join(f'<text x="{left + (i + .5) * bw:.1f}" y="{h - 14}" text-anchor="middle" font-size="10" fill="var(--muted)">{esc(d)}</text>'
                    for i, (d, _) in enumerate(series) if i % step == 0 or i == n - 1)
    extra = ''
    if target:
        pts = ' '.join(f'{left + (i + .5) * bw:.1f},{y(c):.1f}' for i, c in enumerate(cum))
        extra = (f'<polyline points="{pts}" fill="none" stroke="var(--text)" stroke-width="2"/>'
                 f'<line x1="{left}" x2="{w - right}" y1="{y(target):.1f}" y2="{y(target):.1f}" stroke="#C0392B" stroke-dasharray="5 4"/>'
                 f'<text x="{w - right}" y="{y(target) - 5:.1f}" text-anchor="end" font-size="10" fill="#C0392B">{esc(target_label)}</text>')
    return f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{esc(label)}">{grid}{rects}{extra}{ticks}</svg>'


def weekly(items, start, end):
    """Sum (datetime, value) pairs into weeks from `start`, labelled by week start."""
    weeks = []
    d = start
    while d <= end:
        weeks.append([d, 0.0])
        d += timedelta(days=7)
    for when, v in items:
        i = int((when - start).days // 7)
        if 0 <= i < len(weeks):
            weeks[i][1] += v
    return [(w.strftime('%b %-d'), v) for w, v in weeks]


# ----------------------------------------------------------------------------- page

def gtm_page(page):
    src, missed = fetch_sources()
    m = build(src)
    act = epoch_dt(ACTIVATION)
    q = m['q_now']
    qs, qe = epoch_dt(qstart(q)), epoch_dt(qstart(q + 1))
    elapsed = max(0.0, min(1.0, (m['now_epoch'] - qstart(q)) / EPOCHS_PER_QUARTER))
    gate = m['gate'] or {}
    steps_target = float(gate.get('targetUsd') or GATE_ENTRY)

    o = m['orchs'][0] if m['orchs'] else None
    claimed = sum(int(c['fields']['amountAttoFil']) for c in m['claims']) / 1e18
    bal = m['balances'][-1][1] if m['balances'] else None
    pre = next((b for e, b in m['balances'] if e < ACTIVATION), 0.0) if m['balances'] else 0.0
    retained = (bal - pre) / claimed if claimed and bal is not None else None
    fpv_q = (o['volume'].get(str(q)) or {}).get('volumeUsd', 0) if o else 0
    run_rate = fpv_q / elapsed if elapsed > 0.05 else None

    stats = [('Orchestrators admitted', str(len([x for x in m['orchs'] if not x['removed']])), 'SRA registry'),
             (f'Q{q} payment volume so far', fmt_usd(fpv_q), f'{elapsed * 100:.0f}% of the quarter elapsed'),
             ('FIL rewards claimed', fmt_fil(claimed), f'since {fmt_d(act)}'),
             ('Share still in payout wallet', f'{retained * 100:.0f}%' if retained is not None else '—', 'of claimed FIL')]
    stats_html = '<section class="stats">' + ''.join(
        f'<div class="stat"><div class="label">{esc(a)}</div><div class="value">{esc(b)}</div><div class="sub-value">{esc(c)}</div></div>'
        for a, b, c in stats) + '</section>'

    stale = (' Some sources could not be read during this build, so the bundled copy was used for: '
             + esc(', '.join(missed)) + '.') if missed else ''
    intro = ('<section class="card"><div class="card-body" style="padding-top:18px">'
             '<p>How the Solstice Service Orchestrators are doing against what <a href="' + FIP + '" target="_blank" rel="noopener">FIP-0118</a> '
             'and the <a href="' + _gov('README.md') + '" target="_blank" rel="noopener">Solstice governance repository</a> ask of them: '
             'the disclosures and declarations they owe, the quarterly posting and reporting cycle, and the activity that can be measured on chain '
             '(payment volume on registered pairs, reward claims and wallet balances). Everything here is read from public sources: the '
             f'<a href="https://github.com/{WATCH_REPO}/tree/data" target="_blank" rel="noopener">Solstice watchtower record</a>, the '
             f'<a href="{INDEXER}" target="_blank" rel="noopener">FPV reference indexer</a> and the governance repository&rsquo;s '
             f'<code>{GOV_BRANCH}</code> branch. Commercial figures that aren&rsquo;t on chain (ARR, pipeline, use of funds) come only from the '
             'quarterly reports, so they appear here once a report is filed.</p>'
             f'<p class="note">Chain data through epoch {m["now_epoch"]:,} ({esc(fmt_d(m["now"]))}). '
             'This page is unlisted: it isn\'t in the menu and search engines are asked not to index it. Find it again by typing '
             f'<strong>gtm</strong> in the search box.{stale}</p></div></section>')

    # Timeline of the current quarter.
    end = qstart(q + 1)
    steps = [('Quarter starts', qstart(q)), ('Quarter ends; posting period opens', end), ('Posting period closes', end + POST_PERIOD),
             ('Verification window closes; volume binds', end + POST_PERIOD + VERIFICATION_WINDOW)]
    rows = ''.join(f'<tr><td>{esc(t)}</td><td>{esc(fmt_d(epoch_dt(e)))}</td><td>{e:,}</td>'
                   f'<td>{"done" if m["now_epoch"] >= e else "upcoming"}</td></tr>' for t, e in steps)
    report_due = epoch_dt(end + POST_PERIOD + VERIFICATION_WINDOW) + timedelta(days=REPORT_DAYS)
    rows += f'<tr><td>Quarterly report due</td><td>{esc(fmt_d(report_due))}</td><td>—</td><td>upcoming</td></tr>'
    gate_note = ('Quarter 1 is the ungated bootstrap: w2 ramps from 5% to 10% on its own, and the first volume gate checks '
                 f'<strong>quarter 2</strong>&rsquo;s bound volume against {fmt_usd(GATE_ENTRY)} (FIP-0118 §3.1.1).' if q == 1 else
                 f'The next gate needs bound aggregated volume of {fmt_usd(steps_target)} in one quarter (FIP-0118 §3.1.1).')
    timeline = ('<section class="card" id="timeline"><div class="card-head"><h2>Quarter ' + str(q) + ' calendar</h2>'
                f'<span class="hint">{esc(fmt_d(qs))} to {esc(fmt_d(qe))}. Service stream weight w2 now '
                + (f'{m["w2"] * 100:.2f}%' if m['w2'] is not None else 'unknown') + ' of the block reward.</span></div>'
                '<div class="card-body"><div class="table-scroll"><table class="data"><thead><tr><th>Step</th><th>Date (UTC)</th><th>Epoch</th><th>Status</th></tr></thead>'
                f'<tbody>{rows}</tbody></table></div><p class="note">{gate_note}</p></div></section>')

    sections = [stats_html, intro, timeline]
    for o in m['orchs']:
        cs = checks(m, o)
        due = [c for c in cs if c['state'] != NEXT]
        met = sum(c['state'] == OK for c in due)
        crow = ''.join(
            f'<tr><td><span class="pill {PILL[c["state"]][0]}">{PILL[c["state"]][1]}</span></td><td>{esc(c["title"])}</td>'
            f'<td>{c["detail"]}</td><td><a href="{esc(c["ref_url"])}" target="_blank" rel="noopener">{esc(c["ref"])}</a></td></tr>' for c in cs)
        sections.append(
            f'<section class="card" id="obligations"><div class="card-head"><h2>{esc(o["name"])}: obligations</h2>'
            f'<span class="hint">{met} of {len(due)} due checks met; {len(cs) - len(due)} upcoming. Identity {esc(o["id"])}.</span></div>'
            '<div class="card-body"><div class="table-scroll"><table class="data"><thead><tr><th>Status</th><th>Check</th><th>What the record shows</th><th>Rule</th></tr></thead>'
            f'<tbody>{crow}</tbody></table></div></div></section>')

        # Measurable activity
        pays = [p for p in o['payments'] if p.get('q')]
        pay_items = [(epoch_dt(p['epoch']), float(p['totalAmount'] or 0)) for p in pays]
        start = act.replace(hour=0, minute=0) - timedelta(days=act.weekday())
        wk = weekly(pay_items, start, m['now'])
        weeks_with = sum(1 for _, v in wk if v > 0)
        payers = {p['payer'] for p in pays}
        ops = {p['operator'] for p in pays}
        payees = {p['payee'] for p in pays}
        rails = {p['railId'] for p in pays}
        by_payer = {}
        for p in pays:
            by_payer[p['payer']] = by_payer.get(p['payer'], 0) + float(p['totalAmount'] or 0)
        top_share = max(by_payer.values()) / sum(by_payer.values()) if by_payer and sum(by_payer.values()) else None
        claim_items = [(epoch_dt(c['epoch']), int(c['fields']['amountAttoFil']) / 1e18) for c in m['claims']]
        cw = weekly(claim_items, start, m['now'])
        metrics = [
            (f'Q{q} payment volume (FPV) so far', fmt_usd(fpv_q), 'Reference indexer, counted settlements on registered pairs'),
            ('Projected quarter at this pace', fmt_usd(run_rate) if run_rate else '—', 'Volume so far ÷ share of the quarter elapsed; not a forecast'),
            ('Weeks with a counted settlement', f'{weeks_with} of {len(wk)}', 'Cadence of paid usage'),
            ('Paying accounts (payers)', str(len(payers)), f'Largest payer: {top_share * 100:.0f}% of volume' if top_share else ''),
            ('Operators / payees (storage side)', f'{len(ops)} / {len(payees)}', f'{len(rails)} payment rails'),
            ('Registered pairs on chain', str(len(o['bindings'])), f'{sum(1 for b in m["binding_log"] if b["orch"] == o["id"] and b["name"] == "BindingCanceled")} released so far'),
            ('FIL rewards claimed', fmt_fil(claimed), f'{len(m["claims"])} claims'),
            ('Payout wallet balance', fmt_fil(bal) if bal is not None else '—', f'{retained * 100:.0f}% of claimed FIL not yet moved out' if retained is not None else ''),
            ('Volume per 1,000 FIL rewarded', fmt_usd(fpv_q / claimed * 1000) if claimed else '—', 'Context only; rewards lead volume by design'),
        ]
        mrows = ''.join(f'<tr><td>{esc(a)}</td><td><strong>{esc(b)}</strong></td><td class="note">{esc(c)}</td></tr>' for a, b, c in metrics)
        sections.append(
            '<section class="card" id="activity"><div class="card-head"><h2>Measurable activity</h2>'
            '<span class="hint">Only what can be recomputed from public on-chain data.</span></div>'
            f'<div class="card-body"><div class="table-scroll"><table class="data"><tbody>{mrows}</tbody></table></div>'
            f'<h3 style="margin-top:18px">Counted payment volume by week</h3>'
            + bars(wk, fmt_usd, 'Payment volume by week', target=GATE_ENTRY,
                   target_label=f'first gate {fmt_usd(GATE_ENTRY)} (checked on Q2)' if q == 1 else f'gate {fmt_usd(steps_target)}')
            + '<p class="note">Bars: volume settled each week. Line: running total for the quarter. Dashed: the volume gate target.</p>'
            '<h3 style="margin-top:18px">FIL rewards claimed by week</h3>'
            + bars(cw, fmt_fil, 'FIL claimed by week', color='#7c3aed')
            + '</div></section>')

        # Settlements and pair history
        prow = ''.join(
            f'<tr><td>{esc(fmt_d(epoch_dt(p["epoch"])))}</td><td>{esc(fmt_usd(float(p["totalAmount"] or 0)))} {esc(p.get("tokenSymbol") or "")}</td>'
            f'<td>{esc(short(p["payer"]))}</td><td>{esc(short(p["operator"]))}</td><td>{esc(str(p["railId"]))}</td>'
            f'<td><a href="{FILFOX_TX}{esc(p["transactionHash"])}" target="_blank" rel="noopener">{esc(short(p["transactionHash"]))}</a></td></tr>'
            for p in sorted(pays, key=lambda p: -int(p['epoch'])))
        brow = ''.join(
            f'<tr><td>{esc(b["when"])}</td><td>{esc(b["name"].replace("Binding", ""))}</td><td>{esc(short(b["payer"]))}</td><td>{esc(short(b["operator"]))}</td>'
            f'<td>{"payer = operator" if b["payer"] == b["operator"] else ""}</td></tr>' for b in m['binding_log'] if b['orch'] == o['id'])
        sections.append(
            '<section class="card" id="settlements"><div class="card-head"><h2>Settlements and registered pairs</h2></div><div class="card-body">'
            '<details class="call-notes compact" open><summary>Counted settlements</summary><div class="table-scroll"><table class="data"><thead><tr>'
            '<th>Date</th><th>Amount</th><th>Payer</th><th>Operator</th><th>Rail</th><th>Transaction</th></tr></thead>'
            f'<tbody>{prow or "<tr><td colspan=6>None yet.</td></tr>"}</tbody></table></div></details>'
            '<details class="call-notes compact"><summary>Pair registrations and releases</summary><div class="table-scroll"><table class="data"><thead><tr>'
            f'<th>Date</th><th>Event</th><th>Payer</th><th>Operator</th><th></th></tr></thead><tbody>{brow}</tbody></table></div></details>'
            '</div></section>')

    grow = ''.join(
        f'<tr><td>{esc(r["time"][:10])}</td><td>{esc(r["source"])}</td><td><code>{esc(r["name"])}</code></td>'
        f'<td class="note">{esc(", ".join(f"{k}={v}" for k, v in (r.get("fields") or {}).items())[:160])}</td></tr>'
        for r in sorted(m['gov_actions'], key=lambda r: r['epoch'], reverse=True))
    sections.append(
        '<section class="card" id="governance"><div class="card-head"><h2>Governance actions on the contracts</h2>'
        '<span class="hint">SRA and SWA messages from the watchtower record. Each Safe&rsquo;s approval shows as its own row.</span></div>'
        f'<div class="card-body"><details class="call-notes compact"><summary>{len(m["gov_actions"])} messages</summary><div class="table-scroll">'
        f'<table class="data"><thead><tr><th>Date</th><th>Contract</th><th>Call</th><th>Parameters</th></tr></thead><tbody>{grow}</tbody></table></div></details></div></section>')

    method = ('<section class="card" id="method"><div class="card-head"><h2>How this is measured</h2></div><div class="card-body"><ul>'
              '<li><strong>Obligations</strong> come from FIP-0118 and the governance repository; each row links its rule. '
              '&ldquo;Review&rdquo; means allowed but worth a public note, not a breach.</li>'
              '<li><strong>Volume</strong> is the reference indexer&rsquo;s figure for counted settlements on the Orchestrator&rsquo;s registered pairs, '
              'the same figure <code>PostVolume</code> is checked against. It is not final until the quarter&rsquo;s verification window closes.</li>'
              '<li><strong>Rewards</strong> are f02 <code>claim-payout</code> events to the service stream&rsquo;s recipient, and the payout wallet balance '
              'the watchtower reads. &ldquo;Still in payout wallet&rdquo; is the balance gained since activation divided by FIL claimed; spending '
              'is disclosed in the quarterly report, so a high share early in a quarter is expected.</li>'
              '<li><strong>Not measured here</strong>: ARR, pipeline, customer segments and use of funds. They are disclosure items in the quarterly '
              'report (governance §4.2), not on chain.</li>'
              f'<li>Sources read {esc(m["fetched"] or "")} UTC. This page only reads public data; it sends nothing anywhere.</li>'
              '</ul></div></section>')
    sections.append(method)
    return page(title='Service Orchestrator Performance (Solstice)',
                description='Solstice Service Orchestrators against FIP-0118 and the governance repository, from public data.',
                current='gtm', subtitle='Solstice Service Orchestrators: obligations and measurable activity under FIP-0118.',
                body_html='\n'.join(sections), path='gtm.html', noindex=True)
