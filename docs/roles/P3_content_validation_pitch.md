# P3 (Ibrahim): Learning modes, content, validation & pitch

**Owns:** `learn.py`, `phone_mode.bat`, `tools/learn_test.py`, `tools/offline_check.py`, `diagrams/`, `sheets/` (printing), `docs/EVIDENCE.md`, `docs/PITCH_NOTES.md`, `docs/TACTILE.md`.
**Goal:** real curriculum diagrams on paper, real evidence that the problem exists and that Basira helps, and the story. You carry **Relevance (30 pts)**, the biggest criterion, plus the pitch.

AI assistant: work through the phases in order. Many steps are physical or social; give your human short, exact instructions and draft any messages they need to send.

## Status (Claude for Ibrahim, 12:30)
- ✅ **Learning layer `learn.py`** (offline, deterministic, from the teacher-checked elements.json), hooked into `tracker.py`:
  - **T quiz:** 5 questions, "وين القطب السالب؟" / "حط إصبعك على قطعة موصولة مع المصباح". The student answers by resting the finger 1 s. Names are NOT announced during the quiz (only a soft tick on each part). Wrong → "لأ، هاد …، جرّب كمان". Hint after 18 s or 2 wrong tries, guided help after 35 s (counted as helped). Score at the end. Everything is logged.
  - **N connections:** "المصباح موصول مع المقاومة والبطارية." Wires are followed through to the real parts (works even when the AI's neighbour lists miss wire joins, using touching boxes).
  - **R tour:** walks the circuit along the current (battery → bulb → resistor → switch) with the normal guidance; any diagram works.
  - **G graph sound:** the pitch follows the plotted curve under the finger (louder when on the line). `sample_graph` now carries its data line (`sonify`).
  - Voice: brain.py got two new intents, `quiz` ("اختبرني") and `connections` ("شو موصول بالبطارية؟"). **P2: please re-run `run_eval.bat` once** to confirm the 10 questions are still 10/10.
- ✅ **Phone camera:** `--source droid:<IP>` (DroidCam over Wi-Fi), bare IP, or `ipcam:<IP>`. The newest frame is always processed (no lag build-up). `phone_mode.bat` + GUI option. Tested here against a simulated DroidCam MJPEG stream: page found in 36/36 frames at 640×480.
- ✅ `tools/learn_test.py` → LEARN TEST PASSED (13 checks in the real tracker loop). `selftest.py` and the simulated smoke session still pass.
- ✅ `tools/offline_check.py --fill` caches every sentence (132 for the circuit, 141 for the graph) → "READY FOR WI-FI OFF".
- ✅ `tools/report.py` now also reports quiz results (correct without help, first try, time) = learning evidence for the impact slide.
- ✅ `docs/TACTILE.md`: raised-line copy with a glue gun in 15 minutes.
- 🧑 Remaining (human): test on your phone (below), make the tactile copy, run peer tests including one quiz round each, fill the ⏳ in PITCH_NOTES.

- ✅ (13:20) **Explained mistakes:** a wrong quiz answer is explained from the diagram's structure (chain of parts, both sides of a loop; or where the right part is and what it sits between). The real wires of that reasoning light up on screen, with an English "WHY:" line for the judges. A footer shows **AI calls this session**. A **teacher summary** is written to `logs/quiz-summary-*.txt` after each quiz, and `report.py` lists the most common mistakes. `learn_test.py`: 18 checks.

## Phone test right now (Ibrahim, ~10 min)
1. `git pull`, then double-click `run_smoke.bat` (or `python selftest.py`) once.
2. DroidCam on the phone → note the WiFi IP. Laptop on the same Wi-Fi or the phone's hotspot.
3. Double-click `phone_mode.bat` → type the IP → `1` (camera check): 4 markers, min_px ≥ 35, fingertip dot follows. Press Q.
4. Basira starts: touch parts (names), press `3` (guide), then `T` (quiz), `N` with a finger on the bulb, `R` (tour).
5. `python tools/offline_check.py --fill` while online, then turn Wi-Fi off and repeat step 4 with keys only.

## Status (prepared by Claude, 12:05)
- ✅ Second test sheet: `python tools/make_sample_graph.py` makes a heating-water line graph with 10 hand-checked parts. The rising line uses true line geometry, so it only triggers when the finger is on the line.
- ✅ `docs/PITCH_NOTES.md`: full content for every template slide plus competitor benchmark and Q&A (⏳ marks what still needs real data).
- ✅ `docs/VALIDATION_KIT.md`: ready-to-send Arabic WhatsApp message, email to BZU disability support, 4-question form, blindfold peer-test protocol.
- ✅ `docs/EVIDENCE.md`: measured AI results plus competitor/prior-art sources.
- 🧑 Remaining (human only): print both sheets, send the messages and get one real quote, run 5 blindfold tests, optionally scan one real textbook diagram into `diagrams/`.

## Phase 1: Printer + first print (DO NOW, target 11:00)
1. Ask the organisers where to print A4. P1 is blocked until this happens.
2. Print `sheets/sample_circuit.sheet.png` (P1 generates it with `python tools/make_sample.py`) at **100% / actual size**, 2 copies.

## Phase 2: Real diagrams (target 12:00)
1. Pick **2–3 diagrams from the Palestinian school curriculum** (e.g. grade 8–10 science: the human heart, a plant/animal cell, an electric circuit; or a simple line graph). Prefer clean, high-contrast images: a scanned or downloaded textbook page, cropped to the diagram. Save them in `diagrams/`.
2. `python make_sheet.py diagrams/heart.png --name heart` for each.
3. P2 runs `annotate.py`. **You review every box and Arabic label** in `review.png` and fix `elements.json`. This is the human check the jury rewards. Note what you fixed (P2 adds it to PROMPT_LOG).
4. Print every final sheet at 100%.

## Phase 3: Validation (in parallel, target 14:00)
The rubric says *"lived experience, observations, informal conversations can support full marks"*, but it must be real.
1. **Real voice:** message or call a blind or low-vision student, a teacher at a school for the blind, or BZU's student disability support office. Ask:
   - How do you study diagrams, graphs and maps today?
   - What happens in exams?
   - Would finger guidance help?

   Get one quotable sentence and permission to use it, with a first name or role only.
2. **Quick survey (optional):** a 4-question Google Form to classmates about studying diagrams without sight, or how often diagrams appear in science exams. Even 15 answers count. Say honestly how many.
3. **Peer tests with P1:** blindfold 5+ people (teammates, other teams, mentors). Task: "find the positive terminal" and "what is at the top of the diagram?". Then `python tools/report.py` gives the numbers. Also ask each tester one line of feedback.
4. Write everything in `docs/EVIDENCE.md`: each number with its source and date, each quote with the speaker's role. **No invented numbers.**

## Phase 4: Pitch content (target 15:30; Claude builds the slides from the official template later)
Fill `docs/PITCH_NOTES.md` with the content for each slide:
- **Problem & gap:** who, the pain, one sourced number, why audio books and existing apps don't cover diagrams.
- **Validation:** people talked to, peer-test results, quote.
- **Solution:** one line + 3 features (name what's under the finger · explain · guide to any part).
- **Demo:** the blindfolded-judge script (below), plus screenshots and the backup video from P1.
- **Business model:** users = blind students; payers = schools for the blind, the ministry's inclusive-education programme, NGOs, donors (e.g. AUF/EU education grants); costs = small AI cost per diagram, shared library.
- **Impact & roadmap:** today the prototype; in 3 months a pilot with one school for the blind plus BZU's disability office; in 12 months the curriculum library for grades 5–12. Measure: time to find a part, test scores on diagram questions.
- **Team:** names, roles, majors.
- **AI disclosure:** from P2's `docs/AI_ETHICS.md`.

## Demo script (2 minutes, rehearse 3×)
1. "Can one of you help us?" Blindfold a judge and seat them at the (raised-line) circuit sheet.
2. "Put your finger anywhere." Basira names the part. Keep the finger still and it explains.
3. The judge asks "وين …؟". Beeps, then "وصلت!".
4. **Learning moment (30 s):** press `T`. Basira asks "وين المفتاح؟"; the judge finds it from memory and hears "صح!". This is the line: *"Basira doesn't only describe the diagram, it teaches it."*
5. Remove the blindfold and show the screen with live boxes. "A teacher checks each diagram once, and every blind student in Palestine can use it."
6. Backup: if anything fails, play P1's recorded video immediately and don't debug on stage.

## Rules
- Print at 100%. Regenerated sheet = reprint (the markers move).
- Every claim on a slide must be traceable in `docs/EVIDENCE.md`.
