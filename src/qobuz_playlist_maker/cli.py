import argparse
import json
import sys
from dataclasses import dataclass
from typing import Callable, Mapping, TextIO

import httpx

from qobuz_playlist_maker import REPO_URL, __version__
from qobuz_playlist_maker.errors import AppError, UsageError
from qobuz_playlist_maker.http import Throttle, fetch_text, new_client
from qobuz_playlist_maker.models import Entry
from qobuz_playlist_maker.qobuz import QobuzClient
from qobuz_playlist_maker.report import markdown_summary, text_summary, to_json
from qobuz_playlist_maker.sources.billboard_japan import CHARTS, parse_chart
from qobuz_playlist_maker.sources.livefans import normalize_event_url, parse_event
from qobuz_playlist_maker.sources.order import apply_order
from qobuz_playlist_maker.sync import TrackResult, sync_chart, sync_setlist


@dataclass(frozen=True)
class Settings:
    user_id: str
    auth_token: str
    app_id: str | None
    public: bool
    names: dict[str, str]


def _truthy(value: str | None) -> bool:
    return (value or "").strip().lower() in ("1", "true", "yes", "on")


def load_settings(env: Mapping[str, str]) -> Settings:
    return Settings(
        user_id=(env.get("QOBUZ_USER_ID") or "").strip(),
        auth_token=(env.get("QOBUZ_AUTH_TOKEN") or "").strip(),
        app_id=(env.get("QOBUZ_APP_ID") or "").strip() or None,
        public=_truthy(env.get("QOBUZ_PLAYLIST_MAKER_PUBLIC")),
        names={key: (env.get(f"QOBUZ_PLAYLIST_MAKER_NAME_{key.upper()}") or "").strip() or chart.name for key, chart in CHARTS.items()},
    )


def default_qobuz(http: httpx.Client, throttle: Throttle, settings: Settings) -> QobuzClient:
    client = QobuzClient(http, throttle, settings.user_id, settings.auth_token, settings.app_id)
    client.login()
    return client


QobuzFactory = Callable[[httpx.Client, Throttle, Settings], object]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="qobuz-playlist-maker",
        description="Billboard のチャートと LiveFans のセトリから Qobuz のプレイリストを作る",
        epilog=f"環境変数 QOBUZ_USER_ID と QOBUZ_AUTH_TOKEN が必要です（--fetch-only を除く）。詳しくは {REPO_URL}",
    )
    parser.add_argument("--version", action="version", version=f"qobuz-playlist-maker {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="<command>")

    def common(p: argparse.ArgumentParser) -> None:
        mode = p.add_mutually_exclusive_group()
        mode.add_argument("--dry-run", action="store_true", help="プレイリストを変えずに、照合の結果だけを表示する")
        mode.add_argument("--fetch-only", action="store_true", help="Qobuz に接続せず、読み取った曲の一覧だけを表示する")
        p.add_argument("--json", action="store_true", help="結果を JSON で標準出力に出す")
        p.add_argument("--verbose", action="store_true", help="見つからなかった曲ごとに、Qobuz の検索で近かった候補を表示する")

    chart = sub.add_parser("chart", help="Billboard のチャートをプレイリストに同期する", epilog=REPO_URL)
    chart.add_argument("which", choices=sorted(CHARTS), help="jp：Billboard JAPAN Hot 100、us：Billboard US Hot 100")
    chart.add_argument("--force", action="store_true", help="チャートが前回と同じでも入れ替える")
    common(chart)

    livefans = sub.add_parser("livefans", help="LiveFans のセトリからプレイリストを作る", epilog=REPO_URL)
    livefans.add_argument("url", help="ライブのページの URL（例：https://www.livefans.jp/events/1973415）")
    livefans.add_argument("--order", metavar="FILE", help="ブラウザからコピーしたセトリを保存したファイル（- なら標準入力）。曲をこの順に並べる")
    common(livefans)
    return parser


def _entries_json(kind: str, url: str, date: str, entries: list[Entry]) -> dict:
    return {
        "kind": kind,
        "source": {"url": url, "date": date},
        "entries": [{"position": e.position, "title": e.title, "artist": e.artist, "label": e.label} for e in entries],
    }


def _read_order(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    try:
        data = open(path, "rb").read()
    except OSError as exc:
        raise UsageError(f"--order のファイルを開けません：{path}（{type(exc).__name__}）") from exc
    for encoding in ("utf-8-sig", "utf-16", "cp932"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise UsageError(f"--order のファイルの文字コードを読めません：{path}。UTF-8 で保存してください")


def _print_entries(entries: list[Entry], out: TextIO) -> None:
    for e in entries:
        label = f"［{e.label}］" if e.label else ""
        print(f"{e.position}. {e.title} / {e.artist}{label}", file=out)


def _progress(err: TextIO):
    def report(i: int, total: int, t: TrackResult) -> None:
        mark = "見つからない" if t.match is None else ("近さ低め" if t.match.low_confidence else "OK")
        print(f"[{i}/{total}] {t.entry.title} / {t.entry.artist} … {mark}", file=err, flush=True)

    return report


def _utf8(stream: TextIO) -> None:
    if hasattr(stream, "reconfigure"):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError):
            pass


def _run(args: argparse.Namespace, env: Mapping[str, str], out: TextIO, err: TextIO, throttle: Throttle, qobuz_factory: QobuzFactory) -> int:
    settings = load_settings(env)
    if args.command == "livefans":
        url = normalize_event_url(args.url)
    with new_client() as http:
        if args.command == "chart":
            definition = CHARTS[args.which]
            source = parse_chart(fetch_text(http, throttle, definition.url, definition.name), definition)
            print(f"{source.name}（{source.chart_date} 公開）：{len(source.entries)} 曲", file=err)
            kind, date = "chart", source.chart_date
        else:
            source = parse_event(fetch_text(http, throttle, url, "LiveFans のページ"), url)
            print(f"{source.artist} {source.date} {source.venue}：{len(source.entries)} 曲", file=err)
            if source.hidden:
                print("注意：このライブはツアーの開催期間中で、LiveFans ではセトリが非表示になっています。曲が後で変わることがあります。ツアーが終わってから同じ URL で実行し直すと、プレイリストを最新の内容に入れ替えます", file=err)
            if args.order:
                source, unplaced = apply_order(source, _read_order(args.order))
                if not source.ordered:
                    print("注意：--order の内容が空でした。曲順はライブの順ではありません", file=err)
                elif unplaced:
                    print(f"注意：コピーしたセトリの中に見つからなかった曲を、最後に並べました：{'、'.join(unplaced)}", file=err)
            else:
                print("注意：LiveFans のページから読める曲順は、ライブの順ではありません。ライブの順にするには、ブラウザでセトリをコピーして --order で渡してください（README の「ライブのセトリのプレイリスト」）", file=err)
            kind, date = "livefans", source.date

        if args.fetch_only:
            if args.json:
                print(json.dumps(_entries_json(kind, source.url, date, source.entries), ensure_ascii=False, indent=2), file=out)
            else:
                _print_entries(source.entries, out)
            return 0

        if not settings.user_id or not settings.auth_token:
            raise AppError(
                "Qobuz の認証情報がありません。環境変数 QOBUZ_USER_ID と QOBUZ_AUTH_TOKEN を設定してください"
                f"（取り出し方は README の「Qobuz のユーザー ID とトークンを控える」：{REPO_URL}）"
            )
        qobuz = qobuz_factory(http, throttle, settings)
        progress = _progress(err)
        if kind == "chart":
            result = sync_chart(qobuz, source, name=settings.names[args.which], public=settings.public, force=args.force, dry_run=args.dry_run, progress=progress)
        else:
            result = sync_setlist(qobuz, source, public=settings.public, dry_run=args.dry_run, progress=progress)

    print(text_summary(result, verbose=args.verbose), file=err)
    if args.json:
        print(json.dumps(to_json(result), ensure_ascii=False, indent=2), file=out)
    summary_path = env.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as fh:
            fh.write(markdown_summary(result))
    return 0


def main(
    argv: list[str] | None = None,
    *,
    env: Mapping[str, str] | None = None,
    throttle: Throttle | None = None,
    qobuz_factory: QobuzFactory = default_qobuz,
) -> int:
    import os

    out, err = sys.stdout, sys.stderr
    _utf8(out)
    _utf8(err)
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        if exc.code in (0, None):
            raise
        return int(exc.code) if isinstance(exc.code, int) else 2
    if args.command is None:
        parser.print_usage(err)
        print("qobuz-playlist-maker: エラー：コマンド（chart か livefans）を指定してください。使い方は qobuz-playlist-maker --help", file=err)
        return 2
    try:
        return _run(args, os.environ if env is None else env, out, err, throttle or Throttle(), qobuz_factory)
    except AppError as exc:
        print(f"エラー：{exc}", file=err)
        return exc.exit_code
    except KeyboardInterrupt:
        print("中断しました", file=err)
        return 130
