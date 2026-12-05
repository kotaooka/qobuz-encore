import pytest

from qobuz_encore.matching import Candidate, normalize, pick_best, score


def cand(id, title, artist, version="", streamable=True, album_artist=None):
    return Candidate(id=id, title=title, version=version, artists=[artist] + ([album_artist] if album_artist else []), streamable=streamable)


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("Ｆｕｌｌ　Ｗｉｄｔｈ", "fullwidth"),
        ("Choosin' Texas", "choosintexas"),
        ("Choosin’ Texas", "choosintexas"),
        ("ひかりの粒 (feat. 架空シンガー)", "ひかりの粒"),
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


def test_artist_name_in_other_script_is_low_confidence():
    best = pick_best("Lemon", "米津玄師", [cand(1, "Lemon", "Kenshi Yonezu")])
    assert best is not None and best.candidate.id == 1
    assert best.low_confidence


def test_title_only_requires_exact_title():
    assert pick_best("Lemon", None, [cand(1, "Lemons", "Somebody")]) is None
    best = pick_best("Lemon", None, [cand(1, "Lemon", "Somebody")])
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
    assert pick_best("Lemon", "米津玄師", [cand(1, "Lemon", "Karaoke Kings")], allow_artist_mismatch=False) is None


def test_short_unrelated_artist_rejected():
    assert pick_best("Track", "ado", [cand(1, "Track", "cardona")], allow_artist_mismatch=False) is None


def test_symbol_only_title():
    best = pick_best("!!!", "架空バンド", [cand(1, "!!!", "架空バンド"), cand(2, "???", "架空バンド")])
    assert best is not None and best.candidate.id == 1
