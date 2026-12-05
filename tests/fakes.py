from qobuz_playlist_maker.matching import Candidate


class FakeQobuz:

    def __init__(self, catalog=None, playlists=None):
        self.catalog = catalog or {}
        self.playlists = playlists or []
        self.calls = []
        self.queries = []
        self._next_id = 100

    def search_tracks(self, query, limit=10):
        self.queries.append(query)
        hits = []
        for key, cands in self.catalog.items():
            if key in query:
                hits += cands
        return hits

    artists: dict = {}
    albums: dict = {}

    def search_artists(self, query, limit=10):
        self.queries.append(("artist", query))
        return [(aid, name) for aid, name in self.artists.get(query, [])]

    def artist_albums(self, artist_id, max_albums=500):
        self.queries.append(("albums", artist_id))
        return [(aid, title) for aid, (title, _) in self.albums.get(artist_id, {}).items()][:max_albums]

    def album_tracks(self, album_id):
        self.queries.append(("album", album_id))
        for albums in self.albums.values():
            if album_id in albums:
                return list(albums[album_id][1])
        return []

    def own_playlists(self):
        return list(self.playlists)

    def create_playlist(self, name, description, public):
        self._next_id += 1
        self.calls.append(("create", name, description, public))
        self.playlists.append({"id": self._next_id, "name": name, "description": description})
        return self._next_id

    def update_playlist(self, playlist_id, description, name=None):
        self.calls.append(("update", playlist_id, description))
        for p in self.playlists:
            if p["id"] == playlist_id:
                p["description"] = description
                if name is not None:
                    p["name"] = name

    def replace_tracks(self, playlist_id, track_ids):
        self.calls.append(("replace", playlist_id, list(track_ids)))


def c(id, title, artist, **kw):
    return Candidate(id=id, title=title, artists=[artist], **kw)
