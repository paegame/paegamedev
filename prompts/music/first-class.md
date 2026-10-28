# First Class

- **What:** the style prompt, the excluded styles and the lyrics, exactly as entered for the released take.
- **Needs:** Suno, Custom mode (model v6).
- **Fits:** one record of the soundtrack: three takes, one kept by ear, its tempo measured before use.
- **Taken:** 28 Oct 2026.

Earl & Marguerite, on Pinky Ring Records (invented artists on an invented label). Suno, Custom mode, model v6.

The prompt asks for 110 BPM; the record plays at about 106.5, measured from the file with `tools/audio/measure_tempo.py`.

## Style of Music

```text
Amapiano and Afrobeats at 110 BPM, a rolling log-drum bass line, shakers, soft rim clicks, congas, a slow steady groove that never hurries. 1970s West African funk on top: a bright interlocking guitar line, a warm horn section playing long phrases, Fender Rhodes, a little organ. A smooth male singer and a warm female singer trading lines and harmonising on the chorus. Spacious, warm, glowing mix, late and easy, a slow dance.
```

## Exclude Styles

```text
rock, country, trap hi-hats, aggressive, screaming, EDM drop, lo-fi
```

## Lyrics

Words in square brackets are directions to the model, not lyrics; words in round brackets are the backing vocal or the crowd answering.

```text
[Intro: log drum, shakers, Rhodes, a horn line]

[Verse 1: male singer, smooth]
Midnight's gone and the room got slow
Everybody left that was leaving, though
You by the mirror with the gold on your wrist
Moving like a letter that was sealed with a kiss

[Pre-Chorus: female singer]
No ticket, no bag, no gate, no line
Close your eyes, baby, we're already flying

[Chorus: both, call and answer]
First class (first class), no seatbelt sign
First class (first class), your hand in mine
Last dance of the night, first class all the way
We ain't going nowhere, and we'll be there all day
First class

[Verse 2: female singer]
Runway lights on a purple floor
Captain says we're cruising, he don't say no more
You been on the corner, you been on your feet
Put 'em up, baby, this a window seat

[Pre-Chorus]

[Chorus]

[Bridge: horns and guitar line, the log drum drops out and comes back]
Oh-oh, oh-oh
Take it slow, take it slow

[Chorus: full]

[Outro: shakers and Rhodes, fade]
```
