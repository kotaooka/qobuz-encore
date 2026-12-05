"""曲名とアーティストから、Qobuz の検索結果のうちいちばん近い 1 曲を選ぶ。

基準の値は実際のチャートでの結果を見て調整する（SPEC.md の「置いた仮定」）。
"""

import re
import unicodedata
from dataclasses import dataclass, field
from difflib import SequenceMatcher

# 選ぶ基準
TITLE_MIN = 0.85  # 曲名の近さの下限
ARTIST_MIN = 0.6  # アーティストの近さの下限
TITLE_EXACT = 0.97  # 曲名が一致しているとみなす値（アーティストが合わなくても選ぶ）
CONFIDENT_TITLE = 0.9  # これ以上なら「近さが低め」の印を付けない
CONFIDENT_ARTIST = 0.75
ALT_VERSION_PENALTY = 0.15  # カラオケ・インストなど、原曲でない版を後回しにする

_FEAT = re.compile(r"[\(\[（［]\s*(feat\.?|featuring|ft\.)[^\)\]）］]*[\)\]）］]|\s(feat\.?|featuring|ft\.)\s.*$", re.IGNORECASE)
_BRACKETS = re.compile(r"[\(\[（［【〔][^\)\]）］】〕]*[\)\]）］】〕]")
_ARTIST_SPLIT = re.compile(r"\s*(?:,|&|、|，|×|/|＆|\sx\s|\sfeat\.?\s|\sfeaturing\s|\sft\.\s|\swith\s|\sand\s)\s*", re.IGNORECASE)
_ALT_VERSION = re.compile(r"karaoke|カラオケ|instrumental|インスト|off\s*vocal|backing\s*track", re.IGNORECASE)


@dataclass(frozen=True)
class Candidate:
    id: int
    title: str
    artists: list[str] = field(default_factory=list)
    version: str = ""
    streamable: bool = True
    album: str = ""


@dataclass(frozen=True)
class Match:
    candidate: Candidate
    score: float
    low_confidence: bool


def _base(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "").lower()
    text = text.replace("’", "'").replace("‘", "'").replace("&", " and ")
    return _FEAT.sub(" ", text)


def _alnum(text: str) -> str:
    return "".join(ch for ch in text if ch.isalnum())


def normalize(text: str) -> str:
    """比べるための形：feat. と括弧の中を除き、文字と数字だけにする。"""
    return _alnum(_BRACKETS.sub(" ", _base(text)))


def _normalize_keep_brackets(text: str) -> str:
    return _alnum(_base(text))


def _ratio(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    return SequenceMatcher(None, a, b).ratio()


def title_similarity(query: str, candidate: Candidate) -> float:
    return max(
        _ratio(normalize(query), normalize(candidate.title)),
        _ratio(_normalize_keep_brackets(query), _normalize_keep_brackets(candidate.title)),
    )


def _artist_names(text: str) -> set[str]:
    nfkc = unicodedata.normalize("NFKC", text or "")
    names = {_alnum(nfkc.lower())}
    names.update(_alnum(part.lower()) for part in _ARTIST_SPLIT.split(nfkc))
    return {n for n in names if n}


def artist_similarity(query: str, candidate: Candidate) -> float:
    wanted = _artist_names(query)
    have: set[str] = set()
    for artist in candidate.artists:
        have |= _artist_names(artist)
    best = 0.0
    for w in wanted:
        for h in have:
            if len(w) >= 2 and len(h) >= 2 and (w in h or h in w):
                return 1.0
            best = max(best, _ratio(w, h))
    return best


def score(title: str, artist: str | None, candidate: Candidate) -> float:
    t = title_similarity(title, candidate)
    if artist is None:
        return t
    return 0.6 * t + 0.4 * artist_similarity(artist, candidate)


def _is_alt_version(candidate: Candidate) -> bool:
    return bool(_ALT_VERSION.search(f"{candidate.title} {candidate.version}"))


def pick_best(title: str, artist: str | None, candidates: list[Candidate]) -> Match | None:
    """選べる候補のうち、いちばん近い 1 曲。基準に届く候補が無ければ None。

    artist が None のときは曲名の一致だけで選ぶ（カバー曲向け）。その場合は必ず「近さが低め」にする。
    """
    want_alt = bool(_ALT_VERSION.search(title))
    best: tuple[float, Match] | None = None
    for c in candidates:
        if not c.streamable:
            continue
        t = title_similarity(title, c)
        if artist is None:
            if t < TITLE_EXACT:
                continue
            a = 0.0
            total = t
            low = True
        else:
            a = artist_similarity(artist, c)
            total = 0.6 * t + 0.4 * a
            if t >= TITLE_MIN and a >= ARTIST_MIN:
                low = not (t >= CONFIDENT_TITLE and a >= CONFIDENT_ARTIST)
            elif t >= TITLE_EXACT:
                low = True  # アーティスト名の表記が違う（ローマ字など）可能性
            else:
                continue
        rank = total - (ALT_VERSION_PENALTY if _is_alt_version(c) and not want_alt else 0.0)
        if not low:
            rank += 1.0  # 確かな候補を先にする
        if best is None or rank > best[0]:
            best = (rank, Match(candidate=c, score=round(total, 3), low_confidence=low))
    return best[1] if best else None
