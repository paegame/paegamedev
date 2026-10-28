# Slow Money

- **What:** the style prompt, the excluded styles and the lyrics, exactly as entered for the released take.
- **Needs:** Suno, Custom mode (model v6).
- **Fits:** one record of the soundtrack: three takes, one kept by ear, its tempo measured before use.
- **Taken:** 28 Oct 2026.

Yvette Starling, on Pinky Ring Records (invented artists on an invented label). Suno, Custom mode, model v6.

The prompt asks for 62 BPM; the record plays at about 61.2, measured from the file with `tools/audio/measure_tempo.py`.

## Style of Music

```text
Trapsoul slow jam at 62 BPM in a swaying six-eight, a soft deep 808, brushed rimshots, sparse slow hi-hats, finger snaps. A 1970s quiet-storm band: Fender Rhodes with tremolo, a talkbox answering every line of the chorus, lush strings, a harp glissando, clean guitar with a little wah. Female R&B singer, close and breathy, unhurried, with stacked harmonies in the chorus. Intimate warm mix, candlelight, velvet, slow and certain.
```

## Exclude Styles

```text
fast tempo, EDM, rock, rap verse, aggressive, distorted 808, country
```

## Lyrics

Words in square brackets are directions to the model, not lyrics; words in round brackets are the backing vocal or the crowd answering.

```text
[Intro: Rhodes and talkbox melody, slow 808]

[Verse 1: female singer, close and breathy]
Lights down low, turn the hurry off
Clock on the wall, let it run, let it stop
You been counting all day, put the pencil down
I'm the only number in the room right now

[Pre-Chorus]
Fast money comes and it don't stay long
Let me show you how to make it last a whole song

[Chorus: stacked harmonies, talkbox answering]
Slow money, slow
Take your time with me
Slow money, slow
That's the best kind to be
Every dollar that you lay down easy
Comes back around, believe me
Slow money, slow

[Verse 2]
Velvet on the wall and the mirror ball turning
Somebody's candle on the next table burning
You got a whole street waiting outside
Let it wait, let it wait, baby, let it ride

[Pre-Chorus]

[Chorus]

[Bridge: talkbox solo over strings]
Slow
Money

[Chorus: soft, the last time]

[Outro: Rhodes alone]
```
