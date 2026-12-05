# コマンドの詳しい使い方

PC で使うときの、オプション・出力・設定の一覧です。使い始め方は [README](../README.md) を見てください。

## コマンド

```
qobuz-playlist-maker chart jp [--force] [--dry-run | --fetch-only] [--json] [--verbose]
qobuz-playlist-maker chart us [--force] [--dry-run | --fetch-only] [--json] [--verbose]
qobuz-playlist-maker livefans <URL> [--order FILE] [--dry-run | --fetch-only] [--json] [--verbose]
qobuz-playlist-maker --help | --version
```

| オプション | 意味 |
|---|---|
| `--force` | チャートが前回と同じでも入れ替える |
| `--order FILE` | （livefans だけ）ブラウザからコピーしたセトリを保存したファイル。曲をこの順に並べる。`-` なら標準入力から読む。コピーの中に見つからなかった曲は最後に並べて、標準エラーに知らせる |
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

## JSON の形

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

## 設定（環境変数）

GitHub Actions では、`QOBUZ_` で始まる 3 つを Secrets に、`QOBUZ_PLAYLIST_MAKER_` で始まるものを Variables に登録します。

| 名前 | 中身 | 必須 |
|---|---|---|
| `QOBUZ_USER_ID` | Qobuz のユーザー ID | 必須 |
| `QOBUZ_AUTH_TOKEN` | Qobuz の認証トークン | 必須 |
| `QOBUZ_APP_ID` | Qobuz の Web プレイヤーの app_id。普段は自動で取得するので不要。自動の取得が失敗するようになったときだけ設定する | 任意 |
| `QOBUZ_PLAYLIST_MAKER_PUBLIC` | `true` にすると、プレイリストを公開で作る（既定は非公開）。作るときだけ効く。作った後の公開・非公開は Qobuz のアプリで変える | 任意 |
| `QOBUZ_PLAYLIST_MAKER_NAME_JP` | JAPAN Hot 100 のプレイリスト名（既定：`Billboard JAPAN Hot 100`） | 任意 |
| `QOBUZ_PLAYLIST_MAKER_NAME_US` | US Hot 100 のプレイリスト名（既定：`Billboard US Hot 100`） | 任意 |

**プレイリスト名を変えたとき**：このツールは、名前が同じ自分のプレイリストを更新します。名前を変えると、次の実行で新しいプレイリストを作ります。

## 曲の選び方（詳しく）

- 「曲名＋アーティスト」「曲名だけ」「アーティスト名だけ」の順に Qobuz を検索し、アーティストが一致する曲のうち、いちばん近い 1 曲を選びます
- 日本の Qobuz では、洋楽のアーティスト名がカタカナになります。そのため、次の順でアーティストを確かめます
  1. 名前（カタカナ）と、Qobuz のアーティストの slug（`mariah-carey` のような英字の表記。語順が逆でもよい）
  2. 同じチャートやセトリで、そのアーティストの曲として先に見つかった曲のアーティストの ID
  3. Qobuz のアーティスト検索で見つけたアーティストの ID（「A & B」は 1 人ずつ検索）
- それでも見つからなければ、そのアーティストのアルバムを開いて探します。Qobuz の曲の検索には出てこない曲があるためです
  - 曲名と似た名前のアルバム（シングル）から先に開き、見つかった時点でやめます
  - 開く上限は、セトリでは 150 枚、チャートでは 1 アーティストあたり 40 枚です
  - この分だけ時間がかかります（Qobuz へのアクセスは 1 秒に 1 回まで）
  - 全角と半角、feat. の表記、括弧の中の副題などの表記ゆれは、整えてから比べます
  - カラオケやインストの版より、原曲の版を選びます。聴けない曲（配信前の新曲など）は選びません。配信が始まれば、次の更新で入ります
