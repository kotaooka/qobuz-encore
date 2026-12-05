from typing import Any

from qobuz_playlist_maker.sync import SyncResult, TrackResult

ACTIONS = {
    "created": "作成しました",
    "updated": "入れ替えました",
    "unchanged": "チャートが前回と同じなので、変更しませんでした",
    "dry-run": "確認だけ（--dry-run）なので、プレイリストは変えていません",
}


def _status(t: TrackResult) -> str:
    if t.match is None:
        return "missing"
    return "low_confidence" if t.match.low_confidence else "matched"


def _found(t: TrackResult) -> str:
    c = t.match.candidate
    version = f" ({c.version})" if c.version else ""
    return f"{c.title}{version} / {', '.join(c.artists)}"


def _label(t: TrackResult) -> str:
    return f"［{t.entry.label}］" if t.entry.label else ""


def text_summary(result: SyncResult, verbose: bool = False) -> str:
    lines = [f"プレイリスト「{result.playlist_name}」：{ACTIONS.get(result.action, result.action)}"]
    if result.action == "unchanged":
        lines.append(f"  チャートの公開日：{result.source_date}（再取得するには --force）")
        return "\n".join(lines)
    lines.append(f"  {len(result.tracks)} 曲中 {len(result.matched)} 曲を入れました" if result.action != "dry-run" else f"  {len(result.tracks)} 曲中 {len(result.matched)} 曲が見つかりました")
    if result.missing:
        lines.append(f"見つからなかった曲（{len(result.missing)}）：")
        for t in result.missing:
            lines.append(f"  {t.entry.position}. {t.entry.title} / {t.entry.artist}{_label(t)}")
            if verbose:
                if t.artist_ids is not None:
                    lines.append(f"       アーティスト検索：{'ID ' + ', '.join(map(str, t.artist_ids)) if t.artist_ids else '同じ人が見つからない'}")
                if t.seen:
                    lines += [f"       候補：{c.title}{f' ({c.version})' if c.version else ''} / {', '.join(c.artists)}{f'［ID {", ".join(map(str, c.artist_ids))}］' if c.artist_ids else ''}{f'［{", ".join(c.artist_aliases)}］' if c.artist_aliases else ''}{'' if c.streamable else '（Qobuz で再生できない曲）'}" for c in t.seen]
                else:
                    lines.append("       候補：検索結果なし")
    if result.low_confidence:
        lines.append(f"近さが低めの曲（{len(result.low_confidence)}）：念のため確かめてください")
        lines += [f"  {t.entry.position}. {t.entry.title} / {t.entry.artist} → {_found(t)}" for t in result.low_confidence]
    return "\n".join(lines)


def to_json(result: SyncResult) -> dict[str, Any]:
    return {
        "kind": result.kind,
        "playlist": {"name": result.playlist_name, "id": result.playlist_id, "action": result.action, "public": result.public},
        "source": {"url": result.source_url, "date": result.source_date},
        "counts": {
            "total": len(result.tracks),
            "added": len(result.matched),
            "missing": len(result.missing),
            "low_confidence": len(result.low_confidence),
        },
        "tracks": [
            {
                "position": t.entry.position,
                "title": t.entry.title,
                "artist": t.entry.artist,
                "label": t.entry.label,
                "status": _status(t),
                "qobuz": None
                if t.match is None
                else {
                    "id": t.match.candidate.id,
                    "title": t.match.candidate.title,
                    "version": t.match.candidate.version,
                    "artists": t.match.candidate.artists,
                    "score": t.match.score,
                },
            }
            for t in result.tracks
        ],
    }


def _cell(text: str) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def markdown_summary(result: SyncResult) -> str:
    out = [f"## {_cell(result.playlist_name)}", "", f"{ACTIONS.get(result.action, result.action)}（出典：{result.source_url}、{result.source_date}）", ""]
    if result.action == "unchanged":
        return "\n".join(out) + "\n"
    out.append(f"{len(result.tracks)} 曲中 {len(result.matched)} 曲が見つかりました。")
    out.append("")
    if result.missing:
        out += [f"### 見つからなかった曲（{len(result.missing)}）", "", "| # | 曲名 | アーティスト |", "|---:|---|---|"]
        out += [f"| {t.entry.position} | {_cell(t.entry.title)} | {_cell(t.entry.artist)} |" for t in result.missing]
        out.append("")
    if result.low_confidence:
        out += [f"### 近さが低めの曲（{len(result.low_confidence)}）", "", "| # | 曲名 | アーティスト | 選んだ曲 |", "|---:|---|---|---|"]
        out += [f"| {t.entry.position} | {_cell(t.entry.title)} | {_cell(t.entry.artist)} | {_cell(_found(t))} |" for t in result.low_confidence]
        out.append("")
    return "\n".join(out) + "\n"
