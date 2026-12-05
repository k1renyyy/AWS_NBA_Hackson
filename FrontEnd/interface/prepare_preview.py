#!/usr/bin/env python3
"""Install a verified four-freeze render and its matching local preview data."""

import argparse
import copy
import hashlib
import json
from fractions import Fraction
from pathlib import Path
import re
import shutil

from PIL import Image


FRONTEND = Path(__file__).resolve().parent
REPO = FRONTEND.parent.parent
DEFAULT_RENDER = REPO / "artifacts/four-freeze-preview-v5-large-arrows"
IDS = [f"{side}{number}" for side in ("A", "D") for number in range(1, 6)]
STATES = {
    0: ("A1", None), 2000: ("A1", None), 3000: ("A3", None),
    5000: ("A3", "A3"), 6500: ("A2", None), 9000: ("A3", None),
    12000: ("A3", None), 13000: ("A3", None), 13500: (None, "A3"),
    15000: (None, "A3"), 20000: (None, None),
}
EVENTS = [
    (3000, "pass_received", "A3", ["A1", "A3", "D4"], "pass",
     "威廉姆斯突破分球，找到克里斯蒂；史密斯已经扑上来了。"),
    (6500, "possession_recovered", "A2", ["A2", "A3"], "recover",
     "第一次进攻受阻。鲍威尔把球护住，克里斯蒂拉开，准备接应。"),
    (12000, "screen_and_pressure", "A3", ["A2", "A3", "D4"], "cut",
     "进攻时间只剩约3.5秒。克里斯蒂借掩护横移，史密斯依然紧跟。"),
    (13500, "contested_three", "A3", ["A3", "D3", "D4"], "shot",
     "克里斯蒂三分出手，面对卡佩拉正面封堵和史密斯侧后方追防。"),
]
CHAPTERS = [
    {"label": "突破分球", "title": "突破分球，外线防守迅速补上",
     "summary": "威廉姆斯突破后找到克里斯蒂，但史密斯已扑上来，接到球并不代表获得空位。"},
    {"label": "延续进攻", "title": "鲍威尔护住球，进攻得以延续",
     "summary": "近筐进攻受阻后，鲍威尔护住球权；克里斯蒂拉开位置，准备再次接应。"},
    {"label": "掩护横移", "title": "借掩护横移，追防仍未摆脱",
     "summary": "进攻时间只剩约3.5秒。克里斯蒂借鲍威尔掩护向中路横移，史密斯仍紧跟。"},
    {"label": "受扰出手", "title": "双人干扰，三分出手",
     "summary": "卡佩拉正面举手封堵，史密斯从侧后方追赶；克里斯蒂在双重干扰下出手三分。"},
]


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def milliseconds(seconds):
    return round(float(seconds) * 1000, 6)


def table_rows(text):
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells and cells[0] in IDS:
            yield cells


def visibility(note):
    if "离画" in note and "部分离画" not in note:
        return "offscreen"
    if any(word in note for word in ("遮挡", "部分", "裁切", "重叠")):
        return "occluded"
    if "未知" in note:
        return "unknown"
    return "visible"


def read_notes(path):
    text = path.read_text(encoding="utf-8")
    roster_section = text.split("## 2.", 1)[1].split("## 3.", 1)[0]
    roster = []
    for player_id, team_number, name, *_ in table_rows(roster_section):
        jersey = re.search(r"(\d+)号", team_number)
        if jersey is None:
            raise ValueError(f"Missing jersey for {player_id}")
        roster.append({"id": player_id, "name": name.split("（", 1)[0], "jersey": jersey[1]})
    if [player["id"] for player in roster] != IDS:
        raise ValueError("Expected the ten-player roster in analysis.md section 2")

    body = text.split("## 6.", 1)[1]
    parts = re.split(r"(?m)^\[(\d+(?:\.\d+)?)s\]\s*$", body)
    frames = []
    for seconds, section in zip(parts[1::2], parts[2::2]):
        source_ms = round(float(seconds) * 1000)
        players = []
        for cells in table_rows(section):
            player_id, action, position, note = cells[:4]
            players.append({"id": player_id, "court_position": position,
                            "action": action, "visibility": visibility(note),
                            "visibility_note": note})
        if [player["id"] for player in players] != IDS or source_ms not in STATES:
            raise ValueError(f"Unexpected player table or source time at {seconds}s")
        handler, shooter = STATES[source_ms]
        frame = {"source_ms": source_ms, "notes_source_ms": source_ms,
                 "state": {"ball_handler_id": handler, "shooter_id": shooter},
                 "players": players, "court_available": source_ms != 20000}
        # Do not carry the last annotated wide-shot layout into later footage.
        if source_ms == 15000:
            frame["valid_until_ms"] = 15000
        frames.append(frame)
    if [frame["source_ms"] for frame in frames] != list(STATES):
        raise ValueError("Expected all eleven documented source frames")
    return roster, frames


def build_data(manifest, roster, court_frames):
    freezes = manifest["freezes"]
    if len(freezes) != 4 or [freeze["id"] for freeze in freezes] != ["f1", "f2", "f3", "f4"]:
        raise ValueError("This preview adapter expects the approved four-freeze storyboard")
    fps = Fraction(manifest["fps_ratio"])
    source_duration = milliseconds(Fraction(manifest["source_frame_count"], 1) / fps)
    duration = milliseconds(Fraction(manifest["frame_count"], 1) / fps)
    segments = []
    source_cursor = output_cursor = 0.0
    keyframes = []
    by_notes = {frame["notes_source_ms"]: frame for frame in court_frames}
    for freeze, (notes_ms, event_type, actor, actors, icon, summary) in zip(freezes, EVENTS):
        source_ms = milliseconds(freeze["source_time_seconds"])
        start = milliseconds(freeze["output_start_seconds"])
        end = milliseconds(freeze["output_end_seconds"])
        if not (source_cursor <= source_ms and output_cursor <= start < end <= duration):
            raise ValueError("Invalid freeze timeline")
        segments.append({"type": "normal", "source_start_ms": source_cursor,
                         "source_end_ms": source_ms, "output_start_ms": output_cursor,
                         "output_end_ms": start})
        segments.append({"type": "freeze", "source_start_ms": source_ms,
                         "source_end_ms": source_ms, "output_start_ms": start,
                         "output_end_ms": end})
        source_cursor, output_cursor = source_ms, end
        court_frame = by_notes[notes_ms]
        court_frame["source_ms"] = source_ms
        state = dict(court_frame["state"], summary=summary)
        keyframes.append({"id": freeze["id"], "title": freeze["title"],
                          "chapter": CHAPTERS[len(keyframes)],
                          "source_ms": source_ms, "notes_source_ms": notes_ms,
                          "output_time_ms": start, "output_start_ms": start,
                          "output_end_ms": end, "players": copy.deepcopy(court_frame["players"]),
                          "event": {"type": event_type, "primary_actor_id": actor,
                                    "actor_ids": actors}, "state": state,
                          "visualization": {"focus_markers": [{"player_id": actor, "icon_id": icon}]}})
    segments.append({"type": "normal", "source_start_ms": source_cursor,
                     "source_end_ms": source_duration, "output_start_ms": output_cursor,
                     "output_end_ms": duration})
    for segment in segments:
        if segment["type"] == "normal":
            source_span = segment["source_end_ms"] - segment["source_start_ms"]
            output_span = segment["output_end_ms"] - segment["output_start_ms"]
            if abs(source_span - output_span) > .001:
                raise ValueError("Normal footage must preserve its original speed")
    outro = next(cue for cue in manifest["narration_cues"] if cue["id"] == "outro")
    return {
        "schema": "courtside-local-four-freeze-v1",
        "video": {"duration_ms": duration, "source_duration_ms": source_duration,
                  "width": manifest["width"], "height": manifest["height"],
                  "fps_ratio": manifest["fps_ratio"], "segments": segments},
        "roster": roster,
        "event_style_registry": {
            "pass": {"color": "#0091ff", "label": "接球 / PASS"},
            "recover": {"color": "#64dfbd", "label": "护球 / RECOVER"},
            "cut": {"color": "#0091ff", "label": "横移 / MOVE"},
            "shot": {"color": "#ffc66a", "label": "出手 / SHOT"},
        },
        "keyframes": keyframes,
        "court_keyframes": court_frames,
        "outro": {"output_time_ms": milliseconds(outro["start"]),
                  "title": "三分命中，分差只剩1分", "summary": "火箭 44 : 43 独行侠"},
        "provenance": {
            "render": manifest["video"], "notes": "analysis.md 第6节人工输入",
            "court_positions": "人工相邻帧的大致方位示意，不是精确球场投影或逐帧跟踪；notes_source_ms保留原笔记时点。",
            "roster": "analysis.md固定编号；A组和D4经用户核对，其余火箭球员由画面号码和名单对应。",
            "unknown_positions": "离画或未知位置隐藏；末段特写不延续此前十人布局。",
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render-dir", type=Path, default=DEFAULT_RENDER,
                        help="Directory containing the verified four-freeze render")
    args = parser.parse_args()
    render_dir = args.render_dir.resolve()
    manifest = json.loads((render_dir / "render-manifest.json").read_text())
    verification = json.loads((render_dir / "verification.json").read_text())
    checks = verification.get("checks", {})
    if verification.get("status") != "passed" or not checks or not all(value is True for value in checks.values()):
        raise ValueError("Only a render with passing verification may be installed")
    if not manifest.get("source_frames_retained") or manifest.get("frame_count", 0) <= 0:
        raise ValueError("Render manifest is incomplete")
    source_video = render_dir / manifest["video"]
    if source_video.parent != render_dir or not source_video.is_file():
        raise ValueError("Expected a local video filename in the render directory")
    if source_video.stat().st_size != verification["file_size_bytes"]:
        raise ValueError("Rendered file size differs from its verification report")
    if abs(manifest["duration_seconds"] - verification["duration_seconds"]) > .001:
        raise ValueError("Render and verification durations differ")
    roster, court_frames = read_notes(REPO / "analysis.md")
    data = build_data(manifest, roster, court_frames)
    serialized = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if str(REPO) in serialized or str(render_dir) in serialized:
        raise ValueError("Public data must not contain absolute local paths")
    assets = FRONTEND / "assets"
    data_dir = FRONTEND / "data"
    assets.mkdir(exist_ok=True)
    data_dir.mkdir(exist_ok=True)
    destination = assets / "highlights.mp4"
    source_hash = sha256(source_video)
    shutil.copy2(source_video, destination)
    copied_hash = sha256(destination)
    if source_hash != copied_hash:
        raise ValueError("Copied video hash mismatch")
    with Image.open(render_dir / "stills/f1-beat-1.jpg") as poster:
        poster.convert("RGB").save(assets / "highlights-poster.png")
    (data_dir / "highlights.json").write_text(serialized, encoding="utf-8")
    print(json.dumps({"status": "prepared", "video_sha256": copied_hash,
                      "copy_matches_render": True, "duration_ms": data["video"]["duration_ms"],
                      "segments": len(data["video"]["segments"]), "events": len(data["keyframes"]),
                      "court_keyframes": len(data["court_keyframes"])}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
