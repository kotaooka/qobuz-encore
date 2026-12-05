import json

import httpx
import pytest
import respx
from fakes import FakeQobuz, c

from qobuz_playlist_maker import __version__
from qobuz_playlist_maker.cli import main
from qobuz_playlist_maker.http import Throttle

JP_URL = "https://www.billboard-japan.com/charts/detail?a=hot100"
LF_URL = "https://www.livefans.jp/events/1000001"
ENV = {"QOBUZ_USER_ID": "42", "QOBUZ_AUTH_TOKEN": "tok"}


def run(argv, capsys, env=None, qobuz=None):
    made = []

    def factory(http, throttle, settings):
        made.append(settings)
        return qobuz

    code = main(argv, env=dict(env or {}), throttle=Throttle(sleep=lambda s: None), qobuz_factory=factory)
    out, err = capsys.readouterr()
    return code, out, err, made


def test_version(capsys):
    with pytest.raises(SystemExit) as info:
        main(["--version"], env={})
    assert info.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_no_command_is_usage_error(capsys):
    code, out, err, _ = run([], capsys)
    assert code == 2
    assert "usage" in err.lower() or "使い方" in err


def test_help_ends_with_repo_url(capsys):
    with pytest.raises(SystemExit):
        main(["--help"], env={})
    assert "https://github.com/kotaooka/qobuz-playlist-maker" in capsys.readouterr().out.strip().splitlines()[-1]


@respx.mock
def test_fetch_only_needs_no_credentials(capsys, fixture_text):
    respx.get(JP_URL).mock(return_value=httpx.Response(200, text=fixture_text("billboard_japan_hot100.html")))
    code, out, err, made = run(["chart", "jp", "--fetch-only"], capsys)
    assert code == 0
    lines = out.strip().splitlines()
    assert len(lines) == 100
    assert lines[0] == "1. ひかりの粒 (feat. 架空シンガー) / テスト楽団"
    assert made == []
    assert "2026-12-02" in err


@respx.mock
def test_fetch_only_json(capsys, fixture_text):
    respx.get(LF_URL).mock(return_value=httpx.Response(200, text=fixture_text("livefans_event.html")))
    code, out, err, _ = run(["livefans", LF_URL, "--fetch-only", "--json"], capsys)
    assert code == 0
    data = json.loads(out)
    assert data["kind"] == "livefans"
    assert data["entries"][5] == {"position": 6, "title": "また会う日まで", "artist": "架空バンド", "label": "アンコール"}


@respx.mock
def test_missing_credentials(capsys, fixture_text):
    respx.get(JP_URL).mock(return_value=httpx.Response(200, text=fixture_text("billboard_japan_hot100.html")))
    code, out, err, _ = run(["chart", "jp"], capsys)
    assert code == 1
    assert "QOBUZ_USER_ID" in err and "QOBUZ_AUTH_TOKEN" in err


def test_bad_livefans_url(capsys):
    code, out, err, _ = run(["livefans", "https://example.com/events/1"], capsys, env=ENV)
    assert code == 2
    assert "LiveFans" in err


def test_dry_run_and_fetch_only_together(capsys):
    code, *_ = run(["chart", "jp", "--dry-run", "--fetch-only"], capsys)
    assert code == 2


@respx.mock
def test_fetch_failure_exit_1(capsys):
    respx.get(JP_URL).mock(return_value=httpx.Response(503))
    code, out, err, _ = run(["chart", "jp", "--fetch-only"], capsys)
    assert code == 1
    assert "HTTP 503" in err


@respx.mock
def test_livefans_dry_run_json_and_summary(capsys, fixture_text, tmp_path):
    respx.get(LF_URL).mock(return_value=httpx.Response(200, text=fixture_text("livefans_event.html")))
    summary = tmp_path / "summary.md"
    q = FakeQobuz({"はじまりの歌": [c(1, "はじまりの歌", "架空バンド")]})
    env = dict(ENV, GITHUB_STEP_SUMMARY=str(summary))
    code, out, err, made = run(["livefans", LF_URL, "--dry-run", "--json"], capsys, env=env, qobuz=q)
    assert code == 0
    data = json.loads(out)
    assert data["playlist"]["action"] == "dry-run"
    assert data["counts"]["added"] == 1
    assert "見つからなかった曲（6）" in err
    assert summary.read_text(encoding="utf-8").startswith("## ")
    assert q.calls == []
    assert made[0].user_id == "42"


@respx.mock
def test_chart_settings_from_env(capsys, fixture_text):
    respx.get(JP_URL).mock(return_value=httpx.Response(200, text=fixture_text("billboard_japan_hot100.html")))
    q = FakeQobuz({})
    env = dict(ENV, QOBUZ_PLAYLIST_MAKER_PUBLIC="true", QOBUZ_PLAYLIST_MAKER_NAME_JP="私のチャート")
    code, out, err, _ = run(["chart", "jp"], capsys, env=env, qobuz=q)
    assert code == 0
    assert q.calls[0][0] == "create"
    assert q.calls[0][1] == "私のチャート"
    assert q.calls[0][3] is True
    assert "見つからなかった曲（100）" in err


@respx.mock
def test_qobuz_error_exit_1(capsys, fixture_text):
    from qobuz_playlist_maker.errors import AppError

    respx.get(JP_URL).mock(return_value=httpx.Response(200, text=fixture_text("billboard_japan_hot100.html")))

    class Broken(FakeQobuz):
        def own_playlists(self):
            raise AppError("Qobuz の認証に失敗しました。QOBUZ_AUTH_TOKEN を更新してください")

    code, out, err, _ = run(["chart", "jp"], capsys, env=ENV, qobuz=Broken())
    assert code == 1
    assert "認証に失敗" in err
    assert "tok" not in err.replace("QOBUZ_AUTH_TOKEN", "")


@respx.mock
def test_hidden_setlist_warns(capsys, fixture_text):
    respx.get(LF_URL).mock(return_value=httpx.Response(200, text=fixture_text("livefans_event_notyet.html")))
    code, out, err, _ = run(["livefans", LF_URL, "--fetch-only"], capsys)
    assert code == 0
    assert "開催期間中" in err


@respx.mock
def test_without_order_warns_about_order(capsys, fixture_text):
    respx.get(LF_URL).mock(return_value=httpx.Response(200, text=fixture_text("livefans_event.html")))
    code, out, err, _ = run(["livefans", LF_URL, "--fetch-only"], capsys)
    assert code == 0
    assert "--order" in err


@respx.mock
def test_order_file_sets_live_order(capsys, fixture_text, tmp_path):
    respx.get(LF_URL).mock(return_value=httpx.Response(200, text=fixture_text("livefans_event.html")))
    code, out, err, _ = run(["livefans", LF_URL, "--fetch-only"], capsys)
    first = [line.split(". ", 1)[1].rsplit(" / ", 1)[0] for line in out.splitlines() if ". " in line]
    order = tmp_path / "order.txt"
    order.write_text(chr(10).join(reversed(first)) + chr(10), encoding="utf-8")
    code, out, err, _ = run(["livefans", LF_URL, "--fetch-only", "--order", str(order)], capsys)
    assert code == 0
    again = [line.split(". ", 1)[1].rsplit(" / ", 1)[0] for line in out.splitlines() if ". " in line]
    assert again == list(reversed(first))
    assert "--order" not in err


@respx.mock
def test_order_file_missing_is_usage_error(capsys, fixture_text, tmp_path):
    respx.get(LF_URL).mock(return_value=httpx.Response(200, text=fixture_text("livefans_event.html")))
    code, out, err, _ = run(["livefans", LF_URL, "--fetch-only", "--order", str(tmp_path / "none.txt")], capsys)
    assert code == 2
