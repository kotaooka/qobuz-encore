import re
import unicodedata
from dataclasses import replace

from qobuz_playlist_maker.models import Entry, Setlist

_QUOTES = str.maketrans({"’": "'", "‘": "'", "`": "'", "´": "'", "“": '"', "”": '"'})
_NUMBERING = re.compile(r"^\s*(?:m|en|e)?\d+\s*[.．:：)）-]?\s*", re.IGNORECASE)


def _norm(text: str) -> str:
    return "".join(unicodedata.normalize("NFKC", text).translate(_QUOTES).lower().split())


def apply_order(setlist: Setlist, pasted: str) -> tuple[Setlist, list[str]]:
    lines = [_NUMBERING.sub("", line) for line in (pasted or "").splitlines()]
    pieces = [_norm(line) for line in lines]
    text = "".join(pieces)
    if not text:
        return setlist, []

    starts = []
    offset = 0
    for piece in pieces:
        starts.append(offset)
        offset += len(piece)

    keys = [_norm(e.title) for e in setlist.entries]
    place: dict[int, int] = {}
    used: list[tuple[int, int]] = []

    for line_no, piece in enumerate(pieces):
        if not piece:
            continue
        for i, key in enumerate(keys):
            if i not in place and key == piece:
                place[i] = starts[line_no]
                used.append((starts[line_no], starts[line_no] + len(piece)))
                break

    for i in sorted((i for i in range(len(keys)) if i not in place), key=lambda i: -len(keys[i])):
        key = keys[i]
        if not key:
            continue
        pos = text.find(key)
        while pos >= 0 and any(pos < end and pos + len(key) > start for start, end in used):
            pos = text.find(key, pos + 1)
        if pos >= 0:
            place[i] = pos
            used.append((pos, pos + len(key)))

    found = sorted(place, key=lambda i: place[i])
    rest = [i for i in range(len(keys)) if i not in place]
    entries: list[Entry] = []
    for n, i in enumerate([*found, *rest], 1):
        entries.append(replace(setlist.entries[i], position=n))
    return replace(setlist, entries=entries, ordered=True), [setlist.entries[i].title for i in rest]
