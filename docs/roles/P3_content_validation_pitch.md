# P3: Content, validation & pitch

**Owns:** `diagrams/`, `sheets/` (printing), `docs/EVIDENCE.md`, `docs/PITCH_NOTES.md`.
**Goal:** real curriculum diagrams on paper, real evidence that the problem exists and that Basira helps, and the story. You carry **Relevance (30 pts)**, the biggest criterion, plus the pitch.

AI assistant: work through the phases in order. Many steps are physical or social; give your human short, exact instructions and draft any messages they need to send.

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
1. "Can one of you help us?" Blindfold a judge and seat them at the heart sheet.
2. "Put your finger anywhere." Basira names the part. Keep the finger still and it explains.
3. The judge asks "وين …؟". Beeps, then "وصلت!".
4. Remove the blindfold and show the screen with live boxes. "A teacher checks each diagram once, and every blind student in Palestine can use it."
5. Backup: if anything fails, play P1's recorded video immediately and don't debug on stage.

## Rules
- Print at 100%. Regenerated sheet = reprint (the markers move).
- Every claim on a slide must be traceable in `docs/EVIDENCE.md`.
