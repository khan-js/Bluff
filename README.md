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
> Unsigned PyInstaller executables are sometimes flagged by antivirus software (a false positive). The full source is in
> this repository, so you can read it, build it yourself, or run it with Python instead.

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
