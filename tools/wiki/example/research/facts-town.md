# The Town: facts for the wiki

Searched: the design notes (Design/Town.md, Design/Lamps.md), the game's data (Data/Lamps.json, Data/Town.json), the
code (Source/Lamps/, Source/Tide/) and the change notes (Notes/Changes/). Most useful: Data/Lamps.json (every lamp
and its round), Source/Lamps/LampRule.h (how a lamp is lit and how long it burns), Notes/Changes/Lamps-2.md (what
the last change to the lamps actually built). "KESTREL" in the code is the project's working name for the game.

## The harbour
- **Status:** BUILT
- **In the game today:** The quay runs the length of the harbour with six lamps on it; the breakwater ends at a
  red and white lighthouse that is lit at dusk by itself, not by the player (source: Data/Town.json, "quay"; Source/Town/Lighthouse.cpp header). KESTREL starts every evening on the quay at
  18:00 (source: Source/Town/Evening.cpp, StartEvening).
- **Planned or decided:** none found.
- **Open questions:** none found.
- **Key numbers:** 6 quay lamps; 1 lighthouse (source: Data/Town.json).
- **Sources:** Data/Town.json; Source/Town/Lighthouse.cpp; Source/Town/Evening.cpp.

## Street lamps
- **Status:** PARTLY BUILT
- **In the game today:** 36 lamps stand on two rounds, the Quay Round (16) and the Hill Round (20) (source: Data/Lamps.json, counted). A lamp is lit by holding the
  pole up to it for two seconds; it burns for nine game hours and goes out (source: Source/Lamps/LampRule.h, LightTime and BurnHours). The wind that can
  blow a lamp out is written in the rule but switched off (source: Source/Lamps/LampRule.h, bWindOn false).
- **Planned or decided:** a lamp left unlit at nightfall makes its street darker for the night (source: Design/Lamps.md, "Missed lamps").
- **Open questions:** CONTRADICTION: Design/Lamps.md says 40 lamps; Data/Lamps.json places 36. The game is what the
  data places: the wiki says 36 and lists the difference (Notes/Changes/Lamps-2.md says four lamps were cut from the
  Hill Round for the steps' sake). Whether a missed lamp costs the player anything is marked "to decide" in Design/Lamps.md.
- **Key numbers:** 36 lamps (16 + 20); 2 seconds to light; 9 game hours to burn out.
- **Sources:** Data/Lamps.json; Source/Lamps/LampRule.h; Design/Lamps.md; Notes/Changes/Lamps-2.md.

## The tide clock
- **Status:** PLANNED
- **In the game today:** nothing found: the evening ends at 23:00 on a fixed clock (source: Source/Town/Evening.cpp, EndHour).
- **Planned or decided:** the evening is to end when the tide turns, which moves about 50 minutes a day (source: Design/Town.md, "The tide").
- **Open questions:** none found.
- **Key numbers:** about 50 minutes later each day (source: Design/Town.md).
- **Sources:** Design/Town.md; Source/Town/Evening.cpp.
