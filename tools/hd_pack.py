#!/usr/bin/env python3
# Copied from the SMT4-port repo (private), commit 8d542feeb821, unchanged.
"""A Citra/Azahar HD texture pack, converted for the SMT IV Vita port on the player's PC (PLAN.md H1, kb/features/hd-textures.md).

    python tools/hd_pack.py --pack <pack.zip> [--pack <another.zip> ...] [--out <folder>]

Each picture named `tex1_<width>x<height>_<hash>_<format>.png` (or `..._mip0.png`; the name form: refs/azahar
src/video_core/custom_textures/custom_tex_manager.cpp:163) becomes `<hash>.dds` in the out folder (default: `textures` next to the
first pack): DXT5, at twice the original texture's size when the picture is at least that big, else at the original size (the user's
choice, 2026-12-13: "2x, compressed (Recommended)"). Later packs win for the same hash (a button-layout pack after the main pack).
index.bin lists what was written: "SMT4HD1\\0", a u32 count, then per file a u64 hash, a u16 width and a u16 height, sorted by hash.
Each picture is stored bottom row first, as the renderer keeps game textures. Copy the folder to ux0:data/smt4/textures/ on the Vita.

The packs are art made from the game's: they stay on your PC and your Vita; the tool refuses to write into this repo. Needs Pillow 11.2 or
newer (its DDS writer encodes DXT5). NEW: no human-made example.
"""
from __future__ import annotations

import argparse
import io
import re
import struct
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageFilter

REPO = Path(__file__).resolve().parents[1]
NAME = re.compile(r"(?:^|/)tex1_(\d+)x(\d+)_([0-9A-Fa-f]{16})_(\d+)(?:_mip(\d+))?\.png$")
INDEX_MAGIC = b"SMT4HD1\0"


class PackError(Exception):
	pass


def target_size(w: int, h: int, pw: int, ph: int) -> tuple[int, int]:
	"""2x the original when the picture has the pixels for it, else the original size."""
	return (2 * w, 2 * h) if pw >= 2 * w and ph >= 2 * h else (w, h)


def shrink(im: Image.Image, size: tuple[int, int]) -> Image.Image:
	"""The average of what lies under each point, colours by how solid they are. Not Lanczos, as until 2026-12-27: it overshoots beside an edge, and every letter had a faint second outline (the
	user's pictures). A point with nothing under it gets the colour beside it: DXT5 packs 4 x 4 points with two colours between them, and black ones that nobody sees darken the letter's edge."""
	seen = im.convert("RGBa").resize(size, Image.BOX)
	near = Image.merge("RGBa", [c.filter(ImageFilter.BoxBlur(3)) for c in seen.split()]).convert("RGBA")
	out, solid = seen.convert("RGBA"), seen.split()[3]
	near.putalpha(0)
	return Image.composite(out, near, solid.point(lambda v: 255 if v else 0))


def collect(packs: list[Path]) -> tuple[dict, int]:
	"""hash -> (pack, member, w, h): later packs win. Also the count of members skipped."""
	chosen, skipped = {}, 0
	for pack in packs:
		if not pack.is_file():
			raise PackError(f"{pack} is not there")
		if not zipfile.is_zipfile(pack):
			raise PackError(f"{pack} is not a zip")
		with zipfile.ZipFile(pack) as z:
			for name in z.namelist():
				m = NAME.search(name)
				if not m or (m.group(5) is not None and int(m.group(5)) > 0):
					skipped += 0 if name.endswith("/") else 1
					continue
				chosen[int(m.group(3), 16)] = (pack, name, int(m.group(1)), int(m.group(2)))
	return chosen, skipped


def convert(packs: list[Path], out: Path) -> tuple[int, int]:
	resolved = out.resolve()
	if resolved == REPO or REPO in resolved.parents:
		raise PackError(f"refused: {out} is inside the repo (the pack is art made from the game's)")
	chosen, skipped = collect(packs)
	out.mkdir(parents=True, exist_ok=True)
	index = []
	open_zips = {}
	try:
		for hv in sorted(chosen):
			pack, name, w, h = chosen[hv]
			z = open_zips.get(pack) or open_zips.setdefault(pack, zipfile.ZipFile(pack))
			im = Image.open(io.BytesIO(z.read(name))).convert("RGBA")
			tw, th = target_size(w, h, im.width, im.height)
			if im.size != (tw, th):
				im = shrink(im, (tw, th))
			im = im.transpose(Image.FLIP_TOP_BOTTOM)   # the renderer keeps game textures bottom row first, as the 3DS (the user's Vita pictures, 2026-12-13)
			im.save(out / f"{hv:016x}.dds", "DDS", pixel_format="DXT5")
			index.append((hv, tw, th))
	finally:
		for z in open_zips.values():
			z.close()
	data = INDEX_MAGIC + struct.pack("<I", len(index)) + b"".join(struct.pack("<QHH", *e) for e in index)
	(out / "index.bin").write_bytes(data)
	return len(index), skipped


def main(argv=None) -> int:
	ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
	ap.add_argument("--pack", action="append", required=True, type=Path)
	ap.add_argument("--out", type=Path)
	a = ap.parse_args(argv)
	out = a.out or a.pack[0].resolve().parent / "textures"   # copied whole into ux0:data/smt4/
	try:
		written, skipped = convert(a.pack, out)
	except (PackError, OSError, zipfile.BadZipFile) as error:
		print(f"hd_pack: {error}", file=sys.stderr)
		return 2
	print(f"{written} textures written, {skipped} files skipped (not a pack picture, or a mip level above 0)")
	print(f"done: copy the folder {out} into ux0:data/smt4/ on your Vita (it becomes ux0:data/smt4/textures)")
	return 0


if __name__ == "__main__":
	sys.exit(main())
