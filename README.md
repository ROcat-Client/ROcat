<div align="center">

<img src="docs/logo.png" width="120" alt="ROcat logo">

# ROcat

**A cozy Roblox launcher for Windows.**
Run several accounts at once, or play on one with your own sky, cursor, font and sounds.

[![Download for Windows](https://img.shields.io/badge/Download-ROcat%20for%20Windows-ff6fb5?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/ROcat-Client/ROcat/releases/latest/download/ROcat-Setup.exe) [![Join the Discord](https://img.shields.io/badge/Join-the%20Discord-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://discord.gg/k4GQG5kcjP)

[![Latest release](https://img.shields.io/github/v/release/ROcat-Client/ROcat?style=flat-square&color=7c5cff&label=version)](https://github.com/ROcat-Client/ROcat/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/ROcat-Client/ROcat/total?style=flat-square&color=38bdf8)](https://github.com/ROcat-Client/ROcat/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-34d399?style=flat-square)](LICENSE)
![Windows 10/11](https://img.shields.io/badge/Windows-10%20%7C%2011-555?style=flat-square)

<img src="docs/screenshots/midnight-home.png" width="49%"> <img src="docs/screenshots/blossom-play.png" width="49%">

</div>

## Install

1. Click **[Download ROcat-Setup.exe](https://github.com/ROcat-Client/ROcat/releases/latest/download/ROcat-Setup.exe)**.
2. Open it and click through the installer.
3. Start ROcat from the Start menu, pick a password, and add your accounts.

That's it, no Python or anything else needed.

> **"Windows protected your PC"?** ROcat isn't signed with a paid certificate, so Windows SmartScreen may warn you the first time. Click **More info → Run anyway**. Every release is built automatically by GitHub from the code in this repo ([see how](.github/workflows/release.yml)), and you can check the file against its `.sha256` on the [releases page](https://github.com/ROcat-Client/ROcat/releases).

**Updating:** ROcat checks for a new version every time it opens and asks before updating. You can also press *Check for updates* in Settings. Your accounts and settings stay.

## Two apps in one

Click the logo in the top left to flip between the two sides.

### 🐾 Alt manager
For running several accounts at the same time.

- **Multi-instance:** as many Roblox windows as your PC can handle.
- **Accounts:** log in with the real Roblox login page, add many at once, and see who's online, in game, crashed or disconnected.
- **Saved games:** keep your games with their pictures and join with one click.
- **Presets:** a group of accounts plus a game, server, optimization and look. Launch them all at once, on a **schedule**, and share presets with friends.
- **Server browser:** send accounts to the emptiest, fullest or best-ping server, or **follow a player** into theirs.
- **Optimization:** from *Slightly* to *Max* optimized, so alts use almost no CPU, RAM or screen space.
- **Window layouts:** tile every Roblox window in a grid, a focus layout, columns, or your own saved layout.
- **Auto-rejoin**, crash notifications, launch history and login health checks.

### ✨ ROcat Purrfect
Your own pretty Roblox client for one account.

- **Looks:** a whole style in one click, including sky, cursor, font, death and jump sounds, and graphics.
- **Make your own:** a sky maker, cursor colours, custom cursor uploads, and random looks. Share looks as files.
- **Seasonal looks** for Halloween, Easter and Christmas, if you want them.
- **Friends online** with one-click join, **playtime stats**, and a **screenshot gallery**.
- **Discord status** that shows *"ROcat - playing [game]"*.

### Everywhere
Four themes (Midnight, Void, Sakura, Blossom), **mini mode** that can stay on top of other windows, a guided **tour** (the 💡 button), keyboard shortcuts, tray icon, and backups.

<div align="center">
<img src="docs/screenshots/midnight-games.png" width="49%"> <img src="docs/screenshots/sakura-looks.png" width="49%">
<img src="docs/screenshots/void-presets.png" width="49%"> <img src="docs/screenshots/sakura-cursors.png" width="49%">
<img src="docs/screenshots/void-servers.png" width="49%"> <img src="docs/screenshots/blossom-stats.png" width="49%">
</div>

## Help & community

Questions, bugs or ideas? Join the **[ROcat Discord](https://discord.gg/k4GQG5kcjP)**:
- **Open a ticket** for private help or bug reports.
- **Suggestions** forum for new ideas.
- **Updates** channel for every new version.

Staff will never ask for your password or Roblox cookie.

## Safety & privacy

- Your Roblox logins never leave your PC. They're encrypted with Windows' own protection plus your ROcat password.
- ROcat only talks to Roblox (and GitHub, for updates). There's no tracking and no ads.
- Backups and shared presets or looks **never** include logins.
- Uploaded or imported cursors, sounds, fonts and skies are checked and rebuilt from scratch, so a shared file can't carry anything hidden.
- No code injection, no reading or changing game memory, no exploits, macros or auto-farming. ROcat launches Roblox the same way the website does. Its visual changes swap files in Roblox's own content folder and use only settings Roblox allows. For multi-instance it holds (or, if Roblox was already open, closes) Roblox's "only one window" lock, like other alt managers do.

> Using several accounts is allowed by Roblox, but follow each game's own rules. You use ROcat at your own risk.

## Made with AI

ROcat was designed by its owner and built together with **Claude**, an AI assistant made by Anthropic, which wrote most of the code. Everything is open source, so you can read exactly what it does.

## Build it yourself

You need Python 3.10+ and, for the installer, [Inno Setup 6](https://jrsoftware.org/isdl.php).

```bat
git clone https://github.com/ROcat-Client/ROcat.git
cd ROcat
"Start ROcat.bat"      &:: run straight from the code
"Build ROcat.bat"      &:: make dist\ROcat-Setup.exe
```

**Publishing a release:** push a tag like `v1.0.1`. GitHub Actions builds `ROcat-Setup.exe` and its checksum and attaches them to the release, and installed copies offer the update.

More details (launch modes, fast flags, looks, Discord setup) are in the **[guide](docs/GUIDE.md)**.

## License

[MIT](LICENSE). Fonts are under the SIL Open Font License (see `ui/mods/fonts/OFL-NOTICE.txt`).
ROcat is a fan project and isn't affiliated with or endorsed by Roblox Corporation.
