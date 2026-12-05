# CLAUDE.md

Billboard のチャート（JAPAN Hot 100・US Hot 100）と LiveFans のセトリから、Qobuz のプレイリストを作る Python の CLI と GitHub Actions。仕様は SPEC.md、使い方は README.md、開発の手順は `docs/development.md`。

## 作業ルール
- 返答は日本語。コード内コメントは書かない。
- 「できた」と言う前に実際に動かして確かめる（`uv run pytest`、実際のページでの `--fetch-only`）。確かめていないものは未確認と書く。
- 頼まれていない変更はしない。範囲外の問題は Issue に起票する（ラベル：不具合／改善）。
- 挙動を変えたら README も同じコミットで直す。README は日本語（README.md）と英語（README.en.md）の 2 つがあり、両方を同じ内容にそろえる。
- 未確認のままマージした項目は Issue（ラベル：要確認）にある。作業を始めるときに見て、確かめられるものは確かめて閉じる。
- 実際のページの HTML はリポジトリに入れない。fixture は構造だけを写し、曲名などは架空にする。
- 外部サイトへのアクセスの間隔は `src/qobuz_playlist_maker/http.py` の `MIN_INTERVAL` だけで決める。README の「送る情報とアクセスの間隔」と docs/reference.md と合わせる。
- Qobuz の app_id・利用者のトークンをリポジトリ・ログ・エラーの文言に出さない。

## コミット
- 作者・コミッタは `kotaooka <115392256+kotaooka@users.noreply.github.com>`。コミット前に次を実行する。
  ```
  git config user.name "kotaooka"
  git config user.email "115392256+kotaooka@users.noreply.github.com"
  ```
- Issue を直すコミットには `Fixes #番号` を付ける。1 つのコミットに複数の Issue の修正を混ぜない。

## この PC（Windows 11）の環境
- 作業フォルダのパスが長いと git clone が「Filename too long」で失敗する。`git -c core.longpaths=true clone` で取得し、`git config core.longpaths true` を設定する。
- selectolax 1.0 から `selectolax.parser`（Modest）は読み込むとエラーになる。`selectolax.lexbor` の `LexborHTMLParser` を使う。
- uv はこのフォルダの `.venv` だとパスが長すぎて lexbor の DLL を読み込めない。`UV_PROJECT_ENVIRONMENT` で短いパスに仮想環境を置いて `uv run pytest` する。
- Git Bash で Python の出力に日本語を含むときは `PYTHONIOENCODING=utf-8` を付ける（既定の cp932 で書けない文字がある）。

## 調べて分かったこと
- Billboard JAPAN のチャートのページは UTF-8。曲名は `p.musuc_title`（綴りは musuc）、アーティストは `p.artist_name`、公開日は `p.date` の「[ YYYY/MM/DD 公開]」。
- Billboard JAPAN の US 転載ページ（`a=uhot100`）は、本家より 1〜2 週遅れることがある（2026-12-05 時点で本家は 12/5 付、転載は 11/23 公開）。
- billboard.com は利用規約（pmc.com/terms-of-use）で自動取得を禁じている。使わない。
- LiveFans の robots.txt は `python-requests` の User-Agent を拒否している。独自の User-Agent を使う。セトリは `div.setBlock` の中の `table td` にあり、アンコールは `<strong>アンコール：</strong>`、メドレーは `p.medley` と `td.pcslmedley`。公演名は `h4.liveName2`。開催期間中は `div.notyet` の中に曲がある。2026-12 に見た 6 公演では、カバー曲の原曲のアーティストは表示されていなかった。
- LiveFans のページの `table td`（class に `rnd`）は、曲順をわざと混ぜた一覧で、ブラウザでは非表示。正しい順は `jquery.setlist3.js` が別に取ってきて表示する。自動取得を防ぐ仕組みなので回り込まない。曲順は利用者がコピーしたセトリ（`--order`）から取る。曲名の下の `p.memo`（「〇〇 ソロ」「JP ver.」）は曲名に含めない。
- Qobuz の API は `https://www.qobuz.com/api.json/0.2`。ヘッダー `X-App-Id` と `X-User-Auth-Token`。プレイリストの曲の削除には、曲の ID ではなく `playlist_track_id` を使う。

## リリース
- 公開リポジトリ。`pyproject.toml` の `version` を上げた PR を main にマージすると自動リリース（`.github/workflows/release.yml`）。Claude はタグを作らない。
- Secrets：`QOBUZ_USER_ID`・`QOBUZ_AUTH_TOKEN`（任意で `QOBUZ_APP_ID`）。Variables：`QOBUZ_PLAYLIST_MAKER_PUBLIC`・`QOBUZ_PLAYLIST_MAKER_NAME_JP`・`QOBUZ_PLAYLIST_MAKER_NAME_US`。
