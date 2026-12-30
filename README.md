# SMT4 Vita port: Public builds

Builds of the PS Vita port of Shin Megami Tensei IV (3DS, USA). The latest build is on the [Releases](../../releases) page.

This repo holds the app (the VPK) and a few small scripts, nothing from the game: no game card image, no saves, no movies. You make those yourself from your own copy, and they stay on your Vita in `ux0:data/smt4`.

Megaten Vita Ports Discord server: https://discord.gg/TGetAmNaHE

## Setting up the game's data folder

The game runs from your own copy of **Shin Megami Tensei IV (USA)** with its **v1.2.0 update**, both as decrypted dumps: the game as a `.3ds`, `.cci`, `.cia` or `.cxi`, the update as a `.cia`. The script `tools/player_data.py` makes the four files the port reads from them.

You need, on a PC:
- Python 3.8 or newer (python.org);
- for the movies: ffmpeg. On Windows: `winget install Gyan.FFmpeg`, then open a new command window;
- for the HD textures: Pillow 11.2 or newer (`pip install pillow`).

Then, from this repo's folder:

```
python tools/player_data.py --game "D:\Games\Shin Megami Tensei IV (USA).3ds" --update "D:\Games\SMT IV update v1.2.0.cia"
```

It writes a folder `smt4_vita_data` next to the game, with the four files inside. Another region's game, or Apocalypse, is refused.

**Movies (optional).** Without them the game leaves its animated movies out, and from 00.35 on it says so on the screen. This converts them from the `romfs.bin` you just made and takes a few minutes:

```
python tools/movie_convert.py "D:\Games\smt4_vita_data\romfs.bin" "D:\Games\smt4_movies"
```

**HD textures (optional).** The game can use the Citra/Azahar HD texture pack for Shin Megami Tensei IV. It is made by its own author and is not in this repo: get `smt_iv_hd_12.zip` where its author publishes it. This makes it fit the Vita's memory (about 940 MB). Converted before 00.35? Do it once more, the letters come out cleaner now:

```
python tools/hd_pack.py --pack "D:\Downloads\smt_iv_hd_12.zip"
```

On the Vita (with VitaShell over FTP or USB), `ux0:data/smt4` should then hold:

```
ux0:data/smt4/romfs.bin           from smt4_vita_data
ux0:data/smt4/romfs_update.bin    from smt4_vita_data
ux0:data/smt4/icon.bin            from smt4_vita_data
ux0:data/smt4/ngword.bin          from smt4_vita_data
ux0:data/smt4/movies/             optional: the .mp4 files from smt4_movies
ux0:data/smt4/textures/           optional: the whole textures folder hd_pack.py made
```

The game makes its other files and folders (the save, a cache) by itself the first time it runs. If one of the four files is missing or did not arrive whole, the start screen says so.

## Installing and updating

1. Download the newest `smt4_iv_*.vpk` from Releases.
2. Install it with VitaShell. Coming from 00.34 or older? Delete the SMT IV bubble first, this once: the Vita keeps a game's old page otherwise, and the UPDATE button would be missing. Your `ux0:data/smt4` folder (your data files, save and settings) is not touched by either.
   From 00.35 on the game's page has an UPDATE button: it looks for a newer build and installs it over Wi-Fi. Installing a VPK by hand over the old build works too.
3. The game needs `libshacccg.suprx` extracted once on your Vita (the shader compiler vitaGL uses). If you play other vitaGL ports, you have it already. Guide: https://samilops2.gitbook.io/vita-troubleshooting-guide/shader-compiler/extract-libshacccg.suprx
   If the start screen says "The game cannot look inside ur0: on this Vita", turn on Settings > HENkaku Settings > Enable Unsafe Homebrew and start the game again.
4. The first start takes longer, once, and sometimes after an update: a bar shows "First start: getting the graphics ready". You may close the game meanwhile; the next start goes on from there. The graphics of places you have not been to are made ready beside the game while you play (from 00.35 on).

## Controls

- ✕ is the 3DS's A (OK), ○ is B (Back), □ is X, △ is Y. Rather as on a 3DS, with ○ for A and ✕ for B? Settings menu, tab Controls, Button layout: Nintendo (from 00.33 on). A mix, with △ to attack, □ for the menu, ○ to go back and ✕ to confirm: Hybrid (from 00.35 on). L, R and the left stick are as on the 3DS, and the right stick turns the camera.
- In the field, and from 00.35 on outside on Tokyo's map too: tap Start for the big map, hold it for the game's own Start. Select changes the round map; from 00.35 on it starts really small, and Select makes it larger, in three steps.
- L + R and Select together, or Graphics Settings on the title screen (from 00.35 on): the settings menu (Upscaling, Glow, HD textures, FPS counter and more). A place too slow? Take 1.5x or OFF at Upscaling.
- The settings menu's tab Debug (from 00.33 on) takes you to any place of the game by name, to look at a spot again. A story scene may start there: do not save over your own game.

The bottom screen's menus stand on the Vita's one screen, laid out anew. A page that is not made for it yet opens the bottom screen by itself.

## Saving

Your save is the folder `ux0:data/smt4/save`. Copy it somewhere safe before you try a new build.

## Support development for the SMT Vita ports: https://ko-fi.com/zilla416  ❤️

## Reporting a problem

- In https://discord.gg/TGetAmNaHE #feedback say what happened and where in the game, and which build (the number at the top right of the title screen and of the settings menu, for example `00.35`).
- Right after it happens, copy `ux0:data/smt4/log.txt` from the Vita and send it. The log goes on over several starts, and begins anew by itself when it has grown to about 4 MB.
- Did the picture stand still for a moment at a new place? Then send `ux0:data/smt4/cache/new_shaders.txt` too, if it is there.
- For speed: a photo with the FPS counter on helps.
