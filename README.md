# Research Wrapped

I made Research Wrapped to find the papers you kept coming back to this year. The one you opened on the most days gets its own card in the video, even if you never got past the abstract.

You need Google's copy of your Chrome history for the full-year video. Chrome keeps about three months on your computer. [Get your Google history first](#get-your-google-history-first).

Research Wrapped looks up the papers in [OpenAlex](https://openalex.org), a free, open catalogue of scholarly works. The result is a vertical video of about 80 seconds for LinkedIn, Instagram or TikTok. It shows your top papers and authors, reading genres and the countries where the authors work. There are also cards for your oldest and most-cited papers and your reading personality.

![The title, top authors, top papers, globe and summary cards from the demo video](docs/preview.jpg)

## Get your Google history first

When you read the papers, Chrome had to be signed in to your Google account and saving history to that account. **Web & App Activity** also had to be on, with the option to include Chrome history ticked. Some work or study accounts don't offer that option.

1. Open [My Activity](https://myactivity.google.com) in the account you used for reading. Filter by **Chrome** and look for visits from early in the year. If the filter is missing or the visits start late, that account can't supply the missing months.
2. Go to [Google Takeout](https://takeout.google.com) and click **Deselect all**. Tick **My Activity**.
3. Under **All activity data included**, keep only **Chrome**. Under **Multiple formats**, choose **JSON**. Click through to **Create export**.
4. The email takes a few minutes to a few hours to arrive. Download the ZIP into your **Downloads** folder and leave it zipped. Research Wrapped finds it there automatically.

After you download the ZIP, [install and run Research Wrapped](#make-yours). If the program can't find an export, it stops before looking up any papers. It prints these steps and asks you to run it again with the ZIP in Downloads.

To keep next year's history, turn on **Web & App Activity** and leave Chrome history ticked in [Activity controls](https://myactivity.google.com/activitycontrols).

### If you keep the export elsewhere

The first run creates `config.toml` in the `Research Wrapped` folder. Open it with TextEdit or Notepad and list the ZIP's path after `takeout_files =`, for example `takeout_files = ["~/Documents/takeout-20261210T103656Z-1-001.zip"]`. Use forward slashes `/` even on Windows. `~` means your home folder.

The program also finds the ZIP on your Desktop, and an unzipped export in Downloads or on the Desktop. Anywhere else, list the unzipped file instead. Inside the export it's at `Takeout/My Activity/Chrome/MyActivity.json`.

   ```toml
   takeout_files = ["~/Documents/Takeout/My Activity/Chrome/MyActivity.json"]
   ```

Takeout's separate **Chrome** export often contains only the tabs open on your synced devices, going back a few weeks. You can list its `Takeout/Chrome/History.json` (called `BrowserHistory.json` in older exports) alongside the **My Activity** export.

After saving the setting, paste the install line again, or run `uv run python wrapped.py` if you set it up yourself.

## Make yours

Use the computer you read papers on. You can use either route without writing code or signing in to GitHub.

- **With an AI agent.** A skill for Claude Code, Codex or Antigravity installs and runs the program. The company that runs the agent receives the chat, including your surname and the titles of papers the program prints.
- **In Terminal / PowerShell.** Paste the installer command yourself. Your history file and the program's messages stay on your computer.

Both routes send paper identifiers and titles to OpenAlex and Crossref for lookups. See [Privacy](#privacy).

Allow 10 to 20 minutes for the first run, mostly for downloads, and about 1.5 GB of [free space](#what-gets-installed).

I built this on a Mac. I have automated tests for Windows, but I haven't tried it on a real Windows PC. If something breaks there, please [open an issue](https://github.com/hareshsuppiah/research-wrapped-2026/issues).

### With an AI agent

1. Paste this message into your agent's chat.

   ```
   Install the research-wrapped skill from https://github.com/hareshsuppiah/research-wrapped-2026/tree/main/skills/research-wrapped
   ```

2. Open a new chat and type `/research-wrapped` (in Codex, `$research-wrapped`), or ask it to make your Research Wrapped.

The agent tells you what it will see and asks for your agreement before it starts. To install the skill by hand, copy [skills/research-wrapped](skills/research-wrapped) to your agent's skills folder.

| Agent | Skills folder |
|---|---|
| Claude Code | `~/.claude/skills/` |
| Codex | `~/.agents/skills/` |
| Antigravity | `~/.gemini/config/skills/` (older versions: `~/.gemini/antigravity/skills/`) |

### In Terminal / PowerShell

#### In Terminal on a Mac

1. Press Cmd + Space, type `Terminal` and press Enter.
2. Paste the command below, then press Enter.

   ```
   curl -LsSf https://raw.githubusercontent.com/hareshsuppiah/research-wrapped-2026/main/install.sh | sh
   ```

3. Read the list of downloads and press Enter to go ahead. You can check the list under [What gets installed](#what-gets-installed).

If your Mac asks whether Terminal can read Downloads, allow access so the program can open the ZIP there. It also checks that folder for PDFs of papers you've downloaded from the web.

#### In PowerShell on Windows

1. Click **Start**, type `PowerShell` and press Enter.
2. Paste the command below, then press Enter.

   ```
   powershell -ExecutionPolicy ByPass -c "irm https://raw.githubusercontent.com/hareshsuppiah/research-wrapped-2026/main/install.ps1 | iex"
   ```

3. Read the list of downloads and press Enter to go ahead. You can check the list under [What gets installed](#what-gets-installed).
4. If Chrome is open, the installer asks you to close it. Quit Chrome completely, including any icon near the clock, then press Enter. Windows locks the history file while Chrome is running.

### What happens next

1. On the first run, enter your surname as it appears on your papers. The program uses it to leave out papers you wrote.
2. It finds paper visits in the export and in Chrome's history on this computer. A visit in both counts once. On a Mac it also counts papers it finds among downloaded PDFs. Reading the history takes a few seconds.
3. It looks the papers up in OpenAlex and Crossref. Allow a few minutes the first time. The program normally asks Crossref for one record a second.
4. Check the papers the video will name. In Terminal or PowerShell, enter the numbers to hide and press Enter, or press Enter on its own to keep them all. With an agent, tell it which papers to hide. Hidden papers still count in your totals.
5. It makes the video, downloading the video tools on the first run.

The installer opens the finished video. You'll find it at `out/research-wrapped.mp4` in the `Research Wrapped` folder in your home folder.

### Check it before you post

Watch it through. Open `data/review.csv` in the same folder for the full list, ranked by the number of days you opened each paper. The video leaves out your visit dates. The line starting `your history covers` gives the date range the program found. If you expected earlier visits, [check Google's copy](#get-your-google-history-first).

Peer review and journal submission sites are always excluded because manuscripts under review are confidential.

To make the video again after changing a setting, paste the same install line. It picks up program updates and reuses your settings and saved lookups, so the next run is faster.

### What gets installed

The installer puts its files in a folder called `Research Wrapped`. It's in your home folder on a Mac and in `C:\Users\<your name>` on Windows.

| What | What it's for | Where it comes from | Space |
|---|---|---|---|
| Research Wrapped | This program | This repository, on GitHub | 10 MB |
| uv | Runs the Python part of the program | [Astral](https://astral.sh), the company that makes it | 30 MB |
| Python | The language the history reader is written in. uv downloads it. | Astral's Python builds, on GitHub | 80 MB |
| Node.js | Runs the video maker. The installer checks the download against the checksums nodejs.org publishes and won't use it if they don't match. | [nodejs.org](https://nodejs.org) | 200 MB |
| Remotion and the packages it uses | Makes the video | [npmjs.com](https://www.npmjs.com) | 410 MB |
| Chrome Headless Shell | A copy of Chrome with no window, which Remotion uses to draw each frame | Remotion's download server, or Google's Chrome for Testing on some computers | 460 MB |
| Download caches | Make updates quicker | The same places | 100 MB |

The installed files came to about 1.3 GB on a Mac. Each video adds about 85 MB, so leave about 1.5 GB free.

The installer runs without an administrator password and uses its own copies of Python, Node.js and uv. Its PATH and shell settings apply only during the run. Only temporary files go outside the install folder, and the installer leaves no background process running.

If a different folder already has the name `Research Wrapped`, the installer stops before writing to it. You can read the Mac and Windows installers before running them. See [install.sh](install.sh) and [install.ps1](install.ps1).

To uninstall, copy your video somewhere else, then delete the `Research Wrapped` folder.

### Setting it up yourself

You can also install the tools yourself. This route works if your organisation blocks the installer.

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and the LTS version of [Node.js](https://nodejs.org).
2. On this project's GitHub page, click **Code**, then **Download ZIP**. Unzip the project files. Leave the Google Takeout ZIP in Downloads as it is.
3. In Terminal or PowerShell, go to the project folder. On Windows, quit Chrome. Run `uv run python wrapped.py`.

Follow [What happens next](#what-happens-next) to review the papers and find your video.

## If something goes wrong

| What you see | What to do |
|---|---|
| `running scripts is disabled on this system`, or PowerShell won't open | Your organisation blocks scripts. Ask IT, or set it up yourself (above). |
| `curl: (6) Could not resolve host` or `Couldn't download` | Check your internet connection and try again. |
| `can't read the history file while the browser is open` | Quit Chrome completely, including any icon near the clock, and paste the line again. |
| The program stops and asks for your Google export | Follow [Get your Google history first](#get-your-google-history-first). Put the ZIP in Downloads and run the program again. |
| `No paper visits found` | Check `year` in `config.toml` and look for paper visits in your Chrome activity for that year. |
| The dates start later than you expected | Check for early visits in [My Activity](https://myactivity.google.com). If they're there, check that you exported **My Activity** with **Chrome** selected. |
| `pages had only a title ... left out for now` | Your video is still made, minus a few papers. Run it again after midnight UTC to add them, or get a free key (see [Do I need an OpenAlex account?](#do-i-need-an-openalex-account)). Finished lookups are saved, so it carries on where it stopped. |
| `Can't reach OpenAlex` | Check your internet connection and try again later. |
| `uv: command not found` or `Node.js isn't installed` (if you set it up yourself) | Close Terminal or PowerShell, open it again and run the command again. If that doesn't help, reinstall the tool. |

## Add papers from Zotero or another Mac

**Zotero.** Choose **File → Export Library**, select **CSV** and save the file. List its path after `doi_files =` in `config.toml`. The date you added a paper counts as the day you read it. A CSV from another reference manager works too if it has `DOI` and `Date Added` columns.

**PDFs from another Mac.** On a Mac, downloaded PDFs can retain the web address they came from long after Chrome deletes the visit. Research Wrapped checks Downloads automatically on the Mac you're using. To include papers from a second Mac, copy its PDF list across.

1. Copy [scripts/list-downloaded-pdfs.sh](scripts/list-downloaded-pdfs.sh) to the other Mac. Open Terminal there and run `sh list-downloaded-pdfs.sh`. It saves the list on that Mac's Desktop without uploading it.
2. Copy the list to this computer and add its path after `doi_files =` in `config.toml`.

The list may include receipts. Only links that lead to papers count. You can use the PDF list and a Zotero export together. A paper found in several places still counts as one paper.

## Do I need an OpenAlex account?

Lookups are anonymous by default. OpenAlex lets you fetch a paper by DOI or PubMed ID, or an institution by its ID, free of charge. Searches and long lists draw on a daily budget shared by everyone on your network.

For a page with only a title, the program asks Crossref for the DOI first. That lookup is free. If it still needs an OpenAlex search and the budget has run out, it skips the page. It makes the video and tells you how many pages it left out. Run it again after midnight UTC to pick them up. Finished lookups are saved in `data/cache`.

If other people use up the shared budget, get a free key from [openalex.org](https://openalex.org) and set the environment variable `OPENALEX_API_KEY`. A key gives you a personal daily budget [ten times the anonymous allowance](https://help.openalex.org/api/authentication/). You can also set `OPENALEX_MAILTO` to your email address if you'd like OpenAlex and Crossref to have a contact address.

## How it works

```
browser history (SQLite) ─┐
Google Takeout (JSON)     ├─► harvest.py ─► events.csv ─► resolve.py ─► papers.json ─► stats.py ─► wrapped.json ─► Remotion ─► .mp4
DOI list (CSV)            │                                   ▲
~/Downloads PDFs (macOS) ─┘                          OpenAlex + Crossref
```

`wrapped.py` runs three Python steps and then makes the video. Each step writes a file you can inspect before running the next one. You can rerun a single step after changing it. `pipeline/run.py` runs the three Python steps together.

### 1. Find paper visits (`pipeline/harvest.py`)

The script reads the Takeout export and Chrome's local history for your chosen year. Locally, Chrome stores visits in a SQLite database with `urls` and `visits` tables. The script reads a copy because Chrome can lock the original. Timestamps count microseconds since 1 January 1601. The script converts them to your computer's time zone, so a paper opened at 9 am counts on that local date.

`extract(url)` decides whether a link leads to a paper and which identifier to look up.

- **DOIs.** Most publishers put the DOI in the URL (`10.xxxx/...`). `clean_doi()` strips suffixes such as `/full`, `/pdf`, `.pdf`, LWW's `~title-slug`, bioRxiv's `v2`, supplement paths and Oxford's trailing page numbers.
- **Other identifiers.** The script recognises PubMed and PubMed Central IDs, including links through Europe PMC. It also recognises Nature article IDs and Elsevier PIIs on ScienceDirect, Cell and The Lancet. Old and new arXiv IDs become DataCite DOIs. eLife, NBER, ACL Anthology and RSC article numbers become their DOIs.
- **Library proxies.** The script restores the publisher's address. For example, `www-sciencedirect-com.ezproxy.uni.edu` becomes `www.sciencedirect.com`.
- **Tab titles.** A URL may lack an identifier on JSTOR, IEEE Xplore, Project MUSE, institutional repositories or the tens of thousands of journals using Open Journal Systems. The script checks for a scholarly site and a path to one article, such as `/article/`, `/record/`, `/handle/` or a PDF. It strips the `| Journal Name` suffix from the tab title. A lookup needs at least three words and 25 characters, or eight characters in a script written without spaces, such as Chinese, Japanese or Thai.

The script skips peer review and submission systems to protect confidential manuscripts. It also skips sign-in pages, ORCID, Google Scholar searches, course sites, news pages and institutional portals.

Opening one paper can leave a doi.org redirect, a publisher page and a PDF in your history. Matching entries within the same minute count as one visit, including entries that appear in both the export and local history.

The script writes one row per paper visit to `data/events.csv`.

```
source,time,host,id_type,id_value,title,seconds,url
chrome:Default,2026-03-01T09:12:44+11:00,www.nature.com,doi,10.1038/nature14539,Deep learning,95,https://...
```

### 2. Match visits to papers (`pipeline/resolve.py`)

The script groups visits by identifier before looking them up.

- For DOIs, PubMed IDs and PubMed Central IDs, it fetches one OpenAlex record at a time. These lookups are free.
- For a PII, it tries Crossref. Crossref often lacks the PII, so most of these papers get a match by title.
- For titles, it searches Crossref first. That search is free and includes translated titles. If Crossref finds the DOI, the script fetches the OpenAlex record by ID. Otherwise it searches OpenAlex until the daily budget runs out, then skips the remaining titles that need a search.
- If an identifier lookup fails, the script tries the tab title. For a title match it requires at least 85% similarity. A shortened tab title can also match the start of a catalogue title if they share at least 20 characters.

Each match supplies the authors, their institutions and countries, the journal, publication date, topics and citation count. The OpenAlex ID ties visits to the same paper together, even when the URLs differ. Crossref supplies a second citation count because OpenAlex can lag behind. Individual institution lookups are free and supply the coordinates for the globe.

The program identifies your own papers on your computer using the author names in your settings. The lookup services don't receive those names. Matching ignores accents and case, so `Müller` finds `MULLER`. Spelling still counts. `Mueller` is a different name.

The program saves responses by URL in `data/cache/`. Once the records you need are there, you can repeat the lookups offline.

### 3. Count and rank the papers (`pipeline/stats.py`)

This step reads `papers.json` and writes the counts and names for each card to `video/src/data/wrapped.json`.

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

Papers matching `hide_institutions`, `hide` or `hide_topics` still count in the totals. Cards that name a paper or an author draw only from the remaining papers. The video skips empty cards, such as a hidden gems card with no papers, and adjusts the wording for small counts.

Before writing the results, `pipeline/checks.py` checks that genre counts add up and that the cards name only papers you allow. It checks the oldest paper's year and whether the freshest paper's first visit falls before its publication date. It prints any problems it finds.

The stats step also writes `data/review.csv`, the full reading list ranked by days, so you can check it before posting.

### 4. Render the video (`video/`)

Each card in the [Remotion](https://www.remotion.dev) video is a React component in `video/src/scenes/`. Each reads its data from `wrapped.json`. `ResearchWrapped.tsx` sets the order and puts a soft dip between cards.

A WebGL fragment shader in `Contours.tsx` draws the moving backgrounds. It turns layers of simplex noise into contour lines with grain and an iridescent colour shift. Most cards use a mask to keep the area behind the text dark. At 30 fps, 15 frames make one beat of the 120 BPM [music](#music). Cards and transitions each last a whole number of beats.

For the top-paper picture, `video/scripts/page-picture.mjs` opens the paper's DOI link in the headless Chrome that draws the video. It uses a fresh profile without your cookies or sign-ins. It closes cookie banners, hides ads and any “access provided by” line naming your library, then checks that the paper's title appears.

If the publisher's page fails to open or asks for a human check, the script tries open copies listed by OpenAlex. These may be on arXiv, PubMed Central or an institutional repository. If none works, the card shows a plain cover. Set `page_picture = false` under `[privacy]` to use the plain cover every time.

The cards use [Archivo](https://fonts.google.com/specimen/Archivo), a variable font with a width axis. Headings use its extra-wide setting and the wordmark uses condensed italic. The video isolates right-to-left names so punctuation stays in place. For Chinese, Japanese and Korean names it takes the surname from the front.

To preview the video with made-up data, run `npm install` and then `npm run dev` in the `video` folder. This opens Remotion Studio in your browser.

## Settings

`wrapped.py` creates `config.toml` on the first run. It holds your personal settings, and Git ignores it. `config.example.toml` explains every setting.

| Setting | What it does |
|---|---|
| `year` | The year to wrap |
| `[you] names` | Words in author names that mark a paper as yours, for example your surname |
| `[sources] browsers` | New installs use `["chrome"]` for local history. If an older file says `"auto"`, change it to `["chrome"]`. |
| `[sources] takeout_files` | The path to your Google Takeout ZIP or unzipped `MyActivity.json` if you keep it elsewhere. The program finds the ZIP in Downloads or on the Desktop automatically. |
| `[sources] doi_files` | CSV files with a `DOI` column and a date column such as `Date Added`. A Zotero CSV export works. |
| `[privacy] hide_institutions` | OpenAlex institution IDs whose papers count in the totals but are never named, for example your own institution's, so colleagues' work doesn't fill the video |
| `[privacy] hide_topics` | Patterns for topics to keep off the cards, for example `'drug trial\|phase 3'` for a confidential project. Matching papers count in the totals but are never named. |
| `[privacy] hide` | Specific papers (DOIs or OpenAlex IDs) to count but never name |
| `[privacy] exclude` | DOIs or OpenAlex IDs to drop |
| `[privacy] page_picture` | `false` shows a plain cover on the top-paper card instead of a picture of the paper's web page |
| `[genres]` | Your own reading genres as `name = "regex"` |

If TextEdit or Word changes straight quotes to curly ones, leave them. The settings reader straightens them.

To use a different settings file, add `--config path/to/file.toml` to the command or set `RW_CONFIG`.

## Music

Before each render, `video/scripts/make-music.mjs` writes the soundtrack note by note. It's an upbeat 120 BPM synth track. It uses no samples or recordings, so there's no separate music licence or credit. The code has an MIT licence. A soft swish marks each change of card on the beat. The music fades over the last two seconds.

To use your own track, save it in `video/public` as `music.mp3`, `music.m4a` or `music.wav`, then paste the install line again. Use music you have the rights to. A 120 BPM track keeps the cards on the beat. Git ignores the file, so it stays on your computer.

The video plays the music about 4 dB below the track's own level. To change the volume, edit `LEVEL` in `video/src/ResearchWrapped.tsx`. A value of 1 plays the track at its original level.

For a song from Instagram's or TikTok's library, add it in the app and turn the video's original sound down to zero.

## Does it work for my field?

**Real papers from every field.** I tested all 26 OpenAlex fields, from Arts and Humanities to Veterinary. `validation/fields.py` samples papers at random and writes visits to their web pages into a test Chrome history. The pages include publisher sites, repositories and Chinese, Japanese, Korean, Russian and Latin American platforms. The test runs that history through the pipeline and compares each result with the sampled paper.

The test requested 10 papers per field and had 259 pages to check. The program recognised 93% as paper pages and returned the exact OpenAlex record for 90%. Four pages (1.5%) matched a different record with the same title. Three were other versions of the same work, such as a preprint. One was a different case report with an identical title. Most missed pages were on small regional platforms.

```bash
uv run python validation/fields.py --per-field 10                # needs the internet; about 15 minutes and most of a day's free OpenAlex budget
uv run python validation/fields.py --per-field 10 --harvest-only # recognition only, no lookups
```

**Simulated readers.** `validation/synth.py` runs nine made-up readers through the statistics and checks. A historian's papers can date back to 1820 and most lack affiliations. A particle physicist reads papers with 2,500 authors. A clinician reads work from their own hospital, and a chemist reads authors whose names use Chinese, Japanese, Arabic and Greek scripts.

One reader opens three papers all year, another opens 2,500, and one hides every paper. Other cases include missing dates, journals and affiliations. The tests span UTC−8 to UTC+13 and include years other than this one.

```bash
uv run python validation/synth.py            # checks only
uv run python validation/synth.py --render   # also renders every card for each reader into out/validation/
```

**A full run for someone else.** `validation/replicate.py` writes a Google Takeout ZIP for a made-up coastal ecologist in Honolulu. It holds 71 real papers read across the year, plus their own paper, peer review links, a DOI link that redirects to the publisher and then the PDF, and a paper with more than 50 authors. The test runs the real installer in an empty folder with that ZIP in a separate Downloads folder, makes the video and compares the results with the known answers. All 14 checks pass.

```bash
run=$(mktemp -d)
uv run python validation/replicate.py "$run/home"
HOME="$run/home" TZ=Pacific/Honolulu RW_SOURCE="$PWD" RW_DIR="$run/install" RW_YES=1 \
  RW_NAMES=Apostolaki RW_ARGS=--no-review sh install.sh   # about 5 minutes on a fast connection
uv run python validation/check_replication.py "$run/home" "$run/install"
```

## Privacy

**In Terminal or PowerShell,** the lookups send paper identifiers (DOIs, PubMed IDs and PIIs) and tab titles from paper pages to OpenAlex and Crossref. Both services also receive your email address if you set `OPENALEX_MAILTO`. Your history file, the names in your settings and the files in `data/` stay on your computer.

To take the picture for the top-paper card, the program opens that paper's DOI link once in a fresh Chrome profile. If the publisher's page fails, it can try an open copy of the same paper. Set `page_picture = false` to skip the visit and use a plain cover.

**With an AI agent,** the program makes the same requests. The agent also sees your surname and the program's messages, including paper titles and the list of papers the video names. The company that runs the agent receives these as part of your chat. The history file itself stays on your computer.

Before you post, read `data/review.csv` for confidential work. The program excludes peer review sites, but it can't tell which papers you opened for a study under embargo. Watch the authors card too and check you're happy to name the researchers on it.

## Limits

- Chrome is the only supported browser. To cover the full year you need Google's copy of your Chrome history, including visits from early in the year. Chrome keeps about 90 days on your computer. See [Get your Google history first](#get-your-google-history-first).
- A ten-second look counts as a visit. Chrome can't tell how much you read, so the paper rankings use the number of distinct days you opened each one.
- The tests cover Chrome's history paths on Linux, but I haven't run the program on a Linux machine myself.
- OpenAlex sometimes lacks an affiliation or places an author in the wrong country. Papers the program couldn't identify are listed under `unresolved` in `data/papers.json`.
- Many large publishers block automated visits. The top-paper picture then comes from an open copy, or the card shows a plain cover. In a test of 41 papers from more than 30 publishers, 29 got a picture.
- Everyone gets the same built-in track. To add your own, see [Music](#music).

## Tests

```bash
uv run pytest
```

The tests run offline. They check paper URLs across fields and countries, everyday pages to leave out, DOI cleaning, library proxies and tab titles. They cover history formats, time zones, accented author names and the location of Chrome's history on macOS, Windows and Linux. Other tests cover first-run setup, hiding papers and the nine simulated readers.

On every push, GitHub runs the tests and renders a frame of the demo video on Mac, Windows and Linux. On each system it also runs the installer in an empty folder, runs it again to test an update, then renders a frame there.

## Credits and licence

The code is available under the MIT licence in `LICENSE`.

- Paper records come from [OpenAlex](https://openalex.org) (CC0) and [Crossref](https://www.crossref.org).
- Archivo is under the SIL Open Font License (`video/public/fonts/OFL.txt`).
- The soundtrack comes from `video/scripts/make-music.mjs` under the same MIT licence.
- Country shapes come from [world-atlas](https://github.com/topojson/world-atlas) (Natural Earth).
- [Remotion](https://www.remotion.dev) renders the video. It's free for individuals and companies of up to three people. Larger companies need a company licence. See [remotion.dev/license](https://www.remotion.dev/license).

I made Research Wrapped independently of Spotify. Spotify hasn't endorsed it, and the video uses none of Spotify's names, logos or fonts.
