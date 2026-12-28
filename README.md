# Beastmaster

![Seven beasts of the mod, one after the other](docs/media/hero.gif)

Tame the wild animals of Enshrouded and take them with you. They fight beside you, learn talents, carry your things, live in a
stable you build and have young ones. A mod for the [Kiln](https://github.com/frostdev-ops/kiln) loader, for one player, hosted
games and servers, in English, German, French, Spanish and Brazilian Portuguese.

**To play,** get it from [Nexus Mods](https://www.nexusmods.com/enshrouded/mods/412). The same files are also in the
[releases](https://github.com/Kiln-Team/beastmaster/releases/latest) here.
[How to play](mods/beastmaster/README.md), [the whole manual](mods/beastmaster/MANUAL.md), and for mod makers
[how to add your own beasts](mods/beastmaster/MODDING.md). Something wrong? Open an issue here or write in the posts on Nexus.

What is new: [CHANGELOG.md](CHANGELOG.md). Who made what: [CREDITS.md](CREDITS.md). Before you change something:
[CONTRIBUTING.md](CONTRIBUTING.md).

The mod has two parts:

- the **mod** (`mods/beastmaster`, Lua): taming, orders, talents, breeding, the wheel and the windows;
- the **animal pack** (`tools/models/packs`): the models, textures and buildings, written into the game's data by Kiln when the
  game starts. Beasts in armour are an optional second pack.

## Folders

| Folder | What is in it |
|---|---|
| `mods/beastmaster/` | The mod, its texts in five languages and its manual |
| `kiln/beastmaster-controller/` | A small extra mod with controller buttons, in the download too. [README](kiln/beastmaster-controller/README.md) |
| `kiln/beastmaster-window/` | The Beasts window in the game's look as a C# mod; not in the download. [README](kiln/beastmaster-window/README.md) |
| `tools/models/` | The scripts that fit, animate and pack the animals. `packs/` says what is in each pack |
| `tools/nexus/` | The script that puts a release on Nexus |
| `content/lib/` | The helper the packs' own scripts use |
| `scripts/` | Packaging and tests |
| `tests/` | The C++ tests of the mod and the Python tests of the tools |
| `external/emf/` | [EMF](https://github.com/matenm/emf-enshrouded) at a fixed commit: its Lua host runs the mod in the tests |
| `docs/media/` | The moving pictures of the mod's page |
| `check_repo.py`, `hooks/` | The check that keeps secrets, personal data and game files out |

## What is not here

- **Files from the game.** They belong to Keen Games. The scripts read them from `analysis/`, a folder git ignores, where you put
  exports of your own copy (EMF's `mods/model_survey` makes them).
- **The finished models and textures.** They are in the download.

So you can test the mod and make its zip here, but not build the animal packs: take those from the download.

## Build and test

You need Windows, Visual Studio 2022 or its Build Tools with C++, CMake, Ninja, Git Bash, Python 3.11 or newer with `pytest`,
`numpy` and `pillow`, and Lua 5.4. The game is not needed.

```
git submodule update --init --depth 1
scripts\dev.cmd cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
scripts\dev.cmd cmake --build build
bash scripts/test.sh
python -m pytest tests/tools
powershell -ExecutionPolicy Bypass -File scripts\test_package.ps1
```

The tests read the Lua files when they run: after a change in `mods/beastmaster` you don't build again. Tests that need Blender
or the game's data are skipped without them.

The mod's zip, with the packs from the download and the controller mod:

```
powershell -ExecutionPolicy Bypass -File scripts\package_mod.ps1 -Mod beastmaster -Packs <pack folders> -Kiln kiln\beastmaster-controller
```

## Licence

[MIT](LICENSE) for the code, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) for the models and textures in the
downloads. Until version 1.38 Beastmaster was made in EMF, where its earlier history is. Enshrouded belongs to Keen Games; this
is a fan-made mod.
