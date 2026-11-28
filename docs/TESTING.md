# Testing Basira: 15 minutes, every laptop (team)

## 0. Get the code (2 min)
```
git pull
```
First time on this laptop: double-click `run_setup.bat` (creates `.venv`, installs everything).
Gemini key (voice questions only): get it privately from Majd, double-click `set_gemini_key.bat`. Never commit it.

## 1. One-click readiness (3 min, needs internet once)
Double-click **`ready_check.bat`**. It must print:
- `SELFTEST PASSED`
- `LEARN TEST PASSED` (18 checks: quiz, explained mistakes, connections, tour, graph sound, overlay)
- `READY FOR WI-FI OFF` (if only the hand model is missing: do step 2 once, then run it again)

## 2. Camera (pick one)
**Phone, DroidCam over Wi-Fi:** DroidCam app → note the WiFi IP. Laptop on the same Wi-Fi or the phone's hotspot.
Double-click `phone_mode.bat` → type the IP → `1` (camera check).
**Laptop webcam / USB:** `Basira.bat` → tab 3 → Camera `0` (or `1`) → Camera check.

Camera check must show: `markers:4`, `min_px >= 35`, the red dot follows your fingertip. Press Q.
Hold the phone 30–40 cm above the page (on a stand). Print the sheet at 100%, or show the PNG full-screen on a second screen for a quick test.

## 3. Feature test (5 min) on `sample_circuit`
| Do | Expect |
|---|---|
| Finger on the bulb | "المصباح" fast, then the explanation after ~2.5 s |
| Key `3` | beeps speed up + directions → "وصلت!" |
| Key `T` (quiz) | intro + question; only a soft tick on parts (no names) |
| Quiz: rest 1 s on the right part | ding + "صح!" |
| Quiz "connected to the bulb": rest on the **switch** | "لأ، هاد المفتاح" → WHY ("…بينهم المقاومة من جهة، والبطارية من الجهة التانية") → wires light up on screen, WHY line at the bottom |
| Finish the quiz | score spoken; `logs\quiz-summary-*.txt` written |
| Finger on bulb + key `N` | "المصباح موصول مع المقاومة والبطارية" + star on screen |
| Key `R` | tour battery → bulb → resistor → switch |
| `phone_mode.bat sample_graph`, key `G`, slide finger left→right | tone rises, then stays flat |
| `SPACE` "اختبرني" `SPACE` (internet) | quiz starts by voice; footer "AI calls this session: 1" |

## 3b. Glasses: two-way audio + look mode (needs internet)
One-time: Sound settings (`mmsys.cpl`) > Recording > right-click > Show Disabled Devices > **Stereo Mix > Enable**.
1. WhatsApp video call from the phone, switch to the glasses camera (double-press the capture button), maximise the call on the laptop.
2. In the call on the laptop: microphone = **Stereo Mix**, unmuted. **Don't** use "Mute site": Basira mutes the call itself.
3. Double-click `glasses_mode.bat` (or `glasses_screen_test.bat` without a printer).
4. Touch the sheet: you hear Basira **in the glasses**. Hold an **open hand** up ~1 s (beep), ask, lower the hand (beep) → answer in the glasses.
5. Look at a slide / board / book page (no markers) and press `L` (summary) or `K` (read aloud), or open hand + "شو مكتوب؟". A chart is explained and then played as tones.
6. `logs\lecture-notes-YYYYMMDD.md` now has every look with its image.

## 4. Wi-Fi off rehearsal (3 min)
Turn internet off (hotspot with no data is fine). Repeat step 3 with keys. Everything except `SPACE` must work, footer stays at `AI calls: 0`.

## 5. Evidence (after peer tests)
`python tools\report.py` → time to find, quiz correct without help, most common mistakes. Copy the numbers into `docs/EVIDENCE.md`. Never type a number that isn't there.

## If something fails
| Problem | Fix |
|---|---|
| "Cannot open camera source droid:…" | wrong IP / different networks / DroidCam open in a browser tab (one viewer only) |
| markers < 4 or min_px < 35 | closer, more light, flatter page; don't cover the corner squares |
| finger lags | use the phone hotspot instead of venue Wi-Fi |
| silence on some sentences offline | run `ready_check.bat` again while online |
| voice error | key / quota: use keys 1-9, E, D, T, N, R, G (that's why they exist) |
| `learn_test` fails after someone edited `tracker.py` | the learn.py hooks were broken: see AGENTS.md |
