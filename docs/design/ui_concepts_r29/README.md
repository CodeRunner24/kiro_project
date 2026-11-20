# R-29 UI concepts (Frankenstein lab redesign)

Mockups at 1600x1000, rendered by `make_mockups.py` (headless Chromium via Playwright). Every number is read from a recorded artifact (see `facts_used.json`: file + JSON pointer per value); images are recorded artifacts referenced by relative path. Data shown: world drawing_rev_b, version 2 (wider river) and version 3 (longer bridge).

All three concepts share the same simplification: one step on screen at a time (four steps instead of twelve panels), one primary action per screen, a large world view or replay, a plain-language result with the real k of N count, and a "Lab notes" expander that holds run IDs, seeds, start jitter, fall points, file links and every evidence label that does not fit in the one-line captions. Evidence labels kept on screen: "code-drawn example, not a hand drawing", "learned tester (PPO)" vs "hand-written reference, not RL", and the note that the recorded drawing_rev_b fix was applied by the scripted loop through the same functions Kiro's MCP tools call. The recorded demo would use the same look with its 9 recorded steps grouped under these 4 steps, the "Recorded demo" banner kept at the top and run IDs inside the expander.

## A · The Lab Bench

A bright mad-scientist laboratory. The header is a copper pipe with the cute monster-head logo and the title in Creepster; the four steps (Draw, Bring to life, Test, Fix) are glass bulbs on a copper wire, and the current bulb glows yellow. Along the bottom, a wooden shelf holds five specimen jars: the six technologies as the monster's parts (Eyes = computer vision, Brain = Gemma 4 + SAM 3.1, Heart = Unreal Engine 5.8, Legs = PPO tester, Arms = Kiro MCP). Jars light up green when their part has worked, yellow while it works and red when it failed. The start screen puts the drawing on an operating table with brass clamps next to a big knife switch and one primary button, "Bring it to life". The result screen is a large brass-framed monitor with the replay and one verdict card in plain words, a to-scale bridge sketch and one button ("Ask Kiro to fix it"). The fix screen opens with "It's alive!" between two lightning bolts. Run IDs, seeds and files sit behind a "Lab notes" expander.

- Tone: light
- Palette: tiled lab wall #EEF2E6 (grid #DCE3D2), ink #24322A, monster green #5DA94A / #2F6B2A, copper pipe #B8662E, brass #D9A441, shelf wood #C9A27A / #8A5A3B, spark #FFE14D, fail red #D64541, white cards
- Fonts: Creepster (title and "It's alive!", SIL OFL 1.1), Nunito (all UI text, SIL OFL 1.1)
- Screens: `a_1_start.png`, `a_2_result.png`, `a_3_fix.png`

## B · The Monster Is the Map

A big friendly Frankenstein's monster fills the left third of every screen. Its body is the progress bar: the hand holds your drawing, the eyes are computer vision, the brain in a glass dome is Gemma 4 + SAM 3.1, the heart is Unreal Engine 5.8, the legs are the PPO tester and the arm with the wrench is Kiro's MCP tools. Each part is grey until it has run, then lights up green; the active part glows yellow and a failed part glows red. On the start screen the monster is asleep (closed eyes, "z z"), on the fall result it is awake and worried with red legs, and after Kiro's fix it grins with every part lit. The right side shows one step at a time: a short step line, a taped paper drawing or a large replay, the result as the monster's speech bubble in plain words, a "Why" card with the to-scale bridge sketch, and a single pill-shaped primary button. Details sit behind a "Lab notes" expander.

- Tone: light
- Palette: bone background #F6F3EA, white cards, ink #26302A, monster skin #8CC152 / #4E8A2F, jacket #6E7F91, electric purple #7B5EA7, spark #FFD23F, fail red #E0524F, ok green #3E9B4F
- Fonts: Fredoka (UI and titles, SIL OFL 1.1), Patrick Hand (the monster's speech bubble, SIL OFL 1.1)
- Screens: `b_1_start.png`, `b_2_result.png`, `b_3_fix.png`

## C · Storm Tower Control Panel (contrast option, darker)

The contrast option, labelled as such on every screen: a stormy tower lab at night with lightning bolts in the header, but every working surface is a light cream control panel so text stays readable. The steps are four indicator lamps on a brass bar (Draw, Alive, Test, Fix). The start screen has a specimen drawer of examples, the drawing on a slab, and a master switch with one primary button. The result screen is a large copper-framed monitor and a console with a "Crossing meter" gauge whose needle shows k of N runs, the plain-language verdict, the to-scale bridge sketch and one button ("Call Kiro to fix it"). The fix screen stamps "It's alive!" over the replay and the gauge swings to 10 of 10. Details sit behind a "Lab notes" expander.

- Tone: contrast: darker slate wall, light panels
- Palette: storm slate wall #2E3846 to #46556A, cream panels #ECE6D6, ink #1F2630, glow green #9BE15D / #3E7A22, copper bezel #D08C4A, brass lamp bar #D6B06A / #9C7434, volt cyan #6FE7FF, amber #FFC94D, fail red #D64541
- Fonts: Metal Mania (title and "It's alive!", SIL OFL 1.1), Atkinson Hyperlegible (UI, SIL OFL 1.1)
- Screens: `c_1_start.png`, `c_2_result.png`, `c_3_fix.png`

## Fonts

All fonts are from github.com/google/fonts (`ofl/`), SIL Open Font License 1.1; license texts are in `fonts/OFL-*.txt`. Download script: `fetch_fonts.py`.
