# A wiki from a live project

How the game's own wiki is made: a static site, rebuilt whole from facts that agents gather from the project's
code and documents, so that the people making the game can see what is actually in it. The tools are in
`tools/wiki/`; a cut-down build of the real thing is in `wiki-sample/`.

## Why a wiki, and why built

The game is made by several agents at once, each finishing a piece of work a day and leaving behind code, data, a
note of what it built and a folder of stills. Within weeks nobody could say from memory whether a system was in the
game, half built, or only discussed. Plans said one thing, the code another, and the note a change left behind a
third.

A wiki written by hand would not keep up. A wiki that agents edit page by page has the opposite problem: it keeps
up, but nobody can tell which sentence came from where, or whether two pages agree. So the wiki is never edited.
It is built, every time, from sources that each say where they came from.

## The loop

```
outline (a person)          what pages exist, and which facts item each shows
   |
research (one agent a section, read only)  ->  facts files: status, facts, sources, contradictions
   |
import (a script)           wording rules applied on the way in; a forbidden word stops the file
   |
pictures (agents propose, a person or agent picks by id, every pick looked at full size)
   |
build (a script)            the whole site, from scratch
   |
... work is merged ...
   |
update pass (one agent)     the touched pages' notes rewritten from the changes' own notes; build again
```

### 1. The outline is data

A person writes `outline.json`: every page, its parent, a one-line summary, and the facts item it shows
(`facts-places#The harbour`). Ours has about ninety pages in eight sections. It is the only part written by hand,
and it changes rarely: a new page when a new system appears.

Holding the outline as data means the shape of the wiki is decided once, by a person, and every agent after that
fills a slot instead of deciding what the wiki should be.

### 2. Researchers read the code and the documents

One agent a section, all at once, read only. Each gets the list of its items with their exact headings, where to
look, and the shape of the file to write (`tools/wiki/templates/research.md`). For each item it writes a status
and the facts:

- **A status from a fixed list**: built, partly built, planned, idea only, nothing found. "Built" has to be shown
  by the code or by the note a finished change left; a plan alone is "planned", however detailed.
- **A source for every fact**: the file, and a heading or a line. A fact the researcher cannot source does not go
  in. The build draws the source small and grey after the fact, so a reader can check it.
- **Contradictions listed and settled, never averaged.** When the design document says forty and the data places
  thirty-six, the item says both, says which one the game follows (the code and data over a plan, a newer note
  over an older one) and why. Two numbers are never blended into a third, and one is never dropped silently.
- **Where nothing was found, it says so**, and where it searched.

Each researcher writes its own file, so they can all run at the same time without touching each other.

### 3. Wording rules on the way in

The project's sources are written for the team: code names, data keys, shorthand, words the team uses among
itself that a reader should not meet. Asking every researcher to rewrite as it reads works for most items and fails
on a few. So an import script copies each facts file into the wiki through a list of rules (pattern and
replacement), then searches the result for a list of words that must not survive. A file where one does is not
copied (`tools/wiki/import_facts.py`).

### 4. Pictures, picked by id

Every finished piece of work in the project leaves a folder of stills of the running game, named for the place and
the hour. That is where the wiki's pictures come from: nothing is shot for the wiki that a piece of work did not
already need.

- A picture agent searches the still folders by name, looks at what the names promise, and proposes a few
  candidates a page, each with a caption and **where and when it was shot** (the same street at one in the
  afternoon and ten at night are different pictures, and a reader should know which they are looking at).
- The candidates go onto numbered contact sheets, six a sheet, each tile labelled with its page and number
  (`tools/wiki/pictures.py sheets`). Choosing is then one line: "harbour #0, lamps #2".
- **A sheet is for choosing, never for judging.** Every picked picture is opened and looked at at full size before
  the build, for the things that only show at full size: a figure standing inside a wall, an old sign, a prop that
  has since been removed.
- The build resizes each picture and renames it after its page, so no source file name reaches the site.

### 5. The build is whole

`build.py` writes every page again on every run, and removes pages the outline no longer names. Nothing in the
output is ever edited. A page's status comes from the outline if a person set it, else from its facts item; a
section rolls up the statuses under it ("3 built, 1 partly built"). An optional tracker page lists every page by
priority with its next step and anything waiting on a decision.

### 6. An update pass after each batch of merged work

Research is expensive and runs rarely. Between research passes, after each batch of work is merged, one agent runs
an update pass (`tools/wiki/templates/update.md`): it reads the notes the merged changes left, their stills and the
reviewers' lists of what is unfinished, and rewrites the notes of the pages those changes touched. The facts files
are left as they were. A note carries its date and says it is the newer word, so a reader can see the history: the
research facts at the foot of a page, and the newer note above them.

Every page that describes a system ends with what it does not do yet, under "still in development". Unfinished
things are shown and labelled, never left out: the wiki is for the people making the game, and a page that hides
the gaps is worse than no page.

## Which jobs need a careful read

Not every step needs the strongest model, and running it everywhere costs more than it buys.

| Job | Needs | Why |
|---|---|---|
| Research | a careful read | deciding "built" against "planned" means reading code and notes against each other, and settling contradictions is judgment |
| The update pass | a careful read | it has to know what on a page is now out of date |
| Choosing pictures by name and proposing captions | a smaller model is enough | the work is searching and describing |
| Judging each picked picture at full size against the rules | a careful look | the faults are small and the cost of missing one is high |
| Checking that every fact has a source, counting statuses | a smaller model, or a script | it is mechanical |
| Import, build, sheets, resizing | scripts | never ask a model to do what a script does the same way every time |

## What went wrong, and what fixed it

- **Headings that grew words.** The outline asked for "Map"; the researcher wrote "Map (the city as a whole)". An
  exact lookup finds nothing and the page comes out without its facts. Now the build matches the heading exactly,
  then by its start, then anywhere, and prints every miss, and `--strict` fails the build on one.
- **One place, three names.** A business had its name on the sign, another in the code, and an older one in the
  early plans (it was renamed). Researchers searching by the sign's name found half the sources. Now the task text
  gives every item's other names: the code's, and any it used to have.
- **The design document was older than the code.** The first facts quoted the design document's numbers where the
  code had moved on. Now the template says the code and the data beat a plan, and a researcher lists the older
  number as a contradiction instead of choosing quietly. The same happened between two tables of opening hours
  that disagreed for most of the businesses: the page says which table it follows.
- **Words from the sources reached the facts.** Code names carry the team's shorthand. The import step's rules and
  its must-not-survive list fixed it for good; the researchers' own rewriting was never enough on its own.
- **A sheet is not evidence.** At a sixth of its size a figure standing inside a counter, or an old sign, does not
  show. So nothing is judged on a sheet: a sheet chooses, the full-size look judges.
- **Stills go out of date.** A shop was renamed and the best still of it showed the old sign; a prop was taken out
  of the game and still stood in older stills. The picture agent notes what is out of date in each candidate, and
  the next update pass replaces it.
- **The rules for what a picture may show changed between passes.** The rules therefore travel in the text of
  each pass, every time, never in an agent's memory of an earlier one.
- **"Built" did not say whether a player could meet it.** Some systems were built and switched off by default.
  The page says so in its first line: built, switched off.
- **The first site was hundreds of megabytes**: full-size stills and every music file. The build now resizes
  pictures; the sample in this repo is cut to the pages that are ready to be read by a stranger, at 1280 pixels.

## Try it

```sh
cd tools/wiki
python build.py --project example          # then open example/site/index.html
```

The example is a made-up game of four pages, with a researcher's raw facts file, the wording rules, the candidate
pictures and the picks, so every step of the loop can be run on it. `wiki-sample/` holds a cut-down build of the
game's own wiki, made with the same tool.
