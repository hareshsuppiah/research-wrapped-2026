# Research Wrapped: details

This page is for people who want to change the settings or see how the program works. To make your video, follow the [README](../README.md).

## Keep the Google export in another folder

The first run creates `config.toml` in the `Research Wrapped` folder. Open it with TextEdit or Notepad and list the ZIP's path after `takeout_files =`, for example `takeout_files = ["~/Documents/takeout-20261210T103656Z-1-001.zip"]`. Use forward slashes `/` even on Windows. `~` means your home folder.

The program also finds the ZIP on your Desktop, and an unzipped export in Downloads or on the Desktop. Anywhere else, list the unzipped file instead. Inside the export it's at `Takeout/My Activity/Chrome/MyActivity.json`.

   ```toml
   takeout_files = ["~/Documents/Takeout/My Activity/Chrome/MyActivity.json"]
   ```

Takeout's separate **Chrome** export often contains only the tabs open on your synced devices, going back a few weeks. You can list its `Takeout/Chrome/History.json` (called `BrowserHistory.json` in older exports) alongside the **My Activity** export.

After saving the setting, paste the install line again, or run `uv run python wrapped.py` if you set it up yourself.

## What the installer installs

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

If a different folder already has the name `Research Wrapped`, the installer stops before writing to it. You can read the Mac and Windows installers before running them. See [install.sh](../install.sh) and [install.ps1](../install.ps1).

To uninstall, copy your video somewhere else, then delete the `Research Wrapped` folder.

## Install the tools yourself

You can also install the tools yourself. This route works if your organisation blocks the installer.

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and the LTS version of [Node.js](https://nodejs.org).
2. On this project's GitHub page, click **Code**, then **Download ZIP**. Unzip the project files. Leave the Google Takeout ZIP in Downloads as it is.
3. In Terminal or PowerShell, go to the project folder. On Windows, quit Chrome. Run `uv run python wrapped.py`.

The program then asks the same questions as in the [README](../README.md#on-a-mac).

## Add papers from Zotero or another Mac

**Zotero.** Choose **File → Export Library**, select **CSV** and save the file. List its path after `doi_files =` in `config.toml`. The date you added a paper counts as the day you read it. A CSV from another reference manager works too if it has `DOI` and `Date Added` columns.

**PDFs from another Mac.** On a Mac, downloaded PDFs can retain the web address they came from long after Chrome deletes the visit. Research Wrapped checks Downloads automatically on the Mac you're using. To include papers from a second Mac, copy its PDF list across.

1. Copy [scripts/list-downloaded-pdfs.sh](../scripts/list-downloaded-pdfs.sh) to the other Mac. Open Terminal there and run `sh list-downloaded-pdfs.sh`. It saves the list on that Mac's Desktop without uploading it.
2. Copy the list to this computer and add its path after `doi_files =` in `config.toml`.

The list may include receipts. Only links that lead to papers count. You can use the PDF list and a Zotero export together. A paper found in several places still counts as one paper.

## Settings

`wrapped.py` creates `config.toml` on the first run. It holds your personal settings, and Git ignores it. `config.example.toml` explains every setting.

| Setting | What it does |
|---|---|
| `year` | The year to wrap |
| `[you] names` | Words in author names that mark a paper as yours, for example your surname |
| `[sources] browsers` | New installs use `["chrome"]` for local history. If an older file says `"auto"`, change it to `["chrome"]`. |
| `[sources] takeout_files` | The path to your Google Takeout ZIP or unzipped `MyActivity.json` if you keep it elsewhere. The program finds the ZIP in Downloads or on the Desktop automatically. |
| `[sources] require_google_export` | `false` makes the video without Google's copy, from Chrome's history on this computer only (about the last 3 months) |
| `[sources] doi_files` | CSV files with a `DOI` column and a date column such as `Date Added`. A Zotero CSV export works. |
| `[privacy] hide_institutions` | OpenAlex institution IDs whose papers count in the totals but are never named, for example your own institution's, so colleagues' work doesn't fill the video |
| `[privacy] hide_topics` | Patterns for topics to keep off the cards, for example `'drug trial\|phase 3'` for a confidential project. Matching papers count in the totals but are never named. |
| `[privacy] hide` | Specific papers (DOIs or OpenAlex IDs) to count but never name |
| `[privacy] exclude` | DOIs or OpenAlex IDs to drop |
| `[privacy] page_picture` | `false` shows a plain cover on the top-paper card instead of a picture of the paper's web page |
| `[genres]` | Your own reading genres as `name = "regex"` |

If TextEdit or Word changes straight quotes to curly ones, leave them. The settings reader straightens them.

To use a different settings file, add `--config path/to/file.toml` to the command or set `RW_CONFIG`.

## OpenAlex limits

Lookups are anonymous by default. OpenAlex lets you fetch a paper by DOI or PubMed ID, or an institution by its ID, free of charge. Searches and long lists draw on a daily budget shared by everyone on your network.

For a page with only a title, the program asks Crossref for the DOI first. That lookup is free. If it still needs an OpenAlex search and the budget has run out, it skips the page. It makes the video and tells you how many pages it left out. Run it again after midnight UTC to pick them up. Finished lookups are saved in `data/cache`.

If other people use up the shared budget, get a free key from [openalex.org](https://openalex.org) and set the environment variable `OPENALEX_API_KEY`. A key gives you a personal daily budget [ten times the anonymous allowance](https://help.openalex.org/api/authentication/). You can also set `OPENALEX_MAILTO` to your email address if you'd like OpenAlex and Crossref to have a contact address.

## Use your own music

The video uses `video/public/default-music.m4a`, a track made with [Suno](https://suno.com) on a free plan. Suno owns it, so it isn't under the MIT licence. You can use it only for non-commercial purposes.

If that file is missing, `video/scripts/make-music.mjs` writes a 120 BPM synth track note by note before the render. It uses no samples or recordings and has an MIT licence. A soft swish marks each change of card on the beat. The music fades over the last two seconds.

To use your own track, save it in `video/public` as `music.mp3`, `music.m4a` or `music.wav`, then paste the install line again. Use music you have the rights to. A 120 BPM track keeps the cards on the beat. Git ignores the file, so it stays on your computer.

The video plays the music about 4 dB below the track's own level. To change the volume, edit `LEVEL` in `video/src/ResearchWrapped.tsx`. A value of 1 plays the track at its original level.

For a song from Instagram's or TikTok's library, add it in the app and turn the video's original sound down to zero.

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

A WebGL fragment shader in `Contours.tsx` draws the moving backgrounds. It turns layers of simplex noise into contour lines with grain and an iridescent colour shift. Most cards use a mask to keep the area behind the text dark. At 30 fps, 15 frames make one beat of the 120 BPM [music](#use-your-own-music). Cards and transitions each last a whole number of beats.

For the top-paper picture, `video/scripts/page-picture.mjs` opens the paper's DOI link in the headless Chrome that draws the video. It uses a fresh profile without your cookies or sign-ins. It closes cookie banners, hides ads and any “access provided by” line naming your library, then checks that the paper's title appears.

If the publisher's page fails to open or asks for a human check, the script tries open copies listed by OpenAlex. These may be on arXiv, PubMed Central or an institutional repository. If none works, the card shows a plain cover. Set `page_picture = false` under `[privacy]` to use the plain cover every time.

The cards use [Archivo](https://fonts.google.com/specimen/Archivo), a variable font with a width axis. Headings use its extra-wide setting and the wordmark uses condensed italic. The video isolates right-to-left names so punctuation stays in place. For Chinese, Japanese and Korean names it takes the surname from the front.

To preview the video with made-up data, run `npm install` and then `npm run dev` in the `video` folder. This opens Remotion Studio in your browser.

## Tests for other fields and readers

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

## Limits

- Chrome is the only supported browser. To cover the full year you need Google's copy of your Chrome history, including visits from early in the year. Chrome keeps about 90 days on your computer. See the [README](../README.md#1-get-your-chrome-history-from-google).
- A ten-second look counts as a visit. Chrome can't tell how much you read, so the paper rankings use the number of distinct days you opened each one.
- The tests cover Chrome's history paths on Linux, but I haven't run the program on a Linux machine myself.
- OpenAlex sometimes lacks an affiliation or places an author in the wrong country. Papers the program couldn't identify are listed under `unresolved` in `data/papers.json`.
- Many large publishers block automated visits. The top-paper picture then comes from an open copy, or the card shows a plain cover. In a test of 41 papers from more than 30 publishers, 29 got a picture.
- Everyone gets the same track unless they add their own. See [Use your own music](#use-your-own-music).

## Run the tests

```bash
uv run pytest
```

The tests run offline. They check paper URLs across fields and countries, everyday pages to leave out, DOI cleaning, library proxies and tab titles. They cover history formats, time zones, accented author names and the location of Chrome's history on macOS, Windows and Linux. Other tests cover first-run setup, hiding papers and the nine simulated readers.

On every push, GitHub runs the tests and renders a frame of the demo video on Mac, Windows and Linux. On each system it also runs the installer in an empty folder, runs it again to test an update, then renders a frame there.

## Credits and licence

The code is available under the MIT licence in `LICENSE`.

- Paper records come from [OpenAlex](https://openalex.org) (CC0) and [Crossref](https://www.crossref.org).
- Archivo is under the SIL Open Font License (`video/public/fonts/OFL.txt`).
- The music (`video/public/default-music.m4a`) was made with [Suno](https://suno.com) on a free plan. Suno owns it. Use it only for non-commercial purposes. The fallback track from `video/scripts/make-music.mjs` is under the MIT licence.
- Country shapes come from [world-atlas](https://github.com/topojson/world-atlas) (Natural Earth).
- [Remotion](https://www.remotion.dev) renders the video. It's free for individuals and companies of up to three people. Larger companies need a company licence. See [remotion.dev/license](https://www.remotion.dev/license).

I made Research Wrapped independently of Spotify. Spotify hasn't endorsed it, and the video uses none of Spotify's names, logos or fonts.
