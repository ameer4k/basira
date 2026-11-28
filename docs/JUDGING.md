# How we will be judged, and what we show for each criterion

Source: the official *BZU–AUF AI Educathon 2026 Jury Scoring Rubric* (100 points, direct scoring).
Format: **3-minute pitch + 3-minute Q&A**. Jury: university faculty, an AI expert, a private-sector representative, and an AUF representative.

> ⚠️ The pitch template's guide slide lists *older* weights (Creativity 30, Team 10). **The jury rubric below is what counts.** It has **no Team criterion** and gives **15 points to Ethics**.

| # | Criterion | Pts | What earns the top band | Our evidence |
|---|---|---|---|---|
| 1 | Relevance to "Innovating with AI to Learn Differently" | **30** | Focused solution, credible learner insights, clear reason it improves learning | Blind students get audio textbooks, but diagrams are left out, so science and engineering close to them. **Learning differently:** the student explores, then is tested by touch, learns the connections and hears graphs (learn.py), and the quiz results are logged. A quote from a blind student or teacher, or BZU's disability support office (P3). *"Lived experience, observations, informal conversations can support full marks."* |
| 2 | Quality of AI use (prompts, design thinking, vibe coding, originality) | **25** | Well-justified AI use, effective iteration, user-centred design, team's own decisions, outputs checked | `docs/PROMPT_LOG.md` shows prompt v1 → v2 → v3 and why. A teacher checks the AI's element boxes (review.png). AI is used only where it's needed (vision + language). Fast local hand tracking is combined with cached AI. The finger-guidance idea is our own design. |
| 3 | Feasibility & real-world impact | **20** | Convincing prototype + proportionate evidence + realistic path + a way to measure impact | Live demo. Peer-test numbers from `tools/report.py` (time to find a part, success rate). Works with a phone; the glasses are optional. Next step: a pilot with a school for the blind and BZU's disability office. |
| 4 | Ethics: bias, transparency, privacy, digital sustainability | **15** | Transparent AI disclosure, credible safeguards, resource-conscious choices | See "Ethics talking points" below. Also the AI-use disclosure slide. |
| 5 | Pitch & storytelling | **10** | Need → users → solution → value as one story; demo makes the scope clear | The blindfolded-judge demo. Say honestly what is live and what is planned. *Judged on communication, not English fluency or polish.* |

Tie-break order: Relevance → AI use → Feasibility.

## Ethics talking points (15 pts: prepare these, they are cheap points)
- **Accuracy:** the AI's diagram labels are **checked by a teacher once** before students use them. The tutor is told to say "I'm not sure, ask your teacher" instead of guessing.
- **Privacy:** only the page and the hand are in view. Video is processed live and not stored (the only exception is demo recordings we make on purpose). It's never sent to an AI service. In glasses mode, video passes through WhatsApp's end-to-end-encrypted call. Finger tracking runs on the device. Only one image per diagram (once) and the student's spoken question go to the AI. Logs hold no names.
- **Transparency:** the student knows it's an AI. We say in the pitch which parts are AI and which are ours. We include an AI-use disclosure slide.
- **Bias & inclusion:** the voice uses Palestinian/Jordanian Arabic and avoids visual words ("شوف"). It's designed for people who lost their sight recently and don't read Braille. It works on a phone, so no expensive device is required.
- **Digital sustainability:** one AI call per diagram, cached and shared with every student (the library). Speech is cached. Hand tracking is local and needs no internet. A small, fast model is used and "thinking" is turned off. It reuses glasses and phones students already have.

## Likely Q&A (from the template's notes) and who answers
| Question | Answer owner |
|---|---|
| Where do your numbers come from? | P3 (`docs/EVIDENCE.md`) |
| How is this different from ChatGPT / Be My Eyes? | P2: those describe the whole picture; we guide a finger to a part, know the curriculum, speak the local dialect, and need no volunteer |
| How will you sustain it? | P3: a licence or grant for schools for the blind, ministry inclusive-education budget, NGO partners; the library is shared |
| What if the AI is wrong? | P2: teacher-verified library + "I'm not sure" rule |
| Privacy? | P1 |
| What's working vs. mock-up? | P1: be exact |
| How did you use AI to build it? | anyone: disclosure slide |

## Pitch deck
We will fill `AI_Educathon_Pitch_Template.pptx` **later** (Claude will build it from the template once the demo works). Slide map: Cover → Problem & gap → Validation → Solution → Demo → Business model → Impact & sustainability → Team → Thank you → AI disclosure → backups (competitors, financials, the ask). For now, P3 collects content into `docs/PITCH_NOTES.md`.
