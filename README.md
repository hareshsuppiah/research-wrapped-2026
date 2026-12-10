# Research Wrapped

![The title, top authors, top papers, globe and summary cards from the demo video](docs/preview.jpg)

Every December your music app shows you what you listened to. I wanted the same thing for the research papers I read, so I built it.

Research Wrapped scans your browser history on your own computer, picks out the visits that were research papers, looks each one up in [OpenAlex](https://openalex.org) (a free, open catalogue of scholarly works) and makes a vertical video of about 80 seconds for LinkedIn, Instagram or TikTok. It shows your top papers, top authors, reading genres, the countries your reading came from, your oldest and most-cited reads and your reading personality.

I've tested it on papers from all 26 OpenAlex fields, from Arts and Humanities to Veterinary. There's no account, key or server to set up, and your browser history is read on your own computer.

## Make yours

You don't need coding skills or a GitHub account. There are two ways:

- **With an AI agent.** If you use Claude Code, Codex or Antigravity, a skill installs everything and walks you through each step, including getting a full year of history from Google. The agent sees what the program prints, including the titles of papers you read, so they go to the company that runs the agent.
- **In Terminal or PowerShell.** You paste one line and it does the rest. Everything stays on your computer.

The first run takes 10 to 20 minutes, mostly downloads. You need about 1.5 GB of free space ([what that's for](#what-gets-installed)).

**What it needs.** Run it on the computer you read papers on, because it reads the browser history on that computer. Browsers keep only about three months of history, so on its own a run in December covers roughly September onwards. For the whole year, you need Google's copy of your history: you read in Chrome, signed in to your Google account, with your Chrome history saved to that account, so that Google's export has it. [Going back further than three months](#going-back-further-than-three-months) shows how to check and export it. The export takes a few minutes to a few hours to arrive, so you can make a video while you wait and run it again when the export arrives.

I built this on a Mac. I've covered Windows with automated tests, but I haven't tried it on a real Windows PC yet, so if something breaks there, please [open an issue](https://github.com/hareshsuppiah/research-wrapped-2026/issues).

### With an AI agent

1. Give your agent this message:

   ```
   Install the research-wrapped skill from https://github.com/hareshsuppiah/research-wrapped-2026/tree/main/skills/research-wrapped
   ```

2. Open a new chat and type `/research-wrapped` (in Codex, `$research-wrapped`), or ask it to make your Research Wrapped.

Before it starts, the agent tells you what it will see and asks you to agree. To install the skill yourself, copy the [skills/research-wrapped](skills/research-wrapped) folder into your agent's skills folder:

| Agent | Skills folder |
|---|---|
| Claude Code | `~/.claude/skills/` |
| Codex | `~/.agents/skills/` |
| Antigravity | `~/.gemini/config/skills/` (older versions: `~/.gemini/antigravity/skills/`) |

### In Terminal on a Mac

1. Open **Terminal**: press Cmd + Space, type `Terminal` and press Enter.
2. Paste this line and press Enter:

   ```
   curl -LsSf https://raw.githubusercontent.com/hareshsuppiah/research-wrapped-2026/main/install.sh | sh
   ```

3. It lists what it's about to download (the same list as in [What gets installed](#what-gets-installed)). Press Enter to go ahead.

Your Mac may ask whether Terminal can open files in your Downloads folder. It looks there for PDFs of papers you've downloaded. Either answer works.

### In PowerShell on Windows

1. Open **PowerShell**: click Start, type `PowerShell` and press Enter.
2. Paste this line and press Enter:

   ```
   powershell -ExecutionPolicy ByPass -c "irm https://raw.githubusercontent.com/hareshsuppiah/research-wrapped-2026/main/install.ps1 | iex"
   ```

3. It lists what it's about to download (the same list as in [What gets installed](#what-gets-installed)). Press Enter to go ahead.
4. If a browser is open, it asks you to close it, because Windows won't let anything read a browser's history while the browser is running. Quit it completely, including any icon near the clock, and press Enter.

### What happens next

1. It asks for your surname, so the papers you wrote are left out. Type it the way it appears on your papers and press Enter.
2. It reads your browser history and finds the papers. This takes a few seconds.
3. It looks each paper up in OpenAlex and Crossref. This takes a few minutes the first time, because Crossref answers one request a second.
4. It lists the papers your video names. To keep any of them off the cards, type their numbers and press Enter. They still count in your totals. Press Enter on its own to carry on.
5. It makes the video. The first time, it downloads the video tools first.

When it finishes, the video opens. It's saved in the `Research Wrapped` folder in your home folder, as `out/research-wrapped.mp4`.

### Check it before you post

Watch it through. Your full reading list, ranked by how many days you opened each paper, is in `data/review.csv` in the same folder. The video doesn't show dates. To see how far back your history went, look for the line that starts `your history covers` in the messages. If that's shorter than you want, see [Going back further than three months](#going-back-further-than-three-months).

Peer review and journal submission sites are always left out, because manuscripts under review are confidential.

To make the video again, for example after changing a setting, paste the same line again. It keeps your settings and saved lookups, so the second run is much faster, and it picks up any updates to the program.

### What gets installed

Everything goes into one folder called `Research Wrapped`, in your home folder on a Mac and in `C:\Users\<your name>` on Windows.

| What | What it's for | Where it comes from | Space |
|---|---|---|---|
| Research Wrapped | This program | This repository, on GitHub | 10 MB |
| uv | Runs the Python part of the program | [Astral](https://astral.sh), the company that makes it | 30 MB |
| Python | The language the history reader is written in. uv downloads it. | Astral's Python builds, on GitHub | 80 MB |
| Node.js | Runs the video maker. The installer checks the download against the checksums nodejs.org publishes and won't use it if they don't match. | [nodejs.org](https://nodejs.org) | 200 MB |
| Remotion and the packages it uses | Makes the video | [npmjs.com](https://www.npmjs.com) | 410 MB |
| Chrome Headless Shell | A copy of Chrome with no window, which Remotion uses to draw each frame | Remotion's download server, or Google's Chrome for Testing on some computers | 460 MB |
| Download caches | Make updates quicker | The same places | 100 MB |

That's about 1.3 GB, measured on a Mac. Each video adds about 85 MB, so leave about 1.5 GB free. The installer doesn't need an administrator password. It doesn't change your PATH or shell settings, writes nothing outside the folder apart from temporary files while it works, and leaves nothing running in the background. It doesn't use or change any Python, Node.js or uv you already have, so your other projects keep working as before. If you already have a different folder called `Research Wrapped`, the installer stops and leaves it alone. You can read everything it does in [install.sh](install.sh) (Mac) and [install.ps1](install.ps1) (Windows) before you paste the line.

To remove it all, copy your video somewhere else, then delete the `Research Wrapped` folder.

### Setting it up yourself

If you'd rather install the tools yourself, or your organisation blocks the installer:

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and the LTS version of [Node.js](https://nodejs.org).
2. Download this project (the green **Code** button, then **Download ZIP**) and unzip it.
3. In Terminal or PowerShell, go to the project folder and run `uv run python wrapped.py`.

Steps 1 to 5 under "What happens next" are the same. On Windows, close your browser first.

## If something goes wrong

| What you see | What to do |
|---|---|
| `running scripts is disabled on this system`, or PowerShell won't open | Your organisation blocks scripts. Ask IT, or set it up yourself (above). |
| `curl: (6) Could not resolve host` or `Couldn't download` | Check your internet connection and try again. |
| `can't read the history file while the browser is open` | Quit the browser completely, including any icon near the clock, and paste the line again. |
| `No paper visits found` | Check `year` in `config.toml`. If you read in a browser other than Chrome, Edge, Brave, Arc, Vivaldi or Firefox, see the limits below. |
| The video only covers the last few months | Browsers only keep about 90 days of history. See the next section. |
| `pages had only a title ... left out for now` | Your video is still made, minus a few papers. Run it again after midnight UTC to add them, or get a free key (see [Do I need an OpenAlex account?](#do-i-need-an-openalex-account)). Finished lookups are saved, so it carries on where it stopped. |
| `Can't reach OpenAlex` | Check your internet connection and try again later. |
| `uv: command not found` or `Node.js isn't installed` (if you set it up yourself) | Close Terminal or PowerShell, open it again and run the command again. If that doesn't help, reinstall the tool. |

## Going back further than three months

Browsers delete history older than about 90 days. Google keeps a longer copy only if you read in Chrome, signed in to your Google account, with your Chrome history saved to that account. Check that first:

1. Go to [myactivity.google.com](https://myactivity.google.com) and filter by Chrome. If you can see visits from early in the year, Google has them. If there's no Chrome filter, or the visits only start recently, Google didn't save them, and the video covers what your browser kept.
2. Go to [takeout.google.com](https://takeout.google.com) and click **Deselect all**. Tick **My Activity**. Under **All activity data included**, keep only **Chrome**. Under **Multiple formats**, choose **JSON**. Click through to **Create export**.
3. When the email arrives, download the ZIP and unzip it. Inside is `Takeout/My Activity/Chrome/MyActivity.json`.
4. Open `config.toml` in the `Research Wrapped` folder (with TextEdit or Notepad) and list the file after `takeout_files =`, for example:

   ```toml
   takeout_files = ["~/Downloads/Takeout/My Activity/Chrome/MyActivity.json"]
   ```

   Use forward slashes `/`, even on Windows. `~` means your home folder.

5. Paste the install line again (or run `uv run python wrapped.py` if you set it up yourself).

Chrome history is saved to your Google account only when **Web & App Activity** is on and its Chrome history option is ticked. On a work or university account, the option may not be there. To have the whole year next December, turn it on now in [Activity controls](https://myactivity.google.com/activitycontrols).

Takeout's **Chrome** option also exports browsing history, as `Takeout/Chrome/History.json` (older exports call it `BrowserHistory.json`). It often holds only the tabs open on your synced devices, which rarely go back more than a few weeks, but you can list it after `takeout_files =` too.

If you save papers in Zotero, you can include your library as well. Choose **File → Export Library**, pick **CSV** and save the file. List it after `doi_files =` in `config.toml`, the same way as above. The date you added each paper counts as the day you read it. Another reference manager works too, if it can save a CSV with a `DOI` column and a `Date Added` column.

Chrome deletes history after about 90 days, but it never deletes files you downloaded. On a Mac, each downloaded PDF remembers the web address it came from, and the program reads the PDFs in your Downloads folder automatically. To count the PDFs on another Mac you used this year:

1. Copy [scripts/list-downloaded-pdfs.sh](scripts/list-downloaded-pdfs.sh) to that Mac, open Terminal there and run `sh list-downloaded-pdfs.sh`. It saves a list on that Mac's Desktop. Nothing is uploaded.
2. Copy the list to this computer and add it after `doi_files =` in `config.toml`, the same way as above.

The list includes PDFs that aren't papers, such as receipts. The program keeps only the ones that lead to a paper.

You can use all of these together. A paper that turns up in more than one place is counted once.

## Do I need an OpenAlex account?

No. Lookups are anonymous. There's no account or key built in, and you don't need to sign up.

OpenAlex has two kinds of lookup. Fetching one paper or institution by its ID (a DOI, a PubMed ID) is free and unlimited. Searches and long lists come out of a small daily budget, shared by everyone on your network, so on a busy university network other people can use it up.

So the script fetches every paper and institution one at a time, the free way. For a page with only a title, it checks Crossref first (also free) to find the DOI. Only titles Crossref doesn't know need an OpenAlex search. If the day's budget is already used up, the script skips those few pages, makes the video anyway and tells you how many were left out so you can run it again after midnight UTC to add them. Every answer is saved in `data/cache`, so the same lookup never counts twice.

If you read a lot, or you're on a network with several users (a university, say), you can get a free key from [openalex.org](https://openalex.org) and set it as an environment variable called `OPENALEX_API_KEY`. A key gives you ten times the free budget, not shared with your network, so no title is ever skipped. You can also set `OPENALEX_MAILTO` to your email address. That's optional and tells OpenAlex who to contact if something goes wrong.

## How it works

```
browser history (SQLite) ─┐
Google Takeout (JSON)     ├─► harvest.py ─► events.csv ─► resolve.py ─► papers.json ─► stats.py ─► wrapped.json ─► Remotion ─► .mp4
DOI list (CSV)            │                                   ▲
~/Downloads PDFs (macOS) ─┘                          OpenAlex + Crossref
```

There are three Python steps and a video step. Each step reads the previous step's file, so you can stop anywhere, look at the file and rerun only what you changed. `wrapped.py` runs them all; `pipeline/run.py` runs only the three Python steps.

### 1. Harvest: which visits were papers? (`pipeline/harvest.py`)

Browsers keep history in a SQLite database. Chrome, Edge, Brave, Arc and Vivaldi use the same schema: a `urls` table and a `visits` table, with timestamps in microseconds since 1 January 1601. Firefox uses `moz_places` and `moz_historyvisits`, with timestamps from 1970. The script copies each database (the browser keeps it locked) and reads every visit in your chosen year. Times are converted to your computer's time zone, so a paper you open at 9 am counts on that day, not on the day before in UTC.

Most of the work is in `extract(url)`, which decides whether a URL is a paper and, if so, which paper:

- **A DOI in the URL** (`10.xxxx/...`). This covers most publishers. `clean_doi()` strips what publishers add after it: `/full`, `/pdf`, `.pdf`, LWW's `~title-slug`, bioRxiv's `v2`, supplement paths and Oxford's trailing page numbers.
- **Other identifiers.** PubMed and PubMed Central IDs (also through Europe PMC), Nature article IDs and Elsevier PIIs (ScienceDirect, Cell, The Lancet). arXiv IDs, old and new, become DataCite DOIs. eLife, NBER, ACL Anthology and RSC article numbers become their DOIs.
- **Library proxies.** `www-sciencedirect-com.ezproxy.uni.edu` becomes `www.sciencedirect.com` again.
- **The tab title, when the URL has no identifier.** Many article pages carry no ID in the URL: JSTOR, IEEE Xplore, Project MUSE, university repositories, and the tens of thousands of journals that run on Open Journal Systems. A page counts when the site looks scholarly (a journal, repository, publisher or academic domain) and the path looks like one article (`/article/`, `/record/`, `/handle/`, a PDF). The script keeps the tab title and strips the `| Journal Name` suffix. It only looks a title up if it's specific enough: three words and 25 characters, or eight characters in Chinese, Japanese or Thai, which don't put spaces between words.

Some sites are never counted. Peer review and submission systems are always excluded, because manuscripts under review are confidential. So are sign-in pages, ORCID, Google Scholar searches, course sites, news pages and university portals.

Opening one paper often logs several history entries: the doi.org redirect, the publisher page, the PDF. The script merges them into one event per paper per minute, along with visits that appear in two sources (your local history and a Takeout export).

The output is `data/events.csv`, one row per paper visit:

```
source,time,host,id_type,id_value,title,seconds,url
chrome:Default,2026-03-01T09:12:44+11:00,www.nature.com,doi,10.1038/nature14539,Deep learning,95,https://...
```

### 2. Resolve: what is each paper? (`pipeline/resolve.py`)

Visits are grouped by identifier, then looked up:

- DOIs, PubMed IDs and PubMed Central IDs are fetched from OpenAlex one at a time. Fetching a single work is free, so these never use the daily budget.
- PIIs are tried through Crossref. Crossref often doesn't know them, so most of these papers are found by title instead.
- Titles go to Crossref's title search first, because it's free and its records include translated titles. A match is then fetched from OpenAlex by its DOI, which is also free. Only titles Crossref doesn't know go to OpenAlex search, which uses the daily budget; once the budget runs out, remaining titles are skipped. Either way, a result counts only if it is at least 85% similar to the tab title, or starts with the same 20 or more characters (tab titles are often cut short).
- Anything that fails by identifier gets a second try by title.

Each match gives the full record: authors, their institutions and countries, journal, publication date, topics and citation count. Visits to the same paper through different URLs merge on the OpenAlex ID. Crossref supplies a second citation count, because OpenAlex can lag behind. Institutions are fetched one at a time (also free), with their coordinates for the globe.

Your own papers are flagged on your computer, by matching against the author names in your settings. Your name is never sent anywhere. The match ignores accents and case, so `Müller` also finds `MULLER`, but it doesn't guess spellings: `Mueller` is a different name.

Every response is cached in `data/cache/`, keyed by URL, so reruns are free and work offline.

### 3. Stats: what goes on each card? (`pipeline/stats.py`)

This step turns `papers.json` into `video/src/data/wrapped.json`. Every number has a plain rule:

| Card | Rule |
|---|---|
| Papers | Distinct papers, minus your own, datasets and corrections |
| Visits and days | Paper visits after merging repeats, and the number of distinct days with at least one |
| Fields | Distinct OpenAlex fields (for example Medicine, Computer Science) |
| Genres | Up to five, from regex rules in `[genres]`, or your top OpenAlex subfields if you leave it empty. Everything else is "Side Quests". |
| Top authors | Most distinct papers read. Papers with more than 50 authors are skipped here, so a physics consortium doesn't fill the card. |
| Top paper | Most distinct days you opened it |
| Time span | Newest publication year minus oldest. The card names your oldest read and your freshest: the paper you opened soonest after it came out. "Came out" is the earliest full date in OpenAlex or Crossref, usually the online-first date. OpenAlex uses 1 January when it only knows the year, so that date counts only if Crossref agrees. |
| Countries | Countries of the authors' institutions |
| Most-cited read | The journal article or review with the highest citation count (the higher of OpenAlex and Crossref) |
| Hidden gems | Journal articles and reviews at least two years old with fewer than 10 citations. Conference abstracts and new papers are left out, because they haven't had time to be cited. |
| Personality | One of five (Deep Diver, Time Traveller, Cross-Pollinator, Early Adopter or Curator), chosen by simple thresholds in `main()` |

Papers from `hide_institutions`, `hide` and `hide_topics` count in the totals but never appear by name, so every card that names a paper or author picks from the rest. A card with nothing to show (no hidden gems, say) is left out of the video, and the wording adapts to small numbers.

Before writing anything, `pipeline/checks.py` checks the numbers against each other: the genre counts add up to the paper total, nothing hidden is named on a card, the oldest paper really is the oldest, no paper was opened before it came out, and so on. Any problem is printed.

It also writes `data/review.csv`, your full reading list ranked by days, for a check by eye before you post.

### 4. Video (`video/`)

The video is a [Remotion](https://www.remotion.dev) project: each card is a React component in `video/src/scenes/`, and `ResearchWrapped.tsx` lines them up with a soft dip between cards. Each card reads `wrapped.json` and nothing else.

The moving backgrounds are a WebGL fragment shader (`Contours.tsx`): layered simplex noise drawn as contour lines with grain and an iridescent colour shift. On most cards a mask keeps the area behind the text dark, so it stays readable. Every card and transition length is a multiple of 15 frames, which is one beat at 120 BPM and 30 fps. The built-in music is 120 BPM, so cards change on the beat (see [Music](#music)).

The top-paper card shows a picture of the paper's web page. Before each render, `video/scripts/page-picture.mjs` opens the paper's DOI link in the same headless Chrome that draws the video, using a new empty profile, so none of your own cookies or sign-ins are used. It closes cookie banners, hides ads and any "access provided by" line that names your library, and checks the paper's title is on the page. If the publisher's page doesn't open, or asks to check for a human, it tries open copies that OpenAlex lists, such as arXiv, PubMed Central or a university repository. If none works, the card shows a plain cover instead. Set `page_picture = false` under `[privacy]` to always use the plain cover.

The typeface is [Archivo](https://fonts.google.com/specimen/Archivo), a variable font with a width axis. The cards use it extra wide for headings and condensed italic for the wordmark. Names in right-to-left scripts are isolated so punctuation stays in place, and Chinese, Japanese and Korean surnames are taken from the front of the name.

To preview the video with made-up data, run `npm install` and then `npm run dev` inside the `video` folder. Remotion Studio opens in your browser.

## Settings

Everything personal lives in `config.toml`, which `wrapped.py` creates on its first run and git ignores. `config.example.toml` explains every setting. The ones you're most likely to change:

| Setting | What it does |
|---|---|
| `year` | The year to wrap |
| `[you] names` | Words in author names that mark a paper as yours, for example your surname |
| `[sources] browsers` | `"auto"` reads every browser it finds; or list them, for example `["chrome"]` |
| `[sources] takeout_files` | Google Takeout exports, to go back further than local history |
| `[sources] doi_files` | CSV files with a `DOI` column and a date column such as `Date Added`. A Zotero CSV export works. |
| `[privacy] hide_institutions` | OpenAlex institution IDs whose papers count in the totals but are never named, for example your own university's, so colleagues' work doesn't fill the video |
| `[privacy] hide_topics` | Patterns for topics to keep off the cards, for example `'drug trial\|phase 3'` for a confidential project. Matching papers count in the totals but are never named. |
| `[privacy] hide` | Specific papers (DOIs or OpenAlex IDs) to count but never name |
| `[privacy] exclude` | DOIs or OpenAlex IDs to drop |
| `[privacy] page_picture` | `false` shows a plain cover on the top-paper card instead of a picture of the paper's web page |
| `[genres]` | Your own reading genres as `name = "regex"` |

TextEdit and Word turn straight quotes into curly ones as you type. You can leave them, because the settings reader straightens them.

To use a different settings file, add `--config path/to/file.toml`, or set `RW_CONFIG`.

## Music

The video comes with its own soundtrack, an upbeat 120 BPM synth track. Before each render, `video/scripts/make-music.mjs` writes it from scratch, note by note. No samples or recordings go into it, so there's no one to license it from and nothing to credit. The code that makes it is MIT licensed like the rest. Cards change on the beat, a soft swish marks each change, and the music fades out over the last two seconds.

To use your own track instead, save it in the `video/public` folder as `music.mp3` (or `music.m4a` or `music.wav`) and paste the install line again. Only use music you have the rights to. A 120 BPM track keeps the cards on the beat. Git ignores the file, so it stays on your computer.

The music plays about 4 dB quieter than the track itself, so the video doesn't blare when someone turns the sound on. To change that, edit `LEVEL` in `video/src/ResearchWrapped.tsx` (1 plays the track as it is).

To use a song from Instagram's or TikTok's own library, add it in the app as usual and turn the video's original sound down to zero.

## Does it work for my field?

Two kinds of test check this, and you can run both.

**Real papers from every field.** `validation/fields.py` takes a random sample of real papers from each of OpenAlex's 26 fields, from Arts and Humanities to Veterinary, along with the web page each one lives on. That page might be a publisher's site, a university repository or a Chinese, Japanese, Korean, Russian or Latin American platform. It writes those visits into a fake browser history, runs the whole pipeline on it and counts how many come back as the right paper. In the latest run (10 papers per field, 259 in all), 93% of the pages were recognised as papers and 90% came back as exactly the right record. Four (1.5%) came back as a record with the same title: three were another version of the same work, such as a preprint, and one was a different case report with an identical title. The pages it missed are mostly small regional platforms.

```bash
uv run python validation/fields.py --per-field 10                # needs the internet; about 15 minutes and most of a day's free OpenAlex budget
uv run python validation/fields.py --per-field 10 --harvest-only # recognition only, no lookups
```

**Simulated readers.** `validation/synth.py` invents nine readers and runs each through the stats and checks: a historian reading papers back to 1820, most with no affiliations; a particle physicist reading papers by 2,500-member collaborations; a clinician whose reading is mostly from their own hospital; a chemist reading authors whose names are written in Chinese, Japanese, Arabic and Greek; someone who read three papers all year; someone who read 2,500; a reader whose papers are all hidden; and records with missing dates, journals and affiliations. It also covers time zones from UTC−8 to UTC+13 and years other than this one.

```bash
uv run python validation/synth.py            # checks only
uv run python validation/synth.py --render   # also renders every card for each reader into out/validation/
```

## Privacy

**In Terminal or PowerShell,** only identifiers and titles leave your computer. DOIs, PubMed IDs, PIIs and tab titles from paper pages go to OpenAlex and Crossref, and so does your email address if you set `OPENALEX_MAILTO`. To take the picture on the top-paper card, the video step also opens that one paper's page, the same as clicking its DOI link (`page_picture = false` turns this off). Your browsing history, the names in your settings and everything else in `data/` stay on your computer.

**With an AI agent,** the program does the same, but the agent also sees what the program prints: the titles of papers you read, the papers your video names and your surname. They go to the company that runs the agent, as part of your chat. Your browser history file itself isn't uploaded.

Before you post, check two things:

- **Confidential work.** Peer review sites are excluded, but a paper you read for a study under embargo isn't marked as such anywhere. Read `data/review.csv`.
- **The people you name.** The authors card names real researchers. That's the point, but check you're happy with it.

## Limits

- A visit isn't a read. A paper you opened for ten seconds counts the same as one you studied for a week. "Days" (distinct days you opened it) is the most honest measure available, so the rankings use it.
- It reads Firefox and the Chromium browsers (Chrome, Edge, Brave, Arc, Vivaldi). Safari isn't supported, because macOS only lets apps with Full Disk Access read its history.
- Linux paths are in the code and covered by tests, but I haven't run it on Linux.
- OpenAlex is good but not perfect. Affiliations are sometimes missing, and a few authors are placed in the wrong country.
- Some papers aren't found. They're listed under `unresolved` in `data/papers.json`.
- Many large publishers turn automated browsers away, so the top-paper picture often comes from an open copy, or the card shows a plain cover. In a test of 41 papers from more than 30 publishers, 29 got a picture.
- The built-in music is the same track for everyone. To make your video sound different, add your own (see [Music](#music)).

## Tests

```bash
uv run pytest
```

The tests cover URL recognition across fields and countries (and everyday pages that must not count), DOI cleaning, proxy decoding, tab titles, each history format, time zones, own-name matching with accents, the first-run setup, keeping papers off the cards, the nine simulated readers and where browsers keep history on macOS, Windows and Linux. None of them use the internet.

On every push, GitHub also runs the tests on Mac, Windows and Linux, renders a frame of the demo video on each, and runs the installer into an empty folder twice (install, then update), then renders a frame of the video in that folder.

## Credits and licence

The code is MIT licensed (see `LICENSE`).

- Paper data comes from [OpenAlex](https://openalex.org) (CC0) and [Crossref](https://www.crossref.org).
- Archivo is under the SIL Open Font License (`video/public/fonts/OFL.txt`).
- The music is made by `video/scripts/make-music.mjs`, which is MIT licensed like the rest of the code.
- Country shapes come from [world-atlas](https://github.com/topojson/world-atlas) (Natural Earth).
- Video rendering uses [Remotion](https://www.remotion.dev), which has its own licence. It's free for individuals and companies of up to three people; larger companies need a company licence. See [remotion.dev/license](https://www.remotion.dev/license).

This is an independent project. It isn't affiliated with or endorsed by Spotify, and it uses none of Spotify's names, logos or fonts in the video.
