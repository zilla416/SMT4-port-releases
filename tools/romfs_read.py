#!/usr/bin/env python3
# Copied from the SMT4-port repo (private), commit dfa26899e7be, unchanged.
"""List and read the files of a level-3 RomFS image (the game's romfs.bin, kb/adr/0008), for the movie converter.

    python tools/romfs_read.py <image> [suffix]     # lists path, size (only names ending in suffix, any case, when given)

The format: refs/libctru (zlib) include/3ds/romfs.h:11-47 and source/romfs_dev.c, as tools/romfs_image.py writes it: a 0x28-byte header of
ten words (header size, directory hash table offset and size, directory table offset and size, file hash table offset and size, file
table offset and size, file data offset); a directory entry is parent, next sibling, first child directory, first file, next in its hash
bucket, name length, then the UTF-16 name; a file entry is parent, next sibling, data offset (8 bytes), size (8 bytes), next in its
bucket, name length, name. The tables are walked from the root (directory offset 0) by the sibling and child links; the hash tables are not
needed to list. NEW: no human-made Python reader to follow.
"""
import struct
import sys
from collections import namedtuple

NONE = 0xFFFFFFFF   # romfs_dev.c:41 (an empty link)
Entry = namedtuple("Entry", "path offset size")   # offset: from the image's start


class NotRomFS(ValueError):
	pass


def _header(f):
	f.seek(0, 2)
	total = f.tell()
	f.seek(0)
	raw = f.read(0x28)
	if len(raw) < 0x28:
		raise NotRomFS("shorter than a RomFS header")
	h = struct.unpack("<10I", raw)
	if h[0] != 0x28 or h[3] + h[4] > total or h[7] + h[8] > total or h[9] > total or not h[4]:
		raise NotRomFS("the header does not fit the file")
	return h, total


def entries(f):
	"""Every file: Entry(path with "/" between folders, offset in the image, size)."""
	h, total = _header(f)
	f.seek(h[3])
	dirs = f.read(h[4])
	f.seek(h[7])
	files = f.read(h[8])
	out, seen = [], set()

	def name_at(table, at, head):
		if at + head > len(table):
			raise NotRomFS("an entry past its table")
		n = struct.unpack_from("<I", table, at + head - 4)[0]
		raw = table[at + head:at + head + n]
		if len(raw) != n:
			raise NotRomFS("a name past its table")
		return raw.decode("utf-16-le")

	def walk(d, prefix):
		if d in seen:
			raise NotRomFS("a directory loop")
		seen.add(d)
		_parent, _sib, child, first, _next, _n = struct.unpack_from("<6I", dirs, d)
		at = first
		while at != NONE:
			_p, sib, data, size, _nx, _nl = struct.unpack_from("<2I2Q2I", files, at)
			name = name_at(files, at, 32)
			if h[9] + data + size > total:
				raise NotRomFS(f"{name}: data past the end")
			out.append(Entry(prefix + name, h[9] + data, size))
			at = sib
		at = child
		while at != NONE:
			if at + 24 > len(dirs):
				raise NotRomFS("a directory past its table")
			walk(at, prefix + name_at(dirs, at, 24) + "/")
			at = struct.unpack_from("<I", dirs, at + 4)[0]

	if len(dirs) < 24:
		raise NotRomFS("no root directory")
	walk(0, "")
	return out


def read(f, entry):
	f.seek(entry.offset)
	return f.read(entry.size)


def find(f, suffix):
	s = suffix.lower()
	return [e for e in entries(f) if e.path.lower().endswith(s)]


def main(argv=None):
	argv = sys.argv[1:] if argv is None else argv
	with open(argv[0], "rb") as f:
		found = find(f, argv[1]) if len(argv) > 1 else entries(f)
	for e in found:
		print(f"{e.path}\t{e.size}")
	print(f"{len(found)} files, {sum(e.size for e in found)} bytes")
	return 0


if __name__ == "__main__":
	sys.exit(main())
