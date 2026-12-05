import time
from urllib.parse import urlsplit

import httpx

from qobuz_playlist_maker import REPO_URL, __version__
from qobuz_playlist_maker.errors import AppError

USER_AGENT = f"qobuz-playlist-maker/{__version__} (+{REPO_URL})"

MIN_INTERVAL: dict[str, float] = {
    "www.billboard-japan.com": 10.0,
    "www.livefans.jp": 10.0,
    "www.qobuz.com": 1.0,
    "play.qobuz.com": 1.0,
}

TIMEOUT = httpx.Timeout(30.0)


class Throttle:

    def __init__(self, intervals: dict[str, float] | None = None, sleep=time.sleep, clock=time.monotonic):
        self.intervals = MIN_INTERVAL if intervals is None else intervals
        self._last: dict[str, float] = {}
        self._sleep = sleep
        self._clock = clock

    def wait(self, url: str) -> None:
        host = urlsplit(url).hostname or ""
        interval = self.intervals.get(host, 1.0)
        last = self._last.get(host)
        if last is not None:
            remaining = interval - (self._clock() - last)
            if remaining > 0:
                self._sleep(remaining)
        self._last[host] = self._clock()


def new_client() -> httpx.Client:
    return httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT, follow_redirects=True)


def fetch_text(client: httpx.Client, throttle: Throttle, url: str, what: str) -> str:
    throttle.wait(url)
    try:
        response = client.get(url)
    except httpx.HTTPError as exc:
        raise AppError(f"{what}を取得できませんでした（{url}）：{exc}。通信環境を確かめて、時間をおいて実行し直してください") from exc
    if response.status_code != 200:
        raise AppError(
            f"{what}を取得できませんでした（{url}、HTTP {response.status_code}）。"
            "URL が正しいか確かめ、時間をおいて実行し直してください"
        )
    return response.text
