# sleeves: a predicament, not a portrait

The game's soundtrack is released as singles on an invented 1970s record label, each with a painted sleeve made
in an image model's chat. The easy sleeve is a stage portrait: the singer, looking good, in the light. A portrait
says who sings, not what the song is about, and at thumbnail size one portrait looks like the next.

## The rule

A new sleeve paints the song's **predicament**: the confrontation or the split the song is about, caught one
second before it resolves.

- **Two figures**, close, from the waist up, filling about two thirds of the sleeve's height.
- **The hook's barrier or prop between them, at the centre of the frame**: the door, the rope, the gap between two
  hands. If the chorus is about a door, the door is in the middle of the picture.
- The picture and the chorus's first line say the same thing, so a fifteen-second video that opens on the sleeve
  and plays the chorus reads at once.

## The craft in the prompts

- **Say the format first and say it twice**: square 1:1, a sleeve seen flat and straight on, no mock-up, no record,
  no hands holding it. An image model drifts to 4:3 or 16:9; when it does, one line in the same chat fixes it.
- **Name the style by its period, not by an artist**: "in the manner of a 1976 gospel-soul label's cover: one
  painted scene, flat warm colour with hard edges and a little grain".
- **Give every colour as a hex value**, and say where each one may appear (the gold only on the earrings and in
  the logo, the purple only in the floor lights).
- **Spell out every word on the sleeve and forbid the rest**: the name, the title, the catalogue number, the word
  STEREO, and "those are the only words on the sleeve". Without that line the model invents track lists, stickers
  and slogans.
- **Forbid writing inside the picture**: no sign, no ticket, no numbers on a door. Painted text inside a scene is
  where image models garble.
- **Invented people on an invented label**: no real singer's face or likeness, no real record, label or airline,
  no real trade dress.
- **Fix a fault in the same chat with one line naming it**, not with a new prompt: the chat holds the faces.

## The files

| File | The song | The predicament |
|---|---|---|
| `lord-the-rent.md` | *Lord, the Rent*, a 1976 gospel-soul ballad | the first of the month at the door: she holds out bills that are not enough, the landlord waits on the step |
| `first-class.md` | *First Class*, an Afro-soul duet for a nightclub's last dance | his open hand held out, hers halfway to it, the gap at the centre |

Each file holds the prompt text only, verbatim; its header says whether it is confirmed as run. The label's logo was attached to each run and is not part of this
repo; to run a prompt without a logo of your own, delete the sentences that mention it.
