import json
from datetime import datetime, timezone

from fakes import FakeQobuz, c

from qobuz_playlist_maker.models import Chart, Entry
from qobuz_playlist_maker.report import markdown_summary, text_summary, to_json
from qobuz_playlist_maker.sync import sync_chart

NOW = datetime(2026, 12, 5, tzinfo=timezone.utc)


def result():
    chart = Chart("jp", "Billboard JAPAN Hot 100", "2026-12-02", "https://example.invalid/c", [
        Entry(1, "見つかる曲", "A"),
        Entry(2, "見つからない|曲", "B"),
        Entry(3, "Hello World", "Sample"),
    ])
    q = FakeQobuz({"見つかる": [c(1, "見つかる曲", "A")], "Hello World": [c(3, "Hello Worldxyz", "Sample")]})
    return sync_chart(q, chart, name="Billboard JAPAN Hot 100", public=False, force=False, dry_run=True, now=NOW)


def test_text_lists_missing_and_low_confidence():
    text = text_summary(result())
    assert "3 曲中 2 曲" in text
    assert "見つからなかった曲（1）" in text
    assert "2. 見つからない|曲 / B" in text
    assert "近さが低めの曲（1）" in text
    assert "3. Hello World / Sample → Hello Worldxyz / Sample" in text


def test_verbose_lists_candidates_for_missing():
    text = text_summary(result(), verbose=True)
    assert "候補：検索結果なし" in text


def test_json_shape():
    data = json.loads(json.dumps(to_json(result()), ensure_ascii=False))
    assert data["kind"] == "chart"
    assert data["playlist"]["action"] == "dry-run"
    assert data["counts"] == {"total": 3, "added": 2, "missing": 1, "low_confidence": 1}
    statuses = [t["status"] for t in data["tracks"]]
    assert statuses == ["matched", "missing", "low_confidence"]
    assert data["tracks"][0]["qobuz"]["id"] == 1
    assert data["tracks"][1]["qobuz"] is None


def test_markdown_escapes_pipes():
    md = markdown_summary(result())
    assert md.startswith("## ")
    assert r"| 2 | 見つからない\|曲 | B |" in md


def test_verbose_marks_unstreamable_candidates():
    chart = Chart("jp", "Billboard JAPAN Hot 100", "2026-12-02", "https://example.invalid/c", [Entry(1, "配信前の曲", "A")])
    q = FakeQobuz({"配信前": [c(1, "配信前の曲", "A", streamable=False)]})
    r = sync_chart(q, chart, name="x", public=False, force=False, dry_run=True, now=NOW)
    assert "候補：配信前の曲 / A（Qobuz で再生できない曲）" in text_summary(r, verbose=True)


def test_verbose_shows_artist_ids():
    chart = Chart("us", "Billboard US Hot 100", "2026-12-02", "https://example.invalid/c", [Entry(1, "Snow Song", "Fictional Singer")])
    q = FakeQobuz({"Snow Song": [c(2, "Snow Song", "ベツノ・ヒト", artist_ids=(501,))]})
    q.artists = {"Fictional Singer": [(500, "Fictional Singer")]}
    text = text_summary(sync_chart(q, chart, name="x", public=False, force=False, dry_run=True, now=NOW), verbose=True)
    assert "アーティスト検索：ID 500" in text
    assert "候補：Snow Song / ベツノ・ヒト［ID 501］" in text


def test_verbose_shows_artist_not_found():
    chart = Chart("us", "Billboard US Hot 100", "2026-12-02", "https://example.invalid/c", [Entry(1, "Snow Song", "Nobody Known")])
    q = FakeQobuz()
    text = text_summary(sync_chart(q, chart, name="x", public=False, force=False, dry_run=True, now=NOW), verbose=True)
    assert "アーティスト検索：同じ人が見つからない" in text
