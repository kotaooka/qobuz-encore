<div align="center">

<h1>qobuz-playlist-maker</h1>

<p><b>Billboard のヒットチャートや、ライブのセットリストを、Qobuz のプレイリストにするツールです。</b></p>

<p>
<a href="#使い方"><b>使い方</b></a> ·
<a href="#はじめの設定1-回だけ15-分ほど"><b>はじめの設定</b></a> ·
<a href="#必要なもの"><b>必要なもの</b></a> ·
<a href="README.en.md"><b>English</b></a>
</p>

<p>
<a href="https://github.com/kotaooka/qobuz-playlist-maker/releases/latest"><img src="https://img.shields.io/github/v/release/kotaooka/qobuz-playlist-maker?style=flat&color=1B1B1B" alt="Release"></a>
<img src="https://img.shields.io/badge/Python-CLI%20+%20Actions-1B1B1B?style=flat" alt="Python CLI + Actions">
<a href="LICENSE"><img src="https://img.shields.io/github/license/kotaooka/qobuz-playlist-maker?style=flat&color=1B1B1B" alt="License"></a>
</p>

</div>

- **チャート：** 「Billboard JAPAN Hot 100」と「Billboard US Hot 100」のプレイリストを作り、毎日自動で更新します。どちらのチャートも [Billboard JAPAN](https://www.billboard-japan.com/) のサイトから読み取ります
- **セトリ：** LiveFans のライブのページの URL を渡すと、そのライブのセットリストのプレイリストを作ります。スマホのブラウザからも作れます

## 使い方の流れ

青は**あなたがすること**、緑は**自動で動くこと**です。

**はじめの設定（1 回だけ）**

```mermaid
flowchart LR
    A["① Fork する"] --> B["② Qobuz の<br>トークンを控える"] --> C["③ GitHub に<br>登録する"] --> D["④ chart を<br>一度動かす"] --> E["Qobuz に<br>チャートの<br>プレイリストが<br>2 つできる"]
    classDef you fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef auto fill:#dcfce7,stroke:#16a34a,color:#14532d
    class A,B,C,D you
    class E auto
```

**チャート（毎日自動）**

```mermaid
flowchart LR
    A["毎日 9 時ごろ"] --> B{"Billboard JAPAN に<br>新しい週の<br>チャートがある？"}
    B -->|はい| C["Qobuz で<br>曲を探す"] --> D["プレイリストを<br>入れ替える"]
    B -->|いいえ| E["何もしない"]
    classDef auto fill:#dcfce7,stroke:#16a34a,color:#14532d
    class A,B,C,D,E auto
```

**ライブのセトリ（見たいライブごとに）**

```mermaid
flowchart LR
    A["LiveFans で<br>ライブのページを開く"] --> B["URL と<br>セットリストを<br>コピーする"] --> C["Actions の livefans に<br>貼って動かす"] --> D["Qobuz で<br>曲を探す"] --> E["セトリの<br>プレイリストが<br>できる"]
    classDef you fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef auto fill:#dcfce7,stroke:#16a34a,color:#14532d
    class A,B,C you
    class D,E auto
```

## 注意事項・免責事項

- **Qobuz の公式な API は使っていません。** Qobuz の Web プレイヤーの仕組みと、あなた自身のログイン情報を使って動きます（streamrip などの既存のツールと同じ方法です）。**利用は各自の責任で行ってください**
- **LiveFans のセトリは、私的使用の範囲で使ってください。** プレイリストは、既定では非公開で作ります
- **このツールは、Qobuz・LiveFans・Billboard（Billboard JAPAN を含む）のいずれとも関係がありません。** 各社の公式なツールではなく、各社から承認や支援を受けたものでもありません。Qobuz、LiveFans、Billboard は、それぞれの権利者の商標です

## 必要なもの

- Qobuz の有料会員のアカウント
- GitHub のアカウント（無料で作れます）
- 最初の設定に使う Windows の PC

## はじめの設定（1 回だけ、15 分ほど）

### 1. このリポジトリを自分のアカウントに複製する

このページの右上の「Fork」→「Create fork」を押します。以下の「あなたのリポジトリ」は、ここで作った複製のことです。

### 2. Qobuz のユーザー ID とトークンを控える

パスワードはこのツールに渡しません。代わりに、ログインしたブラウザから「ユーザー ID」と「トークン」を取り出します。

1. PC のブラウザ（Chrome か Edge）で https://play.qobuz.com を開き、ログインする
2. F12 キーで開発者ツールを開く
3. 「Application」（アプリケーション）タブ → 左の「Local Storage」→ `https://play.qobuz.com` を選ぶ
4. キーが `localuser` の行の値の中から、次の 2 つを控える
   - `"id"` の数字：ユーザー ID
   - `"token"` の文字列：トークン

> [!WARNING]
> トークンはパスワードと同じです。人に見せたり、チャットや Issue に貼ったりしないでください。

### 3. ユーザー ID とトークンを GitHub に登録する

案内スクリプトが、1 段ずつ質問しながら GitHub に登録します。先に [GitHub CLI](https://cli.github.com/) を入れておいてください。

PowerShell を開き、次の 3 つを 1 つずつ貼り付けて Enter を押します。

作業用のフォルダを作って移動する：

```powershell
New-Item -ItemType Directory -Force "$HOME\qobuz-playlist-maker-setup" | Out-Null; Set-Location "$HOME\qobuz-playlist-maker-setup"
```

案内スクリプトを取ってくる：

```powershell
"register-secrets.ps1","register-secrets.cmd" | ForEach-Object { Invoke-WebRequest "https://raw.githubusercontent.com/kotaooka/qobuz-playlist-maker/main/scripts/$_" -OutFile $_ }
```

案内スクリプトを起動する：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\register-secrets.ps1
```

「リポジトリ（owner/name）」と聞かれたら、あなたのリポジトリを `あなたの GitHub のユーザー名/qobuz-playlist-maker` の形で入れます。最後に「完了しました」と出れば登録できています。

<details>
<summary>スクリプトを使わずに、手で登録するとき</summary>

あなたのリポジトリの Settings → Secrets and variables → Actions → 「New repository secret」で、次の 2 つを登録します。

| 名前 | 値 |
|---|---|
| `QOBUZ_USER_ID` | ユーザー ID |
| `QOBUZ_AUTH_TOKEN` | トークン |

</details>

### 4. 自動更新を動かす

1. あなたのリポジトリの「Actions」タブを開き、「I understand my workflows, go ahead and enable them」を押す（複製したリポジトリでは、最初は止まっています）
2. 左の一覧から「chart」を選び、「Run workflow」→ 緑の「Run workflow」を押す
3. 終わるまで待ちます。Qobuz に「Billboard JAPAN Hot 100」と「Billboard US Hot 100」ができていれば、設定は完了です

あとは毎日 1 回（日本時間 9 時ごろ）自動で確かめ、チャートが新しい週になったときだけ中身を入れ替えます。

## 使い方

### チャートのプレイリスト

何もしなくても毎日自動で更新されます。結果は、Actions の実行を開いたときの「Summary」で見られます。

- **見つからなかった曲：** Qobuz で見つからなかった曲です（理由は下の「見つからない曲があるとき」）
- **近さが低めの曲：** 選んだ曲が合っているか、念のため確かめてほしい曲です

### ライブのセトリのプレイリスト

1. ブラウザで LiveFans のライブのページを開き、URL を控える（例：`https://www.livefans.jp/events/1973415`）
2. 同じページで、セットリストの部分をマウスでなぞって選び、コピーする（曲名の 1 曲目から最後の曲まで。前後に余分な文字が入っても大丈夫です）
3. あなたのリポジトリの「Actions」タブ →「livefans」→「Run workflow」を押す
4. 1 つ目の欄に URL を、「曲順」の欄にコピーしたセトリを貼り付けて、緑の「Run workflow」を押す

> [!IMPORTANT]
> 「曲順」の欄は空でも動きますが、そのときは曲順がライブの順になりません。LiveFans はブラウザ以外には曲順を混ぜて返すためです。

- 「プレイリストを変えずに、照合の結果だけを見る」にチェックを入れると、プレイリストを作らずに、見つかる曲だけを確かめられます
- プレイリスト名は「アーティスト名 - ライブ名 - 会場名」です（例：`ナナヲアカリ - NANAOAKARI TOUR 2026「SIDE B」 - 梅田CLUB QUATTRO`）。日付は説明欄に書きます
- アンコールを含む全曲を入れます。メドレーは 1 曲ずつ、2 回演奏した曲は 2 回入れます。SE や MC は入れません
- 同じ URL でもう一度動かすと、同じプレイリストの中身を入れ替えます（ツアー中にセトリが直されたときなど）

## 見つからない曲があるとき

- **Qobuz に無い曲：** 本人の版が無く、カバーしか無い曲は入れません
- **配信前の新曲：** 配信が始まれば、次の更新で入ります
- **アーティストを確かめられない曲：** 曲名が同じでも別の人の曲は、間違いを避けるために入れません
- **日本のアカウントと US チャート：** 日本の Qobuz に無い洋楽があります

## 詳しい情報

<details>
<summary><b>好みに合わせて変える</b></summary>

あなたのリポジトリの Settings → Secrets and variables → Actions →「Variables」タブ →「New repository variable」で登録します。

| 名前 | 中身 |
|---|---|
| `QOBUZ_PLAYLIST_MAKER_PUBLIC` | `true` にすると、プレイリストを公開で作ります（既定は非公開）。作るときだけ効きます。作った後の公開・非公開は Qobuz のアプリで変えてください |
| `QOBUZ_PLAYLIST_MAKER_NAME_JP` | JAPAN Hot 100 のプレイリスト名（既定：`Billboard JAPAN Hot 100`） |
| `QOBUZ_PLAYLIST_MAKER_NAME_US` | US Hot 100 のプレイリスト名（既定：`Billboard US Hot 100`） |

チャートのプレイリストは名前で探して更新します。名前を変えると、次の実行で新しいプレイリストを作ります（前のプレイリストは残ります）。

</details>

<details>
<summary><b>困ったとき</b></summary>

**「Qobuz の認証に失敗しました」と出る**

トークンの期限が切れたか、パスワードを変えた可能性があります。「はじめの設定」の 2 と 3 をやり直して、新しいトークンを登録し直してください（同じ名前で登録すると上書きされます）。

**毎日の自動更新が止まった**

GitHub は、60 日間更新の無いリポジトリで、定期実行を自動で止めます。「Actions」タブ →「chart」を開き、表示される「Enable workflow」を押してください。

**見つからない曲の理由を知りたい**

「Actions」タブ →「chart」→「Run workflow」で、「プレイリストを変えずに、照合の結果だけを見る」と「見つからなかった曲の候補とアーティストの ID をログに出す」にチェックを入れて動かします。実行のログに、曲ごとの候補が出ます。

**「app_id を取得できませんでした」と出る**

Qobuz の Web プレイヤーが変わった可能性があります。[Issue](https://github.com/kotaooka/qobuz-playlist-maker/issues) で知らせてください。

**案内スクリプトが動かない**

「はじめの設定」の 3 の下にある「手で登録するとき」の方法で登録してください。

</details>

<details>
<summary><b>PC で使う</b></summary>

GitHub を使わずに、PC のコマンドからも動かせます。[uv](https://docs.astral.sh/uv/) を入れてから、PowerShell で次を実行します。

```powershell
uv tool install git+https://github.com/kotaooka/qobuz-playlist-maker
```

ユーザー ID とトークンを入れます（PowerShell を開き直したら、もう一度入れます）。

```powershell
$env:QOBUZ_USER_ID = "<ユーザー ID>"
```

```powershell
$env:QOBUZ_AUTH_TOKEN = Read-Host "トークン" -MaskInput
```

セトリのプレイリストを作る（先にブラウザでセトリをコピーしておき、1 つ目でファイルに保存してから実行します）：

```powershell
Get-Clipboard | Set-Content -Encoding utf8 order.txt
```

```powershell
qobuz-playlist-maker livefans https://www.livefans.jp/events/1973415 --order order.txt
```

チャートのプレイリストを更新する（`jp` か `us`）：

```powershell
qobuz-playlist-maker chart jp
```

プレイリストを変えずに、見つかる曲と見つからない理由を確かめる：

```powershell
qobuz-playlist-maker chart jp --dry-run --verbose
```

新しい版にする：

```powershell
uv tool install --force git+https://github.com/kotaooka/qobuz-playlist-maker
```

ほかのオプション、JSON での出力、終了コードは [docs/reference.md](docs/reference.md) にあります。

</details>

<details>
<summary><b>送る情報とアクセスの間隔</b></summary>

| 送り先 | 送るもの | 間隔 |
|---|---|---|
| www.billboard-japan.com | 通常のページの取得だけ（あなたの情報は送りません） | 10 秒以上あける。自動更新では 1 日 1 回 |
| www.livefans.jp | 通常のページの取得だけ（あなたの情報は送りません） | 10 秒以上あける。実行ごとに 1 回 |
| www.qobuz.com・play.qobuz.com | ユーザー ID、トークン、検索する曲名、プレイリストの中身 | 1 秒以上あける |

- 送信元の名前（User-Agent）は `qobuz-playlist-maker/<版> (+https://github.com/kotaooka/qobuz-playlist-maker)` です
- 利用状況の解析や送信（テレメトリ）はしません

</details>

## ライセンス

MIT（[LICENSE](LICENSE)）。依存ライブラリ：httpx（BSD-3-Clause）、selectolax（MIT）。

開発に参加する方は [docs/development.md](docs/development.md) を見てください。
