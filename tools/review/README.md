# review: one HTML file a reviewer opens anywhere

## The problem

A verification pass ends with dozens of captures and a page that shows them beside their verdicts. The page
works on the machine that made it and nowhere else: its pictures are files next to it, its data is a JSON file
a browser will not `fetch()` from the file system, and a phone or a tablet has neither. The reviewer is often
away from the desk.

## The approach

`make_single_file.py` writes the page as one self-contained HTML file: every local picture as a `data:` URI
(shrunk to a phone's size and re-encoded as JPEG), every local script and stylesheet inline, and each data file
as a `window.NAME = {...}` block. Pictures named inside the data go into a lookup, `window.REVIEW_IMG`, so the
same page script works beside its files (the path) and in the single file (the inlined picture):

```js
img.src = (window.REVIEW_IMG || {})[item.picture] || item.picture;
```

Put the page's own data loader between `<!-- DATA -->` and `<!-- /DATA -->` and the tool replaces exactly that
block; without the markers the data goes before `</head>`.

## How to run it

```sh
pip install pillow          # optional: without it, macOS sips shrinks the pictures, else they go in full size

python make_single_file.py review/index.html --out review-offline.html
python make_single_file.py review/index.html --data items=review/items.json --max 900 --quality 65 \
    --out review-offline.html
```

It prints how many pictures went in, how big they were on disk and how big the file is. Past about 60 MB a phone
struggles: lower `--max` and `--quality`. Exit 1 if a referenced picture or script is missing (the file is
still written, with the missing reference left as it was).

## What it does not do

- It does not make the page. Bring your own `index.html`; the tool only packs it.
- Remote URLs (`https://...`) are left as links, so a page that loads a library from a CDN still needs a network.
- Answers a reviewer types into the page live in that browser's storage. Give the page an export button if the
  answers have to come back.
- Pictures are re-encoded as JPEG: transparency is flattened. Fine for captures, wrong for a logo on a
  coloured ground.
