"""Copy the reviewed source stills for the standalone parallel-world design."""
from pathlib import Path
import shutil

FRONTEND = Path(__file__).resolve().parent
SOURCE = FRONTEND.parent.parent / "artifacts/keyframe-selection-2026-12-05/selected"
FRAMES = {"K2-02.800s.png": "catch.png", "K6-11.750s.png": "screen.png"}


def main():
    missing = [str(SOURCE / name) for name in FRAMES if not (SOURCE / name).is_file()]
    if missing:
        raise SystemExit("Missing source stills:\n" + "\n".join(missing))
    destination = FRONTEND / "assets/parallel-world"
    destination.mkdir(parents=True, exist_ok=True)
    for source, target in FRAMES.items():
        shutil.copy2(SOURCE / source, destination / target)
    print("Prepared two unmodified source stills for /parallel-world.html")


if __name__ == "__main__":
    main()
