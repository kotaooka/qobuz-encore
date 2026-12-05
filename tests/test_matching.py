import pytest

from qobuz_playlist_maker.matching import Candidate, normalize, pick_best, score, split_artists


def cand(id, title, artist, version="", streamable=True, album_artist=None):
    return Candidate(id=id, title=title, version=version, artists=[artist] + ([album_artist] if album_artist else []), streamable=streamable)


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("Ｆｕｌｌ　Ｗｉｄｔｈ", "fullwidth"),
        ("Choosin' Texas", "choosintexas"),
        ("Choosin’ Texas", "choosintexas"),
        ("ひかりの粒 (feat. 架空シンガー)", "ひかりの粒"),
        ("ひかりの粒 feat.架空シンガー", "ひかりの粒"),
        ("ひかりの粒 feat. 架空シンガー", "ひかりの粒"),
        ("Feather Song", "feathersong"),
        ("Song Title [Remastered]", "songtitle"),
        ("Rock & Roll", "rockandroll"),
        ("  空白  ", "空白"),
    ],
)
def test_normalize(raw, expected):
    assert normalize(raw) == expected


def test_exact_match_scores_high():
    assert score("Lemon", "米津玄師", cand(1, "Lemon", "米津玄師")) >= 0.95


def test_feat_in_title_vs_artist():
    c = cand(1, "ひかりの粒", "テスト楽団 feat. 架空シンガー")
    assert score("ひかりの粒 (feat. 架空シンガー)", "テスト楽団", c) >= 0.9


def test_featuring_in_artist():
    c = cand(1, "Two Roads", "Sample Singer")
    assert score("Two Roads", "Sample Singer Featuring Guest Rapper", c) >= 0.9


def test_unrelated_scores_low():
    assert score("Lemon", "米津玄師", cand(1, "Orange", "Someone Else")) < 0.6


def test_pick_best_prefers_original_over_karaoke():
    cands = [
        cand(1, "ひかりの粒", "テスト楽団", version="Instrumental"),
        cand(2, "ひかりの粒", "テスト楽団", version="Karaoke"),
        cand(3, "ひかりの粒", "テスト楽団"),
    ]
    best = pick_best("ひかりの粒", "テスト楽団", cands)
    assert best is not None and best.candidate.id == 3


def test_pick_best_skips_unstreamable():
    cands = [cand(1, "Lemon", "米津玄師", streamable=False), cand(2, "Lemon", "米津玄師")]
    assert pick_best("Lemon", "米津玄師", cands).candidate.id == 2


def test_pick_best_none_when_nothing_close():
    cands = [cand(1, "Orange", "Someone Else"), cand(2, "Banana", "Other")]
    assert pick_best("Lemon", "米津玄師", cands) is None


def test_pick_best_none_for_empty():
    assert pick_best("Lemon", "米津玄師", []) is None


def test_same_title_by_other_artist_is_rejected():
    assert pick_best("POI POI POI", "ナナヲアカリ", [cand(1, "Poi Poi Poi", "Leon Faun")]) is None


def test_version_suffix_in_title():
    best = pick_best("ハッピーになりたい", "ナナヲアカリ", [cand(1, "ハッピーになりたい (2018ver.)", "ナナヲアカリ")])
    assert best is not None and best.candidate.id == 1


def test_low_confidence_for_near_title():
    best = pick_best("Hello World", "Sample", [cand(1, "Hello Worldxyz", "Sample")])
    assert best is not None and best.low_confidence


def test_album_artist_counts():
    c = cand(1, "Track", "Session Player", album_artist="架空バンド")
    best = pick_best("Track", "架空バンド", [c])
    assert best is not None and not best.low_confidence


def test_original_beats_remix_and_live():
    cands = [
        cand(1, "Lemon (Remix)", "米津玄師"),
        cand(2, "Lemon", "米津玄師", version="Live"),
        cand(3, "Lemon", "米津玄師"),
    ]
    assert pick_best("Lemon", "米津玄師", cands).candidate.id == 3


def test_remix_chosen_when_asked():
    cands = [cand(1, "Lemon", "米津玄師"), cand(2, "Lemon (Remix)", "米津玄師")]
    assert pick_best("Lemon (Remix)", "米津玄師", cands).candidate.id == 2


def test_artist_mismatch_rejected_when_not_allowed():
    assert pick_best("Lemon", "米津玄師", [cand(1, "Lemon", "Karaoke Kings")]) is None


def test_short_unrelated_artist_rejected():
    assert pick_best("Track", "ado", [cand(1, "Track", "cardona")]) is None


def test_symbol_only_title():
    best = pick_best("!!!", "架空バンド", [cand(1, "!!!", "架空バンド"), cand(2, "???", "架空バンド")])
    assert best is not None and best.candidate.id == 1


def test_feat_without_space_matches_bracketed_feat():
    m = pick_best("ひかりの粒 feat.架空シンガー", "テスト楽団", [cand(1, "ひかりの粒 (feat. 架空シンガー)", "テスト楽団")])
    assert m is not None and not m.low_confidence


def test_artist_id_match_overrides_localized_name():
    c = Candidate(1, "Snow Song", ["フィクショナル・シンガー"], artist_ids=(500,))
    assert pick_best("Snow Song", "Fictional Singer", [c]) is None
    m = pick_best("Snow Song", "Fictional Singer", [c], artist_ids={500})
    assert m is not None and not m.low_confidence
    assert pick_best("Snow Song", "Fictional Singer", [c], artist_ids={501}) is None


def test_split_artists():
    assert split_artists("Fictional Singer Featuring Guest Rapper") == ["Fictional Singer"]
    assert split_artists("Band A, Band B & Band C") == ["Band A", "Band B", "Band C"]
    assert split_artists("Singer With Friend") == ["Singer", "Friend"]


def test_artist_alias_matches_localized_name():
    c = Candidate(1, "Snow Song", ["フィクショナル・シンガー"], artist_aliases=("fictional singer",))
    m = pick_best("Snow Song", "Fictional Singer", [c])
    assert m is not None and not m.low_confidence


def test_artist_alias_in_other_word_order():
    c = Candidate(1, "Snow Song", ["フィクショナル・ベイビー"], artist_aliases=("baby fictional",))
    assert pick_best("Snow Song", "Fictional Baby", [c]) is not None
