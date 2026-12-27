# Contributing

## No secrets, no personal data, no game files

This repository is public, with its whole history. What is committed once stays in it, so none of this may go in, not even for
one commit:

- **secrets**: passwords, tokens, keys, webhook addresses
- **personal data**: real names, e-mail addresses, the user name of your PC, absolute paths, names of servers, worlds, characters
  and saves, a player's name from a report; also inside pictures and built files
- **files from the game** or made from it: exports, models, skeletons, animations, textures

Models, pictures and built files do not belong here either. The only pictures are the seven of the mod's page in `docs/media`.

`check_repo.py` looks for all this. Switch its hook on once in every clone, then every push is checked first:

```
git config core.hooksPath hooks
```

By hand: `python check_repo.py`. It prints file and line, and ends with 1 if it finds something. GitHub runs it again on every
push and pull request, when the data is already there: the hook is what protects you.

Put words that only you know to be private (your name, your server) into a file called `.private-words`, one a line. Git ignores
it, and the check refuses it if it is ever added.

If the check finds something in a commit you have not pushed, take it out of that commit (amend or rebase); a second commit that
deletes it is not enough. If a secret was pushed, replace the secret itself first.

If it finds something harmless, add that text for that file to `FINE` in `check_repo.py`. A picture that must be here goes into
`PICTURES` with its path, after you looked at every frame of it; it has to be a GIF of at most 8 MB without comments in it.

Commits are made as `matenm` with the GitHub noreply address. The check refuses every other author and committer; a new
contributor's noreply address has to be added to it first (ask in an issue). Merge on your PC, not with the button on GitHub: that
makes a commit in GitHub's name, which the check refuses too.

## Changes

- Write the failing test first. New logic goes into a file of its own where it can.
- Old saves must load, and an older version of the mod must be able to skip new save lines.
- GUIDs in `tools/models/packs` are fixed for ever: players' saves refer to them.
- Every setting and command has one row in `mods/beastmaster/MANUAL.md`; a test checks it.
- Before you hand over: the tests in the [README](README.md#build-and-test).
