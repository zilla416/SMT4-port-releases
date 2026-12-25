#!/usr/bin/env python3
# Copied from the SMT4-port repo (private), commit c0ca8c4c97bd, unchanged.
"""The game's .moflex movies to MP4 for the Vita's own player (kb/adr/0022), run on the player's PC.

    python tools/movie_convert.py <romfs.bin> <out folder outside this repo> [--ffmpeg PATH] [--probe-with PATH] [--threads N]

Each .moflex in the RomFS image (tools/romfs_read.py) is copied out, probed for audio, converted with ffmpeg at low priority (low_priority:
nice for a Linux ffmpeg, Idle priority through tools/win_idle.ps1 for a Windows one) and removed again; the MP4s
and report.json stay in the out folder. The movies are game data: the out folder may not be inside this repo, and nothing of it goes into
git or a VPK (.claude/rules/rulebook/no-game-files.md).

The output, with its sources:
  video  H.264 Constrained Baseline ("-profile:v baseline"), level 3.1, yuv420p, the movie's own size and rate: the format of
         refs/vitaGL samples/video_playback/video.mp4 (ffprobe, 2026-11-16: h264 Constrained Baseline, level 31, yuv420p), which that
         sample plays with sceAvPlayer (main.c:83-154); the DDS port plays baseline H.264 + AAC the same way (its platform/vita/movie.c:2).
         A "(3d)" movie holds the left and the right eye's pictures in turn (24 of SMT IV's 26 measured so, 2026-12-22); only every second
         one, from the first on, is kept, at half the rate: both would shake on a flat screen.
  audio  AAC, stereo, 48,000 Hz: the Vita's main audio port runs at 48,000 Hz (db/facts/vita.json audio_out_buffer_rules), so the player
         needs no resampling.
On Windows' ffmpeg.exe run from WSL, paths are handed over as Windows paths (wslpath -w). NEW: no human-made converter to follow.
"""
import argparse
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from collections import namedtuple
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import romfs_read as rr   # noqa: E402

REPO = Path(__file__).resolve().parents[1]
Job = namedtuple("Job", "entry out")


def is_3d(path):
	return Path(path).stem.lower().endswith("(3d)")


def ffmpeg_args(src, dst, audio=True, threads=2, crf=23, preset="medium", one_eye=False):
	a = ["-y", "-v", "error", "-i", src, "-map", "0:v:0", "-c:v", "libx264", "-profile:v", "baseline", "-level", "3.1", "-pix_fmt", "yuv420p",
	     "-preset", preset, "-crf", str(crf), "-threads", str(threads)]
	if one_eye:
		a += ["-vf", "framestep=2"]
	if audio:
		a += ["-map", "0:a:0", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2"]
	else:
		a += ["-an"]
	return a + ["-movflags", "+faststart", dst]


def plan(image, out):
	with open(image, "rb") as f:
		found = rr.find(f, ".moflex")
	return [Job(e, Path(out) / (Path(e.path).stem + ".mp4")) for e in sorted(found, key=lambda e: e.path)]


def _native(tool, path):
	"""A path as the tool sees it: Windows' own form for a .exe run from WSL."""
	if str(tool).lower().endswith(".exe") and shutil.which("wslpath"):
		return subprocess.run(["wslpath", "-w", str(path)], capture_output=True, text=True, check=True).stdout.strip()
	return str(path)


def low_priority(tool, args, work):
	"""The command that runs tool with args at low priority. A Linux tool: nice -n 19. A Windows .exe ignores WSL's nice (measured
	2026-11-16, docs/_run/LOG.md), so it goes through tools/win_idle.ps1 (Idle priority, inherited by the program); the command line is
	handed over as a JSON file in work, so no argument is re-quoted."""
	if not str(tool).lower().endswith(".exe"):
		return ["nice", "-n", "19", str(tool)] + list(args)
	fd, name = tempfile.mkstemp(suffix=".json", dir=work)
	with os.fdopen(fd, "w") as f:
		json.dump([_native(tool, tool)] + list(args), f)
	shell = shutil.which("powershell.exe") or "/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"
	return [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", _native(tool, REPO / "tools/win_idle.ps1"), _native(tool, name)]


def has_audio(probe, path):
	r = subprocess.run([str(probe), "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_name", "-of", "csv=p=0",
	                    _native(probe, path)], capture_output=True, text=True)
	return r.returncode == 0 and bool(r.stdout.strip())


def main(argv=None):
	ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
	ap.add_argument("image")
	ap.add_argument("out")
	ap.add_argument("--ffmpeg", default=shutil.which("ffmpeg") or shutil.which("ffmpeg.exe") or "ffmpeg")
	ap.add_argument("--probe-with", default=None, help="ffprobe (default: next to ffmpeg)")
	ap.add_argument("--threads", type=int, default=2)
	args = ap.parse_args(argv)
	out = Path(args.out).expanduser().resolve()
	if out == REPO or REPO in out.parents:
		print(f"refused: {out} is inside the repo; the movies are game data", file=sys.stderr)
		return 1
	probe = args.probe_with or str(Path(args.ffmpeg).with_name("ffprobe" + Path(args.ffmpeg).suffix))
	try:
		jobs = plan(args.image, out)
	except OSError as e:
		print(f"cannot read {args.image}: {e.strerror}. Give the path of your romfs.bin.", file=sys.stderr)
		return 1
	except (rr.NotRomFS, struct.error, UnicodeDecodeError) as e:
		print(f"{args.image} is not a romfs.bin ({' '.join(str(e).split())})", file=sys.stderr)   # one line, whatever a damaged name holds
		return 1
	if not jobs:
		print(f"no movies (.moflex) in {args.image}", file=sys.stderr)
		return 1
	for name, tool, flag in (("ffmpeg", args.ffmpeg, "--ffmpeg"), ("ffprobe", probe, "--probe-with")):
		if not shutil.which(tool):
			print(f"{name} not found ({tool}). Install ffmpeg, or give its path with {flag}.", file=sys.stderr)
			return 1
	out.mkdir(parents=True, exist_ok=True)
	items = []
	work = Path(tempfile.mkdtemp(dir=out))   # the low-priority command files (low_priority), removed at the end
	with open(args.image, "rb") as f:
		for job in jobs:
			src = out / (Path(job.entry.path).stem + ".moflex")
			src.write_bytes(rr.read(f, job.entry))
			t0 = time.time()
			audio = has_audio(probe, src)
			cmd = low_priority(args.ffmpeg, ffmpeg_args(_native(args.ffmpeg, src), _native(args.ffmpeg, job.out), audio=audio, threads=args.threads,
			                                                 one_eye=is_3d(job.entry.path)),
			                   work)
			r = subprocess.run(cmd, capture_output=True, text=True)
			ok = r.returncode == 0 and job.out.is_file()
			items.append({"path": job.entry.path, "out": job.out.name, "ok": ok, "audio": audio, "in_bytes": job.entry.size,
			              "out_bytes": job.out.stat().st_size if ok else 0, "seconds": round(time.time() - t0, 1),
			              "error": "" if ok else (r.stderr.strip().splitlines() or [f"exit {r.returncode}"])[-1][:200]})
			src.unlink()
			print(f"{'ok  ' if ok else 'FAIL'} {job.out.name}: {items[-1]['in_bytes']} -> {items[-1]['out_bytes']} bytes, {items[-1]['seconds']} s")
	shutil.rmtree(work, ignore_errors=True)
	report = {"movies": len(items), "converted": sum(i["ok"] for i in items), "failed": sum(not i["ok"] for i in items), "items": items}
	(out / "report.json").write_text(json.dumps(report, indent=1))
	print(f"{report['converted']} of {report['movies']} converted, {report['failed']} failed; report: {out / 'report.json'}")
	return 1 if report["failed"] else 0


if __name__ == "__main__":
	sys.exit(main())
