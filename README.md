# SMT IV Vita port: test builds

Test builds of the PS Vita port of Shin Megami Tensei IV (3DS, USA). The latest build is on the [Releases](../../releases) page.

This repo holds the app (the VPK) and a small script, nothing from the game: no game card image, no saves. You make the game's data files yourself from your own copy, and they stay on your Vita in `ux0:data/smt4`.

## Setting up the game's data folder

The game runs from your own copy of **Shin Megami Tensei IV (USA)** with the **v1.2.0 update**. You need both as decrypted dumps:
- the game: a cartridge dump (`.3ds` / `.cci`), a `.cia` or a `.cxi`;
- the v1.2.0 update: a `.cia`.

You need, on a PC, Python 3.8 or newer (python.org). Then, from this repo's folder:

```
python tools/player_data.py --game "D:\3DS\Shin Megami Tensei IV (USA).3ds" --update "D:\3DS\SMT IV update v1.2.0.cia"
```

It checks both dumps first (another region's game, or Apocalypse, is refused), then writes a folder `smt4_vita_data` next to the game dump with four files:

```
romfs.bin           the game's data
romfs_update.bin    the update's data
icon.bin            the update's icon file
ngword.bin          a word list the game asks for (made by the script, nothing of Nintendo's)
```

Copy the four files to `ux0:data/smt4/` on the Vita (with VitaShell over FTP or USB). If one is missing or did not arrive whole, the game says so on the screen when you start it. The game makes its other files and folders (the save, a cache) by itself the first time it runs.

## Movies (optional)

The game's animated movies need to be converted once on your PC, from your own game data. Without this step the game skips them, as before.

You need Python 3.8 or newer and ffmpeg (on Windows: `winget install Gyan.FFmpeg`, then open a new command window). Then, from this repo's folder, with the `romfs.bin` you made above:

```
python tools/movie_convert.py "D:\3DS\smt4_vita_data\romfs.bin" "D:\3DS\smt4_movies"
```

It takes a few minutes and makes 26 `.mp4` files (about 125 MB). Copy them into a new folder `ux0:data/smt4/movies/` on the Vita. The other file, `report.json`, can stay on the PC. Needs test build 00.26 or newer.

## HD textures (optional)

The game can use a Citra/Azahar HD texture pack for Shin Megami Tensei IV: hand-redrawn menus, fonts, portraits and backgrounds. The pack is made by its own author, not by this port, and it is not in this repo: get it where its author publishes it, as `smt_iv_hd_12.zip`. The button pictures are PlayStation ones in any case: the port paints them itself (from test build 00.28 on; for 00.26 and older, also get the pack's add-on `playstation_buttons_flipped`).

You need, on a PC, Python 3.8 or newer and Pillow 11.2 or newer (`pip install pillow`). Then, from this repo's folder:

```
python tools/hd_pack.py --pack "D:\Downloads\smt_iv_hd_12.zip"
```

It writes a folder `textures` next to the first pack (about 940 MB): each picture made smaller for the Vita's memory and compressed, plus `index.bin`, nothing else. Copy the whole `textures` folder into `ux0:data/smt4/` on the Vita, so you get `ux0:data/smt4/textures/index.bin` (USB is much faster than FTP). Without that folder the game uses its own textures, and "HD textures" in the settings menu is grey. With it you can switch them OFF there; that counts from the next start.

The HD pictures show best with Upscaling at 2x, which is how the game starts when you have not chosen anything else. Is a place too slow? Hold L + R, press Select, and take 1.5x or OFF on the Screen tab.
Glow OFF in the settings menu takes away the game's own soft light: sharper and darker, in battles most of all.

## Installing and updating

1. Download the newest `smt4_iv_*.vpk` from Releases.
2. Install it with VitaShell, also over a build you have. Your `ux0:data/smt4` folder (your data files, save and settings) is not touched.
3. The game needs `libshacccg.suprx` extracted once on your Vita (the shader compiler vitaGL uses). If you play other vitaGL ports, you have it already. Guide: https://samilops2.gitbook.io/vita-troubleshooting-guide/shader-compiler/extract-libshacccg.suprx
4. The first start takes longer, once: a bar shows "First start: getting the graphics ready". The Vita builds what the game's pictures need, so that you do not wait for it while you play. An update can bring more of them. You may close the game meanwhile; the next start goes on from there.

## The two screens

The 3DS has two screens; the Vita has one. The top screen is the main picture. In the field, tap Start for the big map: L and R change the floor, ✕ zooms, □ goes to where you stand, the left stick or the directional buttons move it, ○ closes it. Select changes how near the small round map is. The bottom screen's menus stand on the one screen, laid out anew; a page that is not made for it yet opens the bottom screen by itself.

## Controls

- ✕ is the 3DS's A (OK), ○ is B (Back), □ is X, △ is Y; L and R as on the 3DS; the left stick is the Circle Pad.
- The right stick turns the camera (left and right are the 3DS's L and R).
- Tap Start in the field: the big map. Hold it about half a second there: the game's own Start. Everywhere else Start is the game's own at once.
- Select in the field: the small map's zoom.

## Saving

Your save lives in `ux0:data/smt4/save`. Copy that folder somewhere safe before you try a new build.

## Reporting a problem

- Say what happened and where in the game, and which build: the number at the top right of the settings menu (L + R + Select), for example `00.32`. It is in the log too.
- Right after it happens, copy `ux0:data/smt4/log.txt` from the Vita and send it. The log is written while the game runs and is replaced at the next start.
- Did the picture stand still for a moment at a new place? Then send `ux0:data/smt4/cache/new_shaders.txt` too, if it is there: it names what the first start did not know yet.
