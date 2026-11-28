# P2: AI & voice

**Owns:** `annotate.py`, `brain.py`, `audio.py`, `docs/PROMPT_LOG.md`.
**Goal:** accurate diagram labels, natural Palestinian-Arabic voice, and voice questions that answer in under ~3 seconds. You also produce the evidence for **Quality of AI use (25 pts)** and much of **Ethics (15 pts)**.

AI assistant: work through the phases in order. After each phase, have your human run the checks and paste the output back to you.

## Status (done by Claude for Majd, 11:15)
- ✅ `set_gemini_key.bat`: copy the key in AI Studio, double-click, and the key is saved to `.env` (git-ignored). Then `tools/check_gemini.py` picks working free-tier models and saves them to `.env`.
- ✅ `run_eval.bat` → `tools/eval_annotation.py` (AI boxes vs. the hand-checked circuit) + `tools/eval_brain.py` (10 synthesised spoken questions; intent/target accuracy, latency, visual-word check). Results append to `docs/eval_annotation.md` / `docs/eval_brain.md`.
- ✅ `docs/AI_ETHICS.md` written (Phase 4).
- ✅ **Ran on Ameer's laptop (11:39–11:46):** key OK (free tier), model auto-picked `gemini-3.6-flash` with fallbacks; annotation **6/14 → 12/14** after prompt v2; voice questions **10/10, median 2.9 s**; lite model 7/10 → flash kept. See `docs/PROMPT_LOG.md`.
- Remaining for a human: listen to the voice, judge the dialect quality, review boxes on P3's real diagrams.

## Phase 1: Setup (target 11:00)
1. `pip install -r requirements.txt`, then `python selftest.py` → SELFTEST PASSED.
2. Get a Gemini key from https://aistudio.google.com/apikey and set `GEMINI_API_KEY`. Share it with P1 and P3 privately, **never in git**.
3. Check that the model name works:
   `python -c "from common import *; c=gemini_client(); print(c.models.generate_content(model=GEMINI_MODEL, contents='قول مرحبا').text)"`
   If you get a 404 or "model not found", set `GEMINI_MODEL` to a model your key lists (`c.models.list()`). Tell the team the final value.
4. `python audio.py` → the Arabic voice plays. Try `BASIRA_VOICE=ar-JO-TaimNeural` (male) and pick the clearer one.

**Accept:** a text reply and an Arabic voice. Model name and voice shared with the team.

## Phase 2: Annotation quality (target 12:30)
1. Take P3's first real diagram: `python make_sheet.py diagrams/<x>.png --name <x>`, then `python annotate.py <x>`.
2. Open `sheets/<x>.review.png`. For every element, check: is the box tight on the right part? Is the Arabic label correct and natural? Is the description at school level and in dialect?
3. Improve `PROMPT` in `annotate.py` until it's right. **Log each version in `docs/PROMPT_LOG.md`**: what was wrong, what you changed, the result. This log is our proof of iteration for the jury.
4. If boxes are still loose, try a stronger model only for annotation: `GEMINI_ANNOTATE_MODEL=<pro model>`. It's called once per diagram, so cost doesn't matter.
5. Whatever remains wrong gets fixed by hand in `elements.json` (the human check). Run `python annotate.py <x> --review` to confirm.

**Accept:** every box on 3 diagrams is checked by a human, and PROMPT_LOG has ≥ 2 iterations.

## Phase 3: Voice questions (target 14:00)
1. Run the tracker on the sample: `python tracker.py --sheet sample_circuit` (P1 can help). Press SPACE, ask, press SPACE.
2. Test these 10 questions and log the result of each (✓/✗ and latency from `python tools/report.py`):
   - وين البطارية؟ · وديني عالمصباح · وين القطب الموجب؟ (find)
   - اشرحلي الرسمة · شو هاي الرسمة كلها؟ (explain_all)
   - شو بيصير إذا سكّرنا المفتاح؟ · ليش في مقاومة؟ · شو الفرق بين الموجب والسالب؟ (answer)
   - خلص، وقّف (stop) · one off-topic question
3. Tune the `SYSTEM` prompt in `brain.py` for correct intent, short dialect answers, no visual words, and the "مش متأكد" rule. Log the changes in PROMPT_LOG.
4. Latency: target a median under 3 s. If it's slower, try a smaller or "lite" flash model for `GEMINI_MODEL`. Thinking is already off.

**Accept:** ≥ 8/10 correct intents, median latency < 3 s, results table in PROMPT_LOG.

## Phase 4: Ethics & AI evidence (target 15:00)
Write `docs/AI_ETHICS.md` (it feeds the disclosure slide and the Q&A). One short paragraph each:
- **Where AI is used and why it's needed:** vision (finding parts), language (explaining, answering), speech.
- **Where AI is deliberately not used:** hand tracking runs locally for speed and privacy; the guidance logic is deterministic.
- **Accuracy safeguards:** teacher review of every diagram; the "مش متأكد" rule; checked results from Phase 3.
- **Privacy:** what data goes to Gemini (one diagram image, once; the question audio) and what never does (camera video, names).
- **Bias/inclusion:** the dialect, no visual words, the voice choice, for students who don't read Braille.
- **Digital sustainability:** one call per diagram, cached and shared; TTS cached; small model; no thinking tokens.
- **AI tools used to build the project** (for the disclosure table): Claude (planning, code), Gemini (in the product), and anything else you used. Say how each was checked.

## Rules
- Don't change the JSON shapes in AGENTS.md. `tracker.py` depends on them.
- Never commit keys. Never invent statistics.
