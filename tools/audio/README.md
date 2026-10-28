# audio: loudness and tempo, measured

## The problem

A game soundtrack made with a music generator arrives as files nobody has measured. Two numbers go wrong
without anyone noticing: how loud each track is (a streaming platform turns loud uploads down, and a game's
mix wants its records level with each other) and what tempo it really plays at (the generator does not keep the
tempo its prompt asks for, so lights or dancers set from the prompt step off the beat).

## The method

**Loudness.** Every published track is gained to **-14 LUFS integrated**, with its **true peak at or under
-1.5 dBTP**, and **no limiter**: one straight gain, nothing else. When a track's true peak would pass the ceiling
before it reaches -14, the gain stops at the ceiling and the track ships quieter. A platform only turns loud
uploads down, so a track at -14.8 plays a little under the others; squashing it to reach the number would cost
more than the 0.8 dB. Measure the encoded file too: a lossy encoder can overshoot the true peak by a decibel, so
the final gain is set from the encode, not the master.

**Tempo.** Measured from the file, never copied from the prompt. Of six generated records measured for this
note, prompts that asked for 74, 110 and 78 BPM came back at about 67.5, 106.5 and 67.5, and not one of the six
landed within half a beat a minute of its prompt. Anything in the game that moves on the beat reads the
measured number.

| Script | Measures |
|---|---|
| `measure_loudness.py` | integrated loudness (an approximation of ITU-R BS.1770-4), 4x-oversampled true peak, sample peak; with `--target` the straight gain and where it lands |
| `measure_tempo.py` | the tempo by spectral-flux onsets and autocorrelation, refined past the frame grid; compares to a JSON table and can write it |

## How to run it

```sh
pip install numpy                     # PyAV (pip install av) only for files that are not WAV

python measure_loudness.py --files --target -14 --ceiling -1.5 Music/
python measure_loudness.py --group "^VO_([A-Za-z0-9]+)_" VO/      # voice lines grouped by speaker
python measure_tempo.py Music/club-01.wav --brief 78             # search near what the prompt asked for
python measure_tempo.py Music/ --table tempos.json               # exit 1 if a table value is off
python measure_tempo.py Music/ --table tempos.json --write
```

A test that needs no music: a click track at a known tempo. On a 20-second click at 96 BPM the tracker reads
96.0; on a 1 kHz sine at -20 dBFS the meter reads -23.0 LUFS, which is what the standard says it should.

## What it does not do

- The loudness meter is not certified and has not been run against the EBU test set. Use it to compare files
  and to land near a target, not to sign off a broadcast.
- Neither tool changes audio. They measure; your encoder applies the gain.
- With no `--brief`, the tempo search runs over 60-180 BPM and can return half or double the tempo a listener
  would tap. Give it the prompt's number when you have one: it searches 0.8 to 1.25 of it.
- Six-eight and other compound meters: the tracker finds the pulse it finds. Check it by ear once per record.
