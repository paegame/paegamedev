# music: style prompts and lyrics for a 1970s soundtrack

The game's soundtrack is generated with Suno in Custom mode, written to sound like records from a 1970s that
never ended. Five of the published singles are here, each with its style prompt, its excluded styles and its
lyrics, exactly as they were entered for the take that was released.

| File | Form | Prompt asked | Plays at |
|---|---|---|---|
| `weather-report.md` | Atlanta strip-club trap played by a 1970s funk band | 140 | about 140.6 |
| `slow-money.md` | trapsoul slow jam on a quiet-storm band | 62 | about 61.2 |
| `first-class.md` | amapiano and Afrobeats, an Afro-soul duet | 110 | about 106.5 |
| `lord-the-rent.md` | 1976 gospel-soul ballad in six-eight | 66 | about 64.6 |
| `babylon-on-the-boulevard.md` | 1976 roots reggae | 74 | about 67.5 |

"Plays at" is measured from the released file with `tools/audio/measure_tempo.py`. None of them plays at the
tempo its prompt asked for; anything in the game that moves on the beat reads the measured number.

## The style prompt, in four sentences

Every style block is four sentences in the same order:

1. **the form and the drums** (with a BPM: it steers the feel even when the result misses the number);
2. **the band**, as instruments, in period: wah-wah guitar, Rhodes, clavinet, a horn section, strings, a talkbox;
3. **the voice**: who sings, how close, how hard, who answers;
4. **the mix and the mood**, in a few concrete words.

Delete the second sentence and the same block gives a present-day record; that is the switch between the club's
modern forms and the period's band. **No artist or song names**: the model drops or refuses them, so the sound is
described in musical terms. The excluded styles say what the take must not drift into (a reggae record excludes
dancehall and drum machines; a slow jam excludes a rap verse).

## The lyrics

- Words in **square brackets** are directions to the model (`[Chorus: the choir answers]`), not lyrics.
- Words in **round brackets** are the backing vocal or the crowd answering.
- Written clean enough for the model's filter: innuendo, money and swagger, no slurs.
- A record written for release outside the game keeps the game's names out of its title and its hook; it may nod
  to one place at most. *Babylon on the Boulevard* was written that way, with no name from the game at all. The
  older club records were written for the game's own club first and carry its places in their verses.

## The takes

Three takes of each, kept by ear: the one whose hook you can hum after one listen and whose low end still reads
on a laptop's speakers. The settings that were recorded with a take are in its file.

Two more of the published singles, the title track and a reggae record, are not in this drop: the exact text
entered for their released takes could not be confirmed, and a prompt shown here is the prompt that was run or
nothing.

The lyrics are under the content licence like the rest of this folder (`LICENSE-CONTENT`): cover them, with
attribution. The released recordings are not in this repository and are not licensed by it.
