import re
import unicodedata
from collections.abc import Collection
from dataclasses import dataclass, field
from difflib import SequenceMatcher

TITLE_MIN = 0.85
ARTIST_MIN = 0.7
CONFIDENT_TITLE = 0.9
CONFIDENT_ARTIST = 0.75
ALT_VERSION_PENALTY = 0.15

_FEAT = re.compile(r"[\(\[（［]\s*(feat\.?|featuring|ft\.)[^\)\]）］]*[\)\]）］]|\s(feat\.|ft\.)\s*\S.*$|\s(feat|featuring)\s.*$", re.IGNORECASE)
_BRACKETS = re.compile(r"[\(\[（［【〔][^\)\]）］】〕]*[\)\]）］】〕]")
_ARTIST_SPLIT = re.compile(r"\s*(?:,|&|、|，|×|/|＆|\sx\s|\sfeat\.?\s|\sfeaturing\s|\sft\.\s|\swith\s|\sand\s)\s*", re.IGNORECASE)
_ALT_VERSION = re.compile(r"karaoke|カラオケ|instrumental|インスト|off\s*vocal|backing\s*track", re.IGNORECASE)
_VARIANT = re.compile(r"remix|\bmix\b|\blive\b|acoustic|\bedit\b|version|\bver\.|\bdemo\b|remaster|リミックス|ライブ|アコースティック", re.IGNORECASE)
VARIANT_PENALTY = 0.05
EXACT_BONUS = 0.02


@dataclass(frozen=True)
class Candidate:
    id: int
    title: str
    artists: list[str] = field(default_factory=list)
    version: str = ""
    streamable: bool = True
    album: str = ""
    artist_ids: tuple[int, ...] = ()
    artist_aliases: tuple[str, ...] = ()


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


def _key(text: str) -> str:
    return _alnum(text) or "".join(text.split())


def normalize(text: str) -> str:
    return _key(_BRACKETS.sub(" ", _base(text)))


def _normalize_keep_brackets(text: str) -> str:
    return _key(_base(text))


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
    parts = [nfkc, *_ARTIST_SPLIT.split(nfkc)]
    names = {_alnum(part.lower()) for part in parts}
    names.update("".join(sorted(_alnum(w) for w in part.lower().split())) for part in parts if len(part.split()) > 1)
    return {n for n in names if n}


def artist_similarity(query: str, candidate: Candidate) -> float:
    wanted = _artist_names(query)
    have: set[str] = set()
    for artist in (*candidate.artists, *candidate.artist_aliases):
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


def _has_variant(text: str) -> bool:
    return bool(_VARIANT.search(text))


def top_candidates(title: str, candidates: list[Candidate], n: int = 3) -> list[Candidate]:
    return sorted(candidates, key=lambda c: title_similarity(title, c), reverse=True)[:n]


def pick_best(title: str, artist: str, candidates: list[Candidate], artist_ids: Collection[int] = ()) -> Match | None:
    want_alt = bool(_ALT_VERSION.search(title))
    best: tuple[float, Match] | None = None
    for c in candidates:
        if not c.streamable:
            continue
        t = title_similarity(title, c)
        a = 1.0 if artist_ids and set(artist_ids) & set(c.artist_ids) else artist_similarity(artist, c)
        if t < TITLE_MIN or a < ARTIST_MIN:
            continue
        total = 0.6 * t + 0.4 * a
        low = not (t >= CONFIDENT_TITLE and a >= CONFIDENT_ARTIST)
        rank = total - (ALT_VERSION_PENALTY if _is_alt_version(c) and not want_alt else 0.0)
        if _has_variant(f"{c.title} {c.version}") and not _has_variant(title):
            rank -= VARIANT_PENALTY
        if _normalize_keep_brackets(title) == _normalize_keep_brackets(c.title):
            rank += EXACT_BONUS
        if not low:
            rank += 1.0
        if best is None or rank > best[0]:
            best = (rank, Match(candidate=c, score=round(total, 3), low_confidence=low))
    return best[1] if best else None


def split_artists(text: str) -> list[str]:
    return [part.strip() for part in _ARTIST_SPLIT.split(strip_feat(text)) if part.strip()]


def strip_feat(text: str) -> str:
    return " ".join(_FEAT.sub(" ", text or "").split())
