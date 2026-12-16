#!/usr/bin/env python3
"""fpv.html: an unlisted view of Service Orchestrators and their Filecoin Pay Volume (FIP-0118).

Not in the nav, footer or sitemap, and marked noindex. The header search
offers it only when someone types "fpv". It shows the same things as FIDL's
Service Orchestrators dashboard (https://dashboards.fidl.tech/service-orchestrators):
per quarter, the aggregated FPV (calculated and posted) with gate target
completion, each orchestrator's FPV, and per orchestrator its calculated and
posted FPV and its payments list.

The page reads the public fpv-indexer API in the visitor's browser, so the
numbers are live rather than fixed at build time. It uses the self-hosted
indexer at api.solstice-fpv-indexer.com and falls back to FIDL's reference
indexer if that one can't be reached. Nothing is fetched at build time.
"""

API = 'https://api.solstice-fpv-indexer.com'
FALLBACK_API = 'https://fpvindexer.fidl.tech'

STYLE = r"""
<style>
.fpv-controls { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-top: 4px; }
.fpv-qsel { display: inline-flex; border: 1px solid var(--border); border-radius: 10px; overflow: hidden; background: var(--surface); }
.fpv-qsel button, .fpv-qsel select { border: 0; background: var(--surface); color: var(--text); font: inherit; padding: 6px 10px; cursor: pointer; }
.fpv-qsel select { border-left: 1px solid var(--border); border-right: 1px solid var(--border); }
.fpv-qsel button[disabled] { opacity: .35; cursor: default; }
.fpv-tabs { display: inline-flex; background: var(--surface-2); border-radius: 10px; padding: 3px; }
.fpv-tabs button { border: 0; background: transparent; color: var(--muted); font: inherit; font-weight: 600; padding: 5px 12px; border-radius: 8px; cursor: pointer; }
.fpv-tabs button[aria-selected="true"] { background: var(--surface); color: var(--text); box-shadow: var(--shadow); }
.fpv-hero { font-size: 2.2rem; font-weight: 800; letter-spacing: -.02em; font-variant-numeric: tabular-nums; line-height: 1.2; }
.fpv-atto { color: var(--muted); font-size: .85rem; font-variant-numeric: tabular-nums; margin-top: 2px; }
.fpv-meter { height: 8px; border-radius: 999px; background: var(--surface-2); overflow: hidden; margin: 14px 0 6px; }
.fpv-meter > span { display: block; height: 100%; border-radius: 999px; background: var(--fil-blue); }
.fpv-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0 16px; }
@media (max-width: 720px) { .fpv-grid { grid-template-columns: 1fr; } }
.fpv-mono { font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: .86rem; }
.fpv-addr { display: inline-flex; align-items: center; gap: 2px; position: relative; white-space: nowrap; }
.fpv-dots { border: 0; background: transparent; color: var(--muted); cursor: pointer; padding: 0 6px; border-radius: 6px; font-size: 1rem; line-height: 1.4; }
.fpv-dots:hover { background: var(--surface-2); }
.fpv-menu { position: absolute; z-index: 30; top: 100%; left: 0; min-width: 170px; background: var(--surface); border: 1px solid var(--border); border-radius: 10px; box-shadow: var(--shadow); padding: 4px; }
.fpv-menu button, .fpv-menu label { display: flex; gap: 8px; align-items: center; width: 100%; text-align: left; border: 0; background: transparent; color: var(--text); padding: 6px 10px; border-radius: 6px; cursor: pointer; font: inherit; font-size: .9rem; }
.fpv-menu button:hover, .fpv-menu label:hover { background: var(--surface-2); }
.fpv-cols { position: relative; }
.fpv-cols .fpv-menu { left: auto; right: 0; max-height: 340px; overflow: auto; }
.fpv-btn { border: 1px solid var(--border); background: var(--surface); color: var(--text); border-radius: 10px; padding: 6px 12px; font: inherit; cursor: pointer; }
.fpv-btn[disabled] { opacity: .4; cursor: default; }
.fpv-pager { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 10px; align-items: center; padding: 12px 20px 16px; color: var(--muted); font-size: .9rem; }
.fpv-pager select { font: inherit; background: var(--surface); color: var(--text); border: 1px solid var(--border); border-radius: 8px; padding: 3px 6px; }
.fpv-usd { border-bottom: 1px dotted var(--muted); cursor: help; }
</style>
"""

BODY = r"""
<div class="fpv-controls">
  <span class="chip">Filecoin Mainnet</span>
  <span id="fpv-qsel"></span>
</div>
<div id="fpv-app"><section class="card"><div class="card-body" style="padding-top:18px"><p class="empty">Loading Filecoin Pay volume…</p></div></section></div>
<p class="note" id="fpv-source"></p>
<noscript><p class="callout" style="margin-top:16px">This page reads live data from the FPV indexer and needs JavaScript.</p></noscript>
<script>
(function () {
  'use strict';
  var APIS = [__API__, __FALLBACK__];
  var api = null;
  var STABLE = { '0x80b98d3aa09ffff255c3ba4a241111ff1262f045': 1, '0xeb466342c4d449bc9f53a865d5cb90586f405215': 1 };
  var app = document.getElementById('fpv-app'), qsel = document.getElementById('fpv-qsel');
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function short(a) { return a ? a.slice(0, 6) + '...' + a.slice(-4) : '—'; }
  function usd(n) { return n == null || isNaN(n) ? '—' : '$' + Number(n).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function attoUsd(a) { var s = String(a || '0').padStart(19, '0'); return Number(s.slice(0, -18) + '.' + s.slice(-18, -12)); }
  function spaced(a) { return String(a == null ? '0' : a).replace(/\B(?=(\d{3})+(?!\d))/g, ' '); }
  function tok(n) { return Number(n).toLocaleString('en-US', { maximumFractionDigits: 6 }); }
  var cache = {};
  function get(path) {
    if (cache[path]) return cache[path];
    var p = fetch(api + path).then(function (r) { if (r.status === 404) return null; if (!r.ok) throw new Error(r.status + ' ' + path); return r.json(); });
    cache[path] = p; p.catch(function () { delete cache[path]; });
    return p;
  }
  function pickApi() {
    var tries = APIS.map(function (base) {
      return function () { return fetch(base + '/quarters', { signal: AbortSignal.timeout ? AbortSignal.timeout(8000) : undefined }).then(function (r) { if (!r.ok) throw new Error(); return r.json().then(function (q) { api = base; return q; }); }); };
    });
    return tries[0]().catch(tries[1]);
  }
  function addr(a, href) {
    if (!a) return '<span class="muted">—</span>';
    var label = href ? '<a class="fpv-mono" href="' + esc(href) + '">' + short(a) + '</a>' : '<span class="fpv-mono" title="' + esc(a) + '">' + short(a) + '</span>';
    return '<span class="fpv-addr">' + label + '<button class="fpv-dots" type="button" data-addr="' + esc(a) + '" aria-label="Open menu">⋮</button></span>';
  }
  document.addEventListener('click', function (e) {
    var open = document.querySelector('.fpv-addr .fpv-menu'), b = e.target.closest('[data-addr]');
    if (open && !e.target.closest('.fpv-addr .fpv-menu')) open.remove();
    if (b && !(open && open.parentNode === b.parentNode)) {
      var m = document.createElement('div'); m.className = 'fpv-menu';
      m.innerHTML = '<button type="button" data-copy="' + esc(b.dataset.addr) + '">Copy address</button>';
      b.parentNode.appendChild(m);
    }
    var c = e.target.closest('[data-copy]');
    if (c) { navigator.clipboard && navigator.clipboard.writeText(c.dataset.copy); c.textContent = 'Copied'; setTimeout(function () { var mm = c.closest('.fpv-menu'); if (mm) mm.remove(); }, 600); }
  });

  // routing: #?q=1 (list) and #so/0x...?q=1 (details)
  var quarters = [];
  function hrefFor(so, q) { return '#' + (so ? 'so/' + so : '') + '?q=' + q; }
  function route() {
    var h = location.hash.replace(/^#/, ''), parts = h.split('?'), q = Number(new URLSearchParams(parts[1] || '').get('q'));
    if (!quarters.some(function (x) { return x.q === q; })) q = quarters[quarters.length - 1].q;
    var m = parts[0].match(/^so\/(0x[0-9a-fA-F]{40})$/), so = m ? m[1].toLowerCase() : null;
    var i = quarters.findIndex(function (x) { return x.q === q; });
    qsel.innerHTML = '<span class="fpv-qsel"><button type="button" aria-label="Previous quarter" ' + (i > 0 ? 'data-go="' + hrefFor(so, quarters[i - 1].q) + '"' : 'disabled') + '>‹</button>' +
      '<select aria-label="Quarter">' + quarters.map(function (x) { return '<option value="' + x.q + '"' + (x.q === q ? ' selected' : '') + '>Q' + x.q + '</option>'; }).join('') + '</select>' +
      '<button type="button" aria-label="Next quarter" ' + (i < quarters.length - 1 ? 'data-go="' + hrefFor(so, quarters[i + 1].q) + '"' : 'disabled') + '>›</button></span>';
    qsel.querySelector('select').onchange = function (e) { location.hash = hrefFor(so, e.target.value); };
    (so ? details(so, q) : list(q)).catch(function (err) {
      app.innerHTML = '<section class="card"><div class="card-body" style="padding-top:18px"><p class="callout">Could not load Filecoin Pay volume: ' + esc(err.message) + '</p></div></section>';
    });
  }
  document.addEventListener('click', function (e) { var b = e.target.closest('[data-go]'); if (b) location.hash = b.dataset.go; });
  window.addEventListener('hashchange', route);

  function postingFor(posts, so) {
    var p = ((posts && posts.postings) || []).filter(function (x) { return [x.serviceOrchestrator, x.orchestrator, x.id].some(function (v) { return String(v || '').toLowerCase() === so; }); })[0];
    if (!p) return null;
    var k = Object.keys(p).filter(function (k) { return /volume.*atto/i.test(k); })[0] || Object.keys(p).filter(function (k) { return /atto/i.test(k); })[0];
    return { atto: k ? p[k] : '0' };
  }

  // ---------- list ----------
  var tab = 'calculated';
  function list(q) {
    return Promise.all([get('/service-orchestrators'), get('/volume/' + q), get('/quarters/' + q + '/postings').catch(function () { return null; }), get('/gate/target').catch(function () { return null; })]).then(function (r) {
      var sos = r[0] || [], vol = r[1], posts = r[2], gate = r[3];
      return Promise.all(sos.map(function (s) {
        var ap = s.admissionPeriods[s.admissionPeriods.length - 1] || {};
        return get('/volume/' + q + '/' + s.id).catch(function () { return null; }).then(function (v) { return { id: s.id, wallet: ap.wallet, usd: v ? v.volumeUsd : 0 }; });
      })).then(function (rows) {
        rows.sort(function (a, b) { return b.usd - a.usd; });
        app.innerHTML = '<section class="card"><div class="card-head"><div><h2>Q' + q + ' Aggregated FPV and Gate Target Completion</h2><div class="hint" id="fpv-hint"></div></div>' +
          '<div class="fpv-tabs" role="tablist"><button type="button" role="tab" data-tab="calculated">Calculated</button><button type="button" role="tab" data-tab="posted">Posted</button></div></div>' +
          '<div class="card-body" id="fpv-agg"></div></section>' +
          '<section class="card"><div class="table-scroll"><table class="data"><thead><tr><th>ID</th><th>Wallet</th><th class="num">FPV(Q' + q + ')</th><th></th></tr></thead><tbody>' +
          (rows.length ? rows.map(function (x) {
            return '<tr><td>' + addr(x.id, hrefFor(x.id, q)) + '</td><td>' + addr(x.wallet) + '</td><td class="num"><strong>' + usd(x.usd) + '</strong></td><td class="num"><a href="' + hrefFor(x.id, q) + '">View Details</a></td></tr>';
          }).join('') : '<tr><td colspan="4" class="empty">No Service Orchestrators</td></tr>') + '</tbody></table></div></section>';
        function paint() {
          [].forEach.call(app.querySelectorAll('[data-tab]'), function (b) { b.setAttribute('aria-selected', String(b.dataset.tab === tab)); b.onclick = function () { tab = b.dataset.tab; paint(); }; });
          var calc = tab === 'calculated', atto = calc ? vol && vol.volumeAttoUsd : posts && posts.aggregatedVolumeAttoUsd, value = atto != null ? attoUsd(atto) : null;
          document.getElementById('fpv-hint').textContent = calc ? 'Calculated from indexed Filecoin Pay payments.' : 'Posted on chain by Service Orchestrators.';
          var target = q === 1 || !gate || !gate.targetUsd ? '<p style="margin-top:12px">No target for Q' + q + '</p>'
            : '<div class="fpv-meter" role="meter" aria-label="Gate target completion" aria-valuemin="0" aria-valuemax="' + gate.targetUsd + '" aria-valuenow="' + (value || 0) + '"><span style="width:' + Math.min(100, 100 * (value || 0) / gate.targetUsd).toFixed(1) + '%"></span></div>' +
              '<p class="note" style="margin-top:0">' + (100 * (value || 0) / gate.targetUsd).toFixed(1) + '% of the ' + usd(gate.targetUsd) + ' gate target</p>';
          document.getElementById('fpv-agg').innerHTML = '<div class="fpv-hero">' + (value == null ? 'N/A' : usd(value)) + '</div>' + target;
        }
        paint();
      });
    });
  }

  // ---------- details ----------
  var COLS = [
    ['contract', 'FP Contract', function (p) { return addr(p.filecoinPayContract); }],
    ['epoch', 'Epoch', function (p) { return esc(p.epoch); }, 1],
    ['log', 'Log Index', function (p) { return esc(p.logIndex); }, 0, 'num'],
    ['tx', 'Transaction', function (p) { return '<span class="fpv-mono" title="' + esc(p.transactionHash) + '">' + short(p.transactionHash) + '</span>'; }],
    ['rail', 'Rail', function (p) { return '<a href="https://pay.filecoin.cloud/mainnet/rails/' + esc(p.railId) + '" target="_blank" rel="noopener">' + esc(p.railId) + ' ↗</a>'; }, 1],
    ['payer', 'Payer', function (p) { return addr(p.payer); }, 1],
    ['payee', 'Payee', function (p) { return addr(p.payee); }],
    ['operator', 'Operator', function (p) { return addr(p.operator); }, 1],
    ['token', 'Token', function (p) { return esc(p.tokenSymbol); }],
    ['amount', 'Amount', function (p) { return tok(p.totalAmount) + ' ' + esc(p.tokenSymbol); }, 1, 'num'],
    ['net', 'Net Amount', function (p) { return tok(p.netPayeeAmount) + ' ' + esc(p.tokenSymbol); }, 0, 'num'],
    ['fee', 'Fee', function (p) { return tok(p.networkFee) + ' ' + esc(p.tokenSymbol); }, 0, 'num'],
    ['commission', 'Commission', function (p) { return tok(p.operatorComission) + ' ' + esc(p.tokenSymbol); }, 0, 'num'],
    ['price', 'Price', function (p) { var r = rate(p); return r == null ? '—' : (r === 1 ? '1' : r.toFixed(4)) + ' USD'; }, 1, 'num'],
    ['usd', 'Amount USD', function (p) { var r = rate(p); return r == null ? '—' : '<span class="fpv-usd" title="$' + (p.totalAmount * r).toFixed(6) + '">' + usd(p.totalAmount * r) + '</span>'; }, 1, 'num']
  ];
  function rate(p) {
    if (STABLE[String(p.tokenAddress).toLowerCase()]) return 1;
    var pp = p.pricingPeriod; if (!pp) return null;
    var r = pp.priceUsd || pp.usdPerFil || (pp.lotUsd && pp.claimFil ? pp.lotUsd / pp.claimFil : null);
    return r ? Number(r) : null;
  }
  var visible = COLS.filter(function (c) { return c[3]; }).map(function (c) { return c[0]; }), size = 10;
  function payments(so, quarter) {
    var out = [];
    function page(n) {
      return get('/payments?serviceOrchestrator=' + so + '&fromEpoch=' + quarter.startEpoch + '&toEpoch=' + quarter.endEpoch + '&sort=-epoch&limit=100&page=' + n).then(function (r) {
        out = out.concat((r && r.data) || []);
        var pages = Number(r && r.pagination && r.pagination.pagesCount) || 1, total = Number(r && r.pagination && r.pagination.totalCount) || 0;
        return n < pages && out.length < total && n < 100 ? page(n + 1) : out;
      });
    }
    return page(1);
  }
  function details(so, q) {
    var quarter = quarters.filter(function (x) { return x.q === q; })[0];
    app.innerHTML = '<section class="card"><div class="card-body" style="padding-top:18px"><p class="empty">Loading ' + short(so) + '…</p></div></section>';
    return Promise.all([get('/volume/' + q + '/' + so), get('/quarters/' + q + '/postings').catch(function () { return null; }), payments(so, quarter)]).then(function (r) {
      var vol = r[0], post = postingFor(r[1], so), pays = r[2], pg = 0;
      app.innerHTML = '<p class="note"><a href="' + hrefFor(null, q) + '">Service Orchestrators</a> › ' + short(so) + '</p>' +
        '<h2 style="font-size:1.8rem;margin-top:6px;display:flex;align-items:center;gap:4px">' + addr(so) + '</h2><p class="note" style="margin-top:0">Service Orchestrator Details.</p>' +
        '<div class="fpv-grid">' +
        '<section class="card"><div class="card-body" style="padding-top:18px"><div class="hint muted">Calculated FPV(Q' + q + ')</div><div class="fpv-hero">~' + usd(vol ? vol.volumeUsd : 0) + '</div><div class="fpv-atto">' + spaced(vol ? vol.volumeAttoUsd : '0') + ' attoUSD</div></div></section>' +
        '<section class="card"><div class="card-body" style="padding-top:18px"><div style="display:flex;justify-content:space-between;gap:8px"><span class="hint muted">Posted FPV(Q' + q + ')</span>' +
        (post ? '<span class="status-badge status-final">Posted</span>' : '<span class="status-badge status-withdrawn">Not Posted</span>') + '</div>' +
        '<div class="fpv-hero">' + (post ? usd(attoUsd(post.atto)) : 'N/A') + '</div><div class="fpv-atto">' + (post ? spaced(post.atto) + ' attoUSD' : '-') + '</div></div></section></div>' +
        '<section class="card"><div class="card-head"><h2>Q' + q + ' Orchestrator\'s Payments List</h2><span class="fpv-cols"><button type="button" class="fpv-btn" id="fpv-colbtn"></button></span></div>' +
        '<div class="table-scroll" id="fpv-pays"></div><div class="fpv-pager" id="fpv-pager"></div></section>';
      function paint() {
        var cols = COLS.filter(function (c) { return visible.indexOf(c[0]) !== -1; }), pages = Math.max(1, Math.ceil(pays.length / size));
        pg = Math.min(pg, pages - 1);
        var rows = pays.slice(pg * size, pg * size + size);
        document.getElementById('fpv-colbtn').textContent = visible.length + ' of ' + COLS.length + ' columns visible ▾';
        document.getElementById('fpv-pays').innerHTML = '<table class="data"><thead><tr>' + cols.map(function (c) { return '<th class="' + (c[4] || '') + '">' + c[1] + '</th>'; }).join('') + '</tr></thead><tbody>' +
          (rows.length ? rows.map(function (p) { return '<tr>' + cols.map(function (c) { return '<td class="' + (c[4] || 'nowrap') + '">' + c[2](p) + '</td>'; }).join('') + '</tr>'; }).join('')
            : '<tr><td colspan="' + cols.length + '" class="empty">No payments</td></tr>') + '</tbody></table>';
        document.getElementById('fpv-pager').innerHTML = '<span>Rows ' + (pays.length ? pg * size + 1 : 0) + '-' + Math.min(pays.length, (pg + 1) * size) + ' of ' + pays.length + '</span>' +
          '<span style="display:flex;gap:8px;align-items:center"><select id="fpv-size" aria-label="Rows per page">' + [10, 25, 50, 100].map(function (n) { return '<option' + (n === size ? ' selected' : '') + '>' + n + '</option>'; }).join('') + '</select> rows per page ' +
          '<button type="button" class="fpv-btn" id="fpv-prev"' + (pg ? '' : ' disabled') + '>Previous</button><button type="button" class="fpv-btn" id="fpv-next"' + (pg < pages - 1 ? '' : ' disabled') + '>Next</button></span>';
        document.getElementById('fpv-prev').onclick = function () { pg--; paint(); };
        document.getElementById('fpv-next').onclick = function () { pg++; paint(); };
        document.getElementById('fpv-size').onchange = function (e) { size = Number(e.target.value); pg = 0; paint(); };
      }
      document.getElementById('fpv-colbtn').onclick = function (e) {
        var host = e.currentTarget.parentNode, m = host.querySelector('.fpv-menu');
        if (m) { m.remove(); return; }
        m = document.createElement('div'); m.className = 'fpv-menu';
        m.innerHTML = COLS.map(function (c) { return '<label><input type="checkbox" value="' + c[0] + '"' + (visible.indexOf(c[0]) !== -1 ? ' checked' : '') + '> ' + c[1] + '</label>'; }).join('');
        m.onchange = function (ev) {
          var v = ev.target.value, i = visible.indexOf(v);
          if (ev.target.checked && i === -1) visible.push(v); else if (!ev.target.checked && i !== -1 && visible.length > 1) visible.splice(i, 1); else ev.target.checked = true;
          visible = COLS.map(function (c) { return c[0]; }).filter(function (k) { return visible.indexOf(k) !== -1; });
          paint();
        };
        host.appendChild(m);
        setTimeout(function () { document.addEventListener('click', function off(ev) { if (!host.contains(ev.target)) { m.remove(); document.removeEventListener('click', off); } }); });
      };
      paint();
    });
  }

  pickApi().then(function (qs) {
    quarters = (qs || []).sort(function (a, b) { return a.q - b.q; });
    if (!quarters.length) throw new Error('no quarters');
    var host = api.replace(/^https?:\/\//, '');
    document.getElementById('fpv-source').innerHTML = 'Data: <a href="' + esc(api) + '" target="_blank" rel="noopener">' + esc(host) + '</a>, an <a href="https://github.com/fidlabs/fpv-indexer" target="_blank" rel="noopener">fpv-indexer</a> instance' +
      (api === APIS[1] ? ' (the primary indexer could not be reached)' : '') + '. Rules: <a href="https://github.com/filecoin-project/FIPs/blob/master/FIPS/fip-0118.md" target="_blank" rel="noopener">FIP-0118</a>.';
    route();
  }).catch(function () {
    app.innerHTML = '<section class="card"><div class="card-body" style="padding-top:18px"><p class="callout">The FPV indexer could not be reached. Try again in a few minutes.</p></div></section>';
  });
})();
</script>
"""


def fpv_page(page):
    body = STYLE + BODY.replace('__API__', repr(API)).replace('__FALLBACK__', repr(FALLBACK_API))
    return page(title='Service Orchestrators',
                description='Service Orchestrators and their Filecoin Pay volume under FIP-0118.',
                current='fpv', subtitle='Browse Service Orchestrators and their Filecoin Pay volume.',
                body_html=body, path='fpv.html', noindex=True)
