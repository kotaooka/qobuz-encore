import re
from urllib.parse import urlsplit

from selectolax.lexbor import LexborHTMLParser as HTMLParser

from qobuz_playlist_maker.errors import AppError, UsageError
from qobuz_playlist_maker.models import Entry, Setlist

_HOSTS = {"www.livefans.jp", "livefans.jp"}
_PATH = re.compile(r"^/events/(\d+)/?$")

_NOT_SONGS = re.compile(r"^(se|mc|bgm|影ナレ|ナレーション|転換|メンバー紹介|休憩|-+|―+)\d*$", re.IGNORECASE)
_DATE = re.compile(r"(\d{4})/(\d{1,2})/(\d{1,2})")
_VENUE_DATE = re.compile(r"\s*\(\d{4}\.\d{1,2}\.\d{1,2}\)\s*$")


def normalize_event_url(url: str) -> str:
    hint = "LiveFans のライブのページの URL（例：https://www.livefans.jp/events/1973415）を指定してください"
    raw = (url or "").strip()
    parts = urlsplit(raw)
    if parts.scheme not in ("http", "https") or parts.hostname not in _HOSTS:
        raise UsageError(f"LiveFans の URL ではありません：{raw!r}。{hint}")
    match = _PATH.match(parts.path)
    if not match:
        raise UsageError(f"LiveFans のライブのページではありません：{raw!r}。{hint}")
    return f"https://www.livefans.jp/events/{match.group(1)}"


def _clean(text: str) -> str:
    return " ".join(text.split())


def _input_value(tree: HTMLParser, element_id: str) -> str:
    node = tree.css_first(f"input#{element_id}")
    return _clean(node.attributes.get("value") or "") if node is not None else ""


def parse_event(html: str, url: str) -> Setlist:
    tree = HTMLParser(html)
    block = tree.css_first("div.setBlock")
    if block is None:
        raise AppError(f"セットリストが見つかりません（{url}）。まだ登録されていないか、ページの作りが変わった可能性があります")

    artist = _input_value(tree, "eventEventArtistName")
    tour = tree.css_first("h4.liveName2")
    title = (_clean(tour.text(deep=True)) if tour is not None else "") or _input_value(tree, "eventTitle") or artist
    venue = _VENUE_DATE.sub("", _input_value(tree, "eventSubTitle")).strip()
    date_match = _DATE.search(_input_value(tree, "eventHlDate"))
    date = "-".join(f"{int(x):0{w}d}" for x, w in zip(date_match.groups(), (4, 2, 2))) if date_match else ""

    entries: list[Entry] = []
    in_encore = False
    for cell in block.css("table td"):
        strong = cell.css_first("strong")
        if strong is not None and "アンコール" in strong.text():
            in_encore = True
        is_medley = cell.css_first("p.medley") is not None or "pcslmedley" in (cell.attributes.get("class") or "")
        for ttl in cell.css("div.ttl"):
            for memo in ttl.css("p.memo"):
                memo.decompose()
            name = _clean(ttl.text(deep=True))
            if not name or _NOT_SONGS.match(name):
                continue
            label = "アンコール" if in_encore else ("メドレー" if is_medley else "")
            entries.append(Entry(position=len(entries) + 1, title=name, artist=artist, label=label))

    if not entries:
        raise AppError(f"セットリストに曲がありません（{url}）。まだ登録されていない可能性があります")

    hidden = block.css_first("div.notyet") is not None
    return Setlist(url=url, artist=artist, title=title, venue=venue, date=date, entries=entries, hidden=hidden)
