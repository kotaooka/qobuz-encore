import re
from typing import Any

import httpx

from qobuz_playlist_maker.errors import AppError
from qobuz_playlist_maker.http import Throttle
from qobuz_playlist_maker.matching import Candidate

API = "https://www.qobuz.com/api.json/0.2"
PLAYER = "https://play.qobuz.com"
CHUNK = 50
PAGE = 500
PAGE_ALBUMS = 50

_BUNDLE = re.compile(r'<script[^>]+src="(/resources/[^"]+/bundle\.js)"')
_APP_ID = re.compile(r'production:\{api:\{appId:"(\d{6,12})"')

_AUTH_HINT = (
    "Qobuz の認証に失敗しました。QOBUZ_USER_ID と QOBUZ_AUTH_TOKEN が正しいか確かめてください。"
    "トークンの期限が切れた可能性があります。README の「困ったとき」の手順で、トークンを取り直して QOBUZ_AUTH_TOKEN を更新してください"
)


class QobuzClient:
    def __init__(self, client: httpx.Client, throttle: Throttle, user_id: str, auth_token: str, app_id: str | None = None):
        self._http = client
        self._throttle = throttle
        self._user_id = str(user_id)
        self._token = auth_token
        self.app_id = app_id or None
        self.owner_id: int | None = None


    def _fetch_app_id(self) -> str:
        hint = "Qobuz の Web プレイヤーから app_id を取得できませんでした。Qobuz 側の変更の可能性があります。環境変数 QOBUZ_APP_ID で指定するか、Issue で知らせてください"
        try:
            self._throttle.wait(PLAYER)
            page = self._http.get(f"{PLAYER}/login")
            match = _BUNDLE.search(page.text)
            if page.status_code != 200 or not match:
                raise AppError(hint)
            self._throttle.wait(PLAYER)
            bundle = self._http.get(PLAYER + match.group(1))
        except httpx.HTTPError as exc:
            raise AppError(f"{hint}（{type(exc).__name__}）") from exc
        app = _APP_ID.search(bundle.text) if bundle.status_code == 200 else None
        if not app:
            raise AppError(hint)
        return app.group(1)

    def login(self) -> None:
        if not self.app_id:
            self.app_id = self._fetch_app_id()
        data = self._call("GET", "user/login", params={"user_id": self._user_id, "user_auth_token": self._token, "app_id": self.app_id}, auth=False)
        self._token = data.get("user_auth_token") or self._token
        user = data.get("user") or {}
        self.owner_id = int(user["id"]) if user.get("id") is not None else int(self._user_id)


    def _call(self, method: str, path: str, params: dict | None = None, data: dict | None = None, auth: bool = True) -> dict[str, Any]:
        headers = {"X-App-Id": self.app_id or ""}
        if auth:
            headers["X-User-Auth-Token"] = self._token
        url = f"{API}/{path}"
        self._throttle.wait(url)
        try:
            response = self._http.request(method, url, params=params, data=data, headers=headers)
        except httpx.HTTPError as exc:
            raise AppError(f"Qobuz（{path}）に接続できませんでした（{type(exc).__name__}）。通信環境を確かめて、時間をおいて実行し直してください") from exc
        if response.status_code == 401 or (path == "user/login" and response.status_code in (400, 403)):
            raise AppError(_AUTH_HINT)
        if response.status_code != 200:
            raise AppError(f"Qobuz（{path}）がエラーを返しました（HTTP {response.status_code}）。時間をおいて実行し直してください。続くときは Issue で知らせてください")
        try:
            return response.json()
        except ValueError as exc:
            raise AppError(f"Qobuz（{path}）の応答を読めませんでした。Qobuz 側の変更の可能性があります") from exc


    def search_tracks(self, query: str, limit: int = 10) -> list[Candidate]:
        data = self._call("GET", "track/search", params={"query": query, "limit": limit})
        return [_candidate(item) for item in (data.get("tracks") or {}).get("items") or []]

    def search_artists(self, query: str, limit: int = 10) -> list[tuple[int, str]]:
        data = self._call("GET", "artist/search", params={"query": query, "limit": limit})
        return [(int(a["id"]), a.get("name") or "") for a in (data.get("artists") or {}).get("items") or [] if a.get("id") is not None]

    def artist_albums(self, artist_id: int, max_albums: int = 500) -> list[tuple[str, str]]:
        albums: list[tuple[str, str]] = []
        offset = 0
        while len(albums) < max_albums:
            limit = min(PAGE_ALBUMS, max_albums - len(albums))
            data = self._call("GET", "artist/get", params={"artist_id": artist_id, "extra": "albums", "limit": limit, "offset": offset})
            block = data.get("albums") or {}
            items = block.get("items") or []
            albums += [(str(a["id"]), a.get("title") or "") for a in items if a.get("id") is not None]
            offset += len(items)
            if not items or offset >= int(block.get("total") or 0):
                break
        return albums[:max_albums]

    def album_tracks(self, album_id: str) -> list[Candidate]:
        data = self._call("GET", "album/get", params={"album_id": album_id})
        album = {"title": data.get("title") or "", "artist": data.get("artist") or {}}
        return [_candidate(item, album) for item in (data.get("tracks") or {}).get("items") or []]


    def own_playlists(self) -> list[dict[str, Any]]:
        found: list[dict[str, Any]] = []
        offset = 0
        while True:
            data = self._call("GET", "playlist/getUserPlaylists", params={"limit": PAGE, "offset": offset})
            block = data.get("playlists") or {}
            items = block.get("items") or []
            found += [p for p in items if str((p.get("owner") or {}).get("id")) == str(self.owner_id)]
            offset += len(items)
            if not items or offset >= int(block.get("total") or 0):
                return found

    def create_playlist(self, name: str, description: str, public: bool) -> int:
        data = self._call(
            "POST",
            "playlist/create",
            data={"name": name, "description": description, "is_public": str(public).lower(), "is_collaborative": "false"},
        )
        return int(data["id"])

    def update_playlist(self, playlist_id: int, description: str, name: str | None = None) -> None:
        data: dict[str, Any] = {"playlist_id": playlist_id, "description": description}
        if name is not None:
            data["name"] = name
        self._call("POST", "playlist/update", data=data)

    def playlist_track_ids(self, playlist_id: int) -> list[int]:
        ids: list[int] = []
        offset = 0
        while True:
            data = self._call("GET", "playlist/get", params={"playlist_id": playlist_id, "extra": "tracks", "limit": PAGE, "offset": offset})
            block = data.get("tracks") or {}
            items = block.get("items") or []
            ids += [int(t["playlist_track_id"]) for t in items if t.get("playlist_track_id") is not None]
            offset += len(items)
            if not items or offset >= int(block.get("total") or 0):
                return ids

    def replace_tracks(self, playlist_id: int, track_ids: list[int]) -> None:
        current = self.playlist_track_ids(playlist_id)
        for i in range(0, len(current), CHUNK):
            chunk = current[i : i + CHUNK]
            self._call("POST", "playlist/deleteTracks", data={"playlist_id": playlist_id, "playlist_track_ids": ",".join(map(str, chunk))})
        for i in range(0, len(track_ids), CHUNK):
            chunk = track_ids[i : i + CHUNK]
            self._call("POST", "playlist/addTracks", data={"playlist_id": playlist_id, "track_ids": ",".join(map(str, chunk)), "no_duplicate": "false"})


_SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def _candidate(item: dict[str, Any], album: dict[str, Any] | None = None) -> Candidate:
    album = album or item.get("album") or {}
    artists: list[str] = []
    ids: list[int] = []
    aliases: list[str] = []
    for person in (item.get("performer") or {}, album.get("artist") or {}):
        slug = person.get("slug")
        if isinstance(slug, str) and _SLUG.fullmatch(slug):
            alias = slug.replace("-", " ")
            if alias not in aliases:
                aliases.append(alias)
        name = person.get("name")
        if name and name not in artists:
            artists.append(name)
        if person.get("id") is not None and int(person["id"]) not in ids:
            ids.append(int(person["id"]))
    return Candidate(
        id=int(item["id"]),
        title=item.get("title") or "",
        artists=artists,
        version=item.get("version") or "",
        streamable=bool(item.get("streamable", True)),
        album=album.get("title") or "",
        artist_ids=tuple(ids),
        artist_aliases=tuple(aliases),
    )
