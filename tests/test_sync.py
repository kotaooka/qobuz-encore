from datetime import datetime, timezone

from fakes import FakeQobuz, c

from qobuz_playlist_maker.models import Chart, Entry, Setlist
from qobuz_playlist_maker.sync import chart_description, setlist_playlist_name, sync_chart, sync_setlist

NOW = datetime(2026, 12, 5, 0, 0, tzinfo=timezone.utc)


def chart(date="2026-12-02"):
    return Chart(
        key="jp",
        name="Billboard JAPAN Hot 100",
        chart_date=date,
        url="https://www.billboard-japan.com/charts/detail?a=hot100",
        entries=[
            Entry(1, "ひかりの粒 (feat. 架空シンガー)", "テスト楽団"),
            Entry(2, "誰も知らない曲", "無名の人"),
            Entry(3, "Lemon", "米津玄師"),
        ],
    )


CATALOG = {
    "ひかりの粒": [c(11, "ひかりの粒", "テスト楽団 feat. 架空シンガー")],
    "Lemon": [c(13, "Lemon", "Kenshi Yonezu")],
}


def test_creates_playlist_when_missing():
    q = FakeQobuz(CATALOG)
    result = sync_chart(q, chart(), name="Billboard JAPAN Hot 100", public=False, force=False, dry_run=False, now=NOW)
    assert result.action == "created"
    kinds = [call[0] for call in q.calls]
    assert kinds == ["create", "replace", "update"]
    assert q.calls[0][3] is False
    assert q.calls[1][2] == [11]
    assert "2026-12-02" in q.calls[2][2]
    assert [t.entry.title for t in result.missing] == ["誰も知らない曲", "Lemon"]
    assert result.missing[1].seen[0].id == 13


def test_search_query_drops_feat_list():
    q = FakeQobuz(CATALOG)
    sync_chart(q, chart(), name="x", public=False, force=False, dry_run=True, now=NOW)
    assert q.queries[0] == "ひかりの粒 テスト楽団"


def test_updates_existing_playlist_with_new_week():
    existing = {"id": 5, "name": "Billboard JAPAN Hot 100", "description": chart_description(chart("2026-11-25"), NOW, 0)}
    q = FakeQobuz(CATALOG, playlists=[existing])
    result = sync_chart(q, chart(), name="Billboard JAPAN Hot 100", public=False, force=False, dry_run=False, now=NOW)
    assert result.action == "updated"
    assert [call[0] for call in q.calls] == ["update", "replace", "update"]
    assert "更新中" in q.calls[0][2]
    assert q.calls[1][1] == 5


def test_same_week_does_nothing():
    existing = {"id": 5, "name": "Billboard JAPAN Hot 100", "description": chart_description(chart(), NOW, 1)}
    q = FakeQobuz(CATALOG, playlists=[existing])
    result = sync_chart(q, chart(), name="Billboard JAPAN Hot 100", public=False, force=False, dry_run=False, now=NOW)
    assert result.action == "unchanged"
    assert q.calls == [] and q.queries == []


def test_force_updates_same_week():
    existing = {"id": 5, "name": "Billboard JAPAN Hot 100", "description": chart_description(chart(), NOW, 1)}
    q = FakeQobuz(CATALOG, playlists=[existing])
    result = sync_chart(q, chart(), name="Billboard JAPAN Hot 100", public=False, force=True, dry_run=False, now=NOW)
    assert result.action == "updated"


def test_dry_run_changes_nothing():
    q = FakeQobuz(CATALOG)
    result = sync_chart(q, chart(), name="x", public=False, force=False, dry_run=True, now=NOW)
    assert result.action == "dry-run"
    assert q.calls == []
    assert len(result.matched) == 1


SETLIST_URL = "https://www.livefans.jp/events/1000001"


def setlist(url=SETLIST_URL):
    return Setlist(
        url=url,
        artist="架空バンド",
        title="架空バンド TOUR 2026",
        venue="架空ホール (東京都)",
        date="2026-12-04",
        entries=[
            Entry(1, "はじまりの歌", "架空バンド"),
            Entry(2, "他人の名曲", "架空バンド"),
            Entry(3, "はじまりの歌", "架空バンド", "アンコール"),
        ],
    )


SL_CATALOG = {
    "はじまりの歌": [c(21, "はじまりの歌", "架空バンド")],
    "他人の名曲": [c(22, "他人の名曲", "原曲の歌手")],
}


def test_setlist_creates_playlist_without_other_artists_and_repeats():
    q = FakeQobuz(SL_CATALOG)
    result = sync_setlist(q, setlist(), public=False, dry_run=False, now=NOW)
    assert result.action == "created"
    create = q.calls[0]
    assert create[1] == "架空バンド - 架空バンド TOUR 2026 - 架空ホール"
    replace = [call for call in q.calls if call[0] == "replace"][0]
    assert replace[2] == [21, 21]
    assert [t.entry.title for t in result.missing] == ["他人の名曲"]
    assert SETLIST_URL in q.playlists[0]["description"]


def test_setlist_second_run_reuses_playlist():
    q = FakeQobuz(SL_CATALOG)
    sync_setlist(q, setlist(), public=False, dry_run=False, now=NOW)
    q.calls.clear()
    result = sync_setlist(q, setlist(), public=False, dry_run=False, now=NOW)
    assert result.action == "updated"
    assert [call[0] for call in q.calls] == ["replace", "update"]
    assert len(q.playlists) == 1


def test_setlist_url_prefix_is_not_confused():
    q = FakeQobuz(SL_CATALOG)
    sync_setlist(q, setlist(SETLIST_URL + "0"), public=False, dry_run=False, now=NOW)
    result = sync_setlist(q, setlist(), public=False, dry_run=False, now=NOW)
    assert result.action == "created"
    assert len(q.playlists) == 2


def test_setlist_name_is_artist_live_venue():
    s = setlist()
    s.title = "TOUR 2026"
    assert setlist_playlist_name(s) == "架空バンド - TOUR 2026 - 架空ホール"
    s.title = "架空バンド"
    assert setlist_playlist_name(s) == "架空バンド - 架空ホール"
    s.title = "TOUR 2026"
    s.venue = ""
    assert setlist_playlist_name(s) == "架空バンド - TOUR 2026"
    s.venue = "Zepp Example (TOKYO)"
    assert setlist_playlist_name(s) == "架空バンド - TOUR 2026 - Zepp Example (TOKYO)"
    s.venue = "架空アリーナ (北海道)"
    assert setlist_playlist_name(s) == "架空バンド - TOUR 2026 - 架空アリーナ"


def test_setlist_rerun_renames_old_style_playlist():
    q = FakeQobuz(SL_CATALOG)
    sync_setlist(q, setlist(), public=False, dry_run=False, now=NOW)
    q.playlists[0]["name"] = "古い名前 2026-12-04"
    q.calls.clear()
    sync_setlist(q, setlist(), public=False, dry_run=False, now=NOW)
    assert q.playlists[0]["name"] == "架空バンド - 架空バンド TOUR 2026 - 架空ホール"
    assert len(q.playlists) == 1


class FailingReplace(FakeQobuz):
    def __init__(self, *a, fail_times=1, **kw):
        super().__init__(*a, **kw)
        self.fail_times = fail_times

    def replace_tracks(self, playlist_id, track_ids):
        if self.fail_times:
            self.fail_times -= 1
            raise RuntimeError("network")
        super().replace_tracks(playlist_id, track_ids)


def test_setlist_failed_first_run_does_not_duplicate():
    import pytest

    q = FailingReplace(SL_CATALOG)
    with pytest.raises(RuntimeError):
        sync_setlist(q, setlist(), public=False, dry_run=False, now=NOW)
    result = sync_setlist(q, setlist(), public=False, dry_run=False, now=NOW)
    assert result.action == "updated"
    assert len(q.playlists) == 1


def test_failed_forced_chart_update_is_retried_next_run():
    import pytest

    existing = {"id": 5, "name": "Billboard JAPAN Hot 100", "description": chart_description(chart(), NOW, 0)}
    q = FailingReplace(CATALOG, playlists=[existing])
    with pytest.raises(RuntimeError):
        sync_chart(q, chart(), name="Billboard JAPAN Hot 100", public=False, force=True, dry_run=False, now=NOW)
    result = sync_chart(q, chart(), name="Billboard JAPAN Hot 100", public=False, force=False, dry_run=False, now=NOW)
    assert result.action == "updated"


def test_dry_run_shows_matching_even_when_unchanged():
    existing = {"id": 5, "name": "Billboard JAPAN Hot 100", "description": chart_description(chart(), NOW, 1)}
    q = FakeQobuz(CATALOG, playlists=[existing])
    result = sync_chart(q, chart(), name="Billboard JAPAN Hot 100", public=False, force=False, dry_run=True, now=NOW)
    assert result.action == "dry-run"
    assert len(result.matched) == 1
    assert q.calls == []


def test_chart_title_only_search_needs_artist():
    class TitleOnly(FakeQobuz):
        def search_tracks(self, query, limit=10):
            self.queries.append(query)
            return [] if "無名の人" in query else [c(99, "誰も知らない曲", "別人の楽団")]

    q = TitleOnly()
    ch = chart()
    ch.entries = [Entry(1, "誰も知らない曲", "無名の人")]
    result = sync_chart(q, ch, name="x", public=False, force=False, dry_run=True, now=NOW)
    assert result.missing and not result.matched


def test_found_through_artist_search():
    class ArtistOnly(FakeQobuz):
        def search_tracks(self, query, limit=10):
            self.queries.append((query, limit))
            if query == "架空バンド":
                return [c(31, "ハッピーになりたい (2018ver.)", "架空バンド"), c(32, "別の曲", "架空バンド")]
            return []

    s = setlist()
    s.entries = [Entry(1, "ハッピーになりたい", "架空バンド"), Entry(2, "別の曲", "架空バンド")]
    q = ArtistOnly()
    result = sync_setlist(q, s, public=False, dry_run=True, now=NOW)
    assert [t.match.candidate.id for t in result.tracks] == [31, 32]
    assert [qq for qq in q.queries if qq[0] == "架空バンド"] == [("架空バンド", 50)]


def test_found_by_walking_artist_albums():
    q = FakeQobuz()
    q.artists = {"架空バンド": [(9, "Other"), (7, "架空バンド")]}
    q.albums = {7: {"a1": ("だらだらり", [c(41, "だらだらり", "架空バンド")]), "a2": ("DOPING", [c(42, "FASHION", "架空バンド")])}}
    s = setlist()
    s.entries = [Entry(1, "だらだらり", "架空バンド"), Entry(2, "FASHION", "架空バンド"), Entry(3, "無い曲", "架空バンド")]
    result = sync_setlist(q, s, public=False, dry_run=True, now=NOW)
    assert [t.match.candidate.id if t.match else None for t in result.tracks] == [41, 42, None]
    assert q.queries.count(("albums", 7)) == 1
    assert ("albums", 9) not in q.queries


def test_album_walk_skipped_when_artist_not_found():
    q = FakeQobuz()
    q.artists = {"架空バンド": [(9, "全然違う人")]}
    s = setlist()
    s.entries = [Entry(1, "だらだらり", "架空バンド")]
    result = sync_setlist(q, s, public=False, dry_run=True, now=NOW)
    assert result.missing
    assert not [x for x in q.queries if x[0] == "albums"]


def test_album_with_song_title_is_opened_first_and_walk_stops_when_found():
    q = FakeQobuz()
    q.artists = {"架空バンド": [(7, "架空バンド")]}
    q.albums = {7: {f"x{i}": (f"別のアルバム {i}", [c(100 + i, f"別の曲 {i}", "架空バンド")]) for i in range(10)}}
    q.albums[7]["s1"] = ("だらだらり", [c(41, "だらだらり", "架空バンド")])
    s = setlist()
    s.entries = [Entry(1, "だらだらり", "架空バンド")]
    result = sync_setlist(q, s, public=False, dry_run=True, now=NOW)
    assert result.tracks[0].match.candidate.id == 41
    assert [x for x in q.queries if x[0] == "album"] == [("album", "s1")]


def test_album_cap_differs_for_chart_and_setlist():
    from qobuz_playlist_maker import sync

    assert sync.SETLIST_MAX_ALBUMS > sync.CHART_MAX_ALBUMS


def test_album_walk_respects_cap(monkeypatch):
    from qobuz_playlist_maker import sync

    monkeypatch.setattr(sync, "SETLIST_MAX_ALBUMS", 3)
    q = FakeQobuz()
    q.artists = {"架空バンド": [(7, "架空バンド")]}
    q.albums = {7: {f"x{i}": (f"アルバム {i}", [c(100 + i, f"曲 {i}", "架空バンド")]) for i in range(10)}}
    s = setlist()
    s.entries = [Entry(1, "無い曲", "架空バンド")]
    sync_setlist(q, s, public=False, dry_run=True, now=NOW)
    assert len([x for x in q.queries if x[0] == "album"]) == 3


def test_description_notes_order_and_hidden():
    q = FakeQobuz(SL_CATALOG)
    s = setlist()
    s.hidden = True
    sync_setlist(q, s, public=False, dry_run=False, now=NOW)
    assert "曲順はライブの順ではありません" in q.playlists[0]["description"]
    assert "開催期間中" in q.playlists[0]["description"]
    q2 = FakeQobuz(SL_CATALOG)
    s2 = setlist()
    s2.ordered = True
    sync_setlist(q2, s2, public=False, dry_run=False, now=NOW)
    assert "曲順" not in q2.playlists[0]["description"]
    assert "開催期間中" not in q2.playlists[0]["description"]


def us_chart(*entries):
    ch = chart()
    ch.entries = list(entries)
    return ch


def test_localized_artist_name_matches_by_artist_id():
    q = FakeQobuz({"Snow Song": [c(1, "Snow Song", "フィクショナル・シンガー", artist_ids=(500,))]})
    q.artists = {"Fictional Singer": [(500, "Fictional Singer")]}
    result = sync_chart(q, us_chart(Entry(1, "Snow Song", "Fictional Singer")), name="x", public=False, force=False, dry_run=True, now=NOW)
    assert [t.match.candidate.id for t in result.matched] == [1]


def test_localized_name_of_other_artist_is_not_matched():
    q = FakeQobuz({"Snow Song": [c(2, "Snow Song", "ベツノ・ヒト", artist_ids=(501,))]})
    q.artists = {"Fictional Singer": [(500, "フィクショナル・シンガー")]}
    result = sync_chart(q, us_chart(Entry(1, "Snow Song", "Fictional Singer")), name="x", public=False, force=False, dry_run=True, now=NOW)
    assert not result.matched


def test_second_listed_artist_id_matches():
    q = FakeQobuz({"Duet Song": [c(3, "Duet Song", "セカンド・シンガー", artist_ids=(600,))]})
    q.artists = {"First Band": [(9, "Unrelated")], "Second Singer": [(600, "Second Singer")]}
    result = sync_chart(q, us_chart(Entry(1, "Duet Song", "First Band & Second Singer")), name="x", public=False, force=False, dry_run=True, now=NOW)
    assert [t.match.candidate.id for t in result.matched] == [3]


def test_artist_search_not_used_when_name_matches():
    q = FakeQobuz({"Snow Song": [c(1, "Snow Song", "Fictional Singer")]})
    sync_chart(q, us_chart(Entry(1, "Snow Song", "Fictional Singer")), name="x", public=False, force=False, dry_run=True, now=NOW)
    assert not [x for x in q.queries if isinstance(x, tuple) and x[0] == "artist"]


def test_album_walk_uses_localized_artist():
    q = FakeQobuz()
    q.artists = {"Fictional Singer": [(500, "Fictional Singer")]}
    q.albums = {500: {"a1": ("Winter", [c(7, "Hidden Song", "フィクショナル・シンガー", artist_ids=(500,))])}}
    result = sync_chart(q, us_chart(Entry(1, "Hidden Song", "Fictional Singer")), name="x", public=False, force=False, dry_run=True, now=NOW)
    assert [t.match.candidate.id for t in result.matched] == [7]


def test_artist_id_learned_from_earlier_match():
    q = FakeQobuz({
        "First Song": [c(1, "First Song", "フィクショナル・シンガー", artist_ids=(500,), artist_aliases=("fictional singer",))],
        "Compiled Song": [c(2, "Compiled Song", "フィクショナル・シンガー", artist_ids=(500, 9), artist_aliases=("various artists",))],
    })
    ch = us_chart(Entry(1, "First Song", "Fictional Singer"), Entry(2, "Compiled Song", "Fictional Singer"))
    result = sync_chart(q, ch, name="x", public=False, force=False, dry_run=True, now=NOW)
    assert [t.match.candidate.id for t in result.matched] == [1, 2]


def test_artist_search_does_not_guess_unrelated_localized_artist():
    q = FakeQobuz({"Snow Song": [c(2, "Snow Song", "マーヴィン・ゲイ", artist_ids=(25043,))]})
    q.artists = {"GLAX": [(25043, "マーヴィン・ゲイ")]}
    result = sync_chart(q, us_chart(Entry(1, "Snow Song", "GLAX")), name="x", public=False, force=False, dry_run=True, now=NOW)
    assert not result.matched
