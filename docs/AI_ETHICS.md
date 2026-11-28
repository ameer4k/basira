# Responsible AI in Basira (P2): feeds the 15-point Ethics criterion and the AI-disclosure slide

## Where AI is used, and why it is needed
| Step | AI? | Why |
|---|---|---|
| Finding the parts of a diagram (once per diagram) | **Yes**: Gemini vision | Recognising "battery", "left ventricle" or "x-axis" in an arbitrary textbook image needs a vision model |
| Explaining a part / the whole diagram | **Yes**: Gemini (language) | Simple Palestinian-dialect explanations at school level |
| Understanding the student's spoken question | **Yes**: Gemini (audio in) | One call turns speech into intent + answer (no separate speech-to-text step) |
| Arabic voice | **Yes**: neural text-to-speech (edge-tts) | Natural voice, cached after first use |
| Tracking the page and the finger | **No AI service**: on-device computer vision (ArUco markers + MediaPipe hand model) | Must be instant, private and work offline |
| Guidance logic (directions, beeps, "وصلت") | **No AI**: deterministic code | Predictable and testable; it never makes things up |
| Learning modes: touch quiz, connections, guided tour, graph sound (`learn.py`) | **No AI**: built only from the teacher-checked diagram data | A quiz must never be wrong about the right answer; zero extra AI calls; works offline |
| Explaining a wrong answer ("why") | **No AI**: the chain of parts in the checked diagram structure, also drawn on screen | Transparent and traceable: every explanation can be checked against the diagram |
| Look mode: any slide, board, page, chart (`look.py`) | **Yes**: Gemini vision, **one still frame, only when the student asks** (L / K / a question with no prepared sheet) | Unprepared material can't be checked by a teacher in advance; the prompt forbids guessing, tells the student what it cannot read, and every look is saved (image + answer) in the lecture notes so a teacher can check it later |

## Accuracy safeguards
1. **Teacher in the loop:** AI-labelled diagrams are checked once by a teacher or volunteer (review image + editable JSON) before students use them. The checked version is shared with everyone.
2. **Measured, not assumed:** `tools/eval_annotation.py` scores AI boxes against a hand-checked diagram, and `tools/eval_brain.py` scores 10 spoken questions for correct intent and latency. Results are in `docs/eval_annotation.md` and `docs/eval_brain.md`.
3. **"I'm not sure" rule:** the tutor is instructed to say «مش متأكد، الأحسن تسأل معلمك» instead of guessing.
4. **Grounded answers:** the tutor receives the verified diagram data with every question, so answers stay about what is actually on the page.

## Privacy
- The camera video is processed **in memory on the laptop** and is **never streamed to an AI service**. The only exception is look mode: when the student asks, **one still frame** is sent, and saved locally in the student's own lecture notes. Nothing else is stored unless the team presses "record" for a demo.
- Glasses call: Basira keeps the call muted on the laptop except while it listens to a question, so the student's voice is not looped back (and not played aloud in the room).
- Sent to Gemini: (a) the diagram image, **once**, when a teacher prepares it; (b) the student's spoken question. No names, no faces, no student IDs.
- Session logs hold only timings and part names, for measuring usefulness. They contain no personal data and are not committed to git.
- The API key lives in a local `.env` file that is excluded from git.
- In glasses mode, video travels through WhatsApp's end-to-end-encrypted call.

## Bias & inclusion
- Built for **blind and low-vision students, including people who lost their sight recently** and don't read Braille.
- Palestinian/Jordanian Arabic dialect, simple school-level wording, **no visual language** ("شوف"). The evaluation counts replies that slip into visual words.
- Works with a phone or webcam. Smart glasses are optional, so cost is not a barrier.
- Known limitation: dialect speech recognition can fail for some accents or noisy rooms. Mitigation: keyboard shortcuts and a teacher-assisted mode.

## Digital sustainability
- **One AI call per diagram**, cached and reused by every student (the shared library), instead of describing every camera frame.
- Speech audio is cached and generated once per phrase. `tools/offline_check.py --fill` caches every sentence in advance, so everything except voice questions runs with Wi-Fi off.
- The learning modes add **no AI calls at all**.
- Hand tracking runs locally on the CPU, so no streaming video to the cloud.
- A small, fast model is used for live questions, with "thinking" turned off. A larger model is used only for the once-per-diagram labelling.
- Runs on hardware students already own (phones, laptops) and on the **free tier** of the AI API.

## AI tools used to build the project (for the disclosure slide)
| Tool | Used for | How we checked it |
|---|---|---|
| Claude (Anthropic) | Planning, code, documentation | Code run and tested on the team's laptop (self-test, smoke test, evaluations); docs reviewed by the team |
| Gemini (Google) | Inside the product: diagram labelling, voice Q&A | Measured with the evaluation scripts; teacher review of every diagram |
| edge-tts (Microsoft neural voices) | Arabic speech | Listened to by the team |
