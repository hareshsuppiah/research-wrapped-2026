# Research Wrapped

Research Wrapped makes a short video of the research papers that you opened in Chrome this year.

<img src="docs/example.gif" width="270" alt="The cards of an example video for a made-up coastal ecologist">

This example is for a made-up researcher. [Watch the full example video with sound](docs/example.mp4) (81 seconds).

You need:

- A Mac or a Windows computer
- Chrome, with your Chrome history saved to your Google account
- About 1.5 GB of free space

## 1. Get your Chrome history from Google

Chrome keeps only about 3 months of history on your computer. Google keeps a copy of the full year.

1. Open [My Activity](https://myactivity.google.com) and filter by **Chrome**. Make sure that you see visits from early in the year.
2. Open [Google Takeout](https://takeout.google.com) and click **Deselect all**. Select **My Activity**.
3. Click **All activity data included**. Keep only **Chrome**.
4. Click **Multiple formats**. Set the format to **JSON**.
5. Click **Next step**, then **Create export**.
6. Google sends you an email when the export is ready. This can take a few minutes to a few hours.
7. Download the ZIP file into your **Downloads** folder. Do not unzip it.

If Google does not have your Chrome history, your video can show only about the last 3 months. See [Fix a problem](#fix-a-problem).

## 2. Make the video

Use one of these three methods. The first run downloads the tools and can take up to 20 minutes.

### With an AI agent (Claude Code, Codex or Antigravity)

1. Paste this message into the chat of your agent:

   ```
   Install the research-wrapped skill from https://github.com/hareshsuppiah/research-wrapped-2026/tree/main/skills/research-wrapped
   ```

2. Open a new chat and type `/research-wrapped`. In Codex, type `$research-wrapped`.
3. Follow the instructions from the agent.

The company that runs the agent sees the chat. This includes your surname and the titles of your papers. To keep all your data on your computer, use Terminal or PowerShell.

### On a Mac

1. Press **Cmd + Space**, type `Terminal` and press **Enter**.
2. Paste this line into Terminal and press **Enter**:

   ```
   curl -LsSf https://raw.githubusercontent.com/hareshsuppiah/research-wrapped-2026/main/install.sh | sh
   ```

3. Press **Enter** to start.
4. Type your surname as it shows on your papers and press **Enter**. The video does not include your own papers.
5. The program shows the papers that the video names. To remove a paper from the video, type its number and press **Enter**. To keep all of them, press **Enter**.

If your Mac asks if Terminal can open files in Downloads, click **Allow**.

### On Windows

1. Quit Chrome. Also close the Chrome icon near the clock, if there is one.
2. Click **Start**, type `PowerShell` and press **Enter**.
3. Paste this line into PowerShell and press **Enter**:

   ```
   powershell -ExecutionPolicy ByPass -c "irm https://raw.githubusercontent.com/hareshsuppiah/research-wrapped-2026/main/install.ps1 | iex"
   ```

4. Press **Enter** to start.
5. Type your surname as it shows on your papers and press **Enter**. The video does not include your own papers.
6. The program shows the papers that the video names. To remove a paper from the video, type its number and press **Enter**. To keep all of them, press **Enter**.

The video opens when it is ready. It is in the `Research Wrapped` folder in your home folder, at `out/research-wrapped.mp4`. Watch it before you post it.

## Make the video again

Paste the same line again. The program keeps your settings and gets any updates. On Windows, quit Chrome first.

## Music

The music in the video was made with [Suno](https://suno.com) on a free plan. Suno owns it. You can use it only for non-commercial purposes. For example, do not use it in an advertisement or on a channel that makes money.

To use a different track, save it as `music.mp3` in `Research Wrapped/video/public`. Then paste the install line again.

## Fix a problem

| Problem | What to do |
|---|---|
| The program stops and asks for your Google export | Do [step 1](#1-get-your-chrome-history-from-google). Put the ZIP file in your Downloads folder. Then paste the line again. |
| Google does not have your Chrome history | Open `config.toml` in the `Research Wrapped` folder. Change `require_google_export = true` to `false`. Then paste the line again. The video shows only about the last 3 months. |
| `can't read the history file while the browser is open` | Quit Chrome. Also close the Chrome icon near the clock. Then paste the line again. |
| `running scripts is disabled on this system` | Your organisation blocks scripts. Ask your IT team for help. |
| The program says that some pages were left out | Paste the line again the next day. |

For other problems, [open an issue](https://github.com/hareshsuppiah/research-wrapped-2026/issues).

## Remove Research Wrapped

Copy your video to a different folder. Then delete the `Research Wrapped` folder.

## Privacy

- The program reads your Chrome history on your computer. It does not upload your history.
- To get the details of each paper, it sends the paper IDs and page titles to [OpenAlex](https://openalex.org) and [Crossref](https://www.crossref.org).
- It opens the web page of your top paper one time, to make a picture for the card.
- It never includes pages from peer review or journal submission sites.
- If you use an AI agent, the company that runs the agent sees the chat.

## More information

For the settings, how the program works and the tests, see [docs/details.md](docs/details.md).

MIT licence, except the music. See [Music](#music).
