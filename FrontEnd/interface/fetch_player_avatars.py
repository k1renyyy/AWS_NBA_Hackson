"""Download official NBA headshots so the deployed roster has no image hotlinks."""
import json
import struct
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def fetch(player):
    player_id = player['id']
    if not player_id.isdigit():
        raise ValueError('Invalid player ID')
    target = ROOT / 'assets/players' / f'{player_id}.png'
    url = f'https://cdn.nba.com/headshots/nba/latest/260x190/{player_id}.png'
    result = subprocess.run(['curl', '--fail', '--silent', '--show-error', '--location',
                             '--retry', '2', '--max-time', '30', url], check=True, capture_output=True)
    payload = result.stdout
    if payload[:8] != b'\x89PNG\r\n\x1a\n' or len(payload) < 24:
        raise ValueError(f'{player_id}: expected PNG')
    width, height = struct.unpack('>II', payload[16:24])
    if not width or not height:
        raise ValueError(f'{player_id}: invalid dimensions')
    target.write_bytes(payload)
    return f'{player_id}: {width}x{height}, {len(payload)} bytes'

if __name__ == '__main__':
    players = json.loads((ROOT / 'data/players.json').read_text())['players']
    (ROOT / 'assets/players').mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for result in pool.map(fetch, players):
            print(result)
