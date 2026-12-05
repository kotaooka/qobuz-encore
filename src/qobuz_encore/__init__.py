from importlib.metadata import PackageNotFoundError, version

REPO_URL = "https://github.com/kotaooka/qobuz-encore"

try:
    __version__ = version("qobuz-encore")
except PackageNotFoundError:
    __version__ = "0.0.0"
