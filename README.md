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

It checks both dumps first, then writes a folder `smt4_vita_data` next to the game dump with four files:

```
romfs.bin           the game's data
romfs_update.bin    the update's data
icon.bin            the update's icon file
ngword.bin          a word list the game asks for (made by the script, nothing of Nintendo's)
```

Copy the four files to `ux0:data/smt4/` on the Vita (with VitaShell over FTP or USB). The game makes its other files and folders (the save, a cache) by itself the first time it runs.

## Installing and updating

1. Download the newest `smt4_iv_*.vpk` from Releases.
2. Install it with VitaShell, also over a build you have. Your `ux0:data/smt4` folder (your data files, save and settings) is not touched.
3. The game needs `libshacccg.suprx` extracted once on your Vita (the shader compiler vitaGL uses). If you play other vitaGL ports, you have it already. Guide: https://samilops2.gitbook.io/vita-troubleshooting-guide/shader-compiler/extract-libshacccg.suprx

## The two screens

The 3DS has two screens; the Vita has one. The top screen is the main picture. Push the right stick to see the bottom screen (its menus, the map) in a corner or full screen; push it again to go back. Menus that need the bottom screen open it by themselves.

## Saving

Your save lives in `ux0:data/smt4/save`. Copy that folder somewhere safe before you try a new build.

## Reporting a problem

- Say what happened and where in the game, and which build (the release name, for example `00.16`).
- Right after it happens, copy `ux0:data/smt4/log.txt` from the Vita and send it. The log is written while the game runs and is replaced at the next start.
