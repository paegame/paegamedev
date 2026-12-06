# wiki-sample: a few pages of the game's own wiki

A small, cut-down build of the wiki the developers keep for themselves, to show what the tool in `tools/wiki/`
makes from a live project. Open `index.html` by double-clicking it; every link is relative, so the folder can also
be served as it is by any static host.

- **What is in it**: the game in one page; the city (the map, the districts, addresses, pay phones); four of the
  businesses a player walks into and uses; a break-dance battle; the games (pool, golf, horse racing, dice,
  dominoes); and getting around (cars, the subway, the buses). 24 pages, 43 stills of the game.
- **What is not**: the rest of the developers' wiki, which stays private: the story and its characters, how the
  work is planned and run, and anything about the team.
- **Everything shown is in development.** The game is coming in 2027. Each page says what is not finished.
- **How it was made**: the developers' outline, fact files and page notes were cut down to these pages and
  rewritten where needed for a reader outside the team; the pictures are stills taken while each piece of the game
  was checked, resized to 1280 pixels wide. The build is `tools/wiki/build.py`; the loop behind it is in
  `docs/wiki-from-a-live-project.md`.

## Not under this repository's open licences

The text and pictures in this folder are © 2026 the Pimpin' Ain't Easy developers, all rights reserved. They are
not covered by `LICENSE` (MIT) or `LICENSE-CONTENT` (CC BY 4.0). You may link to this folder and look at it; you may
not copy, adapt or republish its text or pictures. The code that built it, in `tools/wiki/`, is MIT like the rest
of `tools/`.
