#!/usr/bin/env python3
# Copied from the SMT4-port repo (private), commit c0ca8c4c97bd, unchanged.
"""The level-3 RomFS straight out of a decrypted dump (kb/adr/0008): the bytes the game reads, which port/services.c serves as `romfs.bin`.

    python tools/romfs_extract.py info --from <a decrypted .cci, .cia or .cxi>
    python tools/romfs_extract.py extract --from <the dump> --out <a file outside this repo>
    python tools/romfs_extract.py icon --from <the update's decrypted .cia> --out <a file outside this repo, served as icon.bin>

The user's request (2026-11-13): instead of Azahar's "Dump RomFS", read it from the decrypted dump on this PC. The program's NCCH is the file itself,
a cartridge's first partition with an NCCH (NCSD), or a CIA's content 0, found with the decomp's own loader (decomp/smt4/tools/n3ds.py). The NCCH's
RomFS region (header words 0x1B0 and 0x1B4, in content units; the no-crypto flag, bit 2 of 0x18F: refs/azahar src/core/file_sys/ncch_container.h,
GPL, read for these facts only) starts with an IVFC wrapper. The game is handed the region from 0x1000 to its end (ncch_container.cpp:642-643):
level 3, the file system, then the hash levels. That is what this tool writes, byte for byte.
No cryptography: an encrypted NCCH is refused. The output is game data: the tool refuses to write it into this repo, and only sizes are printed.

icon (2026-12-09, the Vita run away12b): the SDK also opens the ExeFS file "icon" (an SMDH) through the RomFS archive (decomp FUN_0035511c.cpp,
FUN_0035633c.cpp). The ExeFS sits at NCCH header words 0x1A0 and 0x1A4, its 0x200-byte table holds up to 10 entries of an 8-byte name, an offset
and a size, the data from 0x200 on (decomp/smt4/tools/n3ds.py _ncch_program). With an update, Azahar serves the update's icon (refs/azahar
src/core/loader/ncch.cpp:347-348, 384-395), so give this command the update's dump. An SMDH starts with "SMDH" and has at least 0x36C0 bytes
(refs/azahar src/core/loader/smdh.cpp:14-22, smdh.h:121).
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "decomp" / "smt4" / "tools"))
import n3ds   # noqa: E402  the decomp's own loader (read only)

LEVEL3 = 0x1000        # where the game's RomFS data starts in the region: ncch_container.cpp:642
HEADER = 0x28          # a level-3 header: ten words, the first its own size (refs/libctru include/3ds/romfs.h:11-23)
CHUNK = 1 << 22
SMDH_SIZE = 0x36C0     # refs/azahar src/core/loader/smdh.h:121


class DumpError(Exception):
	pass


def _ncch(handle, path):
	"""(file offset, size) of the program's NCCH in a dump."""
	handle.seek(0, 2)
	file_size = handle.tell()
	handle.seek(0)
	head = handle.read(0x200)
	if len(head) >= 0x20 and head[0:4] == b"\x20\x20\x00\x00" and head[8:12] == b"\x00\x0a\x00\x00":   # a CIA (n3ds.py open_program)
		try:
			return n3ds._cia_content(handle, head, file_size, path)
		except n3ds.ImageError as error:
			raise DumpError(str(error)) from error
	if head[0x100:0x104] == b"NCCH":
		return 0, file_size
	if head[0x100:0x104] == b"NCSD":
		unit = 1 << (9 + head[0x18E])   # n3ds.py open_program
		for index in range(8):
			offset, size = struct.unpack_from("<II", head, 0x120 + index * 8)
			if not size or (offset + size) * unit > file_size:
				continue
			handle.seek(offset * unit + 0x100)
			if handle.read(4) == b"NCCH":
				return offset * unit, size * unit
		raise DumpError(f"{path}: no NCCH partition in this cartridge image")
	raise DumpError(f"{path}: not an NCCH, a cartridge image or a CIA")


def region(path):
	"""(file offset, bytes) of what the game reads as its RomFS: the NCCH's RomFS region from 0x1000 to its end, checked."""
	with open(path, "rb") as handle:
		base, size = _ncch(handle, path)
		handle.seek(base)
		h = handle.read(0x200)
		if len(h) < 0x200 or h[0x100:0x104] != b"NCCH":
			raise DumpError(f"{path}: not an NCCH")
		version = struct.unpack_from("<H", h, 0x112)[0]
		unit = 1 if version == 1 else 0x200 << h[0x18E]   # n3ds.py _ncch_program
		if not h[0x18F] & 0x4:
			raise DumpError(f"{path}: this NCCH is encrypted (decrypt the dump first; this tool does no cryptography)")
		offset, length = (n * unit for n in struct.unpack_from("<II", h, 0x1B0))
		if h[0x18F] & 0x2 or not length:
			raise DumpError(f"{path}: this NCCH has no RomFS")
		if offset + length > size or length <= LEVEL3 + HEADER:
			raise DumpError(f"{path}: the RomFS region does not fit its NCCH")
		handle.seek(base + offset)
		if handle.read(4) != b"IVFC":
			raise DumpError(f"{path}: the RomFS region does not start with the IVFC magic")
		handle.seek(base + offset + LEVEL3)
		words = struct.unpack("<10I", handle.read(HEADER))
		body = length - LEVEL3
		if words[0] != HEADER or any(w % 4 for w in words[1::2]) or not all(words[i] + words[i + 1] <= body for i in range(1, 9, 2)) or words[9] > body:
			raise DumpError(f"{path}: the data at 0x1000 in the RomFS region is not a level-3 header")
		return base + offset + LEVEL3, body


def _header(handle, path, base):
	"""The NCCH header at base, checked: present and not encrypted; and its content unit."""
	handle.seek(base)
	h = handle.read(0x200)
	if len(h) < 0x200 or h[0x100:0x104] != b"NCCH":
		raise DumpError(f"{path}: not an NCCH")
	if not h[0x18F] & 0x4:
		raise DumpError(f"{path}: this NCCH is encrypted (decrypt the dump first; this tool does no cryptography)")
	version = struct.unpack_from("<H", h, 0x112)[0]
	return h, 1 if version == 1 else 0x200 << h[0x18E]   # n3ds.py _ncch_program


def product_code(path):
	"""What the dump calls itself, e.g. "CTR-P-AMXE": 16 bytes at 0x150 of its NCCH header (refs/azahar src/core/file_sys/ncch_container.h product_code); "" when it says nothing."""
	with open(path, "rb") as handle:
		base, _size = _ncch(handle, path)
		h, _unit = _header(handle, path, base)
	return h[0x150:0x160].split(b"\0")[0].decode("ascii", "replace").strip()


def icon_section(path):
	"""(file offset, bytes) of the ExeFS file "icon", checked to be an SMDH."""
	with open(path, "rb") as handle:
		base, size = _ncch(handle, path)
		h, unit = _header(handle, path, base)
		offset, length = (n * unit for n in struct.unpack_from("<II", h, 0x1A0))
		if not length:
			raise DumpError(f"{path}: this NCCH has no ExeFS")
		if offset + length > size or length < 0x200:
			raise DumpError(f"{path}: the ExeFS does not fit its NCCH")
		handle.seek(base + offset)
		table = handle.read(0x200)
		for index in range(10):
			name, at, bytes_ = struct.unpack_from("<8sII", table, index * 16)
			if name.rstrip(b"\0") == b"icon":
				break
		else:
			raise DumpError(f"{path}: the ExeFS has no icon")
		if 0x200 + at + bytes_ > length:
			raise DumpError(f"{path}: the ExeFS icon runs past the ExeFS end")
		handle.seek(base + offset + 0x200 + at)
		if bytes_ < SMDH_SIZE or handle.read(4) != b"SMDH":
			raise DumpError(f"{path}: the ExeFS icon is not an SMDH")
		return base + offset + 0x200 + at, bytes_


def _outside_repo(out):
	out = Path(out)
	resolved = out.resolve()
	if resolved == REPO or REPO in resolved.parents:
		raise DumpError(f"refused: {out} is inside the repo (game data)")
	return out


def icon(path, out):
	out = _outside_repo(out)
	at, length = icon_section(path)
	with open(path, "rb") as src:
		src.seek(at)
		blob = src.read(length)
	if len(blob) != length:
		raise DumpError(f"{path}: the file ends inside its icon")
	out.parent.mkdir(parents=True, exist_ok=True)
	out.write_bytes(blob)
	return {"offset": at, "bytes": length}


def info(path):
	at, length = region(path)
	return {"offset": at, "bytes": length}


def extract(path, out):
	out = Path(out)
	resolved = out.resolve()
	if resolved == REPO or REPO in resolved.parents:
		raise DumpError(f"refused: {out} is inside the repo (game data)")
	at, length = region(path)
	out.parent.mkdir(parents=True, exist_ok=True)
	with open(path, "rb") as src, open(out, "wb") as dst:
		src.seek(at)
		left = length
		while left:
			chunk = src.read(min(CHUNK, left))
			if not chunk:
				raise DumpError(f"{path}: the file ends inside its RomFS")
			dst.write(chunk)
			left -= len(chunk)
	return {"offset": at, "bytes": length}


def main(argv=None):
	ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
	sub = ap.add_subparsers(dest="cmd", required=True)
	i = sub.add_parser("info")
	i.add_argument("--from", dest="src", required=True)
	e = sub.add_parser("extract")
	e.add_argument("--from", dest="src", required=True)
	e.add_argument("--out", required=True)
	c = sub.add_parser("icon")
	c.add_argument("--from", dest="src", required=True)
	c.add_argument("--out", required=True)
	args = ap.parse_args(argv)
	try:
		got = info(args.src) if args.cmd == "info" else extract(args.src, args.out) if args.cmd == "extract" else icon(args.src, args.out)
	except DumpError as error:
		print(f"refused: {error}", file=sys.stderr)
		return 1
	print(json.dumps(got))
	return 0


if __name__ == "__main__":
	sys.exit(main())
