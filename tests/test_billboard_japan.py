import pytest

from qobuz_playlist_maker.errors import AppError
from qobuz_playlist_maker.sources.billboard_japan import CHARTS, parse_chart


def test_reads_100_entries_in_rank_order(fixture_text):
    chart = parse_chart(fixture_text("billboard_japan_hot100.html"), CHARTS["jp"])
    assert len(chart.entries) == 100
    assert [e.position for e in chart.entries] == list(range(1, 101))


def test_title_and_artist_are_trimmed_and_unescaped(fixture_text):
    chart = parse_chart(fixture_text("billboard_japan_hot100.html"), CHARTS["jp"])
    first, _, third = chart.entries[:3]
    assert first.title == "ひかりの粒 (feat. 架空シンガー)"
    assert first.artist == "テスト楽団"
    assert third.title == "Rock & Roll Night"
    assert third.artist == "架空 & 楽団"


def test_artist_without_link_is_read(fixture_text):
    chart = parse_chart(fixture_text("billboard_japan_uhot100.html"), CHARTS["us"])
    assert chart.entries[0].title == "Choosin' Lights"
    assert chart.entries[0].artist == "Example Band"
    assert len(chart.entries) == 100


def test_chart_date_is_iso(fixture_text):
    jp = parse_chart(fixture_text("billboard_japan_hot100.html"), CHARTS["jp"])
    us = parse_chart(fixture_text("billboard_japan_uhot100.html"), CHARTS["us"])
    assert jp.chart_date == "2026-12-02"
    assert us.chart_date == "2026-11-23"
    assert jp.key == "jp" and us.key == "us"


def test_empty_chart_is_an_error(fixture_text):
    with pytest.raises(AppError, match="曲を読み取れません"):
        parse_chart(fixture_text("billboard_japan_empty.html"), CHARTS["jp"])


def test_chart_definitions_point_to_billboard_japan():
    assert CHARTS["jp"].url == "https://www.billboard-japan.com/charts/detail?a=hot100"
    assert CHARTS["us"].url == "https://www.billboard-japan.com/charts/detail?a=uhot100"
