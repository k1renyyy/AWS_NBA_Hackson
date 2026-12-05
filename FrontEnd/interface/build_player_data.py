"""Build the local player panel snapshot from repository CSVs (no network needed)."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'Data/statistics'
OUTPUT = Path(__file__).parent / 'data/players.json'
METRICS = [('PTS', '得分', '分 / 场'), ('REB', '篮板', '个 / 场'), ('AST', '助攻', '次 / 场'),
           ('SHOT_LVG', '投篮影响', '影响力值'), ('CREATION_LVG', '创造机会', '影响力值'), ('DEF_LVG', '防守影响', '影响力值')]
# Display positions are roster metadata, not inferred from statistical performance.
POSITIONS = {
 '1642843': 'F', '1629655': 'F-C', '1630230': 'F', '1631108': 'G', '1629023': 'F',
 '1630314': 'G', '1642948': 'G', '1628963': 'F-C', '203114': 'F', '202691': 'G',
 '203939': 'F-C', '1628997': 'F', '201142': 'F', '1630578': 'C', '1641708': 'G-F',
 '1631095': 'F', '1642263': 'G', '1631106': 'F', '203991': 'C', '1629006': 'G',
}
def read(name):
    with (SOURCE / f'{name}_2025-26_regular_season.csv').open(encoding='utf-8-sig') as handle:
        return list(csv.DictReader(handle))

def build():
    impact = read('win_impact')
    gravity = {r['PLAYERID']: r for r in read('player_gravity')}
    shots = {r['PLAYERID']: r for r in read('shot_difficulty')}
    populations = {key: [float(r[key]) for r in impact if r[key] != ''] for key, _, _ in METRICS}
    players = []
    for row in impact:
        team = Path(row['lightLogo']).name.split('_')[0]
        if team not in ('DAL', 'HOU'):
            continue
        metrics = []
        for key, label, unit in METRICS:
            value = float(row[key]) if row[key] != '' else None
            population = populations[key]
            percentile = None if value is None else round(100 * (sum(v < value for v in population) + .5 * sum(v == value for v in population)) / len(population), 1)
            metrics.append(dict(key=key, label=label, unit=unit, value=value, percentile=percentile, sample=len(population)))
        player_id = row['PLAYERID']
        shot = shots.get(player_id, {})
        grav = gravity.get(player_id, {})
        players.append(dict(id=player_id, name=f"{row['FIRSTNAME']}·{row['LASTNAME']}", team=team,
                            position=POSITIONS.get(player_id, '—'), avatar=f'./assets/players/{player_id}.png',
                            avatarSource=row['AVATAR'],
                            games=int(row['GP']), minutes=float(row['MP']), metrics=metrics,
                            gravity=float(grav['OVERALL_GRAV']) if grav else None,
                            fg=float(shot['FGPCT']) if shot else None,
                            aboveExpected=float(shot['FGPCTABOVEEXPECTED']) if shot else None))
    assert len({p['id'] for p in players}) == len(players)
    result = dict(season='2025–26', seasonType='常规赛', population=len(impact),
                  sources=[f'Data/statistics/{name}_2025-26_regular_season.csv' for name in ('win_impact', 'player_gravity', 'shot_difficulty')],
                  players=players)
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(f'Built {len(players)} players; reference population: {len(impact)}')

if __name__ == '__main__':
    build()
