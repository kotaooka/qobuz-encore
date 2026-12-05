# qobuz-encore

Billboard のヒットチャートや、ライブのセットリストを、Qobuz のプレイリストにするツールです。

- **チャート**
  - 「Billboard JAPAN Hot 100」と「Billboard US Hot 100」のプレイリストを作ります
  - GitHub Actions が毎日確認し、チャートが更新されたときだけ中身を入れ替えます
- **セトリ**
  - LiveFans のライブのページの URL を渡すと、そのセットリストのプレイリストを作ります
  - アンコールを含む全曲を、ライブの順に入れます
  - PC のコマンドからも、GitHub の画面（スマホのブラウザでも可）からも作れます

## 先に読んでください

- **Qobuz の公式な API は使っていません**
  - Qobuz は、新しい開発者に公式の API を提供していません
  - このツールは、既存のオープンソースのツール（streamrip など）と同じく、Qobuz の Web プレイヤーの仕組みと、あなた自身のログイン情報を使って動きます
  - Qobuz の API 利用規約と食い違う可能性があります
  - Qobuz 側の変更で、予告なく動かなくなることがあります
  - **利用は各自の責任で行ってください**
- **LiveFans のセトリは私的使用の範囲で使ってください**
  - LiveFans の利用規約は、私的使用以外の利用を禁じています
  - プレイリストは、既定では非公開で作ります
- Billboard US Hot 100 は、billboard.com ではなく Billboard JAPAN の転載ページから取得します
  - billboard.com の利用規約が自動取得を禁じているためです
  - 転載ページは本家より 1〜2 週遅れることがあります

## 使い始める

### 1. Qobuz のユーザー ID とトークンを取り出す

Qobuz の有料会員のアカウントが必要です。パスワードはこのツールに渡しません。代わりに、ログインしたブラウザからユーザー ID と認証トークンを取り出します。

1. PC のブラウザ（Chrome・Edge）で https://play.qobuz.com を開き、ログインする
2. F12 キーで開発者ツールを開く
3. 「Application」（アプリケーション）タブ → 左の「Local Storage」 → `https://play.qobuz.com` を選ぶ
4. キーが `localuser` の行の値の中から、次の 2 つを控える
   - `"id"` の数字：ユーザー ID
   - `"token"` の文字列：認証トークン

トークンはパスワードと同じように扱ってください。人に見せたり、チャットに貼ったりしないでください。

### 2. GitHub Actions で自動更新する

1. このリポジトリの右上の「Fork」で、自分のアカウントに複製する
2. 次の 2 つを Secrets に登録する。Windows なら、[scripts/register-secrets.cmd](scripts/register-secrets.cmd) と同じフォルダの `register-secrets.ps1` をダウンロードし、`register-secrets.cmd` をダブルクリックすると、1 段ずつ案内して登録します（[GitHub CLI](https://cli.github.com/) が必要）。手で登録するなら、複製したリポジトリの Settings → Secrets and variables → Actions → 「New repository secret」から

   | 名前 | 値 |
   |---|---|
   | `QOBUZ_USER_ID` | 1 で控えたユーザー ID |
   | `QOBUZ_AUTH_TOKEN` | 1 で控えたトークン |

3. 「Actions」タブを開き、「I understand my workflows, go ahead and enable them」を押す。fork したリポジトリでは、最初は Actions が止まっています
4. 「chart」のワークフローを選び、「Run workflow」で一度手動で実行する。Qobuz に「Billboard JAPAN Hot 100」と「Billboard US Hot 100」ができます

あとは毎日 1 回（日本時間 9 時ごろ）自動で確認します。チャートの公開日が前回と同じなら何もしません。

実行のたびに、Actions の画面の「Summary」に次の 2 つの一覧が出ます。

- **見つからなかった曲：** Qobuz で見つからなかった曲です
- **近さが低めの曲：** 念のため確かめてほしい曲です

### 3. LiveFans のセトリからプレイリストを作る

**GitHub の画面から（スマホでも可）**

1. 「Actions」タブ → 「livefans」 → 「Run workflow」を押す
2. ライブのページの URL（例：`https://www.livefans.jp/events/1973415`）を入れて実行する
   - 「照合の結果だけを見る」にチェックを入れると、プレイリストを変えずに結果だけを確かめられます

**PC のコマンドから**：下の「PC で使う」を見てください。

同じ URL で実行し直すと、新しく作らずに同じプレイリストの中身を入れ替えます。セトリが後から直されたときに使えます。

**ツアーの開催期間中のライブ**：LiveFans はセトリを非表示にしています。このあいだは、読むたびに曲順が変わり、ライブの順になっていないことがあります（2026-12-05 に同じ公演を 3 回読んで、3 回とも違う順でした）。このときは実行時に注意を出し、プレイリストの説明欄にもその旨を書きます。ツアーが終わってから同じ URL で実行し直すと、最新の内容に入れ替わります。

## PC で使う

[uv](https://docs.astral.sh/uv/) を入れてから、次を実行します（Windows の PowerShell の例）。

```powershell
uv tool install git+https://github.com/kotaooka/qobuz-encore
```

ユーザー ID とトークンを環境変数に入れて実行します。

```powershell
$env:QOBUZ_USER_ID = "<ユーザー ID>"
```

```powershell
$env:QOBUZ_AUTH_TOKEN = Read-Host "トークン" -MaskInput
```

```powershell
qobuz-encore livefans https://www.livefans.jp/events/1973415
```

### コマンド

```
qobuz-encore chart jp [--force] [--dry-run | --fetch-only] [--json] [--verbose]
qobuz-encore chart us [--force] [--dry-run | --fetch-only] [--json] [--verbose]
qobuz-encore livefans <URL> [--dry-run | --fetch-only] [--json] [--verbose]
qobuz-encore --help | --version
```

| オプション | 意味 |
|---|---|
| `--force` | チャートが前回と同じでも入れ替える |
| `--dry-run` | プレイリストを変えずに、照合の結果だけを表示する（チャートが前回と同じでも照合する） |
| `--fetch-only` | Qobuz に接続せず、読み取った曲の一覧だけを表示する（ユーザー ID とトークンが無くても使える） |
| `--json` | 結果を JSON で標準出力に出す（形は下の「JSON の形」） |
| `--verbose` | 見つからなかった曲ごとに、Qobuz の検索で曲名が近かった候補を 3 つまで表示する（見つからない理由を調べるとき）。配信前などで再生できない曲には「（Qobuz で再生できない曲）」と付ける |

進み具合と結果の要約は標準エラーに出します。

**終了コード**

| コード | 意味 |
|---|---|
| 0 | 成功（見つからない曲があっても成功） |
| 1 | 取得・通信・認証の失敗 |
| 2 | 使い方の誤り（URL の誤り・引数の不足など） |

### JSON の形

`--json` の出力：

```json
{
  "kind": "chart",
  "playlist": {"name": "Billboard JAPAN Hot 100", "id": 123, "action": "updated", "public": false},
  "source": {"url": "https://www.billboard-japan.com/charts/detail?a=hot100", "date": "2026-12-02"},
  "counts": {"total": 100, "added": 97, "missing": 3, "low_confidence": 5},
  "tracks": [
    {"position": 1, "title": "曲名", "artist": "アーティスト", "label": "", "status": "matched",
     "qobuz": {"id": 456, "title": "曲名", "version": "", "artists": ["アーティスト"], "score": 1.0}}
  ]
}
```

各項目の値：

- `kind`：`chart` か `livefans`
- `action`
  - `created`：作った
  - `updated`：入れ替えた
  - `unchanged`：チャートが同じなので何もしなかった
  - `dry-run`：確認だけ
- `status`
  - `matched`：見つかった
  - `low_confidence`：近さが低め
  - `missing`：見つからない（`qobuz` は `null`）
- `label`：`アンコール`、`メドレー`、または空

`--fetch-only --json` の出力は、`{"kind", "source", "entries": [{"position", "title", "artist", "label"}]}` です。

### 設定（環境変数）

GitHub Actions では、`QOBUZ_` で始まる 3 つを Secrets に、`QOBUZ_ENCORE_` で始まるものを Variables に登録します。

| 名前 | 中身 | 必須 |
|---|---|---|
| `QOBUZ_USER_ID` | Qobuz のユーザー ID | 必須 |
| `QOBUZ_AUTH_TOKEN` | Qobuz の認証トークン | 必須 |
| `QOBUZ_APP_ID` | Qobuz の Web プレイヤーの app_id。普段は自動で取得するので不要。自動の取得が失敗するようになったときだけ設定する | 任意 |
| `QOBUZ_ENCORE_PUBLIC` | `true` にすると、プレイリストを公開で作る（既定は非公開）。作るときだけ効く。作った後の公開・非公開は Qobuz のアプリで変える | 任意 |
| `QOBUZ_ENCORE_NAME_JP` | JAPAN Hot 100 のプレイリスト名（既定：`Billboard JAPAN Hot 100`） | 任意 |
| `QOBUZ_ENCORE_NAME_US` | US Hot 100 のプレイリスト名（既定：`Billboard US Hot 100`） | 任意 |

**プレイリスト名を変えたとき**：このツールは、名前が同じ自分のプレイリストを更新します。名前を変えると、次の実行で新しいプレイリストを作ります。

## 曲の選び方と制限

- 「曲名＋アーティスト」「曲名だけ」「アーティスト名だけ」の順に Qobuz を検索し、アーティストが一致する曲のうち、いちばん近い 1 曲を選びます
- それでも見つからなければ、そのアーティストのアルバムを開いて探します。Qobuz の曲の検索には出てこない曲があるためです
  - 曲名と似た名前のアルバム（シングル）から先に開き、見つかった時点でやめます
  - 開く上限は、セトリでは 150 枚、チャートでは 1 アーティストあたり 40 枚です
  - この分だけ時間がかかります（Qobuz へのアクセスは 1 秒に 1 回まで）
  - 全角と半角、feat. の表記、括弧の中の副題などの表記ゆれは、整えてから比べます
  - カラオケやインストの版より、原曲の版を選びます。聴けない曲（配信前の新曲など）は選びません。配信が始まれば、次の更新で入ります
- 曲名が同じでもアーティストが違う曲は入れません。Qobuz がアーティスト名を別の表記（ローマ字など）で持っている曲は、見つからない扱いになります
- **カバー曲**：LiveFans のページには原曲のアーティストが書かれていないので、演奏したアーティストの版が Qobuz に無ければ、見つからない扱いになります
- **入れる曲**
  - メドレーの曲は、1 曲ずつ入れます
  - 同じ曲を 2 回演奏したときは、2 回入れます
  - SE や MC の行は入れません
- **セトリの名前：** プレイリスト名は「アーティスト名 - ライブ名 - 会場名」です（例：`ナナヲアカリ - NANAOAKARI TOUR 2026「SIDE B」 - 梅田CLUB QUATTRO`）
  - 会場名の後ろの都道府県は付けません
  - 日付は入れないので、同じ会場で 2 日続けた公演は同じ名前になります。日付は説明欄で見分けられます
  - 同じ URL で実行し直すと、名前もこの形に直します
- **日本のアカウントと US チャート：** 日本のアカウントでは、US チャートの曲の一部が Qobuz に無いことがあります

## アクセスの間隔と外部への送信

| 送り先 | 何を | なぜ | 間隔 |
|---|---|---|---|
| www.billboard-japan.com | 通常のページの取得（あなたの情報は送らない） | チャートを読むため | 10 秒以上あける。Actions では 1 日 1 回 |
| www.livefans.jp | 通常のページの取得（あなたの情報は送らない） | セトリを読むため | 10 秒以上あける。実行ごとに 1 回 |
| www.qobuz.com・play.qobuz.com | ユーザー ID・トークン・検索する曲名・プレイリストの中身 | プレイリストを作るため | 1 秒以上あける |

- 送信元の名前（User-Agent）は `qobuz-encore/<版> (+https://github.com/kotaooka/qobuz-encore)` です
- 利用状況の解析や送信（テレメトリ）はしません

## 困ったとき

**「Qobuz の認証に失敗しました」と出る（トークンの取り直し）**

トークンの期限が切れた可能性があります。

1. 上の「1. Qobuz のユーザー ID とトークンを取り出す」で、トークンを取り直す
2. Secrets の `QOBUZ_AUTH_TOKEN` を新しい値で更新する（同じ名前で登録し直す）

**毎日の自動更新が止まった**

GitHub は、60 日間コミットの無い公開リポジトリで、定期実行を自動で止めます。

1. 「Actions」タブ → 「chart」を開く
2. 表示される「Enable workflow」を押す

**「app_id を取得できませんでした」と出る**

Qobuz の Web プレイヤーが変わった可能性があります。Issue で知らせてください。

## ライセンス

MIT（[LICENSE](LICENSE)）。依存ライブラリ：httpx（BSD-3-Clause）、selectolax（MIT）。

## 開発者向け

[docs/development.md](docs/development.md)
