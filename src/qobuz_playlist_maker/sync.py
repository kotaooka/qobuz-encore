import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, Protocol

from qobuz_playlist_maker.matching import CONFIDENT_ARTIST, TITLE_MIN, Candidate, Match, artist_similarity, pick_best, split_artists, strip_feat, title_similarity, top_candidates
from qobuz_playlist_maker.models import Chart, Entry, Setlist

NAME_LIMIT = 120
_CHART_DATE = re.compile(r"（(\d{4}-\d{2}-\d{2}) 公開）")


class Qobuz(Protocol):
    def search_tracks(self, query: str, limit: int = 10) -> list[Candidate]: ...
    def search_artists(self, query: str, limit: int = 10) -> list[tuple[int, str]]: ...
    def artist_albums(self, artist_id: int, max_albums: int = 500) -> list[tuple[str, str]]: ...
    def album_tracks(self, album_id: str) -> list[Candidate]: ...
    def own_playlists(self) -> list[dict]: ...
    def create_playlist(self, name: str, description: str, public: bool) -> int: ...
    def update_playlist(self, playlist_id: int, description: str, name: str | None = None) -> None: ...
    def replace_tracks(self, playlist_id: int, track_ids: list[int]) -> None: ...


@dataclass
class TrackResult:
    entry: Entry
    match: Match | None
    seen: list[Candidate] = field(default_factory=list)
    artist_ids: list[int] | None = None


@dataclass
class SyncResult:
    kind: str
    playlist_name: str
    action: str
    public: bool
    source_url: str
    source_date: str
    playlist_id: int | None = None
    tracks: list[TrackResult] = field(default_factory=list)

    @property
    def matched(self) -> list[TrackResult]:
        return [t for t in self.tracks if t.match is not None]

    @property
    def missing(self) -> list[TrackResult]:
        return [t for t in self.tracks if t.match is None]

    @property
    def low_confidence(self) -> list[TrackResult]:
        return [t for t in self.tracks if t.match is not None and t.match.low_confidence]


Progress = Callable[[int, int, TrackResult], None]


SEARCH_LIMIT = 25
ARTIST_LIMIT = 50
CHART_MAX_ALBUMS = 40
SETLIST_MAX_ALBUMS = 150


_LATIN = re.compile(r"[A-Za-z]")
ARTIST_SEARCH_LIMIT = 5


def find_artist_ids(qobuz: Qobuz, artist: str) -> list[int]:
    ids: list[int] = []
    for name in split_artists(artist):
        results = qobuz.search_artists(name, limit=ARTIST_SEARCH_LIMIT)
        similar = [aid for aid, found in results if artist_similarity(name, Candidate(id=0, title="", artists=[found])) >= CONFIDENT_ARTIST]
        if not similar and results and _LATIN.search(name) and not _LATIN.search(results[0][1]):
            similar = [results[0][0]]
        ids += [aid for aid in similar if aid not in ids]
    return ids


class ArtistCatalog:
    def __init__(self, qobuz: Qobuz, artist_ids: list[int], max_albums: int):
        self.qobuz = qobuz
        self.artist_ids = artist_ids
        self.max_albums = max_albums
        self.tracks: list[Candidate] = []
        self.opened: set[str] = set()
        self.albums: list[tuple[str, str]] = qobuz.artist_albums(artist_ids[0]) if artist_ids else []

    def find(self, entry: Entry) -> Match | None:
        match = pick_best(entry.title, entry.artist, self.tracks, self.artist_ids)
        if match:
            return match
        waiting = [a for a in self.albums if a[0] not in self.opened]
        waiting.sort(key=lambda a: title_similarity(entry.title, Candidate(id=0, title=a[1])) < TITLE_MIN)
        for album_id, _ in waiting:
            if len(self.opened) >= self.max_albums:
                break
            self.opened.add(album_id)
            tracks = self.qobuz.album_tracks(album_id)
            self.tracks += tracks
            match = pick_best(entry.title, entry.artist, tracks, self.artist_ids)
            if match:
                return match
        return None


def resolve(qobuz: Qobuz, entries: list[Entry], max_albums: int = CHART_MAX_ALBUMS, progress: Progress | None = None) -> list[TrackResult]:
    results = []
    cache: dict[tuple[str, str], tuple[Match | None, list[Candidate]]] = {}
    by_artist: dict[str, list[Candidate]] = {}
    artist_ids: dict[str, list[int]] = {}
    learned: dict[str, list[int]] = {}
    catalogs: dict[str, ArtistCatalog] = {}
    for i, entry in enumerate(entries, 1):
        key = (entry.title, entry.artist)
        if key not in cache:
            cache[key] = _find(qobuz, entry, by_artist, artist_ids, learned, catalogs, max_albums)
        match, seen = cache[key]
        if match and match.candidate.artist_ids:
            known = learned.setdefault(strip_feat(entry.artist), [])
            if match.candidate.artist_ids[0] not in known:
                known.append(match.candidate.artist_ids[0])
        result = TrackResult(entry=entry, match=match, seen=[] if match else seen, artist_ids=None if match else artist_ids.get(strip_feat(entry.artist)))
        results.append(result)
        if progress:
            progress(i, len(entries), result)
    return results


def _find(
    qobuz: Qobuz,
    entry: Entry,
    by_artist: dict[str, list[Candidate]],
    artist_ids: dict[str, list[int]],
    learned: dict[str, list[int]],
    catalogs: dict[str, "ArtistCatalog"],
    max_albums: int,
) -> tuple[Match | None, list[Candidate]]:
    title = strip_feat(entry.title) or entry.title
    artist = strip_feat(entry.artist)
    seen: list[Candidate] = []
    known = learned.get(artist, [])
    for query in (f"{title} {artist}".strip(), title):
        found_items = qobuz.search_tracks(query, limit=SEARCH_LIMIT)
        seen += found_items
        if artist:
            match = pick_best(entry.title, entry.artist, found_items, known)
            if match:
                return match, []
    if artist:
        if artist not in by_artist:
            by_artist[artist] = qobuz.search_tracks(artist, limit=ARTIST_LIMIT)
        match = pick_best(entry.title, entry.artist, by_artist[artist], known)
        if match:
            return match, []
        seen += by_artist[artist]
        if artist not in artist_ids:
            artist_ids[artist] = find_artist_ids(qobuz, artist)
        ids = [*known, *(i for i in artist_ids[artist] if i not in known)]
        if ids:
            match = pick_best(entry.title, entry.artist, seen, ids)
            if match:
                return match, []
        if artist not in catalogs:
            catalogs[artist] = ArtistCatalog(qobuz, ids, max_albums)
        match = catalogs[artist].find(entry)
        if match:
            return match, []
        seen += catalogs[artist].tracks
    unique = list({c.id: c for c in seen}.values())
    return None, top_candidates(entry.title, unique)


def _stamp(now: datetime) -> str:
    return now.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def chart_description(chart: Chart, now: datetime, missing: int) -> str:
    return (
        f"{chart.name}（{chart.chart_date} 公開）を qobuz-playlist-maker で自動更新。"
        f"更新：{_stamp(now)}／見つからなかった曲：{missing}／出典：{chart.url}"
    )


HIDDEN_NOTE = "開催期間中のセトリのため、曲順がライブの順になっていないことがあります"


def setlist_description(setlist: Setlist, now: datetime, missing: int) -> str:
    return (
        f"{setlist.artist} {setlist.date} {setlist.venue} のセットリスト（LiveFans: {setlist.url} ）。"
        f"qobuz-playlist-maker で作成。更新：{_stamp(now)}／見つからなかった曲：{missing}"
        + (f"／{HIDDEN_NOTE}" if setlist.hidden else "")
    )


_PREFECTURE = re.compile(r"\s*[（(](?:北海道|東京都|京都府|大阪府|.{2,3}県)[)）]\s*$")


def setlist_playlist_name(setlist: Setlist) -> str:
    artist = setlist.artist.strip()
    title = setlist.title.strip()
    venue = _PREFECTURE.sub("", setlist.venue).strip()
    parts = [artist, "" if title == artist else title, venue]
    return " - ".join(p for p in parts if p)[:NAME_LIMIT]


def _write(qobuz: Qobuz, result: SyncResult, existing: dict | None, pending: str, description: str, public: bool) -> None:
    track_ids = [t.match.candidate.id for t in result.matched]
    if existing is None:
        result.playlist_id = qobuz.create_playlist(result.playlist_name, pending, public)
        result.action = "created"
    else:
        result.playlist_id = int(existing["id"])
        result.action = "updated"
        if (existing.get("description") or "") != pending:
            qobuz.update_playlist(result.playlist_id, pending)
    qobuz.replace_tracks(result.playlist_id, track_ids)
    rename = existing is not None and existing.get("name") != result.playlist_name
    qobuz.update_playlist(result.playlist_id, description, name=result.playlist_name if rename else None)


def sync_chart(qobuz: Qobuz, chart: Chart, name: str, public: bool, force: bool, dry_run: bool, now: datetime | None = None, progress: Progress | None = None) -> SyncResult:
    now = now or datetime.now(timezone.utc)
    result = SyncResult(kind="chart", playlist_name=name, action="dry-run", public=public, source_url=chart.url, source_date=chart.chart_date)
    existing = next((p for p in qobuz.own_playlists() if p.get("name") == name), None)
    if existing is not None:
        result.playlist_id = int(existing["id"])
        last = _CHART_DATE.search(existing.get("description") or "")
        if last and last.group(1) == chart.chart_date and not force and not dry_run:
            result.action = "unchanged"
            return result
    result.tracks = resolve(qobuz, chart.entries, max_albums=CHART_MAX_ALBUMS, progress=progress)
    if dry_run:
        return result
    pending = f"{chart.name} を qobuz-playlist-maker で更新中（{_stamp(now)}）"
    _write(qobuz, result, existing, pending, chart_description(chart, now, len(result.missing)), public)
    return result


def sync_setlist(qobuz: Qobuz, setlist: Setlist, public: bool, dry_run: bool, now: datetime | None = None, progress: Progress | None = None) -> SyncResult:
    now = now or datetime.now(timezone.utc)
    name = setlist_playlist_name(setlist)
    result = SyncResult(kind="livefans", playlist_name=name, action="dry-run", public=public, source_url=setlist.url, source_date=setlist.date)
    marker = f"LiveFans: {setlist.url} ）"
    existing = next((p for p in qobuz.own_playlists() if marker in (p.get("description") or "")), None)
    if existing is not None:
        result.playlist_id = int(existing["id"])
    result.tracks = resolve(qobuz, setlist.entries, max_albums=SETLIST_MAX_ALBUMS, progress=progress)
    if dry_run:
        return result
    description = setlist_description(setlist, now, len(result.missing))
    _write(qobuz, result, existing, existing.get("description") if existing else description, description, public)
    return result
