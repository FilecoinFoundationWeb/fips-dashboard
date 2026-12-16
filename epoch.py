#!/usr/bin/env python3
"""epoch.html: an unlisted Filecoin epoch calculator for planning network upgrades.

Not in the nav, footer or sitemap, and marked noindex. The header search
offers it only when someone types "epoch". Everything runs in the visitor's
browser from the two genesis timestamps below; nothing is fetched.

epoch = floor((target_unix_timestamp - genesis_unix_timestamp) / 30)
"""

# Genesis Unix timestamps (docs.filecoin.io/networks/mainnet and /calibration).
MAINNET_GENESIS = 1598306400    # 2020-08-24 22:00:00 UTC
CALIBNET_GENESIS = 1667326380   # 2022-11-01 18:13:00 UTC

STYLE = r"""
<style>
.ep-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
@media (max-width: 760px) { .ep-grid { grid-template-columns: 1fr; } }
.ep-row { display: flex; flex-wrap: wrap; gap: 10px; align-items: end; margin: 6px 0 4px; }
.ep-row label { display: flex; flex-direction: column; gap: 4px; font-size: .85rem; color: var(--muted); font-weight: 600; }
.ep-row input, .ep-row select { font: inherit; color: var(--text); background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 7px 10px; }
.ep-row input[type=number] { width: 11ch; }
.ep-btn { border: 1px solid var(--border); background: var(--surface); color: var(--text); border-radius: 10px; padding: 7px 12px; font: inherit; cursor: pointer; }
.ep-btn:hover { border-color: var(--fil-blue); }
.ep-out { margin-top: 12px; }
.ep-out td, .ep-out th { padding: 8px 10px; }
.ep-big { font-size: 1.6rem; font-weight: 800; letter-spacing: -.01em; font-variant-numeric: tabular-nums; }
.ep-mono { font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: .86rem; }
.ep-ok { color: var(--ok, #1a7f37); font-weight: 600; }
.ep-bad { color: var(--bad, #cf222e); font-weight: 600; }
pre.ep-sh { background: var(--surface-2); border-radius: 10px; padding: 12px 14px; overflow: auto; margin: 8px 0 0; }
.ep-now { font-variant-numeric: tabular-nums; }
.ep-explain p { margin: 0 0 10px; max-width: 78ch; }
.ep-explain ol { margin: 4px 0 0; padding-left: 1.3em; max-width: 78ch; }
.ep-explain li { margin: 4px 0; }
</style>
"""

BODY = r"""
<section class="card"><div class="card-head"><h2>What this is</h2></div>
<div class="card-body ep-explain">
  <p><strong>An epoch is one step of the Filecoin chain.</strong> The chain moves forward one epoch every 30 seconds, and epochs are numbered
  from the network's genesis, its first block. The clock never stops: an epoch where no block is made (a null round) still counts, so every
  epoch number maps to one exact time.</p>
  <p><strong>Network upgrades switch on at an epoch, not at a clock time.</strong> Each client release (Lotus, Forest, Venus) carries the upgrade
  epoch, and every node changes to the new rules when the chain reaches it. Mainnet and Calibration started at different times, so the same
  moment is a different epoch on each, and each network needs its own number.</p>
  <p><strong>This page does the conversion for you.</strong> Pick a date and a time of day in UTC, and it gives the upgrade epoch for Mainnet and
  Calibration at once, converts each back to a time to prove it, and prints the shell commands so anyone can check the result. It also turns
  an epoch back into a date and shows the current epoch on both networks. Nothing is sent anywhere: it is all worked out in your browser
  from each network's genesis time.</p>
  <h3 class="sub-h">Picking an upgrade epoch</h3>
  <ol>
    <li>Agree the date and time in UTC. Upgrades usually land on the hour, such as 14:00 or 23:00; NV29 used 12:59:30, one epoch before 13:00.</li>
    <li>Enter them below and take the epoch for each network. "Exact" means the time falls on an epoch boundary; if it doesn't, the epoch
    rounds down and starts a few seconds earlier.</li>
    <li>Check it with "Epoch to date and time" or the shell commands, then put it in the client releases and the upgrade announcement.</li>
  </ol>
</div></section>

<section class="card"><div class="card-head"><h2>Current epoch</h2>
<span class="hint">A new epoch every 30 seconds. Updates live.</span></div>
<div class="card-body"><div class="ep-grid">
  <div><div class="muted">Mainnet</div><div class="ep-big ep-now" id="ep-now-main">…</div><div class="muted ep-now" id="ep-now-main-t"></div></div>
  <div><div class="muted">Calibration</div><div class="ep-big ep-now" id="ep-now-cal">…</div><div class="muted ep-now" id="ep-now-cal-t"></div></div>
</div></div></section>

<section class="card"><div class="card-head"><h2>Date and time to epoch</h2>
<span class="hint">Times are UTC. The epoch is rounded down: partial epochs don't exist.</span></div>
<div class="card-body">
  <div class="ep-row">
    <label>Date (UTC)<input type="date" id="ep-date" value="2027-01-07"></label>
    <label>Time (UTC, 24-hour)<input type="text" id="ep-time" value="13:00:00" placeholder="HH:MM:SS" inputmode="numeric" size="9" pattern="[0-2][0-9]:[0-5][0-9](:[0-5][0-9])?"></label>
    <button class="ep-btn" type="button" id="ep-round">Round to the hour</button>
    <button class="ep-btn" type="button" id="ep-nowbtn">Now</button>
  </div>
  <p class="muted" id="ep-local" style="margin:6px 0 0"></p>
  <table class="ep-out"><thead><tr><th>Network</th><th>Upgrade epoch</th><th>Converted back (UTC)</th><th>Check</th><th>One epoch earlier</th></tr></thead>
  <tbody id="ep-fwd"></tbody></table>
  <details class="more" style="margin-top:12px"><summary>Shell commands to reproduce</summary><pre class="ep-sh ep-mono" id="ep-sh"></pre></details>
</div></section>

<section class="card"><div class="card-head"><h2>Epoch to date and time</h2>
<span class="hint">What time is a given epoch on each network?</span></div>
<div class="card-body">
  <div class="ep-row">
    <label>Epoch<input type="number" id="ep-epoch" min="0" step="1" value="4400014"></label>
  </div>
  <table class="ep-out"><thead><tr><th>Network</th><th>UTC</th><th>Your local time</th></tr></thead>
  <tbody id="ep-back"></tbody></table>
</div></section>

<section class="card"><div class="card-head"><h2>Reference</h2></div>
<div class="card-body">
  <table><thead><tr><th>Network</th><th>Genesis Unix timestamp</th><th>Genesis date (UTC)</th></tr></thead><tbody>
    <tr><td>Mainnet</td><td class="ep-mono">__MAIN__</td><td>2020-08-24 22:00:00</td></tr>
    <tr><td>Calibration</td><td class="ep-mono">__CAL__</td><td>2022-11-01 18:13:00</td></tr>
  </tbody></table>
  <p class="muted" style="margin-top:8px">Sources: <a href="https://docs.filecoin.io/networks/mainnet" target="_blank" rel="noopener">Mainnet docs</a> ·
  <a href="https://docs.filecoin.io/networks/calibration" target="_blank" rel="noopener">Calibration docs</a>.
  Formula: <span class="ep-mono">epoch = floor((target − genesis) / 30)</span>.</p>
  <p class="muted">NV29 activated at 12:59:30 UTC on both networks: Calibration epoch 4109133 (2026-09-28) and Mainnet epoch 6470279 (2026-10-19).
  "One epoch earlier" gives that half-minute-before-the-hour form.</p>
  <p class="muted">Common mistakes: using the other network's genesis, working in local time instead of UTC, and not rounding down.</p>
</div></section>
<noscript><p class="callout" style="margin-top:16px">This calculator runs in your browser and needs JavaScript.</p></noscript>

<script>
(function () {
  var NETS = [['Mainnet', __MAIN__, 'main'], ['Calibration', __CAL__, 'cal']];
  function $(id) { return document.getElementById(id); }
  function pad(n) { return String(n).padStart(2, '0'); }
  function utc(sec) { var d = new Date(sec * 1000); return d.getUTCFullYear() + '-' + pad(d.getUTCMonth() + 1) + '-' + pad(d.getUTCDate()) + ' ' + pad(d.getUTCHours()) + ':' + pad(d.getUTCMinutes()) + ':' + pad(d.getUTCSeconds()); }
  function wk(sec) { return new Date(sec * 1000).toLocaleDateString('en-US', {weekday: 'short', timeZone: 'UTC'}); }
  function local(sec) { return new Date(sec * 1000).toLocaleString(undefined, {weekday: 'short', year: 'numeric', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', second: '2-digit', timeZoneName: 'short'}); }
  function epochAt(sec, g) { return Math.floor((sec - g) / 30); }
  function target() {
    var d = $('ep-date').value, t = $('ep-time').value || '00:00:00';
    if (!/^\d{4}-\d{2}-\d{2}$/.test(d)) return null;
    t = t.trim(); if (/^\d{1,2}:\d{2}$/.test(t)) t += ':00';
    if (/^\d:/.test(t)) t = '0' + t;
    if (!/^([01]\d|2[0-3]):[0-5]\d:[0-5]\d$/.test(t)) return null;
    var ms = Date.parse(d + 'T' + t + 'Z');
    return isNaN(ms) ? null : Math.floor(ms / 1000);
  }
  function forward() {
    var s = target(), rows = '', sh = '';
    if (s === null) { $('ep-fwd').innerHTML = '<tr><td colspan="5" class="muted">Enter a date and a 24-hour UTC time, e.g. 13:00:00.</td></tr>'; $('ep-sh').textContent = ''; $('ep-local').textContent = ''; return; }
    $('ep-local').textContent = 'Unix timestamp ' + s + ' · ' + wk(s) + ' ' + utc(s) + ' UTC · your local time: ' + local(s);
    sh = "date --utc --date='" + utc(s) + "' +%s\n# → " + s + '\n';
    NETS.forEach(function (n) {
      var e = epochAt(s, n[1]), back = n[1] + e * 30, exact = back === s;
      rows += '<tr><td>' + n[0] + '</td><td><strong class="ep-mono" style="font-size:1rem">' + e + '</strong></td><td>' + wk(back) + ' ' + utc(back) +
        '</td><td>' + (exact ? '<span class="ep-ok">exact</span>' : '<span class="ep-bad">' + (s - back) + ' s before target</span>') +
        '</td><td class="ep-mono">' + (e - 1) + ' <span class="muted">(' + utc(back - 30).slice(11) + ')</span></td></tr>';
      sh += '\n# ' + n[0] + '\necho $(( (' + s + ' - ' + n[1] + ') / 30 ))\n# → ' + e +
            '\ndate --utc -d @$(( ' + n[1] + ' + ' + e + ' * 30 ))\n# → ' + utc(back) + ' UTC\n';
    });
    $('ep-fwd').innerHTML = rows;
    $('ep-sh').textContent = sh;
  }
  function backward() {
    var v = $('ep-epoch').value, rows = '';
    if (!/^\d+$/.test(v)) { $('ep-back').innerHTML = '<tr><td colspan="3" class="muted">Enter a whole epoch number.</td></tr>'; return; }
    NETS.forEach(function (n) { var s = n[1] + Number(v) * 30; rows += '<tr><td>' + n[0] + '</td><td>' + wk(s) + ' ' + utc(s) + '</td><td>' + local(s) + '</td></tr>'; });
    $('ep-back').innerHTML = rows;
  }
  function tick() {
    var s = Math.floor(Date.now() / 1000);
    NETS.forEach(function (n) { var e = epochAt(s, n[1]); $('ep-now-' + n[2]).textContent = e.toLocaleString('en-US');
      $('ep-now-' + n[2] + '-t').textContent = 'started ' + utc(n[1] + e * 30) + ' UTC'; });
  }
  $('ep-round').addEventListener('click', function () {
    var s = target(); if (s === null) return; s = Math.round(s / 3600) * 3600;
    $('ep-date').value = utc(s).slice(0, 10); $('ep-time').value = utc(s).slice(11); forward();
  });
  $('ep-nowbtn').addEventListener('click', function () {
    var s = Math.floor(Date.now() / 1000); $('ep-date').value = utc(s).slice(0, 10); $('ep-time').value = utc(s).slice(11); forward();
  });
  ['input', 'change'].forEach(function (ev) {
    $('ep-date').addEventListener(ev, forward); $('ep-time').addEventListener(ev, forward); $('ep-epoch').addEventListener(ev, backward);
  });
  forward(); backward(); tick(); setInterval(tick, 1000);
})();
</script>
"""


def epoch_page(page):
    body = STYLE + BODY.replace('__MAIN__', str(MAINNET_GENESIS)).replace('__CAL__', str(CALIBNET_GENESIS))
    return page(title='Epoch calculator',
                description='Convert dates to Filecoin epochs and back, for mainnet and Calibration.',
                current='epoch', subtitle='Plan network upgrade epochs: date and time to epoch, epoch to date, for Mainnet and Calibration.',
                body_html=body, path='epoch.html', noindex=True)
