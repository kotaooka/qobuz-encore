from qobuz_playlist_maker.models import Entry, Setlist
from qobuz_playlist_maker.sources.order import apply_order


def shuffled():
    titles = [("FREEZE", ""), ("いつもの歌", ""), ("Don't say", ""), ("Baby", ""), ("Babydoll", ""), ("アンコールの歌", "アンコール")]
    entries = [Entry(i + 1, t, "架空バンド", label) for i, (t, label) in enumerate(titles)]
    return Setlist(url="u", artist="架空バンド", title="T", venue="V", date="2026-12-04", entries=entries)


PASTED_LINES = """セットリスト
01
Babydoll
02
Don’t say
架空ソロ
03
いつもの歌
04
Baby
05
FREEZE
JP ver.
アンコール
EN1
アンコールの歌
"""


def titles(setlist):
    return [e.title for e in setlist.entries]


def test_pasted_lines_give_live_order():
    result, missing = apply_order(shuffled(), PASTED_LINES)
    assert titles(result) == ["Babydoll", "Don't say", "いつもの歌", "Baby", "FREEZE", "アンコールの歌"]
    assert [e.position for e in result.entries] == [1, 2, 3, 4, 5, 6]
    assert result.entries[-1].label == "アンコール"
    assert missing == []
    assert result.ordered is True


def test_pasted_text_without_newlines_gives_live_order():
    one_line = " ".join(PASTED_LINES.split())
    result, missing = apply_order(shuffled(), one_line)
    assert titles(result) == ["Babydoll", "Don't say", "いつもの歌", "Baby", "FREEZE", "アンコールの歌"]
    assert missing == []


def test_song_missing_from_paste_goes_last_and_is_reported():
    result, missing = apply_order(shuffled(), "Baby\nFREEZE\nいつもの歌\nBabydoll\nアンコールの歌")
    assert titles(result) == ["Baby", "FREEZE", "いつもの歌", "Babydoll", "アンコールの歌", "Don't say"]
    assert missing == ["Don't say"]


def test_song_played_twice_keeps_both_places():
    s = shuffled()
    s.entries = [Entry(1, "Song A", "x"), Entry(2, "Song B", "x"), Entry(3, "Song A", "x")]
    result, missing = apply_order(s, "Song A\nSong B\nSong A")
    assert titles(result) == ["Song A", "Song B", "Song A"]
    assert missing == []


def test_empty_paste_changes_nothing():
    result, missing = apply_order(shuffled(), "  \n ")
    assert titles(result) == titles(shuffled())
    assert result.ordered is False
