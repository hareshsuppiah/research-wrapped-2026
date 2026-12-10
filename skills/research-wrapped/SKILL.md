---
name: research-wrapped
description: Make a Spotify-Wrapped-style video of the research papers the user opened this year, from their browser history, with Research Wrapped (github.com/hareshsuppiah/research-wrapped-2026). Use when the user types /research-wrapped or $research-wrapped, or asks for their Research Wrapped, a "wrapped" video of their reading, or help installing or re-running Research Wrapped.
---

# Research Wrapped

Research Wrapped reads the browser history on the user's computer, finds the research papers they opened, looks each one up in OpenAlex and Crossref, and makes a vertical video of about 80 seconds. Your job is to set it up, guide the user through the choices only they can make, and run it. The program does the work. Don't rewrite it.

Talk to the user in plain, short sentences. Most users are researchers, not programmers. Don't paste long logs at them: summarise.

## 1. Tell the user what you'll see, and get a yes

Before anything else, tell the user this, in your own words:

- Running Research Wrapped through you means the program's messages appear in this chat. They include the titles of papers the user read, the papers the video names, and their surname. These go to the company that runs this AI agent, like the rest of the chat.
- The browser history file itself isn't uploaded. The program reads it on their computer.
- To keep everything on their computer, they can skip the agent and paste one line into Terminal or PowerShell instead (see "Make yours" in the README of the GitHub repo).

Continue only if they say yes. Never open, copy or upload the browser history files yourself.

## 2. Ask the questions only the user can answer

Ask these together, in one message:

1. **Their surname** as it appears on their papers (several are fine, separated by commas). Their own papers are left out.
2. **Whether they want the whole year.** Browsers keep only about three months of history. For the whole year, Google must have kept a copy, which happens only if they read in Chrome, signed in to their Google account, with Chrome history saved to that account. Ask them to check: open [myactivity.google.com](https://myactivity.google.com) and filter by Chrome. If visits from early in the year are there, Google has them.
3. **On Windows only:** they must quit every browser they read papers in, completely, including any icon near the clock, before each run. Windows won't let anything read a browser's history while the browser is open.

If Google has their year, give them these steps. The export takes minutes to hours to arrive, so carry on with step 3 while they wait:

1. Go to [takeout.google.com](https://takeout.google.com) and click **Deselect all**. Tick **My Activity**.
2. Under **All activity data included**, keep only **Chrome**. Under **Multiple formats**, choose **JSON**.
3. Click through to **Create export**. When the email arrives, download the ZIP and unzip it.
4. Tell you where `Takeout/My Activity/Chrome/MyActivity.json` is.

If Google doesn't have it, the video covers about the last three months. Say so plainly. Suggest they turn on Chrome history in [Activity controls](https://myactivity.google.com/activitycontrols) now, so next year's video can cover the whole year.

## 3. Install and find the papers

Run the installer. It puts everything in one folder, `Research Wrapped`, in the user's home folder. It doesn't need an administrator password and doesn't touch anything else. The first run downloads about 1.5 GB and takes 10 to 20 minutes. Run it in the background or with your longest timeout, and check its output until it finishes. Later runs take a few minutes.

`RW_YES=1` skips the installer's questions, `RW_NAMES` answers the surname question, and `RW_ARGS` passes options to the program. Replace `Surname` with what the user told you.

**Mac or Linux:**

```sh
curl -LsSf https://raw.githubusercontent.com/hareshsuppiah/research-wrapped-2026/main/install.sh | RW_YES=1 RW_NAMES="Surname" RW_ARGS="--no-video" sh
```

**Windows (PowerShell):**

```powershell
$env:RW_YES='1'; $env:RW_NAMES='Surname'; $env:RW_ARGS='--no-video'; irm https://raw.githubusercontent.com/hareshsuppiah/research-wrapped-2026/main/install.ps1 | iex
```

If your shell on Windows is bash rather than PowerShell, put the PowerShell line in a file and run it with `powershell -ExecutionPolicy ByPass -File <file>`.

On a Mac, the computer may ask whether your app can open files in Downloads. Tell the user that either answer works: the program looks there for PDFs of papers they downloaded.

The surname is saved in `config.toml` the first time. On later runs, leave `RW_NAMES` out.

When it finishes, report to the user: how many papers it found, the line that starts `your history covers`, and anything it says it skipped. If a search limit message appears (pages left for another day), tell them those pages will be looked up on a later run. It doesn't stop the video.

## 4. Add the Google export, if they have one

Open `config.toml` in the `Research Wrapped` folder. Set the line `takeout_files = []` to the export's full path, with forward slashes even on Windows, for example:

```toml
takeout_files = ["~/Downloads/Takeout/My Activity/Chrome/MyActivity.json"]
```

Then run the step 3 command again, without `RW_NAMES`. Check that `your history covers` now starts earlier in the year.

## 5. Let the user choose which papers are named

The output ends with a numbered list of the papers the video names, each with an ID in brackets, like `[W123]`. Show the user this list. Ask whether any should stay off the cards, for example confidential work or a colleague's paper they'd rather not name. Hidden papers still count in the totals.

For each paper they pick, add its ID to the `hide = []` line under `[privacy]` in `config.toml`, for example `hide = ["W123", "W456"]`. Then run the step 3 command again to check the new list.

Peer review and journal submission sites are always left out, so manuscripts under review never appear.

## 6. Make the video

Run the step 3 command with `RW_ARGS="--open"` (Windows: `$env:RW_ARGS='--open'`). On Windows, remind the user to quit their browsers first. The first video also downloads the video tools, which takes a few minutes more.

The video opens when it's ready. It's saved as `out/research-wrapped.mp4` in the `Research Wrapped` folder. Tell the user:

- Watch it through before posting.
- Their full reading list, ranked by days, is in `data/review.csv`.
- The top-paper card shows a picture of the paper's web page. If the publisher blocks automated browsers and there's no open copy, it shows a plain cover instead. That's expected. Setting `page_picture = false` under `[privacy]` always uses the plain cover.
- To use their own music, they can save a track as `music.mp3` in the `video/public` folder and make the video again. It should be music they have the right to post.

## If something goes wrong

Before you try anything else, read the table of error messages and fixes in the README in the `Research Wrapped` folder. Fix the cause it names, then run the same command again: finished lookups are saved, so nothing is lost. Don't edit the program's code to get past an error. If the README doesn't cover it, show the user the error and suggest they open an issue at github.com/hareshsuppiah/research-wrapped-2026/issues.
