# Measure, never assume

Every substantial bug in this game's tooling was a quantity assumed instead of measured, or measured from the
wrong thing. The rule that came out of them: before a fix, measure the fault; before a pass, measure the result;
and check that the instrument can fail.

## Seven of the bugs that taught it

**1. The arm through the sleeve.** A character's arm showed through the back of a coat sleeve. The shoulder was
rebuilt by eye eight times. Then a dump of the skinned vertices, in the live pose and the reference pose, and a
ray cast from the camera to every arm vertex found every bare vertex in one run: all of them at the elbow. The
sleeve was a straight tube past a bent joint. The shoulder had never been the problem.

**2. The re-import that said yes.** An asset re-imported into the editor reported success and kept its old
geometry, because the session had already loaded it. Hours went into "fixes" that were never on screen. Now:
relaunch, import with Play stopped, then look.

**3. The metric that passed before the change.** A measure of the coat's surface contrast was written to prove
a cloth change worked. It passed after the change, and it also passed before it: it was measuring the light, not
the cloth. Its replacement measures the fabric's fine variation on a flat panel inside a mask, and was first run
on the known-bad captures to see it fail.

**4. The tempo from the prompt.** Lights and dancers were set to the tempo each music prompt asked for. Most
records do not play at that tempo (one asked for 78 BPM and plays at about 67.5), so everything that moved on the
beat drifted off it. The tempos are now measured from the audio (`tools/audio/measure_tempo.py`).

**5. The answer from the wrong process.** A headless check booted the game beside the open editor and started
its own copy of the editor's network server on the same port. For a while the editor-lane agent's questions were
answered by the headless boot: a different world, believable numbers. Nothing failed; the numbers were simply
about the wrong thing. Now every headless boot turns that server off (`tools/unreal-agent/headless_flags.py`).

**6. The distance measured in the wrong session.** Level-of-detail switch distances were measured right after
an import, in the session that did the import. In the next session they were different: the importing session's values are
not the ones a fresh session loads. Now they are measured in a session that loaded the meshes from disk.

**7. The frame times taken with the clock stopped.** Every change that could cost frame time came with a frame
reading, and every reading was fine. The readings were all taken with the game's hour held still, so that the
light was the same from one run to the next. Holding the hour also stopped a step that ran once every game
minute: a refresh of the shop fronts that woke several systems, each of which walked every part of the city
generator. With the clock running, the game froze for half a second to three quarters of a second once a game
minute, and had done for days. No reading showed it, because no reading ran the clock. Now a frame proof for
anything that touches a timed step is taken with the clock live for a whole game day, and it counts the frames
over a tenth of a second rather than reporting an average.

## The habits

- **Measure the fault before touching the fix.** A dump, a count, a capture from a fixed position. If you cannot
  measure it, you cannot know you fixed it.
- **Prove the instrument fails.** Run every new check on a known-bad case first. A check that cannot fail is
  decoration.
- **Measure the thing, not its neighbour.** The cloth, not the light; the record, not its prompt; the editor, not
  whichever process answered.
- **Measure in the conditions that ship.** A fresh session, the packaged build, the encoded file, the clock
  running.
- **Count the worst frames, not the mean.** A freeze once a minute hardly moves an average.
- **Write the number down.** "Looks right" does not survive the next change; "0.31 ms, 600 frames" does.
