"""Boot the candidate and start the last three chapter finales for play.py."""
import argparse
from pathlib import Path

import drive
import scenes


def start(iso, out, chapter):
    game = drive.Game(out, iso, drive.saves(iso) / "world/ULJM054680000")
    try:
        for command in scenes.ending(scenes.ENDINGS[chapter - 1], 1):
            game.command(command)
        game.step(120)
        game.shot("start")
        game.run.save_state(out / "start.ppst")
    finally:
        game.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iso", type=Path, default=Path("build/sekai-atashi_en.iso"))
    parser.add_argument("--out", type=Path, default=Path("work/playtest/starts"))
    args = parser.parse_args()
    for chapter, name in enumerate(("desert", "snow", "chaos"), 2):
        start(args.iso.resolve(), args.out.resolve() / name, chapter)
