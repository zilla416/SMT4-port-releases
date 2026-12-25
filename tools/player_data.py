#!/usr/bin/env python3
# Copied from the SMT4-port repo (private), commit c0ca8c4c97bd, unchanged.
"""The four data files the SMT IV Vita port reads, made from your own decrypted dumps (kb/adr/0028; tested by tools/tests/test_player_data.py).

    python tools/player_data.py --game <your SMT IV (USA) dump: .3ds/.cci, .cia or .cxi, decrypted> --update <the v1.2.0 update, decrypted .cia>
                                [--out <folder>]

Writes into the out folder (default: smt4_vita_data next to the game dump):
  romfs.bin          the game's RomFS (tools/romfs_extract.py extract)
  romfs_update.bin   the update's RomFS (the same tool)
  icon.bin           the update's icon file (romfs_extract.py icon)
  ngword.bin         an NG word list of our own, nothing of Nintendo's (tools/system_archives.py)
Copy them to ux0:data/smt4/ on the Vita. Everything is checked before anything is written; on an error nothing stays behind (exit 2).
The files are game data: they stay on your PC and your Vita, and the script refuses to write them into this repo.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from tools import romfs_extract as rx   # noqa: E402
from tools import system_archives as sa   # noqa: E402

FILES = ("romfs.bin", "romfs_update.bin", "icon.bin", "ngword.bin")
GAME = "AMXE"   # the last four letters of the code a dump carries: Shin Megami Tensei IV, USA (db/facts/project.json: CTR-P-AMXE, the update CTR-U-AMXE)
OTHERS = {"BG4E": "Shin Megami Tensei IV: Apocalypse (USA)"}   # db/facts/project.json smt4a: CTR-P-BG4E


def right_game(path: Path, what: str) -> None:
	"""The port's program is the USA game's: another region's or another game's files would look right and not work."""
	code = rx.product_code(path)
	if code and code[-4:] != GAME:
		name = OTHERS.get(code[-4:]) or ("Shin Megami Tensei IV of another region" if code[-4:-1] == GAME[:3] else "another game")
		raise rx.DumpError(f"the {what} dump {path} is {name} ({code}). This port needs Shin Megami Tensei IV (USA), CTR-P-{GAME}, and its update 1.2.0, CTR-U-{GAME}")


def make(game: Path, update: Path, out: Path) -> dict:
	"""Checks both dumps, then writes the four files into out; returns each file's size."""
	for path, what in ((game, "game"), (update, "update")):
		if not path.is_file():
			raise rx.DumpError(f"the {what} dump {path} is not there")
	rx._outside_repo(out / FILES[0])
	rx.region(game)            # the game's RomFS is there (raises DumpError when not)
	rx.region(update)          # the update's too
	rx.icon_section(update)    # and the update's icon
	right_game(game, "game")
	right_game(update, "update")
	out.mkdir(parents=True, exist_ok=True)
	written = []
	try:
		rx.extract(game, out / "romfs.bin")
		written.append(out / "romfs.bin")
		rx.extract(update, out / "romfs_update.bin")
		written.append(out / "romfs_update.bin")
		rx.icon(update, out / "icon.bin")
		written.append(out / "icon.bin")
		written.append(out / "ngword.bin")
		sa.build(out)
	except BaseException:
		for p in written:
			p.unlink(missing_ok=True)
		raise
	return {name: (out / name).stat().st_size for name in FILES}


def main(argv=None) -> int:
	ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
	ap.add_argument("--game", required=True, type=Path)
	ap.add_argument("--update", required=True, type=Path)
	ap.add_argument("--out", type=Path)
	a = ap.parse_args(argv)
	out = a.out or a.game.resolve().parent / "smt4_vita_data"
	try:
		sizes = make(a.game, a.update, out)
	except (rx.DumpError, OSError) as error:
		print(f"player_data: {error}", file=sys.stderr)
		return 2
	for name, size in sizes.items():
		print(f"{name}: {size:,} bytes")
	print(f"done: copy the files in {out} to ux0:data/smt4/ on your Vita")
	return 0


if __name__ == "__main__":
	sys.exit(main())
