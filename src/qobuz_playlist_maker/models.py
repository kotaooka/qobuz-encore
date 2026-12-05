from dataclasses import dataclass, field


@dataclass(frozen=True)
class Entry:

    position: int
    title: str
    artist: str
    label: str = ""


@dataclass
class Chart:
    key: str
    name: str
    chart_date: str
    url: str
    entries: list[Entry] = field(default_factory=list)


@dataclass
class Setlist:
    url: str
    artist: str
    title: str
    venue: str
    date: str
    entries: list[Entry] = field(default_factory=list)
    hidden: bool = False
    ordered: bool = False
