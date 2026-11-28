# Prompt & design iteration log (evidence for "Quality of AI use", 25 pts)

Every change below was measured with our own evaluation scripts on Ameer's laptop (free-tier Gemini, 28 Nov 2026).
Full result tables: [`eval_annotation.md`](eval_annotation.md) · [`eval_brain.md`](eval_brain.md).

| # | Time | Component | Problem observed | Change | Measured result |
|---|---|---|---|---|---|
| 1 | 10:30 | design | Describing the whole picture (what existing apps do) loses the diagram's spatial structure, and streaming video to AI is slow, costly and not private | **Finger-guided exploration**: AI labels the parts **once**; local hand tracking does the real-time work | Instant feedback, works offline after labelling, 1 AI call per diagram |
| 2 | 10:45 | brain | Risk of confident made-up answers | Rule: say «مش متأكد، الأحسن تسأل معلمك» instead of guessing; answers grounded in the verified diagram data | — |
| 3 | 11:20 | models | Hard-coded model names were retired (404) on the free tier | `check_gemini.py` lists available models and auto-picks the newest working one | Picked `gemini-3.6-flash` |
| 4 | 11:35 | models | Free-tier spikes: 503 "high demand" / 429 quota → errors and 28–30 s answers | Automatic fallback chain (lite models first, separate quota), 60 s timeout, one short back-off pass | No failed calls in the next runs |
| 5 | 11:39 | annotate v1 | AI returned only **4 elements**: big components only, no wires, no battery poles. A blind student touching a wire heard nothing | — (baseline) | **6/14 parts found (43%)** |
| 6 | 11:43 | annotate **v2** | Same | Prompt asks for **fine granularity**: sub-parts (terminals, chambers, axes), **one element per wire/vessel/arrow segment**, labels belong to their part, 8–30 elements | **12/14 parts found (86%)**, 12 elements |
| 7 | 11:50 | annotate post-processing | AI wire boxes are 1–2 px thin, so a fingertip (~1.5 cm) would almost never "hit" them | Minimum touchable box size (40/1000 of the page) applied to every element | Wires become touchable without the AI having to be pixel-perfect |
| 8 | 11:41 | brain v1 | 2/10 failed with *400 INVALID_ARGUMENT* on a fallback model that doesn't allow turning "thinking" off | Per-model retry with a simpler config | — |
| 9 | 11:44 | brain v2 | — | (fixes 4 + 8) | **10/10 correct intent, median 2.9 s, 0 visual words** (`gemini-3.6-flash`) |
| 10 | 11:46 | model choice | Is the faster "lite" model good enough for live questions? | Same 10 questions on `gemini-3.5-flash-lite` | **7/10, median 2.6 s**: 3 replies in the wrong JSON shape → **keep flash as primary**, lite only as fallback, and accept list-wrapped JSON |

| 11 | 12:20 | learning design | Basira helped a student *access* a diagram, but the challenge is to *learn differently* | Touch quiz (retrieval practice with instant feedback), connections, guided tour, graph sound, all **deterministic** from the checked data, no AI | 13/13 automated checks in the real tracker loop (`tools/learn_test.py`) |
| 12 | 12:20 | quiz UX | If Basira names every part during a quiz, the student can just sweep the page until they hear the answer | During a quiz only a soft tick marks "you are on a part"; the answer is judged after the finger rests 1 s; a wrong rest names that part ("لأ، هاد …") so it still teaches | covered by learn_test ("names not announced while answering") |
| 13 | 12:20 | connections | AI neighbour lists miss wire joins, so "what is the battery connected to?" would answer "a wire" | Follow wires through to real parts, and treat touching boxes as joined in wired diagrams | Circuit: battery ↔ bulb, switch; bulb ↔ resistor (all correct) |
| 14 | 12:20 | phone camera | Phone streams over Wi-Fi queue frames, so tracking lags seconds behind the finger | Read the stream on a background thread and process only the newest frame (`droid:<IP>`) | Simulated DroidCam stream: page found in 36/36 frames |

| 15 | 13:20 | explainable feedback | "لأ" alone doesn't teach; a blind student needs to know *why* and build a mental map | Wrong answers are explained from the diagram's structure: shortest chain(s) of parts between question and touched part (both sides of a loop), or where the right part is and what it sits between. Same reasoning drawn on screen; teacher summary per quiz | Sample circuit: all 8 non-connected pairs explained correctly (e.g. switch↔bulb: resistor on one side, battery on the other) |
| 16 | 13:20 | sustainability made visible | "Sustainable" is a claim judges can't see | Live on-screen counter: AI calls this session (only spoken questions call AI) | 0 during explore, guide, quiz, explanations |

| 17 | 14:50 | look mode | Prepared sheets cover only what a teacher labelled; lectures are full of slides, boards and charts | One Gemini vision call on a still frame, only on request; prompt: reading order, positions, charts with axes/trend/extremes/takeaway, "never guess numbers, say what you can't read"; line/bar chart data returned as numbers and played as tones; every look saved to lecture notes | 14/14 automated checks (`tools/look_test.py`, Gemini simulated); live accuracy to be checked on real slides |
| 18 | 14:50 | glasses audio | Blind student can't press SPACE, and the glasses mic is on the call, not the laptop | Basira records the call audio (Stereo Mix); asking by **holding an open hand up**; the call is muted on the laptop except while listening, so there is no echo | Simulated: one gesture → one recording; call un-muted only while listening |

| 19 | 15:35 | field test | Showing the graph sheet made Basira name circuit parts: every sheet uses the same 4 corner markers | Recognise the sheet by its drawing (page warped flat, correlation with every prepared sheet, switch after 2 agreeing checks) | Circuit vs graph: 0.88–0.97 match vs ≈0 for the wrong sheet, ~1 ms per check |
| 20 | 15:35 | field test | Holding another paper while the circuit was in view: answers still about the circuit (the diagram tutor never saw the image) | Every spoken question now includes the sharpest recent camera frame; prompt: answer about what is shown, never the prepared diagram when something else is held up | Simulated in `tools/look_test.py` |
| 21 | 15:35 | interaction | "Feels like a set of commands" | Conversation: memory of recent turns in every prompt, warm tutor persona with one short offer, Basira listens again after each answer (voice-activity detection: speech then 1.2 s silence sends, 5 s silence ends) | Simulated: follow-up sent with history; silence ends without an empty question |
| 22 | 15:35 | speed | Every follow-up re-uploaded the image | Sharpest frame of the last second; unchanged scene → follow-up answered from Basira's notes without the image; if the notes aren't enough the model asks for the image and Basira looks again automatically | Simulated: follow-up without upload; automatic re-look |

## Design decisions driven by user needs (design thinking)
- **No visual language**: every reply is checked for «شوف / شايف». Result: 0 in all runs.
- **Dialect**: Palestinian/Jordanian Arabic voice and wording. The test questions themselves are spoken in dialect by a different synthetic voice.
- **Touch first**: the AI answer says *where* to move ("حرّك إصبعك لفوق جهة البطارية"), and the deterministic guide (beeps + directions) takes over.
- **Teacher in the loop**: AI labels are reviewed once (review image + editable JSON), then shared with all students.
