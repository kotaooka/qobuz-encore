import pytest

from qobuz_playlist_maker.errors import AppError, UsageError
from qobuz_playlist_maker.sources.livefans import normalize_event_url, parse_event

URL = "https://www.livefans.jp/events/1000001"


def test_songs_in_order_without_mc_and_se(fixture_text):
    setlist = parse_event(fixture_text("livefans_event.html"), URL)
    titles = [e.title for e in setlist.entries]
    assert titles == [
        "はじまりの歌",
        "Higher's Sky",
        "メドレーの一曲目",
        "メドレーの二曲目",
        "夜明けのテスト",
        "また会う日まで",
        "最後の一曲",
    ]
    assert [e.position for e in setlist.entries] == list(range(1, 8))


def test_songs_outside_setlist_block_are_ignored(fixture_text):
    setlist = parse_event(fixture_text("livefans_event.html"), URL)
    titles = {e.title for e in setlist.entries}
    assert "セトリの外の曲" not in titles
    assert "おすすめの曲" not in titles


def test_encore_and_medley_are_labelled(fixture_text):
    entries = parse_event(fixture_text("livefans_event.html"), URL).entries
    labels = {e.title: e.label for e in entries}
    assert labels["はじまりの歌"] == ""
    assert labels["メドレーの一曲目"] == "メドレー"
    assert labels["メドレーの二曲目"] == "メドレー"
    assert labels["夜明けのテスト"] == ""
    assert labels["また会う日まで"] == "アンコール"
    assert labels["最後の一曲"] == "アンコール"


def test_artist_is_performer(fixture_text):
    entries = parse_event(fixture_text("livefans_event.html"), URL).entries
    assert {e.artist for e in entries} == {"架空バンド"}


def test_event_info(fixture_text):
    setlist = parse_event(fixture_text("livefans_event.html"), URL)
    assert setlist.artist == "架空バンド"
    assert setlist.title == '架空バンド TOUR 2026 "テスト"'
    assert setlist.venue == "架空ホール (東京都)"
    assert setlist.date == "2026-12-04"
    assert setlist.url == URL


def test_hidden_setlist_during_tour_is_read(fixture_text):
    setlist = parse_event(fixture_text("livefans_event_notyet.html"), URL)
    assert [e.title for e in setlist.entries] == ["はじまりの歌", "Higher's Sky"]
    assert setlist.hidden is True


def test_visible_setlist_is_not_hidden(fixture_text):
    assert parse_event(fixture_text("livefans_event.html"), URL).hidden is False


def test_alternative_layout(fixture_text):
    setlist = parse_event(fixture_text("livefans_event_alt.html"), URL)
    assert [(e.title, e.label) for e in setlist.entries] == [
        ("PHANTOM TEST", ""),
        ("Encore Test", "アンコール"),
    ]
    assert setlist.title == "Fictional Unit TOUR 2026"
    assert setlist.date == "2026-11-30"


def test_empty_setlist_is_an_error(fixture_text):
    with pytest.raises(AppError, match="セットリスト"):
        parse_event(fixture_text("livefans_event_empty.html"), URL)


@pytest.mark.parametrize(
    "given, expected",
    [
        ("https://www.livefans.jp/events/1973415", "https://www.livefans.jp/events/1973415"),
        ("http://livefans.jp/events/1973415/", "https://www.livefans.jp/events/1973415"),
        ("https://www.livefans.jp/events/1973415?x=1#setlist", "https://www.livefans.jp/events/1973415"),
        ("  https://www.livefans.jp/events/42  ", "https://www.livefans.jp/events/42"),
    ],
)
def test_url_is_normalized(given, expected):
    assert normalize_event_url(given) == expected


@pytest.mark.parametrize(
    "bad",
    [
        "",
        "https://www.livefans.jp/events/abc",
        "https://www.livefans.jp/artists/123",
        "https://example.com/events/123",
        "https://www.livefans.jp.example.com/events/123",
        "ftp://www.livefans.jp/events/123",
    ],
)
def test_bad_url_is_usage_error(bad):
    with pytest.raises(UsageError, match="LiveFans"):
        normalize_event_url(bad)


def test_memo_under_title_is_not_part_of_title(fixture_text):
    titles = [e.title for e in parse_event(fixture_text("livefans_event.html"), URL).entries]
    assert "はじまりの歌" in titles
    assert not [t for t in titles if "架空ソロ" in t]
