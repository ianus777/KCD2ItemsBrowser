# KCD2 Items Browser

A desktop app for browsing, searching, and collecting items from **Kingdom Come: Deliverance 2**.
Reads data directly from the game's PAK files — no game modification needed.

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![PyQt6](https://img.shields.io/badge/UI-PyQt6-green)
![License](https://img.shields.io/badge/License-PolyForm%20Noncommercial%201.0-lightgrey)

---

## Screenshots

![Item browser](docs/assets/kcd2ib_screeshot_1.jpg)

![Gear loadout window](docs/assets/kcd2ib_screeshot_2.jpg)

---

## Features

- Browse all in-game items — armour, weapons, food, misc and more
- Filter and search by name, type, language, source file, quest flag
- View full item stats, buff effects and raw attributes
- Generate console spawn commands (`wh_cheat_additem`)
- Organize items into named **collections**
- Build named **gear loadouts** with per-slot in-use toggles and live RPG stat summary

---

## Download

Grab the latest `kcd2ib.exe` from the [Releases](https://github.com/ianus777/KCD2ItemsBrowser/releases) page.  
No installer needed — just place the exe anywhere and run it.

---

## First launch — set your game path

On first run `settings.ini` is created next to the exe with default values.  
**You must set the correct path to your KCD2 installation** — either:

- Edit `settings.ini` and set `game_dir` under `[paths]`, or
- Use **File → Settings** inside the app

Default path (change if your game is installed elsewhere):

```ini
[paths]
game_dir = E:\SteamLibrary\steamapps\common\KingdomComeDeliverance2
```

If the path is wrong the app will start but show no items.

---

## Running from source

```
pip install PyQt6 Pillow
python main.py
```

## Building

```
python -m PyInstaller kcd2ib.spec
```

Output: `dist/kcd2ib.exe` (~54 MB, single file, no installer)

---

## License

[PolyForm Noncommercial License 1.0.0](LICENSE)  
Copyright © Jozef Nižnanský
