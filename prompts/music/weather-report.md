# Weather Report

- **What:** the style prompt, the excluded styles and the lyrics, exactly as entered for the released take.
- **Needs:** Suno, Custom mode (model v6).
- **Fits:** one record of the soundtrack: three takes, one kept by ear, its tempo measured before use.
- **Taken:** 28 Oct 2026.

Roxie Monsoon, on Pinky Ring Records (invented artists on an invented label). Suno, Custom mode, model v6.

The prompt asks for 140 BPM; the record plays at about 140.6, measured from the file with `tools/audio/measure_tempo.py`.

## Style of Music

```text
Hard Atlanta strip-club trap anthem at 140 BPM with a half-time bounce, booming 808s that slide, rapid triplet hi-hat rolls, sharp claps, crowd chants answering every line of the hook. A 1970s funk band on top: staccato horn-section stabs, a clavinet riff, wah-wah guitar chops, a timpani fill into each hook. Female rapper, commanding and playful, tight pockets and a chanted hook with ad-libs. Loud glossy modern club mix, huge low end, celebratory, money in the air.
```

## Exclude Styles

```text
rock, country, acoustic, lo-fi, ballad, male lead vocal, EDM drop
```

## Lyrics

Words in square brackets are directions to the model, not lyrics; words in round brackets are the backing vocal or the crowd answering.

```text
[Intro: horn stabs, crowd noise, female rapper spoken like a newsreader]
We interrupt this program.
Peach Street, check your umbrellas.

[Hook: female rapper, chanted, crowd answers]
Forecast: rain (rain!)
In the Velvet Room (room!)
Hundred percent chance (chance!)
From the chandelier down to my shoes
Forecast: rain (rain!)
Better bring a broom (broom!)
When the ones come down like that
Baby, that's the weather report

[Verse 1]
I'm a front, I'm a system, I'm a pressure drop
Walked on stage and the whole bar stopped
Six-inch heels on a lacquer top
Tip rail looking like a bumper crop
He said what's your name, I said read the sign
He said what's it cost, I said read my mind
Melania takes thirty, the rest is mine
And I count it twice 'cause I like the rhyme

[Hook]

[Verse 2]
Ms. Ruby did the hair, that's a crown, not a style
Dressed like a payday, walk like a mile
Man from the Heights wanna take me out the life
Condo and a Buick, wanna call me wife
I said baby, that's sweet, that's nice
But I made your rent on a Tuesday night
Put your hands up if you paid your own light
Put 'em up twice if you did it in spite

[Bridge: drums drop out, clavinet and claps]
Drip, drop
Drip, drop
Don't stop
Make the clouds pop

[Hook: full, with horns]

[Outro: spoken over horn stabs]
Back to you in the studio.
```
