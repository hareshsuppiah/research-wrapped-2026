# Research Wrapped

![Five cards from the demo video: title, top authors, top papers, a globe of countries, and the summary card](docs/preview.jpg)

Every December your music app tells you what you listened to. I wanted the same thing for the research papers I read, so I built it.

Research Wrapped reads your browser history on your own machine, picks out the visits that were research papers, looks each paper up in [OpenAlex](https://openalex.org) (an open catalogue of scholarly works), and renders a 68-second vertical video (1080 × 1920) in the style of a year-end Wrapped story. It shows your top papers, top authors, reading genres, the countries your reading came from, your oldest and most-cited reads and a reading personality.

The whole thing is about 1,000 lines of Python and 1,200 lines of TypeScript (React). It needs no accounts, keys or servers.

## Quick start

You need [uv](https://docs.astral.sh/uv/) for the Python side and [Node.js](https://nodejs.org) 20 or later for the video. I've tested it on macOS. The Linux and Windows browser paths are in the code but untested.

To see the demo video first:

```bash
git clone https://github.com/hareshsuppiah/research-wrapped-2026
cd research-wrapped-2026/video
npm install
npm run dev        # opens Remotion Studio in your browser, using the demo data
```

To make your own:

1. Copy the settings file and add your name, so your own papers are left out:

   ```bash
   cp config.example.toml config.toml
   ```

2. Run the pipeline. It reads your browser history, looks the papers up and writes the numbers the video shows:

   ```bash
   uv run python pipeline/run.py
   ```

3. Open `data/review.csv` and read the list. Anything you don't want in a public post goes in `[privacy] exclude` in `config.toml`. Then rerun the pipeline. It's fast the second time, because every API response is cached.

4. Render:

   ```bash
   cd video
   npm run dev        # preview
   npm run render     # writes out/research-wrapped.mp4 at the repo root
   ```

## How it works

```
browser history (SQLite) ─┐
Google Takeout (JSON)     ├─► harvest.py ─► events.csv ─► resolve.py ─► papers.json ─► stats.py ─► wrapped.json ─► Remotion ─► .mp4
DOI list (CSV)            │                                   ▲
~/Downloads PDFs (macOS) ─┘                          OpenAlex + Crossref
```

There are three Python steps and a video. Each step reads the previous step's file, so you can stop anywhere, look at the file and rerun only what you changed. `pipeline/run.py` runs all three.

### 1. Harvest: which visits were papers? (`pipeline/harvest.py`)

Browsers keep history in a SQLite database. Chrome, Edge, Brave, Arc and Vivaldi use the same schema: a `urls` table and a `visits` table, with timestamps in microseconds since 1 January 1601. Firefox uses `moz_places` and `moz_historyvisits`, with timestamps from 1970. The script copies each database (the browser keeps it locked) and reads every visit in your chosen year. Times are converted to your computer's time zone, so a paper you open at 9 am counts on that day, not on the day before in UTC.

Most of the work is in `extract(url)`, which decides whether a URL is a paper and, if so, which paper:

- **A DOI in the URL** (`10.xxxx/...`). This covers most publishers. `clean_doi()` strips what publishers add after it: `/full`, `/pdf`, `.pdf`, LWW's `~title-slug`, supplement paths and Oxford's trailing page numbers.
- **Other identifiers.** arXiv IDs become DataCite DOIs. The script also reads PubMed IDs, PubMed Central IDs, Nature article IDs and ScienceDirect PIIs.
- **Library proxies.** `www-sciencedirect-com.ezproxy.uni.edu` becomes `www.sciencedirect.com` again.
- **The page title, as a last resort.** On known journal sites, an article page with no identifier in its URL is still one paper. The script keeps the tab title and strips the `| Journal Name` suffix.

Some sites are never counted. Peer review and submission systems are always excluded, because manuscripts under review are confidential. So are sign-in pages, ORCID and Google Scholar searches.

Opening one paper often logs several history entries: the doi.org redirect, the publisher page, the PDF. Those, and visits that appear in two sources (your local history and a Takeout export), are merged into one event per paper per minute.

The output is `data/events.csv`, one row per paper visit:

```
source,time,host,id_type,id_value,title,seconds,url
chrome:Default,2026-03-01T09:12:44+11:00,www.nature.com,doi,10.1038/nature14539,Deep learning,95,https://...
```

### 2. Resolve: what is each paper? (`pipeline/resolve.py`)

Visits are grouped by identifier, then looked up:

- DOIs go to OpenAlex in batches of 40 per request.
- PubMed and PubMed Central IDs are looked up one at a time.
- ScienceDirect PIIs are tried through Crossref. Crossref often doesn't know them, so most of these papers are found by title instead.
- Titles go to OpenAlex search. A result counts only if it is at least 85% similar to the tab title, or starts with the same 20 or more characters (tab titles are often cut short).
- Anything that fails by identifier gets a second try by title.

Each match gives the full record: authors, their institutions and countries, journal, publication date, topics and citation count. Visits to the same paper through different URLs merge on the OpenAlex ID. Crossref supplies a second citation count, because OpenAlex can lag behind. Institutions are fetched with their coordinates for the globe.

Your own papers are flagged here, by matching author names from your config on your machine. Your name is never sent anywhere.

Every response is cached in `data/cache/`, keyed by URL, so reruns are free and work offline.

### 3. Stats: what goes on each card? (`pipeline/stats.py`)

This step turns `papers.json` into `video/src/data/wrapped.json`. Every number has a plain rule:

| Card | Rule |
|---|---|
| Papers | Distinct papers, minus your own, datasets and corrections |
| Visits and days | Paper visits after merging repeats, and the number of distinct days with at least one |
| Fields | Distinct OpenAlex fields (for example Medicine, Computer Science) |
| Genres | Up to five, from regex rules in `[genres]`, or your top OpenAlex subfields if you leave it empty. Everything else is "Side Quests". |
| Top authors | Most distinct papers read |
| Top paper | Most distinct days you opened it |
| Time span | Newest publication year minus oldest. The card names your oldest read and your freshest: the paper you opened soonest after it came out. "Came out" is the earliest full date in OpenAlex or Crossref, usually the online-first date. OpenAlex uses 1 January when it only knows the year, so that date counts only if Crossref agrees. |
| Countries | Countries of the authors' institutions |
| Most-cited read | The journal article or review with the highest citation count (the higher of OpenAlex and Crossref) |
| Hidden gems | Journal articles and reviews at least two years old with fewer than 10 citations. Conference abstracts and new papers are left out, because they haven't had time to be cited. |
| Personality | One of five, chosen by simple thresholds in `main()`: Deep Diver, Time Traveller, Cross-Pollinator, Early Adopter or Curator |

Papers from `hide_institutions` count in the totals but never appear by name, so every card that names a paper or author picks from the rest. A card with nothing to show (no hidden gems, say) is left out of the video, and the wording adapts to small numbers.

It also writes `data/review.csv`, your full reading list ranked by days, for a check by eye before you post.

### 4. Video (`video/`)

The video is a [Remotion](https://www.remotion.dev) project: each card is a React component in `video/src/scenes/`, and `ResearchWrapped.tsx` lines them up with a soft dip between cards. Each card reads `wrapped.json` and nothing else.

The moving backgrounds are a WebGL fragment shader (`Contours.tsx`): layered simplex noise drawn as contour lines with grain and an iridescent colour shift. On most cards a mask keeps the area behind the text dark, so it stays readable. The field pulses every 15 frames, which is one beat at 120 BPM and 30 fps, and every card and transition length is a multiple of 15. If you add a 120 BPM track, the cuts land on the beat.

The typeface is [Archivo](https://fonts.google.com/specimen/Archivo), a variable font with a width axis. The cards use it extra wide for headings and condensed italic for the wordmark.

## Configuration

Everything personal lives in `config.toml`, which git ignores. `config.example.toml` documents every setting. The ones you are most likely to change:

| Setting | What it does |
|---|---|
| `year` | The year to wrap |
| `locale` | How dates look on the cards, for example `"en-US"` (Sep 30) or `"en-GB"` (30 Sept). Defaults to your computer's region. |
| `[you] names` | Words in author names that mark a paper as yours, for example your surname |
| `[sources] browsers` | `"auto"` reads every browser it finds; or list them, for example `["chrome"]` |
| `[sources] takeout_files` | Google Takeout exports, to go back further than local history (see below) |
| `[sources] doi_files` | CSV files with `doi` and `date` columns. A Zotero CSV export works. |
| `[privacy] hide_institutions` | OpenAlex institution IDs whose papers count in the totals but are never named, for example your own university's, so colleagues' work doesn't fill the video |
| `[privacy] exclude` | DOIs or OpenAlex IDs to drop |
| `[genres]` | Your own reading genres as `name = "regex"` |

To use a different settings file, pass `--config path/to/file.toml` or set `RW_CONFIG`. The demo is just another settings file: `uv run python pipeline/run.py --config examples/demo.toml`.

**More history.** Browsers keep about 90 days of history on disk, so a run in December misses most of the year. Google Takeout can export Chrome history (`Chrome/BrowserHistory.json`) or your Google activity (My Activity, JSON format). Depending on your account's sync and activity settings, these can go further back. Add the file to `takeout_files`.

**API limits.** OpenAlex and Crossref are free and need no key. Without a key, OpenAlex gives you a small daily allowance. A typical year of reading uses a few hundred requests, and the cache means you only pay for each one once. For more, set `OPENALEX_API_KEY` (a free key from openalex.org). To join the APIs' "polite pool", set `OPENALEX_MAILTO` to your email address.

## Privacy

What leaves your machine: DOIs, PubMed IDs, PIIs and tab titles from journal sites, sent to OpenAlex and Crossref. With `OPENALEX_MAILTO` set, your email address is sent too.

What doesn't: your browsing history, the names in your config, or anything else in `data/`.

Before you post, two things are worth checking:

- **Confidential work.** Peer review sites are excluded by default, but a paper you read for a study under embargo isn't marked as such anywhere. Read `data/review.csv`.
- **The people you name.** The authors card names real researchers. That's the point, but check you're happy with it.

## Limits

- A visit isn't a read. A paper you opened for ten seconds counts the same as one you studied for a week. "Days" (distinct days you opened it) is the most honest measure available, so the rankings use it.
- Safari isn't supported: macOS only lets apps with Full Disk Access read its history.
- OpenAlex is good but not perfect. Affiliations are sometimes missing, and a few authors are placed in the wrong country.
- Title matching misses some papers. They are listed under `unresolved` in `data/papers.json`.
- There's no music yet. The beat grid is ready for it.

## Tests

```bash
uv run pytest
```

The tests cover URL parsing, DOI cleaning, proxy decoding, tab titles, each history format and the genre rules. None of them use the network.

## Credits and license

The code is MIT licensed (see `LICENSE`).

- Paper data comes from [OpenAlex](https://openalex.org) (CC0) and [Crossref](https://www.crossref.org).
- Archivo is under the SIL Open Font License (`video/public/fonts/OFL.txt`).
- Country shapes come from [world-atlas](https://github.com/topojson/world-atlas) (Natural Earth).
- Video rendering uses [Remotion](https://www.remotion.dev), which has its own license. It's free for individuals and companies of up to three people; larger companies need a company license. See [remotion.dev/license](https://www.remotion.dev/license).

This is an independent project. It isn't affiliated with or endorsed by Spotify, and it uses none of Spotify's names, logos or fonts in the video.
