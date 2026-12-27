# Credits and licences

Beastmaster is made by the EMF contributors.

**Code:** MIT ([LICENSE](LICENSE)).

**Models and textures:** CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Credit: "EMF contributors, made with
Meshy".

- Most creature models are made with [Meshy](https://www.meshy.ai) and fitted onto the game's own skeletons, so they move with the
  game's animations. So are the shapes of the Stable, the Large Stable and the Training Grounds.
- The snakes with their movements, the armour, the mouths and the Breeding Den are our own.

The models are in the downloads, not in this repository. No model, texture or sound by anybody else is in them.

**What it runs on and is tested with**

| What | Used for | Licence | In the downloads |
|---|---|---|---|
| [Kiln](https://github.com/frostdev-ops/kiln) | the loader the mod runs on; it writes the packs into the game's data | MIT, some parts under their own licences | no, you install it yourself |
| [EMF](https://github.com/matenm/emf-enshrouded) (`external/emf`, a submodule) | its Lua host runs the mod in the tests; its helper for new items is in `content/lib` and in the packs | MIT, some parts under their own licences (its `THIRD_PARTY_NOTICES.md`) | the helper |
| [Lua 5.4](https://www.lua.org), inside EMF | the tests | MIT | no |
| [doctest](https://github.com/doctest/doctest), inside EMF | the tests | MIT | no |

**The game:** Enshrouded is a game by Keen Games. This is a fan-made mod, not affiliated with or endorsed by Keen Games. There
are no game files here or in the downloads: the packs reuse the skeletons, animations and materials of your installed game. The
pictures in `docs/media` show the mod in the game.
