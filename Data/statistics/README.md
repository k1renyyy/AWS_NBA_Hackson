# NBA Inside the Game · 2025–26 常规赛

运行 `python scripts/fetch_inside_the_game.py` 会从 [NBA 中国站深度赛场](https://china.nba.cn/inside-the-game)当前公开接口重新生成本目录的三份 CSV。脚本先读取网站公布的赛季列表，确认 `2025-26` / `Regular Season` 可用，再读取三个完整榜单；网站只在前端将返回结果每 20 行分页，CSV 保留接口返回的全部行。

| 文件 | 页面 | 行数（本次抓取） | 数据类型 |
| --- | --- | ---: | --- |
| `shot_difficulty_2025-26_regular_season.csv` | [投篮难度](https://china.nba.cn/inside-the-game/shot-difficulty) | 125 | 预期命中率、实际命中率、高于预期值、两分/三分预期命中率、防守者距离和防守压力等 |
| `player_gravity_2025-26_regular_season.csv` | [球员引力](https://china.nba.cn/inside-the-game/player-gravity) | 234 | 总引力、持球/无球引力、出场和场均基础数据 |
| `win_impact_2025-26_regular_season.csv` | [胜率影响力](https://china.nba.cn/inside-the-game/win-impact) | 261 | 总影响力、进攻/防守、投篮、创造机会、篮板和失误影响力等 |

CSV 使用 UTF-8 BOM 编码，便于直接用 Excel 打开。每行增加 `SEASON` 和 `SEASON_TYPE`；其余列保留网站接口原始字段名及数值，不把小数比例转换成显示百分数。`PLAYERID` 可用于跨表关联。三张表的球员覆盖范围由网站决定，缺席一张表不代表该球员的指标为零。
