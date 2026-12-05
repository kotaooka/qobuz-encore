# 開発者向け

## 構成

| ファイル | 役割 |
|---|---|
| `src/qobuz_playlist_maker/cli.py` | 引数、設定（環境変数）、エラーの表示、Job Summary |
| `src/qobuz_playlist_maker/http.py` | User-Agent と、取得先ごとのアクセスの間隔（`MIN_INTERVAL`） |
| `src/qobuz_playlist_maker/sources/billboard_japan.py` | Billboard JAPAN のチャートの読み取り。チャートを足すときは `CHARTS` に 1 行足す |
| `src/qobuz_playlist_maker/sources/livefans.py` | LiveFans の URL の検証とセトリの読み取り |
| `src/qobuz_playlist_maker/matching.py` | 表記ゆれの整えと、候補から 1 曲を選ぶ基準 |
| `src/qobuz_playlist_maker/qobuz.py` | Qobuz の API（非公式な使い方） |
| `src/qobuz_playlist_maker/sync.py` | チャートとセトリの同期の流れ |
| `src/qobuz_playlist_maker/report.py` | 文字・JSON・Markdown の出力 |

前回のチャートの公開日と、セトリの URL との対応は、Qobuz のプレイリストの名前と説明欄から読み取ります。ツール自身は何も保存しません。

## テスト

```powershell
uv sync
```

```powershell
uv run pytest
```

- 外部への通信は、すべて respx か `tests/fakes.py` で差し替えています
- fixture（`tests/fixtures/`）は、実際のページの構造だけを写して、曲名などを架空にしたものです。実際のページの HTML はリポジトリに入れないでください
- 実際のページで読み取りを確かめるときは、`uv run qobuz-playlist-maker chart jp --fetch-only` を使います（Qobuz には接続しません）

## CI とリリース

| workflow | いつ | 何を |
|---|---|---|
| `ci.yml` | PR | テスト（Ubuntu の Python 3.12・3.13、Windows の 3.13） |
| `security.yml` | PR・main・毎週 | 秘密情報の漏れ（check-leaks・gitleaks）と依存の脆弱性（OSV-Scanner） |
| `release.yml` | main への push | `pyproject.toml` の `version` の Release が無ければ、テストしてタグと Release を作る |
| `chart.yml` | 毎日 0:07 UTC・手動 | JP と US のチャートの同期。Secrets が無ければ何もしない |
| `livefans.yml` | 手動 | 入力された URL のセトリからプレイリストを作る |

- リリースするには、`pyproject.toml` の `version` を上げた PR を main にマージします。タグは手で作りません
- アクションの版はコミットの SHA で固定しています。Dependabot が更新の PR を作ります
