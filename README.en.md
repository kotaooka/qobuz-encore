# qobuz-playlist-maker

[日本語](README.md) | English

A tool that turns Billboard hit charts and concert setlists into Qobuz playlists.

- **Charts:** Creates "Billboard JAPAN Hot 100" and "Billboard US Hot 100" playlists and updates them automatically every day. Both charts are read from the [Billboard JAPAN](https://www.billboard-japan.com/) website
- **Setlists:** Give it the URL of a concert page on LiveFans, and it creates a playlist of that concert's setlist. Works from a phone browser too

The tool's messages, the GitHub Actions input labels, and the setup script are in Japanese. This page gives the Japanese labels in quotes so you can find them.

## How it works

Blue is **what you do**, green is **what runs automatically**.

**First-time setup (once)**

```mermaid
flowchart LR
    A["① Fork"] --> B["② Copy your<br>Qobuz token"] --> C["③ Register it<br>on GitHub"] --> D["④ Run chart<br>once"] --> E["Two chart<br>playlists appear<br>on Qobuz"]
    classDef you fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef auto fill:#dcfce7,stroke:#16a34a,color:#14532d
    class A,B,C,D you
    class E auto
```

**Charts (automatic, every day)**

```mermaid
flowchart LR
    A["Every day<br>around 00:07 UTC"] --> B{"New week's chart<br>on Billboard JAPAN?"}
    B -->|Yes| C["Find the songs<br>on Qobuz"] --> D["Replace the<br>playlist contents"]
    B -->|No| E["Do nothing"]
    classDef auto fill:#dcfce7,stroke:#16a34a,color:#14532d
    class A,B,C,D,E auto
```

**Concert setlists (for each concert you want)**

```mermaid
flowchart LR
    A["Open the concert<br>page on LiveFans"] --> B["Copy the URL<br>and the setlist"] --> C["Paste them into<br>livefans on Actions<br>and run it"] --> D["Find the songs<br>on Qobuz"] --> E["A setlist<br>playlist is<br>created"]
    classDef you fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef auto fill:#dcfce7,stroke:#16a34a,color:#14532d
    class A,B,C you
    class D,E auto
```

## Notes and disclaimer

- **This tool does not use an official Qobuz API.** It works through the mechanisms of the Qobuz web player and your own login (the same approach as existing tools such as streamrip). **Use it at your own risk**
- **Use LiveFans setlists for private use only.** Playlists are created as private by default
- **This tool is not affiliated with Qobuz, LiveFans, or Billboard (including Billboard JAPAN).** It is not an official tool of any of them, and it is not endorsed or supported by any of them. Qobuz, LiveFans, and Billboard are trademarks of their respective owners

## What you need

- A paid Qobuz subscription
- A GitHub account (free)
- A Windows PC for the first-time setup

## First-time setup (once, about 15 minutes)

### 1. Copy this repository to your account

Press "Fork" → "Create fork" at the top right of this page. "Your repository" below means the copy you made here.

### 2. Note your Qobuz user ID and token

You never give your password to this tool. Instead, take your "user ID" and "token" from a browser where you are logged in.

1. Open https://play.qobuz.com in a PC browser (Chrome or Edge) and log in
2. Press F12 to open the developer tools
3. "Application" tab → "Local Storage" on the left → select `https://play.qobuz.com`
4. In the value of the row whose key is `localuser`, note these two:
   - the number for `"id"`: your user ID
   - the string for `"token"`: your token

> [!WARNING]
> Treat the token like a password. Do not show it to anyone or paste it into a chat or an Issue.

### 3. Register your user ID and token on GitHub

A setup script asks you one question at a time and registers them on GitHub. Install the [GitHub CLI](https://cli.github.com/) first.

Open PowerShell, paste the following three commands one at a time, and press Enter after each.

Create a working folder and move into it:

```powershell
New-Item -ItemType Directory -Force "$HOME\qobuz-playlist-maker-setup" | Out-Null; Set-Location "$HOME\qobuz-playlist-maker-setup"
```

Download the setup script:

```powershell
"register-secrets.ps1","register-secrets.cmd" | ForEach-Object { Invoke-WebRequest "https://raw.githubusercontent.com/kotaooka/qobuz-playlist-maker/main/scripts/$_" -OutFile $_ }
```

Start the setup script:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\register-secrets.ps1
```

When it asks for "リポジトリ（owner/name）" (repository), enter your repository as `your-GitHub-username/qobuz-playlist-maker`. When it shows "完了しました" (done), registration is complete.

<details>
<summary>To register by hand without the script</summary>

In your repository, go to Settings → Secrets and variables → Actions → "New repository secret" and register these two:

| Name | Value |
|---|---|
| `QOBUZ_USER_ID` | Your user ID |
| `QOBUZ_AUTH_TOKEN` | Your token |

</details>

### 4. Start the automatic updates

1. Open the "Actions" tab of your repository and press "I understand my workflows, go ahead and enable them" (Actions are off at first in a forked repository)
2. Select "chart" in the list on the left, then press "Run workflow" → the green "Run workflow"
3. Wait until it finishes. If "Billboard JAPAN Hot 100" and "Billboard US Hot 100" appear on Qobuz, setup is complete

From then on, it checks once a day (around 00:07 UTC, 09:07 in Japan) and replaces the contents only when a new week's chart is out.

## Usage

### Chart playlists

They update automatically every day with nothing to do. You can see the results in the "Summary" of each run in Actions.

- **見つからなかった曲 (songs not found):** songs that could not be found on Qobuz (see "When songs are not found" below)
- **近さが低めの曲 (lower-confidence matches):** songs worth double-checking

### Concert setlist playlists

1. Open the concert page on LiveFans in a browser and copy the URL (example: `https://www.livefans.jp/events/1973415`)
2. On the same page, select the setlist with the mouse and copy it (from the first song to the last. Extra text before or after is fine)
3. In your repository, open the "Actions" tab → "livefans" → "Run workflow"
4. Paste the URL into the first field and the copied setlist into the "曲順" (song order) field, then press the green "Run workflow"

> [!IMPORTANT]
> **Paste the copied setlist to get the right song order.** LiveFans shuffles the song order on pages read by anything other than a browser. This tool reads the list of songs from the page and takes only the order from the setlist you copied. If you do not paste it, the songs are still added but not in concert order (the playlist description says so).

- Check "プレイリストを変えずに、照合の結果だけを見る" (only show the matching results without changing the playlist) to see which songs are found without creating a playlist
- The playlist name is "Artist - Concert name - Venue" (example: `ナナヲアカリ - NANAOAKARI TOUR 2026「SIDE B」 - 梅田CLUB QUATTRO`). The date goes in the description
- Every song is added, encores included. Medley songs are added one by one, and a song played twice is added twice. SE and MC are skipped
- Running again with the same URL replaces the contents of the same playlist instead of creating a new one. Use this when the setlist is corrected later

> [!NOTE]
> **For concerts during a tour**, the setlist may be corrected later. Run again with the same URL after the tour ends to get the latest version.

## When songs are not found

These songs may be left out:

- **Songs not on Qobuz:** if only covers or other artists' songs are available, nothing is added
- **New songs not released yet:** songs that are on Qobuz but cannot be played yet are skipped. They are added in the next update once they become available
- **Songs whose artist cannot be confirmed:** Qobuz in Japan shows the names of Western artists in katakana (Mariah Carey → マライア・キャリー, for example). The tool then compares the Latin form Qobuz keeps (mariah-carey for Mariah Carey), and skips the song if the artist cannot be confirmed. A song with the same title by a different artist is never added, to avoid mistakes
- **Covers (setlists):** if Qobuz does not have the performing artist's version, the song is treated as not found
- **Japanese accounts and the US chart:** with a Japanese account, some US chart songs may not be on Qobuz

Differences such as full-width and half-width characters, how `feat.` is written, and subtitles in brackets are normalized before comparing. Original versions are preferred over karaoke and instrumental ones.

## Customizing

Register these in your repository under Settings → Secrets and variables → Actions → "Variables" tab → "New repository variable".

| Name | What it does |
|---|---|
| `QOBUZ_PLAYLIST_MAKER_PUBLIC` | Set to `true` to create playlists as public (private by default). Applies only when a playlist is created. Change public or private later in the Qobuz app |
| `QOBUZ_PLAYLIST_MAKER_NAME_JP` | Name of the JAPAN Hot 100 playlist (default: `Billboard JAPAN Hot 100`) |
| `QOBUZ_PLAYLIST_MAKER_NAME_US` | Name of the US Hot 100 playlist (default: `Billboard US Hot 100`) |

Chart playlists are found by name. If you change the name, the next run creates a new playlist (the old one stays).

## Troubleshooting

**"Qobuz の認証に失敗しました" (Qobuz authentication failed)**

Your token may have expired, or you changed your password. Redo steps 2 and 3 of "First-time setup" and register the new token (registering with the same name overwrites the old one).

**The daily update stopped**

GitHub automatically stops scheduled runs in a repository with no changes for 60 days. Open the "Actions" tab → "chart" and press "Enable workflow".

**You want to know why songs were not found**

Open the "Actions" tab → "chart" → "Run workflow", check "プレイリストを変えずに、照合の結果だけを見る" (only show the matching results) and "見つからなかった曲の候補とアーティストの ID をログに出す" (log candidates and artist IDs for songs not found), and run it. The run log lists the candidates for each song.

**"app_id を取得できませんでした" (could not get the app_id)**

The Qobuz web player may have changed. Please report it in an [Issue](https://github.com/kotaooka/qobuz-playlist-maker/issues).

**The setup script does not work**

Register by hand as described under step 3 of "First-time setup" ("To register by hand without the script").

## Using it on a PC

You can also run it from the command line on a PC, without GitHub. Install [uv](https://docs.astral.sh/uv/), then run this in PowerShell:

```powershell
uv tool install git+https://github.com/kotaooka/qobuz-playlist-maker
```

Set your user ID and token (set them again whenever you reopen PowerShell):

```powershell
$env:QOBUZ_USER_ID = "<your user ID>"
```

```powershell
$env:QOBUZ_AUTH_TOKEN = Read-Host "Token" -MaskInput
```

Create a setlist playlist (copy the setlist in your browser first, save it to a file with the first command, then run the second):

```powershell
Get-Clipboard | Set-Content -Encoding utf8 order.txt
```

```powershell
qobuz-playlist-maker livefans https://www.livefans.jp/events/1973415 --order order.txt
```

Update a chart playlist (`jp` or `us`):

```powershell
qobuz-playlist-maker chart jp
```

Check which songs are found, and why others are not, without changing the playlist:

```powershell
qobuz-playlist-maker chart jp --dry-run --verbose
```

Update to the latest version:

```powershell
uv tool install --force git+https://github.com/kotaooka/qobuz-playlist-maker
```

Other options, JSON output, and exit codes are described (in Japanese) in [docs/reference.md](docs/reference.md).

## What is sent, and how often

| Destination | What is sent | Interval |
|---|---|---|
| www.billboard-japan.com | Ordinary page requests only (none of your information) | At least 10 seconds apart. Once a day in automatic updates |
| www.livefans.jp | Ordinary page requests only (none of your information) | At least 10 seconds apart. Once per run |
| www.qobuz.com, play.qobuz.com | Your user ID, token, song titles being searched, and playlist contents | At least 1 second apart |

- The User-Agent is `qobuz-playlist-maker/<version> (+https://github.com/kotaooka/qobuz-playlist-maker)`
- No usage analytics or telemetry

## License

MIT ([LICENSE](LICENSE)). Dependencies: httpx (BSD-3-Clause), selectolax (MIT).

If you want to contribute, see [docs/development.md](docs/development.md) (in Japanese).
