#!/usr/bin/env python3
"""Export NBA China Inside the Game player tables for 2025-26 regular season.

Run from anywhere: python scripts/fetch_inside_the_game.py
The three CSVs are written to Data/statistics under this repository.
"""

import csv
import json
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


SEASON = "2025-26"
SEASON_TYPE = "Regular Season"
BASE_URL = "https://api.nba.cn/nba-web/api/web/inside/season/"
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "Data" / "statistics"
HEADERS = {
    "Accept": "application/json",
    "Referer": "https://china.nba.cn/inside-the-game",
    "User-Agent": "Mozilla/5.0 (compatible; NBAInsideTheGameCSV/1.0)",
}
TABLES = (
    ("shotDifficulty", "shots", "shot_difficulty_2025-26_regular_season.csv"),
    ("playerGravity", "players", "player_gravity_2025-26_regular_season.csv"),
    ("playerLeverage", "players", "win_impact_2025-26_regular_season.csv"),
)


def fetch_json(endpoint: str, params: dict[str, str] | None = None) -> object:
    url = BASE_URL + endpoint
    if params:
        url += "?" + urlencode(params)
    request = Request(url, headers=HEADERS)
    for attempt in range(3):
        try:
            with urlopen(request, timeout=30) as response:
                payload = json.load(response)
            break
        except HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise RuntimeError(f"HTTP {exc.code}: {url}") from exc
        except (URLError, TimeoutError) as exc:
            if attempt == 2:
                raise RuntimeError(f"Cannot fetch {url}: {exc}") from exc
        time.sleep(2 ** attempt)
    if not isinstance(payload, dict) or payload.get("code") != 0:
        raise RuntimeError(f"Unexpected API response from {url}: {payload!r}")
    return payload.get("data")


def fetch_tables() -> list[tuple[str, list[dict[str, object]]]]:
    seasons = fetch_json("year")
    if not isinstance(seasons, list) or not any(
        isinstance(item, dict)
        and item.get("season") == SEASON
        and item.get("seasonType") == SEASON_TYPE
        for item in seasons
    ):
        raise RuntimeError(f"Site does not list {SEASON} {SEASON_TYPE}")

    result = []
    for endpoint, row_key, filename in TABLES:
        data = fetch_json(endpoint, {"season": SEASON, "seasonType": SEASON_TYPE})
        rows = data.get(row_key) if isinstance(data, dict) else None
        if not isinstance(rows, list) or not rows or not all(isinstance(row, dict) for row in rows):
            raise RuntimeError(f"{endpoint}: missing or empty {row_key} table")
        if any(not row.get("PLAYERID") for row in rows):
            raise RuntimeError(f"{endpoint}: row missing PLAYERID")
        result.append((filename, rows))
        time.sleep(0.5)
    return result


def write_tables(tables: list[tuple[str, list[dict[str, object]]]]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    pending = []
    try:
        for filename, rows in tables:
            fields = list(dict.fromkeys(key for row in rows for key in row))
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8-sig", newline="", dir=OUTPUT_DIR,
                prefix=".nba_", suffix=".csv", delete=False,
            ) as handle:
                temp_path = Path(handle.name)
                pending.append((temp_path, OUTPUT_DIR / filename))
                writer = csv.DictWriter(handle, fieldnames=["SEASON", "SEASON_TYPE", *fields])
                writer.writeheader()
                for row in rows:
                    writer.writerow({"SEASON": SEASON, "SEASON_TYPE": SEASON_TYPE, **row})
        for temp_path, destination in pending:
            temp_path.replace(destination)
    finally:
        for temp_path, _ in pending:
            temp_path.unlink(missing_ok=True)


def main() -> int:
    try:
        tables = fetch_tables()
        write_tables(tables)
    except (RuntimeError, OSError, ValueError) as exc:
        print(f"Export failed: {exc}", file=sys.stderr)
        return 1
    for filename, rows in tables:
        print(f"{OUTPUT_DIR / filename}: {len(rows)} rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
