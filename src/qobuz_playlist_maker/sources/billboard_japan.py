import re
from dataclasses import dataclass

from selectolax.lexbor import LexborHTMLParser as HTMLParser

from qobuz_playlist_maker.errors import AppError
from qobuz_playlist_maker.models import Chart, Entry

BASE = "https://www.billboard-japan.com/charts/detail?a="


@dataclass(frozen=True)
class ChartDef:
    key: str
    code: str
    name: str

    @property
    def url(self) -> str:
        return BASE + self.code


CHARTS: dict[str, ChartDef] = {
    "jp": ChartDef("jp", "hot100", "Billboard JAPAN Hot 100"),
    "us": ChartDef("us", "uhot100", "Billboard US Hot 100"),
}

_DATE = re.compile(r"(\d{4})/(\d{1,2})/(\d{1,2})\s*公開")


def _text(node) -> str:
    return " ".join(node.text(deep=True).split()) if node is not None else ""


def parse_chart(html: str, chart: ChartDef) -> Chart:
    tree = HTMLParser(html)

    date_node = tree.css_first("p.date")
    match = _DATE.search(_text(date_node))
    if not match:
        raise AppError(f"{chart.name} の公開日を読み取れません（{chart.url}）。ページの作りが変わった可能性があります。Issue で知らせてください")
    year, month, day = (int(x) for x in match.groups())
    chart_date = f"{year:04d}-{month:02d}-{day:02d}"

    entries: list[Entry] = []
    for detail in tree.css("div.name_detail"):
        title = _text(detail.css_first("p.musuc_title"))
        artist = _text(detail.css_first("p.artist_name"))
        if not title:
            continue
        entries.append(Entry(position=len(entries) + 1, title=title, artist=artist))

    if not entries:
        raise AppError(f"{chart.name} の曲を読み取れません（{chart.url}）。ページの作りが変わった可能性があります。Issue で知らせてください")

    return Chart(key=chart.key, name=chart.name, chart_date=chart_date, url=chart.url, entries=entries)
