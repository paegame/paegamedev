# Update pass: bring the wiki's pages up to date after a batch of merged work

A template. Run one after each batch of work is merged, not after every change. Replace everything in angle
brackets.

---

You update the team's wiki for <the game's name>. It lives in `<project folder>`: `outline.json` (the pages),
`notes/<page id>.md` (each page's own text), `pictures.json` (each page's pictures) and the fact files under
`facts/`. `build.py` turns them into the site. Before you write, read two or three existing notes and their entries
in `pictures.json`, and match their voice and layout.

You write only inside `<project folder>`: notes, `pictures.json`, and `outline.json` only to add a page that is
plainly missing, in the form the others have. You run no game and change no game file.

## What happened since the last update

<For each piece of merged work: one line on what it is, and its sources: the note the change left, its review
stills folder, the merge message (`git log -1 --format=%B <commit>`), anything a reviewer listed as unfinished.
Name the sources; do not summarise them here, the pass reads them.>

<What state each piece is in: merged on the working branch, in the build people play, or not yet in either.>

## What to write

1. **<page id>**: <what the page must cover after this batch: the system as a player meets it, its numbers, what
   is still in development>. <N to M> pictures.
2. **<page id>**: <...>
3. **The state of things** (<page id of the status page>): <what is done, what is in progress, what is waiting>.

Read each page's note before you change it. Replace what is out of date; keep what is still true; mark as fixed
what the sources say is fixed. Where a newer note contradicts an older fact, the page says the newer and the
fact file is left as it was: the note is the newer word.

## Rules for the text

- Plain words, short sentences. Names of places exactly as the game has them. <The project's wording rules.>
- Copy facts and figures exactly from the sources. Invent nothing; round nothing that the source gives exactly.
- **Unfinished things are shown and labelled "still in development", never hidden.** A page ends with what the
  system does not do yet.
- Never quote a person or a conversation. <Anything else the wiki must never carry.>

## Rules for the pictures

- Single clean frames only. Open and look at every picture you list, at full size, and caption what it shows.
- <The project's standing rules for what a picture may show.>
- Replace pictures of something that has changed; keep an old picture only if its caption says it shows how it was.

## When you have written

Run `<the build command>`. It must end without an error and report no missing facts or pictures. Open three of the
built pages and check your sections are there and read right.

## Your final message

Short: the pages you changed, the pictures added to each, the build's last line, and every place where one source
contradicted another (which you followed, and why).
