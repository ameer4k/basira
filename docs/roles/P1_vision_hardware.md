# P1: Vision & hardware (Ameer)

**Owns:** `tracker.py`, `tools/`. **Goal:** a finger on the printed page reliably triggers the right part, live, in front of the judges, with the glasses if possible and a webcam if not.

Status legend: ✅ done in code (needs your physical check) · 🧑 you must do it physically

## Phase 1: Bring-up (target 11:15)
- ✅ `tools/camera_check.py`: camera list, FPS, marker size, fingertip, pointing detection.
- 🧑 `pip install -r requirements.txt`, then `python selftest.py` → **SELFTEST PASSED**.
- 🧑 `python tools/camera_check.py --list` → note your camera index.
- 🧑 The first `camera_check` or `tracker` run downloads the hand model (`models/hand_landmarker.task`, ~8 MB). It needs internet once.

- ✅ `tools/smoke_test.py` (or `run_smoke.bat`): **ran on Ameer's laptop at 10:57 → ALL PASSED** (hand model, Arabic TTS, camera 0 at 640x480, simulated explore + guided find).

**Accept:** camera_check shows ≥ 15 fps. Your index fingertip dot follows your finger, and turns red when you point.

## Phase 2: Sample sheet, no API key needed (target 11:45)
- ✅ `python tools/make_sample.py` → `sheets/sample_circuit.sheet.png` with 14 hand-checked elements in Arabic.
- 🧑 Print it on A4 **at 100% / "actual size"** (not "fit to page"). Lay it flat in good light.
- 🧑 `python tools/camera_check.py --source <idx>` with the sheet in view: 4 markers, `min_px ≥ 35`.

**Accept:** 4/4 markers detected at your demo distance.

## Phase 3: Tracking & guidance (target 12:45 = MVP)
- ✅ `tracker.py`:
  - picks the **pointing hand on the page** (ignores the other hand and the off-page hand)
  - keeps tracking if a finger covers one marker
  - smooths the fingertip
  - announce delay and dwell are adjustable: `--announce-delay`, `--dwell`
  - guide mode gives spoken directions plus beeps that speed up and rise in pitch as the finger gets closer
  - camera auto-reconnects
- 🧑 `python tracker.py --sheet sample_circuit --source <idx>`
- 🧑 Tune: if names fire too eagerly, use `--announce-delay 0.4`. If descriptions come too late, use `--dwell 1.8`.
- 🧑 Press `1`–`9` to test guiding with the keyboard (no API needed).

**Accept:** (1) finger on the bulb → "المصباح" within about 0.5 s. (2) Key `2` (positive terminal) → guided there and it says "وصلت". (3) The overlay boxes sit on the printed parts.

👉 **As soon as it works: press `V`, record a 30-second clean run, press `V` again.** That's the backup video for the pitch (`recordings/`).

## Phase 4: Glasses via WhatsApp (timebox 60 minutes)
- ✅ **Tested on Ameer's laptop 11:06:** screen capture reads the sheet (4/4 markers at 1920x1080), so `--source screen` works. Audio devices found: Realtek speakers, **HitPaw Virtual Audio** (virtual cable candidate), NVIDIA monitor; no VB-Cable yet.
- ✅ `glasses_check.bat` re-runs those checks. `glasses_mode.bat` starts glasses mode (asks for the call area once; reads `cache\audio_device.txt`).
- 🧑 Laptop WhatsApp must be a **different account** from the phone paired to the glasses (teammate's number, or WhatsApp Web in Chrome).
- ✅ `tools/pick_region.py` saves the call-video area. After that, `--source screen` uses it automatically.
- 🧑 Steps in README §4 (VB-Cable on Windows / BlackHole on Mac). From the glasses: "Hey Meta, video call … on WhatsApp", then switch to the glasses camera.
- 🧑 `python tools/pick_region.py`, then `python tracker.py --sheet sample_circuit --source screen --audio-device "<cable>"`.
- 🧑 Check `min_px` with the glasses at about 30–40 cm. If it's too low, raise `MARKER` in `make_sheet.py`, regenerate the sheet and reprint (tell P3).

**Accept:** the student hears Basira **in the glasses** while pointing at the paper. If it isn't working by the timebox, stop and present with the webcam. Say "glasses mode works over a video call; today we demo with a webcam".

## Phase 5: Evidence & freeze (target 15:45)
- ✅ Every run is logged to `logs/`. Run `python tools/report.py` to get time-to-find, success rate and voice latency.
- 🧑 Run 5+ blindfolded peer tests with P3 (other teams count). The report numbers go on the impact slide. Don't make up numbers.
- 🧑 Press `P` for screenshots for the demo slide.
- 🧑 Code freeze: tag `git tag demo && git push --tags`. After that, no changes except critical fixes.

## What you answer in Q&A
- Live vs. planned: say exactly what runs live: tracking, guidance and voice. Glasses: whatever is true today. Planned: the native Meta SDK app, the diagram library, offline voice.
- Privacy: frames are processed in memory and nothing is saved unless we record a demo on purpose. Video never goes to an AI service. The AI only gets the diagram image once (for labelling) and the student's spoken question.
