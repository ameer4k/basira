# Basira (بصيرة): AI that lets blind students explore science diagrams by touch

> **Easiest: double-click `Basira.bat` (Windows) or run `python gui.py`**: one window for setup, diagrams (AI labelling, review, print), running Basira, and evidence.
>
> **Team: start with [AGENTS.md](AGENTS.md), then your role brief in `docs/roles/`.** Judging criteria: [docs/JUDGING.md](docs/JUDGING.md).
>
> **Testing (every laptop, after every `git pull`): [docs/TESTING.md](docs/TESTING.md)**: double-click `ready_check.bat`, then `phone_mode.bat` (DroidCam) or `Basira.bat`.

The student puts a finger on a printed diagram. The camera (Ray-Ban Meta glasses, phone or webcam) sees the page and the finger. Basira names what's under the finger, explains it, and can guide the finger to any part ("وين البطارية؟") with voice and parking-sensor beeps.

**Look mode (look.py, online, any material, no preparation):** point the glasses or phone at a lecture slide, a whiteboard, a book page, a chart or a table and press **L** (what is in front of me: summary, charts explained with trend and extremes, and played as sound) or **K** (read the text aloud), or just ask a question. Every look is saved to accessible lecture notes (`logs/lecture-notes-YYYYMMDD.md` + the image).

Then the student **learns** from it (learn.py, all offline): **T** a quiz answered by touch ("وين القطب السالب؟"), **N** what a part is connected to, **R** a guided tour (circuits: along the current), **G** graph sound (the pitch follows the curve).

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
Look keys: `L` what is in front of me · `K` read it aloud · `SPACE` with no prepared sheet in view = question about the camera image.
Any prepared sheet is **recognised automatically** (all sheets share the same corner markers; Basira compares the drawing). Questions always include the camera image, follow-ups remember the conversation, and an unchanged scene is answered from memory (faster).
Glasses flags: `--converse` (after each answer Basira listens again: talk back and forth, silence ends it) · `--mic "Stereo Mix"` (hear the student through the glasses) · `--duck-call` (no echo) · `--palm-ask` (hold an open hand up to ask, lower it to send).
Learning keys: `T` quiz (start/stop) · `N` what is the part under the finger connected to · `R` guided tour · `G` graph sound on/off. Voice works too: "اختبرني", "شو موصول بالمقاومة؟".
Tuning: `--announce-delay 0.25` (s before a name is spoken), `--dwell 2.5` (s before the description). Sessions are logged to `logs/`; run `python tools/report.py` for test evidence.

Keep the page flat and well lit. At least 1 of the 4 corner markers must be visible (4 is best). Only one hand should be on the page.

## 3b. Phone as the camera (DroidCam), before the glasses arrive
**Windows shortcut:** `phone_mode.bat [sheet]`: asks once for the phone's IP, optional camera check, then runs Basira.
1. Install **DroidCam** on the phone and open it. Note the **WiFi IP** it shows (port 4747).
2. Phone and laptop on the **same Wi-Fi**, or connect the laptop to the phone's hotspot (most reliable at events).
3. `python tools/camera_check.py --source droid:192.168.1.23` → want 4 markers, `min_px ≥ 35`. Hold the phone ~30–40 cm above the page (a glass/stand helps).
4. `python tracker.py --sheet sample_circuit --source droid:192.168.1.23`
- In the GUI: Camera → `droid:<IP>  phone over Wi-Fi`, edit the IP. A bare IP also works; `ipcam:<IP>` = Android "IP Webcam" app (port 8080).
- Network streams are read on a background thread and only the **newest** frame is processed, so the finger doesn't lag.
- USB / DroidCam PC client: it appears as a normal webcam → `--source 1` (or 2).
- Close any browser tab showing the DroidCam stream: the app serves one viewer at a time.

## 3c. Before the demo: Wi-Fi-off check
`python tools/offline_check.py --fill` (while online) caches every sentence Basira can say for every diagram; then `python tools/offline_check.py` must print **READY FOR WI-FI OFF**. Only voice questions need internet; keys cover everything else.
`python tools/learn_test.py` → **LEARN TEST PASSED** (quiz, connections, tour, graph sound in the real tracker loop, no camera needed).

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
| `look.py` | P3 (Ibrahim) | look mode: any slide / board / page / chart via one Gemini vision call, chart data as sound, lecture notes |
| `call_audio.py` | P3 | glasses call: keep the call muted on the laptop except while listening (no echo with Stereo Mix) |
| `tools/look_test.py` | P3 | look mode, palm-to-ask, glasses mic and echo control tested in the real tracker loop |
| `learn.py` | P3 (Ibrahim) | learning modes: touch quiz, connections, guided tour, graph sound (offline, deterministic) |
| `phone_mode.bat` | P3 | phone camera over Wi-Fi (DroidCam) |
| `tools/learn_test.py` | P3 | learning modes tested in the real tracker loop (no camera) |
| `tools/offline_check.py` | P3 | Wi-Fi-off readiness: speech cache + hand model (`--fill` to cache) |
| `docs/TACTILE.md` | P3 | 15-minute raised-line copy of a sheet (hot glue / puffy paint) |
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
