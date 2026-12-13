#!/usr/bin/env python3
# Copied from the SMT4-port repo (private), commit 5ee7dcc15a6a, unchanged.
"""The 3DS system data archives the game asks for, made by us (kb/adr/0008 update 2026-11-13): port/services.c serves them from the data folder.

    python tools/system_archives.py build --out <the port's data folder, outside this repo>

A 3DS keeps these on its internal storage; the Vita has none of them. Each is our own content, written as a level-3 RomFS image (tools/romfs_image.py),
so nothing of Nintendo's or of an emulator's is copied.
- `ngword.bin`, the NG word list (title 0x000400DB00010302: refs/azahar src/core/system_titles.cpp:531-535, facts only). The game reads
  `ngword:/<n>.txt` (decomp/smt4/src/_code/0035/FUN_0035edac.cpp:31) as a UTF-16 text stream. The layout, 17 language files and version.dat, each
  list UTF-16LE with its byte-order mark and one anchored pattern per line, is the one of the open-source replacement Azahar carries
  (refs/azahar externals/open_source_archives, facts only). Our list has one pattern of our own that no name a player can type matches.
"""
from __future__ import annotations

import argparse
import struct
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from tools import romfs_image as ri   # noqa: E402

NGWORD_IMAGE = "ngword.bin"
NGWORD_LANGUAGES = 17            # 0.txt .. 16.txt: the replacement's layout (externals/open_source_archives, facts only)
NGWORD_VERSION = 0x12            # its version.dat; what the game checks of it is TO_VERIFY
NGWORD_PATTERN = "^smt4portnone$"   # NEW: our own pattern, 12 letters: no name of at most 8 characters matches it


def ngword_tree(root):
	root = Path(root)
	text = "﻿" + NGWORD_PATTERN + "\n"
	for i in range(NGWORD_LANGUAGES):
		(root / f"{i}.txt").write_bytes(text.encode("utf-16-le"))
	(root / "version.dat").write_bytes(struct.pack("<I", NGWORD_VERSION))


def build(out_dir):
	out = Path(out_dir)
	resolved = out.resolve()
	if resolved == REPO or REPO in resolved.parents:
		raise SystemExit(f"refused: {out} is inside the repo (the port's data folder lives outside it)")
	with tempfile.TemporaryDirectory() as tmp:
		ngword_tree(tmp)
		image = ri.build_image(Path(tmp))
	out.mkdir(parents=True, exist_ok=True)
	(out / NGWORD_IMAGE).write_bytes(image)
	return {NGWORD_IMAGE: len(image)}


def main(argv=None):
	ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
	sub = ap.add_subparsers(dest="cmd", required=True)
	b = sub.add_parser("build")
	b.add_argument("--out", required=True)
	args = ap.parse_args(argv)
	print(build(args.out))
	return 0


if __name__ == "__main__":
	sys.exit(main())
