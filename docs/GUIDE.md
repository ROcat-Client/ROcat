# ROcat

Roblox multi-instance alt manager for Windows.

## Install
1. Install Python 3.10+ from python.org (tick **Add python.exe to PATH**).
2. Double-click **Build ROcat.bat**. After a few minutes you get **dist\ROcat-Setup.exe**.
3. Run **ROcat-Setup.exe**. ROcat installs for your Windows user (no admin needed) with a Start menu entry, an optional desktop shortcut and an uninstaller.

You only build once. Copy `ROcat-Setup.exe` anywhere, or to another PC; that PC doesn't need Python.
Windows may show "Windows protected your PC" the first time, because the app isn't code-signed: click **More info → Run anyway**.

For quick testing without installing: **Start ROcat.bat** runs it straight from the folder.

App icon: `assets/ROcat.ico`. To use one of the cat pictures instead, replace it with `assets/alt-kitten.ico` or `assets/alt-angels.ico` (rename to ROcat.ico) before building.

## How it works
- **Multi-instance:** ROcat holds Roblox's single-client lock while open. Close any Roblox already running before you start it.
- **Logins:** "Log in with Roblox" opens the real login page in a throwaway window and saves only the session. Sessions are encrypted with Windows DPAPI, so only your Windows user on this PC can read them.
- **Launching:** with the launcher set to *ROcat*, the app starts `RobloxPlayerBeta.exe` itself and writes that account's fast flags just before each launch. This bypasses Bloxstrap/Fishstrap for these launches.
- **Profile priority:** preset profile → account profile → none. Presets set to "Account's own" use each account's profile.
- **Status:** Joining / In game / In menu / Disconnected come from Roblox presence. Crashed / Closed come from the process exit code.

## Notes
- Since Sept 2025 Roblox only honours allowlisted fast flags, and the graphics options use those. FPS target is a flag Roblox may ignore. **CPU limit** (a Windows job object) is what reliably holds FPS down.
- Very low CPU limits (under ~5%) can make heavy games disconnect. Raise it a little if that happens.
- Your original `ClientAppSettings.json`, if you had one, is backed up once to `%APPDATA%\ROcat`.
- Data lives in `%APPDATA%\ROcat\data.json`.

- Upgrading from zodManager: your accounts, presets and settings are copied over automatically on first start.

## ROcat Purrfect (client side)
Click the logo in the top left to flip between the **alt manager** and **ROcat Purrfect**. Each side remembers its own theme.

- **Play**: choose the account you're playing as, pick a look, paste a game (or private server) link, and press **Launch**. Purrfect never applies the alt manager's optimization profiles.
- **Looks** bundle a sky, cursor, shift-lock cursor, font, death/jump sounds and visuals. Ten are built in, including Spooky, Springtime and Cozy Christmas. Click ✎ on a look to edit it.
- **Cursors**: 35 shapes (cat faces including =^.^=, treats and toys, classic, crosshairs, Halloween, Easter, Christmas). Shapes come in 12 colours, season shapes in Classic and Pastel.
- ROcat writes the look into Roblox right before launching and keeps the original files in `%APPDATA%\ROcat\backups`. Settings → **Vanilla Roblox** restores them, **Apply look now** writes a look for launches outside ROcat (until Roblox updates).
- Alt accounts use the look set under alt manager Settings → **Look for alts**, or their own look from the ⋯ panel / preset.
- Import your own skies (6 images named ..._bk/_dn/_ft/_lf/_rt/_up), cursors (.png), fonts (.ttf/.otf) and sounds (.ogg/.mp3/.wav).
- Skies only show in games that use the default sky.
- All bundled skies, cursors and sounds are original. Fonts are SIL OFL, see `ui/mods/fonts/OFL-NOTICE.txt`.
- `tools/` holds the scripts that generated the bundled content (not needed to run the app).

## Password & security
- The first time ROcat opens you create a password (6+ characters). It's asked every time ROcat opens; **Remember for 24 hours** skips it for a day.
- **Saved logins need both your Windows account and your ROcat password.** They're encrypted with Windows DPAPI plus a key derived from your password (PBKDF2-SHA256, 240k rounds), which is never stored. Another program running as you can't read them on its own. During a "remember for 24 hours" period the key is kept in a Windows-protected token, so that's the trade-off of that option.
- The password itself is stored only as a salted hash. While locked, ROcat refuses every request from the interface, not just the screen.
- Wrong guesses are handled one at a time and slow down; after 5 misses ROcat locks for 30 s and longer each time, even across restarts.
- Logins are only ever sent to Roblox over HTTPS, and logged-in requests never follow redirects to other sites.
- The interface can't load outside scripts or send data anywhere (Content Security Policy). Everything it saves is checked and length-limited, and it can only ever start a file named RobloxPlayerBeta.exe.
- **Lock now**: lock icon at the bottom of the sidebar, or Settings → Password. Running accounts keep being watched while locked.
- **Forgot password?** Resetting removes every saved login (they can't be decrypted without the password). Your accounts stay listed; just log in again.

## New in this version

**Alt manager**
- **Servers page**: browse a game's servers, sort by emptiest, fullest or best ping, and send picked accounts to one. *Follow a player* sends them to a friend's server (or the same game if their server is hidden).
- **Check logins** finds expired cookies. **Add many** takes a pasted list of cookies.
- **Launch history** for each account (in its drawer), and **Tile** has layouts: Grid, Focus, Columns, Corner, plus your own saved layouts.
- **Schedules** on presets: pick days, a start time and an optional close time. They run while ROcat is open (also from the tray).
- **Share presets**: export one to a `.rocat` file, import someone else's. Shared files never contain logins.

**Purrfect**
- **Friends**: who's online and in which game, with one-click Join. The Play page shows friends in a game too.
- **Gallery**: your Roblox screenshots, with a viewer and "Show in folder".
- **Stats**: playtime for the last 7 days and your top games.
- **Random look**, **Make a sky** (your own colours, stars, clouds and glow), and **Share/Import looks**.
- **Lo-fi** and **Retro** sound packs.
- **Upload cursors**: every upload is checked and redrawn from its pixels, so it can only be a picture. Hidden data, scripts or disguised files are removed, also when a look gets shared.
- **Seasonal looks** (setting): Spooky in October, Springtime around Easter, Cozy Christmas in December. Your own look comes back afterwards.

**Everywhere**
- **Lightbulb** (top right, or F1): a guided tour that dims everything except the part it explains. Skip any time.
- **Mini mode** (Ctrl+M): a small window with launch, presets and running accounts. The pin keeps it on top of every window.
- **Tray**: closing the window keeps ROcat running in the tray. You get notifications for crashes, disconnects and rejoins.
- **Backup**: Settings → Backup exports presets, looks, settings and your account list. Logins and your password are never included, so after restoring you just log in again.
- **Keyboard shortcuts**: Ctrl+L launch, Ctrl+T tile, Ctrl+K search, Ctrl+1–9 pages, Ctrl+Tab switch side, Ctrl+M mini, Ctrl+P pin, Ctrl+Shift+L lock, F1 tour, Esc close.

## Discord status (optional)

Shows **"ROcat - playing [game]"** on your Discord profile while you play from Purrfect.

1. Go to https://discord.com/developers/applications and click **New Application**. Name it **ROcat** (that name is what shows on your profile).
2. Under **Rich Presence → Art Assets**, upload the ROcat logo (`assets/ROcat-512.png`) with the name `rocat`.
3. Copy the **Application ID** from General Information.
4. In ROcat: switch to Purrfect → Settings → turn on **Discord status**, paste the ID and press **Test**.

Discord has to be open on the same PC.

## Auto-update (optional)

1. Put ROcat on GitHub and make a release (for example tag `v1.0.1`).
2. Bump the version in `rocat/app.py` (`VERSION`) and `build/installer.iss`, then run `Build ROcat.bat`.
3. Upload **both** `dist\ROcat-Setup.exe` and `dist\ROcat-Setup.exe.sha256` to the release.
4. In ROcat Settings, turn on **Auto-update**. The update source is already set to `ROcat-Client/ROcat`; change it only if you publish from your own fork.

ROcat checks for updates when it starts and asks first. It refuses a download whose checksum doesn't match.
