import json
from urllib.parse import parse_qs

import httpx
import pytest
import respx

from qobuz_playlist_maker.errors import AppError
from qobuz_playlist_maker.http import Throttle
from qobuz_playlist_maker.qobuz import API, QobuzClient

LOGIN_PAGE = '<html><script src="/resources/9.9.9-b001/bundle.js"></script></html>'
BUNDLE = 'x={production:{api:{appId:"123456789",appSecret:"abcdefabcdefabcdefabcdefabcdef12"}}}'


def no_wait():
    return Throttle(sleep=lambda s: None)


def make_client(app_id=None):
    return QobuzClient(httpx.Client(), no_wait(), user_id="42", auth_token="tok", app_id=app_id)


def mock_login(router, status=200):
    body = {"user_auth_token": "tok2", "user": {"id": 42, "login": "someone"}}
    return router.get(f"{API}/user/login").mock(return_value=httpx.Response(status, json=body if status == 200 else {"message": "x"}))


@respx.mock
def test_app_id_is_read_from_bundle():
    respx.get("https://play.qobuz.com/login").mock(return_value=httpx.Response(200, text=LOGIN_PAGE))
    respx.get("https://play.qobuz.com/resources/9.9.9-b001/bundle.js").mock(return_value=httpx.Response(200, text=BUNDLE))
    login = mock_login(respx)
    client = make_client()
    client.login()
    assert client.app_id == "123456789"
    params = parse_qs(login.calls.last.request.url.query.decode())
    assert params["app_id"] == ["123456789"]
    assert params["user_id"] == ["42"]
    assert params["user_auth_token"] == ["tok"]


@respx.mock
def test_given_app_id_skips_bundle():
    bundle = respx.get("https://play.qobuz.com/login")
    mock_login(respx)
    client = make_client(app_id="999")
    client.login()
    assert not bundle.called
    assert client.app_id == "999"


@respx.mock
def test_missing_app_id_in_bundle_is_error():
    respx.get("https://play.qobuz.com/login").mock(return_value=httpx.Response(200, text=LOGIN_PAGE))
    respx.get("https://play.qobuz.com/resources/9.9.9-b001/bundle.js").mock(return_value=httpx.Response(200, text="nothing"))
    with pytest.raises(AppError, match="QOBUZ_APP_ID"):
        make_client().login()


@respx.mock
def test_login_401_explains_how_to_fix():
    mock_login(respx, status=401)
    with pytest.raises(AppError, match="QOBUZ_AUTH_TOKEN"):
        make_client(app_id="999").login()


@respx.mock
def test_requests_carry_auth_headers_after_login():
    mock_login(respx)
    search = respx.get(f"{API}/track/search").mock(return_value=httpx.Response(200, json={"tracks": {"items": []}}))
    client = make_client(app_id="999")
    client.login()
    client.search_tracks("Lemon 米津玄師")
    req = search.calls.last.request
    assert req.headers["X-App-Id"] == "999"
    assert req.headers["X-User-Auth-Token"] == "tok2"
    assert parse_qs(req.url.query.decode())["query"] == ["Lemon 米津玄師"]


@respx.mock
def test_search_converts_items():
    mock_login(respx)
    items = [
        {
            "id": 7,
            "title": "Lemon",
            "version": None,
            "streamable": True,
            "performer": {"name": "Kenshi Yonezu"},
            "album": {"title": "Lemon", "artist": {"name": "米津玄師"}},
        },
        {"id": 8, "title": "Other", "streamable": False},
    ]
    respx.get(f"{API}/track/search").mock(return_value=httpx.Response(200, json={"tracks": {"items": items}}))
    client = make_client(app_id="999")
    client.login()
    result = client.search_tracks("Lemon")
    assert result[0].id == 7
    assert result[0].artists == ["Kenshi Yonezu", "米津玄師"]
    assert result[0].version == ""
    assert result[0].album == "Lemon"
    assert result[1].streamable is False and result[1].artists == []


@respx.mock
def test_own_playlists_only_and_paged():
    mock_login(respx)
    page1 = {"playlists": {"total": 3, "items": [
        {"id": 1, "name": "Billboard JAPAN Hot 100", "description": "d", "owner": {"id": 42}},
        {"id": 2, "name": "Billboard JAPAN Hot 100", "description": "someone else", "owner": {"id": 7}},
    ]}}
    page2 = {"playlists": {"total": 3, "items": [{"id": 3, "name": "Mine", "description": "", "owner": {"id": 42}}]}}
    route = respx.get(f"{API}/playlist/getUserPlaylists").mock(side_effect=[httpx.Response(200, json=page1), httpx.Response(200, json=page2)])
    client = make_client(app_id="999")
    client.login()
    playlists = client.own_playlists()
    assert [p["id"] for p in playlists] == [1, 3]
    assert route.call_count == 2


@respx.mock
def test_create_playlist_private_by_default():
    mock_login(respx)
    create = respx.post(f"{API}/playlist/create").mock(return_value=httpx.Response(200, json={"id": 55}))
    client = make_client(app_id="999")
    client.login()
    assert client.create_playlist("名前", "説明", public=False) == 55
    form = parse_qs(create.calls.last.request.content.decode())
    assert form["name"] == ["名前"]
    assert form["description"] == ["説明"]
    assert form["is_public"] == ["false"]
    assert form["is_collaborative"] == ["false"]


@respx.mock
def test_replace_tracks_deletes_then_adds_in_order():
    mock_login(respx)
    existing = {"tracks": {"total": 3, "items": [{"playlist_track_id": 901}, {"playlist_track_id": 902}, {"playlist_track_id": 903}]}}
    respx.get(f"{API}/playlist/get").mock(return_value=httpx.Response(200, json=existing))
    delete = respx.post(f"{API}/playlist/deleteTracks").mock(return_value=httpx.Response(200, json={}))
    add = respx.post(f"{API}/playlist/addTracks").mock(return_value=httpx.Response(200, json={}))
    client = make_client(app_id="999")
    client.login()
    client.replace_tracks(55, list(range(1, 121)))
    del_form = parse_qs(delete.calls.last.request.content.decode())
    assert del_form["playlist_track_ids"] == ["901,902,903"]
    assert add.call_count == 3
    sent = []
    for call in add.calls:
        form = parse_qs(call.request.content.decode())
        assert form["playlist_id"] == ["55"]
        assert form["no_duplicate"] == ["false"]
        sent += [int(x) for x in form["track_ids"][0].split(",")]
    assert sent == list(range(1, 121))


@respx.mock
def test_replace_tracks_on_empty_playlist_skips_delete():
    mock_login(respx)
    respx.get(f"{API}/playlist/get").mock(return_value=httpx.Response(200, json={"tracks": {"total": 0, "items": []}}))
    delete = respx.post(f"{API}/playlist/deleteTracks")
    respx.post(f"{API}/playlist/addTracks").mock(return_value=httpx.Response(200, json={}))
    client = make_client(app_id="999")
    client.login()
    client.replace_tracks(55, [1, 2])
    assert not delete.called


@respx.mock
def test_server_error_is_app_error():
    mock_login(respx)
    respx.get(f"{API}/track/search").mock(return_value=httpx.Response(500, text="oops"))
    client = make_client(app_id="999")
    client.login()
    with pytest.raises(AppError, match="track/search"):
        client.search_tracks("x")


@respx.mock
def test_token_never_appears_in_error_text():
    mock_login(respx)
    respx.get(f"{API}/track/search").mock(side_effect=httpx.ConnectError("boom"))
    client = make_client(app_id="999")
    client.login()
    with pytest.raises(AppError) as info:
        client.search_tracks("x")
    assert "tok" not in str(info.value)


@respx.mock
def test_owner_id_as_string():
    mock_login(respx)
    page = {"playlists": {"total": 1, "items": [{"id": 1, "name": "x", "description": "", "owner": {"id": "42"}}]}}
    respx.get(f"{API}/playlist/getUserPlaylists").mock(return_value=httpx.Response(200, json=page))
    client = make_client(app_id="999")
    client.login()
    assert [p["id"] for p in client.own_playlists()] == [1]


@respx.mock
def test_search_artists():
    mock_login(respx)
    body = {"artists": {"items": [{"id": 77, "name": "ナナヲアカリ"}, {"id": 78, "name": "Other"}]}}
    respx.get(f"{API}/artist/search").mock(return_value=httpx.Response(200, json=body))
    client = make_client(app_id="999")
    client.login()
    assert client.search_artists("ナナヲアカリ") == [(77, "ナナヲアカリ"), (78, "Other")]


@respx.mock
def test_artist_albums_paged():
    mock_login(respx)
    page1 = {"id": 77, "albums": {"total": 3, "items": [{"id": "a1", "title": "T1"}, {"id": "a2", "title": "T2"}]}}
    page2 = {"id": 77, "albums": {"total": 3, "items": [{"id": "a3", "title": "T3"}]}}
    route = respx.get(f"{API}/artist/get").mock(side_effect=[httpx.Response(200, json=page1), httpx.Response(200, json=page2)])
    client = make_client(app_id="999")
    client.login()
    assert client.artist_albums(77) == [("a1", "T1"), ("a2", "T2"), ("a3", "T3")]
    params = parse_qs(route.calls[0].request.url.query.decode())
    assert params["extra"] == ["albums"] and params["artist_id"] == ["77"]


@respx.mock
def test_album_tracks():
    mock_login(respx)
    body = {
        "id": "a1",
        "title": "DOPING",
        "artist": {"id": 77, "name": "ナナヲアカリ"},
        "tracks": {"items": [{"id": 5, "title": "FASHION", "version": None, "streamable": True, "performer": {"id": 77, "name": "ナナヲアカリ"}}]},
    }
    respx.get(f"{API}/album/get").mock(return_value=httpx.Response(200, json=body))
    client = make_client(app_id="999")
    client.login()
    tracks = client.album_tracks("a1")
    assert tracks[0].id == 5 and tracks[0].title == "FASHION"
    assert tracks[0].artists == ["ナナヲアカリ"]
    assert tracks[0].album == "DOPING"
    assert tracks[0].artist_ids == (77,)


@respx.mock
def test_update_playlist_sends_name_only_when_given():
    mock_login(respx)
    update = respx.post(f"{API}/playlist/update").mock(return_value=httpx.Response(200, json={"id": 55}))
    client = make_client(app_id="999")
    client.login()
    client.update_playlist(55, "説明")
    assert "name" not in parse_qs(update.calls.last.request.content.decode())
    client.update_playlist(55, "説明", name="新しい名前")
    assert parse_qs(update.calls.last.request.content.decode())["name"] == ["新しい名前"]


@respx.mock
def test_search_reads_artist_slug_as_alias():
    mock_login(respx)
    body = {"tracks": {"items": [{
        "id": 1, "title": "Snow Song", "streamable": True,
        "performer": {"id": 500, "name": "フィクショナル・シンガー"},
        "album": {"title": "Winter", "artist": {"id": 500, "name": "フィクショナル・シンガー", "slug": "fictional-singer"}},
    }]}}
    respx.get(f"{API}/track/search").mock(return_value=httpx.Response(200, json=body))
    client = make_client(app_id="999")
    client.login()
    cand = client.search_tracks("Snow Song")[0]
    assert cand.artist_aliases == ("fictional singer",)
