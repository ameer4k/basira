# AGENTS.md: read this first (for humans AND their AI assistants)

**Basira (بصيرة)** helps blind and low-vision students learn from science diagrams by touch.
The student puts a finger on a printed diagram. A camera (Ray-Ban Meta glasses through a WhatsApp video call, or a phone or webcam) sees the page and the finger. Basira:
- says the name of whatever is under the finger, in Palestinian Arabic,
- explains a part if the finger rests on it,
- guides the finger to any part the student asks for ("وين البطارية؟"), using spoken directions and parking-sensor beeps.

Event: BZU–AUF AI Educathon 2026, Saturday 28 Nov, 9:00–17:00. Pitch: 3 min + 3 min Q&A.
Track: **Inclusive learning (التعلّم الشامل)**. Team of 3; each person owns one role.

## Which file is yours
| Person | Role brief | Owns |
|---|---|---|
| P1 (Ameer) | `docs/roles/P1_vision_hardware.md` | `tracker.py`, `tools/` |
| P2 | `docs/roles/P2_ai_voice.md` | `annotate.py`, `brain.py`, `audio.py`, `docs/PROMPT_LOG.md` |
| P3 (Ibrahim) | `docs/roles/P3_content_validation_pitch.md` | `look.py`, `call_audio.py`, `tools/look_test.py`, `learn.py`, `phone_mode.bat`, `tools/learn_test.py`, `tools/offline_check.py`, `diagrams/`, `sheets/`, `docs/EVIDENCE.md`, `docs/PITCH_NOTES.md`, `docs/TACTILE.md` |

**AI assistant:** read this file, `docs/JUDGING.md`, and your human's role brief. Then work through the phases in order, ticking each acceptance check. Some steps are physical (printing, holding the paper in front of the camera, talking to people): tell your human exactly what to do and wait for the result.

## Architecture (do not break these contracts)
```
camera frame ─► PageTracker (ArUco, 4 corner markers) ─► homography frame→sheet
            └─► FingerTracker (MediaPipe hands) ─► index fingertip (pointing hand on the page)
fingertip → sheet → diagram coords (0..1000) ─► hit-test elements.json ─► explore / guide state machine
                                                             └─► Audio (edge-tts Arabic, cached) + beeps
SPACE → mic WAV ─► Brain (1 Gemini call: transcript + intent + answer) ─► speech / start guidance
keys T/N/R/G or intents quiz/connections ─► learn.Learning (offline, from elements.json) ─► quiz · connections · tour · graph sound
keys L/K, or SPACE/open palm with NO sheet in view ─► look.Looker (1 Gemini vision call: still frame [+ question audio]) ─► speech · chart tones · lecture notes
```
- **Looker.look(frame, mode="summary|read|question", wav_bytes) →** `{transcript, kind, title, speech, text, series[]}`. `python tools/look_test.py` must pass after any tracker change.
- **learn.py hooks in tracker.py** (keep them): `self.learn = Learning(self)`, `learn.busy()/update()` replace explore during a quiz, `learn.tick()` every frame, `learn.key(k)`, `learn.handle_intent(r)`, `learn.stop()` on S/stop. `python tools/learn_test.py` must pass after any tracker change.
- **Coordinates:** `box_2d = [ymin, xmin, ymax, xmax]`, integers 0..1000, relative to the *diagram image* (`sheets/<name>.diagram.png`), not the printed sheet.
- **elements.json** = `{title_ar, summary_ar, elements:[{id, label_ar, label_en, box_2d, description_ar, neighbors[]}]}`. `tracker.py` depends on these exact keys.
- **Brain.ask(wav_bytes, current_id) →** `{transcript, intent: find|explain_all|connections|quiz|answer|stop, target_id|null, speech}`.
- **Optional `sonify`** in elements.json: `[[x,y],...]` (0..1000) = the plotted data line of a graph, for graph sound. Without it, the `line` polylines are used.
- **Audio:** `say(text, interrupt)`, `stop()`, `speaking()`, `beep(freq, dur, vol)`, `success()`, `prefetch(texts)`.
- Sheets are made by `make_sheet.py`. Never hand-edit `*.sheet.json`. Reprinting after regenerating a sheet is required.

## Team rules
1. `python selftest.py` must pass before every push.
2. Only edit the files you own. If you need a change in someone else's file, tell them.
3. Commit small and often: `git pull --rebase && git add -A && git commit -m "P2: ..." && git push`.
4. No API keys in git. Use environment variables (`GEMINI_API_KEY`).
5. No invented statistics anywhere (judges check). Every number needs a source in `docs/EVIDENCE.md`.

## How the jury scores (full detail in docs/JUDGING.md)
Relevance 30 · Quality of AI use 25 · Feasibility & impact 20 · **Ethics 15** · Pitch 10.
Everything we build should produce **evidence** for one of these.
