# Filecoin Governance Hub

🔗 **Live:** [Lifecycle (home)](https://filecoinfoundationweb.github.io/fips-dashboard/) · [Overview](https://filecoinfoundationweb.github.io/fips-dashboard/overview.html) · [FIPs](https://filecoinfoundationweb.github.io/fips-dashboard/fips-dashboard-static.html) · [Core Devs](https://filecoinfoundationweb.github.io/fips-dashboard/core-devs.html) · [Implementers](https://filecoinfoundationweb.github.io/fips-dashboard/implementers.html) · [Upgrades](https://filecoinfoundationweb.github.io/fips-dashboard/network-upgrades.html) · [Timeline](https://filecoinfoundationweb.github.io/fips-dashboard/fips-timeline-tracker.html)

One place to keep up with Filecoin governance. It pulls the public records in [filecoin-project/FIPs](https://github.com/filecoin-project/FIPs) and [filecoin-project/core-devs](https://github.com/filecoin-project/core-devs) into a readable site: proposals and their status, Core Devs meetings with recordings and notes, network upgrades, and open discussions. It's read-only. It never changes a status, assigns a number or decides an outcome; that stays with the process in [FIP-0001](https://github.com/filecoin-project/FIPs/blob/master/FIPS/fip-0001.md).

## What it shows

**Overview** (`overview.html`)
- The latest Core Devs meeting: topics, FIPs mentioned, recording (playable in the page for YouTube), notes and agenda.
- **Open now**: Last Calls in progress, the next meeting's agenda issue and any scheduled upgrade.
- **Recent activity**: a 90-day feed of FIP status changes, meetings, upgrade activations and new FIP discussions.
- Most recently active FIP discussions, and links for getting involved.

**Lifecycle** (`index.html`, the home page; `fip-lifecycle.html` redirects here)
- **Explainers** drawn from the FIPs repo: what a FIP is and who's involved (the FIP editors list is read from FIP-0001 on every build), proposing a FIP step by step, the types of FIP with live counts, and what a FIP must contain.
- **How a FIP moves**: the FIP-0001 path (Idea → Draft → Last Call → Accepted → Final) with how many FIPs are at each stage and the median time to the next one, plus the side outcomes (Rejected, Withdrawn, Superseded, Active).
- **Where open FIPs are now**: every Draft, Last Call and Accepted FIP with time in stage, when Core Devs or the implementers last discussed it, and whether it's a candidate for the next upgrade or already shipped.
- **Live on mainnet, still Accepted**: FIPs shipped in an activated upgrade but not yet marked Final, flagged for editors.
- **How long stages take** (medians over 2 years) and a **stage guide** paraphrasing FIP-0001.

**Core Devs** (`core-devs.html`)
- Latest meeting in detail, and **FIPs on the agenda**: every FIP mentioned in the last 6 meetings' notes, how often, when it was last discussed and whether it has shipped. Mentions are shown as discussion, not decisions.
- A searchable archive of every meeting (filter by FIP number, meeting number or topic) with recording, notes or slides, and agenda links.

**Implementers** (`implementers.html`)
- The latest implementers' call: summary, upgrades and FIPs mentioned, recording (playable in the page for YouTube) and notes.
- **Network upgrade discussions**: for the upcoming and most recent upgrades, the implementers' calls that named each one or discussed its FIPs.
- The full call log from the implementers' meeting database in Notion, searchable by FIP, NV or topic.
- **Meeting notes**: each call's public "AI Meeting Notes" (topic headings and points), shown open on the latest call and expandable in the log. Attributions such as "(Name)" and raw URLs are removed; async team updates aren't published.

**Upgrades** (`network-upgrades.html`)
- Every network upgrade from `upgrades.json`: mainnet and calibration dates, epoch, actors version, included FIPs and the upgrade write-up.
- **Discussed in N calls**: the Core Devs meetings and implementers' calls that discussed each upgrade. A call counts when it names the upgrade (NV27, "network upgrade 27" or its name, e.g. Golden Week) or mentions one of its FIPs in the 400 days before mainnet activation. Each entry says which.
- **Scope planning**: for upgrades that haven't shipped yet, the candidate FIPs from the public `nvNN Network Upgrade Planning` discussion in core-devs, with readiness (ready, at risk, carried over), status, timeline and T-shirt size; the milestone dates; the naming note; and the Core Devs meetings and implementers' calls that named the upgrade. Rebuilt every run, so edits to the discussion show up within 6 hours.
- **Accepted, not yet in an upgrade**: Accepted FIPs not listed in any upgrade, with when Core Devs last discussed them.

**FIPs** (`fips-dashboard-static.html`)
- **Last Call**: FIPs currently in Last Call, when they entered, when the review period ends (`review-period-end` from the FIP file, or the FIP-0001 default of 14 days, marked *est.*) and where to comment. Past Last Calls with their outcome and duration.
- **In flight**: Draft, Last Call, Accepted and Deferred FIPs that changed status in the last year, with the date, time since and when Core Devs last discussed them. Longer-running ones are only counted in a footnote (they still appear under All FIPs by status).
- **Consistency check**: FIPs where the README table and the FIP's own `status:` line disagree, or that appear in only one of them. Flagged for editors; the dashboard doesn't say which is right.
- **Open pull requests**: matched to FIPs by the files they change, with review state (approved, changes requested, awaiting review, draft) and days since last activity.
- **All FIPs by status**, with open-PR counts.

**Timeline** (`fips-timeline-tracker.html`)
- Every status change in the README, dated by commit and linked to it, back to December 2020.
- A count of transitions (e.g. Draft → Last Call) over the last 24 months.

**FIP pages** (`fip/0119.html`)

One page per FIP, linked from every FIP number on the site and reachable from the search box in the header (type a number or words from the title; press `/` to jump to it).
- What it proposes: the FIP's own Simple Summary (or Abstract), with a link to the full text.
- At a glance: where it is on the Draft → Last Call → Accepted → Final path, time in stage, type, authors, the network upgrade it shipped in or is a planning candidate for, the FIPs it requires and its discussion thread.
- A Last Call or Draft banner with the review deadline and a button to comment, while input still counts.
- Status history from the README, with commits and past Last Call windows; every Core Devs meeting and implementers' call whose notes mention it; open PRs; ways to take part, a short glossary, and previous / next FIP.

**This week** (top of the home page)

Last Calls with days left, the next Core Devs agenda and latest meeting, a countdown to the next network upgrade (or the one in planning), and status changes in the last 7 days.

**Follow along without visiting**

- `feed.xml`: RSS of FIP status changes, Last Calls opening, upgrade activations and Core Devs meetings (last 120 days).
- `calendar.ics`: Core Devs and implementers' calls, Last Call review deadlines and upgrade dates on mainnet and calibration. Subscribe by URL in Google Calendar, Outlook or Apple Calendar and it refreshes as the site rebuilds.

**Editor checklist** (`editors.html`)

Signals from the records for FIP editors: Last Calls past their review period, FIPs live on mainnet but still Accepted, README/file status mismatches, PRs idle 30+ days, Drafts with no activity for a year, and open FIPs with no discussion link. Prompts, not judgments. Each FIP page also has a "Where it's at" list built the same way, and "The FIP's text mentions" tags (storage providers, clients, smart contract developers, wallets and exchanges, RPC and tooling) found by searching the FIP's own wording; they're labelled as such and aren't an impact assessment.

**Upgrade readiness**

The Upgrades page opens with a "Get ready for NVxx" checklist for the next upgrade (or one that shipped in the last 30 days): dates, epoch, actors version, the client releases (Lotus, Venus, Forest, Curio) named in the core-devs upgrade notes, and what changes. Every upgrade card lists its client releases too.

**Open data and feedback**

- `data.json`: every FIP (status, history, Last Call, upgrade, discussion links, mentions) and every upgrade (dates, FIPs, client releases), for anyone to build on.
- "Report a data problem" on every page opens a pre-filled GitHub issue.
- `og/*.png`: link-preview images for every page and FIP, so links shared in Slack, X or Discord show a card. Drawn with Pillow (installed by the workflow); without it pages just don't advertise an image.

**Optional features** (`data/site.json`, all off until filled in)

- `analytics`: privacy-friendly page counts with Plausible (`provider: plausible`, `domain`) or GoatCounter (`provider: goatcounter`, `goatcounter_code`).
- `giscus`: embed each FIP's GitHub discussion on its page so people can read and reply there (as themselves). Needs the [giscus app](https://github.com/apps/giscus) installed on `filecoin-project/FIPs` by that org, and the `repo_id` / `category_id` from [giscus.app](https://giscus.app).
- `digest_signup_url`: a sign-up page for the email digest (e.g. a Google Group or Buttondown form), shown in the footer and the This week card.

**Checks**

`check_site.py` builds nothing; it checks the built site: every page present, every internal link and image resolves, the feed and calendar are valid, and the search index and `data.json` agree. The update workflow runs it before publishing, so a broken build never goes live, and `.github/workflows/check.yml` runs the full build and check on every pull request.

**Internal report** (not published)
- `python3 internal_report.py` writes `internal/fips-internal-report.html`: every in-flight FIP with its full time in status and authors, the complete Last Call history, the consistency check and PRs idle 30+ days. `internal/` is gitignored and the workflow never commits it, so it stays off GitHub Pages. Share the file directly.

## How it works

The scripts clone `filecoin-project/FIPs` (about 25 MB) and `filecoin-project/core-devs` and read them locally: the FIPs README table and its full git history, each FIP file's front matter, the core-devs meetings table, meeting notes and `upgrades.json`. Only open PRs, FIP discussions and open agenda issues come from the GitHub API; if those calls fail, the pages still build and say what's missing. Everything is Python standard library; no `pip install` needed.

| File | Purpose |
|---|---|
| `fip_utils.py` | Parsing (README table across its historical layouts, FIP front matter), git history, status timeline, Last Call windows, PR matching and review state |
| `core_devs.py` | Core Devs meetings (README table + notes), recordings, FIP mentions, network upgrades, open agenda issues |
| `implementers.py` | Implementers' calls from the public Notion meetings database (API token or CSV export as fallbacks) |
| `lifecycle_explainers.py` | Explainer sections for the lifecycle page, paraphrasing FIP-0001 and proposing.md |
| `scope_planning.py` | Upgrade scope planning parsed from the core-devs planning discussions |
| `fip_pages.py` | Builds `fip/NNNN.html` for every FIP, the This week card, `fips-index.json` (search), `feed.xml` and `calendar.ics` |
| `extras.py` | Editor checklist, "where it's at", text mentions, upgrade readiness, `data.json`, optional features from `data/site.json` |
| `og_cards.py` | Link-preview images (optional, needs Pillow) |
| `check_site.py` | Checks the built site before it's published |
| `generate_hub.py` | Builds `index.html` (lifecycle), `overview.html`, `core-devs.html`, `implementers.html` and `network-upgrades.html` |
| `theme.py` | Shared page shell: navigation, Filecoin colors, Archivo font, light/dark mode, the corgi |
| `generate_fips_dashboard.py` | Builds `fips-dashboard-static.html` |
| `fips_timeline_tracker.py` | Builds `fips-timeline-tracker.html` |
| `fetch_fip_prs.py` | Prints open PRs and review state to the terminal |
| `internal_report.py` | Builds the unpublished internal report in `internal/` |
| `fpv.py` | Builds the unlisted `fpv.html` (type "fpv" in the search box): Service Orchestrators and their Filecoin Pay volume under FIP-0118, read live from an fpv-indexer in the browser |

## Usage

```bash
python3 generate_fips_dashboard.py
python3 fips_timeline_tracker.py
python3 generate_hub.py
python3 -m http.server 8000   # then open http://localhost:8000/ (the lifecycle page)
```

Optional environment variables:
- `GITHUB_TOKEN`: raises the GitHub API rate limit for PR and review lookups.
- `FIPS_REPO_DIR`, `CORE_DEVS_REPO_DIR`: paths to existing clones to reuse between runs.
- `NOTION_PUBLIC_SITE`: the public Notion site to read (default `https://filecoindev.notion.site`; empty to skip). `NOTION_MEETINGS_DB` overrides the database ID.
- `NOTION_TOKEN`: optional fallback, a Notion internal integration token.
- `IMPLEMENTERS_MATCH`: which rows count as implementers' calls, matched against the title and type columns (default `implement`; empty keeps every row).
- `NOTION_READ_BODIES=0`: with the token fallback, don't read call pages' bodies (they're only scanned for FIP and upgrade mentions).

### Implementers' calls

The implementers' Meetings database is published at [filecoindev.notion.site](https://filecoindev.notion.site/6e47427dee6c4095a90fec4bbe89929d), so `implementers.py` reads it from the public site with no token, the same way a visitor's browser does. Only public data is used, and only these parts of it: each call's title and date, its public page link, its agenda lines (with proposer names and raw URLs removed), recording links, and FIP and upgrade mentions. Hosts, attendees, @-mentions and the async-update tables are never published.

If the public site can't be read, the scripts fall back to the Notion API (`NOTION_TOKEN`, an internal integration the database is shared with) and then to `data/implementers-calls.csv`. If none works, the page says the log couldn't be loaded.


If the PR lookup fails (rate limit, network), the dashboard still builds and shows a notice in the PR section instead of claiming there are no PRs.

## Auto-update

`.github/workflows/update-dashboard.yml` rebuilds all the pages every 6 hours, on manual dispatch, and on pushes to `master` that change the scripts. See [PUBLISHING_GUIDE.md](PUBLISHING_GUIDE.md) for hosting options.

## Notes

- Status dates are when the README table showed the change, which can lag the decision itself by a few days.
- Core Devs topics come from each meeting's Agenda section (or its headings for older notes). Meetings whose notes are slides only show links, not topics.
- The README table only goes back to December 2020; FIPs whose status hasn't changed since then show that date as a floor.
- Colors use the public Filecoin palette (Filecoin Blue `#0090FF`, Filecoin Dark `#091B2A`) and Filecoin Foundation's Archivo typeface. Tokens are at the top of `theme.py` if the official brand guide differs.
- The corgi chases a FIP tennis ball, and it's clickable.

## License

This dashboard is provided as-is for tracking Filecoin Improvement Proposals. Unofficial community tool.
