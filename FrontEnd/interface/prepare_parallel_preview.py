"""Install source stills and locally verified narrated parallel-world clips."""
import hashlib
import json
from pathlib import Path
import shutil

FRONTEND = Path(__file__).resolve().parent
SOURCE = FRONTEND.parent.parent / "artifacts/keyframe-selection-2026-12-05/selected"
FRAMES = {"K2-02.800s.png": "catch.png", "K6-11.750s.png": "screen.png"}
RENDER = FRONTEND.parent.parent / "artifacts/parallel-world-video-v1"


def main():
    missing = [str(SOURCE / name) for name in FRAMES if not (SOURCE / name).is_file()]
    if missing:
        raise SystemExit("Missing source stills:\n" + "\n".join(missing))
    destination = FRONTEND / "assets/parallel-world"
    destination.mkdir(parents=True, exist_ok=True)
    for source, target in FRAMES.items():
        shutil.copy2(SOURCE / source, destination / target)
    verification = RENDER / 'verification.json'
    if not verification.is_file():
        raise SystemExit('Stills prepared; missing verified narrated clips. Run local media verification first.')
    result = json.loads(verification.read_text())
    if not result.get('passed'):
        raise SystemExit('Narrated clips have not passed media verification')
    for name in ('screen', 'catch'):
        media = RENDER / f'{name}-explained.mp4'
        if hashlib.sha256(media.read_bytes()).hexdigest() != result['clips'][name]['sha256']:
            raise SystemExit(f'Verified video hash mismatch: {name}')
    for name in ('screen', 'catch'):
        shutil.copy2(RENDER / f'{name}-explained.mp4', destination / f'{name}-explained.mp4')
    print("Prepared two source stills and two verified narrated videos for the parallel-world section")


if __name__ == "__main__":
    main()
