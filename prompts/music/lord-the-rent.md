# Lord, the Rent

- **What:** the style prompt, the excluded styles and the lyrics, exactly as entered for the released take.
- **Needs:** Suno, Custom mode (model v6).
- **Fits:** one record of the soundtrack: three takes, one kept by ear, its tempo measured before use.
- **Taken:** 28 Oct 2026.

Sister Bernice Pettaway & the First of the Month Choir, on Pinky Ring Records (invented artists on an invented label). Suno, Custom mode, model v6; Style Influence 74%, Weirdness 22%, Vocal Gender Female.

The prompt asks for 66 BPM; the record plays at about 64.6, measured from the file with `tools/audio/measure_tempo.py`.

## Style of Music

```text
Gospel-soul ballad at 66 BPM in a slow six-eight sway, a soft kick, a brushed snare, a tambourine on the back beat, a bass that moves only on the changes. A 1976 Sunday-morning soul session played live: a Hammond organ with a slow rotating speaker, a grand piano, a clean guitar with a little tremolo, a string section arriving on the second chorus, a choir of twelve. A female contralto lead, church-trained, warm and enormous, holding back until the last chorus and then not, with a full gospel choir answering her. Warm, roomy, analog mix with the choir wide behind her, grief and joy at once, a hymn with a landlord in it.
```

## Exclude Styles

```text
trap, 808, EDM, modern pop, autotune, rock, country, lo-fi, rap, fast tempo
```

## Lyrics

Words in square brackets are directions to the model, not lyrics; words in round brackets are the backing vocal or the crowd answering.

```text
[Intro: organ and piano, the tambourine, the choir hums]
Mm, mm

[Verse 1: contralto lead, held back]
First of the month comes round like a Sunday
Lands on my door like a brick through the glass
I did the hair, I did the hours, I did the counting
And the counting came up short, like the counting always has

[Chorus: the choir answers]
Lord, the rent (the rent)
Lord, the rent (the rent)
I ain't asking for a mansion, I ain't asking for a car
Just enough to keep the door where the door already are
Lord, the rent

[Verse 2]
Eddie's got a loan with a smile on the paper
Lucky's got a bottle with a prayer on the bag
Ruby says, baby, you can pay me on Tuesday
And Tuesday's the one day I ain't ever had

[Chorus: strings arrive]

[Bridge: organ swells, the lead opens up, the choir in full]
I know the street don't love nobody
And the street don't ever lie
But the street don't collect on the first of the month
That's a man, and he's standing outside

[Chorus: full, the lead over the top, ad-libs]
Lord (the rent!)
Oh Lord (the rent!)
Just enough, just enough
To keep the door where the door already are

[Outro: organ and piano, the choir hums, the tambourine stops]
Mm, the rent
Mm
```
