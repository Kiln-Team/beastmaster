# Changelog

What every version changed for players is on the [Nexus page](https://www.nexusmods.com/enshrouded/mods/412); what older versions
did differently is at the end of [MODDING.md](mods/beastmaster/MODDING.md#what-changed-when).

## 1.38.1

- Fixed: long pauses on a PC or server with a slow or busy disk, above all in fights and while exploring. The game waits while
  Beastmaster's save file is written. Beastmaster now times each write, and when one is slow it saves less often: what comes all
  the time, such as points from kills, at most every two minutes, a newly tamed beast or a new loyalty within 20 seconds. On a
  good disk everything is saved as quickly as before.
- When a save made the game wait for a quarter of a second or more, the log now says so.
- Several things saved by one kill are written once, not one after the other.
- Fixed: when Beastmaster's files were loaded anew while you played, a coloured animal or an alpha that had come into the world
  less than half a minute before was forgotten.

## 1.38.0

- The first version in this repository. Before, Beastmaster was a part of [EMF](https://github.com/matenm/emf-enshrouded).
