# Basira (بصيرة): AI that lets blind students explore science diagrams by touch

> **Easiest: double-click `Basira.bat` (Windows) or run `python gui.py`**: one window for setup, diagrams (AI labelling, review, print), running Basira, and evidence.
>
> **Team: start with [AGENTS.md](AGENTS.md), then your role brief in `docs/roles/`.** Judging criteria: [docs/JUDGING.md](docs/JUDGING.md).

The student puts a finger on a printed diagram. The camera (Ray-Ban Meta glasses, phone or webcam) sees the page and the finger. Basira names what's under the finger, explains it, and can guide the finger to any part ("وين البطارية؟") with voice and parking-sensor beeps.

## 1. Setup (each laptop, ~10 min)
**Windows shortcut:** double-click `run_setup.bat` (does all of the steps below), then `run_smoke.bat` (checks hand model, Arabic voice, camera and a simulated session; must print ALL PASSED).

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate     Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
# Windows PowerShell: $env:GEMINI_API_KEY="..."     Mac/Linux: export GEMINI_API_KEY=...
python selftest.py          # must print SELFTEST PASSED (no camera / keys needed)
python audio.py             # you should hear Basira speak Arabic + beeps
```
Optional env vars:
- `GEMINI_MODEL` (default `gemini-flash-latest`). Set it to a model your key has, e.g. `gemini-2.5-flash`.
- `GEMINI_ANNOTATE_MODEL`: set a Pro model here for more accurate boxes.
- `BASIRA_VOICE` (default `ar-JO-SanaNeural`; male: `ar-JO-TaimNeural`).

## 2. Try it now without an API key
```bash
python tools/make_sample.py              # ready-made, hand-checked circuit sheet -> print sheets/sample_circuit.sheet.png
python tools/camera_check.py --list      # find your camera index
python tools/camera_check.py --source 0  # markers + fingertip diagnostics
python tracker.py --sheet sample_circuit # press 1-9 to test guidance
```

## 2b. Content pipeline (per real diagram)
```bash
python make_sheet.py diagrams/circuit.png --name circuit   # -> sheets/circuit.sheet.png  (PRINT at 100%, A4)
python annotate.py circuit                                  # -> sheets/circuit.elements.json + circuit.review.png
# open review.png, fix wrong boxes / Arabic text in elements.json by hand, then:
python annotate.py circuit --review                         # redraw to verify
```
`box_2d` = `[ymin, xmin, ymax, xmax]`, normalised 0..1000 over the diagram image.

## 3. Run
```bash
python tracker.py --sheet circuit                      # laptop webcam
python tracker.py --sheet circuit --source 1           # USB webcam / phone-as-webcam (Camo, DroidCam, Continuity Camera)
python tracker.py --sheet circuit --source http://PHONE_IP:8080/video   # Android "IP Webcam" app
python tracker.py --sheet circuit --source screen [--region x,y,w,h]    # WhatsApp call from the glasses
```
Keys: `SPACE` start/stop voice question · `E` explain whole diagram · `D` describe element under finger · `1-9` guide to element N (backup if voice fails) · `S` stop · `M` mute beeps · `V` record demo video · `P` screenshot · `Q` quit.
Tuning: `--announce-delay 0.25` (s before a name is spoken), `--dwell 2.5` (s before the description). Sessions are logged to `logs/`; run `python tools/report.py` for test evidence.

Keep the page flat and well lit. At least 1 of the 4 corner markers must be visible (4 is best). Only one hand should be on the page.

## 4. Glasses mode (WhatsApp bridge, no Meta SDK needed)
**Windows shortcut:** `glasses_check.bat` (lists audio devices + verifies Basira can read the page from the screen) → `glasses_mode.bat [sheet]` (asks once for the call-video area, then runs). Put the audio device name in `cache\audio_device.txt` to route Basira's voice into the call.

1. Laptop: WhatsApp Desktop (or WhatsApp Web in Chrome) logged into a **different** account **B** (e.g. a teammate's number). The glasses are paired to a phone with account **A**.
2. Audio back into the call:
   - Windows: install VB-Cable. In WhatsApp Desktop, set the **microphone** to `CABLE Output`. Run with `--audio-device "CABLE Input (VB-Audio Virtual Cable)"`. (Ameer's laptop already has **HitPaw Virtual Audio**: output `Line (HitPaw Virtual Audio)`. Try setting WhatsApp's mic to the HitPaw microphone first.)
   - Mac: install BlackHole 2ch. In WhatsApp, set the mic to `BlackHole 2ch`. Run with `--audio-device "BlackHole 2ch"`.
   - Exact names: `python audio.py --list`.
3. From the glasses: "Hey Meta, video call B on WhatsApp", then switch the call to the glasses camera (on Ray-Ban Meta: double-press the capture button, or use the camera switch in the call).
4. On the laptop, run `python tools/pick_region.py` and drag over the call video. Then run `--source screen`; the saved region is used automatically.
5. Voice questions are recorded by the laptop mic, so seat the student near the laptop.

If glasses video is too blurry for the markers: move the head closer (~35 cm) or print bigger markers (raise `MARKER` in `make_sheet.py`). If it still fails, use the webcam. The demo must never depend on the glasses.

## 5. Files
| file | owner | what |
|---|---|---|
| `gui.py` / `Basira.bat` | all | control panel for the whole workflow (no command line) |
| `make_sheet.py` | P3 | diagram → printable sheet with ArUco markers |
| `annotate.py` | P2 / P3 | Gemini finds elements + boxes; review image |
| `tracker.py` | P1 | camera, page homography, fingertip, explore/guide state machine, overlay |
| `audio.py` | P2 | cached Arabic TTS (edge-tts) + beeps, output device routing |
| `brain.py` | P2 | push-to-talk → one Gemini call → transcript + intent + spoken answer |
| `selftest.py` | all | offline geometry test |
| `tools/make_sample.py` | P1 | sample circuit sheet with hand-checked elements (no API key) |
| `tools/make_sample_graph.py` | P3 | second sample: line graph (heating water) with line-geometry elements |
| `tools/camera_check.py` | P1 | camera / marker size / fingertip diagnostics |
| `tools/pick_region.py` | P1 | choose the WhatsApp video area for glasses mode |
| `tools/report.py` | P1/P3 | test evidence: time-to-find, success rate, voice latency |
| `tools/smoke_test.py` | all | on-laptop check: hand model, TTS, camera, simulated session |
| `tools/check_gemini.py` | P2 | verify the key, pick working free-tier models → `.env` (Windows: `set_gemini_key.bat`) |
| `tools/eval_annotation.py` | P2 | annotation accuracy vs. hand-checked diagram → `docs/eval_annotation.md` |
| `tools/eval_brain.py` | P2 | 10 spoken test questions: intent accuracy + latency → `docs/eval_brain.md` (Windows: `run_eval.bat`) |
| `tools/screen_check.py` | P1 | glasses mode: can Basira read the page from the screen (`--live` previews the call area) |
