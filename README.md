<h1 align="center">
  <br>
  <img src="assets/logo.png" alt="Bluff" width="160">
  <br>
  <b>Bluff</b>
  <br>
</h1>

<h4 align="center">A small, clean desktop app that shows a custom "Playing ..." status on your Discord profile.</h4>

<p align="center">
  <a href="#features">Features</a> |
  <a href="#project-status">Status</a> |
  <a href="#download">Download</a> |
  <a href="#antivirus-warnings">Antivirus warnings</a> |
  <a href="#how-to-use">How to use</a> |
  <a href="#how-to-build">How to build</a> |
  <a href="#how-it-works">How it works</a> |
  <a href="#want-to-help">Want to help?</a> |
  <a href="#credits">Credits</a> |
  <a href="#license">License</a>
</p>

<p align="center">
  <img src="docs/screenshot.png" alt="Bluff screenshot" width="720">
</p>

Bluff uses Discord Rich Presence to display a game on your profile. You pick a game from Discord's public list of
detectable games, optionally add your own Details and State lines, and click **Start status**. It runs entirely on your
PC and talks only to your local Discord app.

> [!IMPORTANT]
> This tool **only changes how your own activity is displayed**. It does not interact with real games, other users or
> Discord's servers beyond Discord's normal Rich Presence connection. It is not affiliated with or endorsed by Discord.
> Use it responsibly and follow [Discord's Terms of Service](https://discord.com/terms).

## Features

- Search thousands of games from Discord's public detectable-games list (cached for offline use)
- Live Discord-style preview card with a ticking timer
- Custom **Details** and **State** lines
- "Played for" offset, so the timer can start in the past
- Optional custom Application ID, for your own Rich Presence app and artwork
- Switch games while live; your settings are remembered
- Dark, responsive UI with no console window

## Project status

| What | Status |
|---|---|
| Game list download, search and cache | ✅ Works |
| UI, live preview and timer | ✅ Works (checked in a headless render) |
| Discord Rich Presence connection (`pypresence`) | ⚠️ Not yet tested against a live Discord client |
| Windows `.exe` build (GitHub Actions) | ⚠️ Workflow in place, first release build pending |
| macOS and Linux | ⚠️ Runs from source where tkinter and Discord desktop are available. Not tested |
| System tray mode, presets | ❌ Not yet |

## Download

Grab `Bluff.exe` from the [Releases](../../releases) page and run it. No install needed.

> [!NOTE]
> Windows or your antivirus may warn about `Bluff.exe`. This is a known false positive, see
> [Antivirus warnings](#antivirus-warnings) below for why it happens and how to fix it.

## Antivirus warnings

Sometimes Windows SmartScreen, Microsoft Defender or another antivirus will block or quarantine `Bluff.exe`, or say
something like *"Windows protected your PC"*, `Trojan:Win32/Wacatac` or `Generic.Malware`. **This is a false positive.**

**Why it happens**
- Bluff is packaged into a single `.exe` with [PyInstaller](https://pyinstaller.org/). Antivirus tools often distrust
  PyInstaller files because some malware uses the same packer.
- The exe is **not code-signed** (certificates cost money), and it's new, so it has no reputation with Microsoft yet.
- It talks to Discord's local Rich Presence connection, which can look unusual to heuristic scanners.

**Check it's safe**
- The full source code is in this repository, so you can read exactly what it does. Bluff only changes your own
  Discord status. It never asks for your Discord password or token.
- Download only from this repo's [Releases](../../releases) page. Releases are built automatically by GitHub Actions
  from the public source (see `.github/workflows/build.yml`).
- Optional: upload the exe to [VirusTotal](https://www.virustotal.com/). A handful of detections out of 70 or more
  engines, usually with generic names, is typical for PyInstaller apps.
- Most cautious option: skip the exe and [run from source](#how-to-build) with Python, or build the exe yourself.

**How to fix it (only if you trust the download)**

*SmartScreen says "Windows protected your PC":*
1. Click **More info**.
2. Click **Run anyway**.

*Microsoft Defender deleted or blocked the file:*
1. Open **Windows Security → Virus & threat protection → Protection history**.
2. Find the `Bluff.exe` entry, click **Actions**, then choose **Restore** (or **Allow on device**).
3. To stop it happening again: **Virus & threat protection → Manage settings → Exclusions → Add or remove exclusions →
   Add an exclusion → File**, then pick `Bluff.exe`.

*Browser says the file "isn't commonly downloaded" or blocks the download:*
1. In Chrome or Edge, open the downloads list, click **⋯ → Keep**, then **Keep anyway**.

*Using a different antivirus:* open its quarantine or history, restore `Bluff.exe`, and add it to the allow list
(often called "exclusions" or "exceptions").

*Still flagged?* Please report it as a false positive so detections improve over time:
- Microsoft: [submit a file for analysis](https://www.microsoft.com/wsi/filesubmission) and choose "Incorrectly detected as malware".
- Other vendors have similar "report a false positive" pages, and you can also open an
  [issue](../../issues) here so I know which antivirus is affected.

> [!WARNING]
> Never turn off your antivirus completely. Only allow `Bluff.exe` itself, and only if it came from this repository's
> Releases page. If you're not comfortable, run it from source instead.

## How to use

1. Open the **Discord desktop app**. The browser and mobile apps do not support Rich Presence.
2. In Discord, turn on *Settings → Activity Privacy → Share my activity*.
3. Open Bluff, search for a game and select it.
4. Optionally fill in **Details**, **State** and **Played for (minutes)**.
5. Click **Start status**. Click **Stop status** to clear it.

Custom Application ID: create an application in the [Discord Developer Portal](https://discord.com/developers/applications),
paste its Application ID into the custom field, and its name (and any art assets you upload) will be used instead.

## How to build

**Run from source:**

```bash
git clone https://github.com/YOUR_USERNAME/bluff.git
cd bluff
pip install -r requirements.txt
python bluff.py
```

Requires Python 3.9+ with tkinter (on Debian/Ubuntu: `sudo apt install python3-tk`).

**Build the Windows exe yourself:**

```bash
pip install pyinstaller
pyinstaller --onefile --noconsole --icon assets/icon.ico --add-data "assets/icon.ico;assets" --collect-all customtkinter --name Bluff bluff.py
```

The result is `dist/Bluff.exe`. Pushing a tag like `v1.0.0` also builds it and attaches it to a release through
GitHub Actions (see `.github/workflows/build.yml`).

## How it works

| Piece | What it does | Where |
|---|---|---|
| Game list | Downloads Discord's public detectable-games list and caches it in `~/.bluff/games.json` | `fetch_games()` |
| Presence worker | Keeps one connection to the local Discord app in a background thread, so the UI never freezes | `PresenceWorker` |
| UI | CustomTkinter window with a game picker, live preview card, form and start/stop button | `App` |
| Settings | Last game, text and timer values saved to `~/.bluff/config.json` | `_save()`, `_restore()` |

## Want to help?

Ideas for the biggest open pieces:

- **Live testing** on different Discord clients and operating systems.
- **System tray mode** so it can run in the background.
- **Presets** for quickly switching between saved games and texts.
- **Game icons** in the list and preview card.

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Credits

- [pypresence](https://github.com/qwertyquerty/pypresence): Discord Rich Presence client.
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter): modern tkinter UI.
- [PyInstaller](https://pyinstaller.org/): Windows executable packaging.

Discord and all related names are trademarks of their owners. This project is not affiliated with or endorsed by them.

## License

MIT. See [LICENSE](LICENSE).
