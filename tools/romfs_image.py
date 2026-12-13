#!/usr/bin/env python3
# Copied from the SMT4-port repo (private), commit 5ee7dcc15a6a, unchanged.
"""A level-3 RomFS image from a folder of files (kb/adr/0008): what port/services.c serves as `romfs.bin`, made from the folder Azahar's
"Dump RomFS" writes (refs/azahar src/citra_qt/citra_qt.cpp:2339-2375, src/core/file_sys/layered_fs.cpp:597-604).

    python tools/romfs_image.py build --from <the dumped folder> --out <a file outside this repo>

The format follows refs/libctru (zlib) include/3ds/romfs.h:11-47 and source/romfs_dev.c:41, :359-400, the reader the tests model: a 0x28-byte header,
the directory hash table, the directory table, the file hash table, the file table, then the file data. Names are UTF-16, entries 4-byte aligned.
Our choices: entries and siblings in sorted name order (the same folder gives the same bytes), one hash bucket per entry, file data on 16 bytes.
The image is game data: the command refuses to write it into this repo. The player's dump never leaves the player's PC.
"""
from __future__ import annotations

import argparse
import io
import struct
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
HEADER = 0x28          # ten words (romfs.h:11-23)
NONE = 0xFFFFFFFF      # romfs_dev.c:41
DATA_ALIGN = 16        # our choice
CHUNK = 1 << 20


def calc_hash(parent, units, total):
	"""calcHash (romfs_dev.c:359-369): the parent directory's offset and the name's UTF-16 units."""
	h = parent ^ 123456789
	for c in units:
		h = ((h >> 5) | (h << 27)) & 0xFFFFFFFF
		h ^= c
	return h % total


def units(name):
	b = name.encode("utf-16-le")
	return struct.unpack(f"<{len(b) // 2}H", b)


def pad4(n):
	return (n + 3) & ~3


def align(n, a):
	return (n + a - 1) // a * a


def layout(root):
	"""Directories and files with their table offsets, in sorted depth-first order. Each directory: [path, name, parent index, child dirs, files]."""
	dirs, files = [], []

	def visit(path, name, parent):
		me = len(dirs)
		dirs.append({"path": path, "name": name, "parent": parent, "dirs": [], "files": []})
		children = sorted(path.iterdir(), key=lambda p: p.name)
		for p in children:
			if p.is_file():
				dirs[me]["files"].append(len(files))
				files.append({"path": p, "name": p.name, "parent": me, "size": p.stat().st_size})
		for p in children:
			if p.is_dir():
				dirs[me]["dirs"].append(visit(p, p.name, me))
		return me

	visit(Path(root), "", 0)
	at = 0
	for d in dirs:
		d["off"] = at
		at += 24 + pad4(2 * len(units(d["name"])))
	dir_bytes = at
	at = 0
	for f in files:
		f["off"] = at
		at += 32 + pad4(2 * len(units(f["name"])))
	file_bytes = at
	data = 0
	for f in files:
		data = align(data, DATA_ALIGN)
		f["data"] = data
		data += f["size"]
	return dirs, files, dir_bytes, file_bytes


def hash_table(entries, parent_off, buckets):
	"""Bucket heads, and each entry's next in its chain (prepended: a chain lists later entries first)."""
	heads, nxt = [NONE] * buckets, {}
	for i, e in enumerate(entries):
		h = calc_hash(parent_off(e), units(e["name"]), buckets)
		nxt[i], heads[h] = heads[h], e["off"]
	return heads, nxt


def write_image(root, out):
	dirs, files, dir_bytes, file_bytes = layout(root)
	dir_buckets, file_buckets = max(1, len(dirs)), max(1, len(files))
	dh = HEADER
	dt = dh + 4 * dir_buckets
	fh = dt + dir_bytes
	ft = fh + 4 * file_buckets
	fd = align(ft + file_bytes, DATA_ALIGN)
	out.write(struct.pack("<10I", HEADER, dh, 4 * dir_buckets, dt, dir_bytes, fh, 4 * file_buckets, ft, file_bytes, fd))
	dheads, dnext = hash_table(dirs, lambda d: dirs[d["parent"]]["off"], dir_buckets)
	out.write(struct.pack(f"<{dir_buckets}I", *dheads))
	for i, d in enumerate(dirs):
		name = d["name"].encode("utf-16-le")
		sib = NONE
		siblings = dirs[d["parent"]]["dirs"] if i else []
		if i in siblings and siblings.index(i) + 1 < len(siblings):
			sib = dirs[siblings[siblings.index(i) + 1]]["off"]
		child = dirs[d["dirs"][0]]["off"] if d["dirs"] else NONE
		first_file = files[d["files"][0]]["off"] if d["files"] else NONE
		out.write(struct.pack("<6I", dirs[d["parent"]]["off"], sib, child, first_file, dnext[i], len(name)) + name + b"\0" * (pad4(len(name)) - len(name)))
	fheads, fnext = hash_table(files, lambda f: dirs[f["parent"]]["off"], file_buckets)
	out.write(struct.pack(f"<{file_buckets}I", *fheads))
	for i, f in enumerate(files):
		name = f["name"].encode("utf-16-le")
		siblings = dirs[f["parent"]]["files"]
		k = siblings.index(i)
		sib = files[siblings[k + 1]]["off"] if k + 1 < len(siblings) else NONE
		out.write(struct.pack("<2I2Q2I", dirs[f["parent"]]["off"], sib, f["data"], f["size"], fnext[i], len(name)) + name + b"\0" * (pad4(len(name)) - len(name)))
	out.write(b"\0" * (fd - (ft + file_bytes)))
	at = 0
	for f in files:
		out.write(b"\0" * (f["data"] - at))
		with open(f["path"], "rb") as src:
			left = f["size"]
			while left:
				block = src.read(min(CHUNK, left))
				if not block:
					raise IOError(f"{f['path']} got shorter while it was read")
				out.write(block)
				left -= len(block)
		at = f["data"] + f["size"]
	return {"directories": len(dirs), "files": len(files), "data_offset": fd, "bytes": fd + at}


def build_image(root):
	buf = io.BytesIO()
	write_image(Path(root), buf)
	return buf.getvalue()


def main(argv=None):
	ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
	sub = ap.add_subparsers(dest="cmd", required=True)
	b = sub.add_parser("build")
	b.add_argument("--from", dest="src", required=True, help="the folder of files (Azahar's Dump RomFS)")
	b.add_argument("--out", required=True, help="the image file, outside this repo")
	args = ap.parse_args(argv)
	src, out = Path(args.src).expanduser().resolve(), Path(args.out).expanduser().resolve()
	if not src.is_dir():
		print(f"not a folder: {src}", file=sys.stderr)
		return 1
	if out == REPO or REPO in out.parents:
		print(f"refused: {out} is inside the repo; the image is game data (.claude/rules/rulebook/no-game-files.md)", file=sys.stderr)
		return 1
	out.parent.mkdir(parents=True, exist_ok=True)
	with open(out, "wb") as fp:
		s = write_image(src, fp)
	print(f"{out}: {s['directories']} folders, {s['files']} files, {s['bytes']} bytes")
	return 0


if __name__ == "__main__":
	sys.exit(main())
