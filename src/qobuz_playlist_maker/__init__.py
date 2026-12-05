from importlib.metadata import PackageNotFoundError, version

REPO_URL = "https://github.com/kotaooka/qobuz-playlist-maker"

try:
    __version__ = version("qobuz-playlist-maker")
except PackageNotFoundError:
    __version__ = "0.0.0"
