# wiki: a game's wiki, built from what the project's files say

## The problem

A game made by a team of agents changes every day, in hundreds of files nobody reads end to end: design notes,
plans, the notes each finished change leaves behind, the game's data and its code. The people making it lose track
of what is actually in the game, what is half built, and what was only ever talked about. A wiki written by hand
goes stale in a week. A wiki that an agent edits page by page drifts: facts without sources, two pages that
disagree, a status nobody can check.

## The approach

The wiki is never edited. It is built, whole, every time, from four kinds of source that agents write and people
read:

| Source | Written by | What it holds |
|---|---|---|
| `outline.json` | a person, once, then rarely | every page: its id, title, parent, summary, status if set by hand, the facts item it shows |
| `facts/*.md` | research agents, through `import_facts.py` | one item per page: its status (built, partly built, planned, idea only, nothing found), what is in the game today, what is planned, the open questions, the key numbers; every fact with its source |
| `notes/<page>.md` | update agents, after a batch of work is merged | a page's own text when the facts are not enough: how a system plays, what is still in development |
| `pictures.json` | picture agents, picked by id | each page's pictures: the file, a caption, where and when it was shot |

`build.py` turns them into a static site: one page per outline entry, a home page, and (optionally) a tracker that
lists every page by status and priority. Statuses roll up, so a section says "3 built, 1 partly built". Pictures
are resized and renamed for the site, so no private file name leaks into it.

`docs/wiki-from-a-live-project.md` tells the whole loop: who writes what, in what order, which jobs suit a smaller
model, and what went wrong before each rule existed. `templates/` holds the three task descriptions the loop runs
on: research, pictures and the update pass.

| File | What |
|---|---|
| `build.py` | the build: project folder in, static site out |
| `import_facts.py` | copies the researchers' fact files in through the project's wording rules; a file that still holds a forbidden word is not copied |
| `pictures.py` | numbered contact sheets of a researcher's candidates, picking by id into `pictures.json`, and finding the single frames on a review sheet |
| `example/` | a made-up game of four pages and three pictures (drawn by `example/pictures/make_pictures.py`) to try it all on |
| `templates/` | research, pictures and update task templates |

## How to run it

```sh
python build.py --project example                        # builds example/site; open example/site/index.html

# the loop, on the example
python import_facts.py --project example --from example/research
python pictures.py sheets example/research/pictures-candidates.json sheets/      # look at the sheets
python pictures.py pick --project example example/research/pictures-candidates.json "town-lamps#0"
python build.py --project example --strict               # exit 1 if a facts item or a picture is missing
```

Python 3.8 or newer. `build.py`, `import_facts.py` and `pictures.py pick` need only the standard library. Pillow
resizes the pictures in the build and draws the sheets; without it the build copies pictures as they are, metadata
and all. Note that `python -I` ignores packages installed with `pip install --user`: run the build without `-I`
when Pillow is installed that way.

A new project is a folder with `wiki.json` (see the example's for every setting), `outline.json`, and whatever of
`facts/`, `notes/` and `pictures.json` it has so far. Point `--project` at it and `--out` wherever the site should
go. The output folder belongs to the build: every page in it is written again, and pages the outline no longer
names are removed. A folder the build did not make is refused unless it is empty.

## What it does not do

- It does not research. The facts are only as good as the agents' reading; the templates say how to make that
  reading checkable (a source for every fact, contradictions listed, never averaged).
- It does not check facts against the game. A fact's source is shown so a person can.
- Markdown is a small subset: headings, lists one level deep, tables, bold, italic, code and links. No images
  inside notes (pictures go through `pictures.json`), no raw HTML (everything is escaped).
- No search box. The site is a few dozen static pages; the browser's find and the tracker do the job.
- It does not publish. The site is a folder of files that opens by double-click and can be served as it is by any
  static host.
