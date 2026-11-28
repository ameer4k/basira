# Pitch content (P3): ready to drop into the official template

Official rubric: Relevance 30 · AI use 25 · Feasibility 20 · Ethics 15 · Pitch 10 · **3 min pitch + 3 min Q&A**.
Numbers marked ✅ are measured (see `EVIDENCE.md`); ⏳ = fill after today's peer tests / interviews. **Never present a ⏳ value as fact.**

## Slide 1: Cover (10 s)
- **Basira (بصيرة)**: *"Basira lets blind students explore science diagrams by touch: AI names each part under their finger and guides them to any part, in Arabic."*
- Team: Ameer Khalili (vision & hardware) · Majd (AI & voice) · Ibrahim Irshaid (learning design, validation & pitch), Birzeit University.
- Track: **Inclusive learning (التعلّم الشامل)**.

## Slide 2: Problem & gap (25 s)
- **Title:** "A blind student can listen to the textbook, but nobody reads them the diagram."
- **Who:** blind and low-vision school and university students in Palestine, including people who recently lost their sight and don't read Braille.
- **Pain:** audio textbooks skip diagrams, graphs, circuits and maps, so science subjects slowly close to blind students. Today they depend on a sighted person being available.
- **Gap:**
  - Image-description apps describe the *whole picture* in a paragraph, which loses where things are.
  - Tactile graphics displays cost thousands of dollars (Dot Pad X lists at about $5,900).
  - Existing tools are English-first.
- **Story opener:** "Imagine studying for the Tawjihi science exam without being able to see a single diagram."

## Slide 3: Validation (20 s)
- ⏳ N people we talked to (blind student / teacher / BZU disability support).
- ⏳ Real quote from a blind student or teacher.
- ✅ Our measurements: **AI found 12/14 parts of a circuit diagram (86%)**; **10/10 spoken dialect questions understood, median 2.9 s**.
- ⏳ Peer tests (blindfolded): time to find a part, success rate (from `tools/report.py`).

## Slide 4: Solution (30 s), "Basira: diagrams you can explore with your finger"
1. **Touch:** put a finger anywhere on the printed diagram and Basira says what's there. Rest the finger and it explains it.
2. **Ask:** "وين البطارية؟" and Basira guides the finger with spoken directions and beeps that speed up, then "وصلت!".
3. **Learn:** Basira **tests the student by touch** ("وين المفتاح؟" → the student finds it → "صح!"), says what each part is **connected to**, gives a **guided tour** along the circuit, and lets them **hear a graph** (the pitch follows the curve). All offline, from the teacher-checked data.
4. **Any textbook page:** a teacher photographs a page, AI labels every part once, the teacher checks it, and every blind student can use it.
- **What's different:**
  - It's **spatial**: it tells you what is *under your finger*, not a paragraph about the picture.
  - It's **guided**: it takes you *to* a part.
  - It **teaches**, not only describes: the student practises recalling where things are and how they connect, with instant feedback.
  - It speaks **Arabic dialect**, works with **any printed page**, and runs on a **phone/webcam or smart glasses**.

## Slide 5: Demo (30 s)
- **Live:** blindfold a judge → explore the (raised-line) circuit → ask "وين المقاومة؟" → beeps → "وصلت!" → press T (quiz) → one **deliberately wrong** answer → Basira explains **why** ("المفتاح مش موصول مباشرة مع المصباح، بينهم المقاومة من جهة، والبطارية من الجهة التانية") while the screen lights up the real wires of that reasoning → turn Wi-Fi off: "AI calls this session: 0", it keeps working.
- **Beyond prepared sheets (look mode):** turn to the projector slide and raise an open hand: "شو قدامي؟" → Basira reads the title, summarises the slide, explains the chart (trend, highest, lowest) and **plays the chart as sound**; the slide is saved in the student's accessible lecture notes. Works on any slide, board, page or chart, in Arabic and English.
- **One line for the jury:** "AI perceives the diagram once and a teacher checks it. Everything the student hears after that is derived from that checked structure, so every sentence is traceable and runs on the laptop."
- **Backup:** P1's recorded video (`recordings/`), plus screenshots of the review image and the live overlay.
- **Live today:** page and finger tracking, naming, descriptions, guidance, voice questions, AI labelling, touch quiz, connections, guided tour, graph sound, phone camera over Wi-Fi, glasses via a WhatsApp call (if tested). Everything except voice questions also works with Wi-Fi off.
- **Planned:** native Meta glasses app, a shared diagram library, offline voice.

## Slide 6: Business model (25 s)
- **UVP:** "For blind students who need to learn from diagrams, Basira is an AI study companion that turns any printed diagram into a guided, talking diagram. Unlike description apps or $5,900 tactile displays, it works with a phone and paper, in Arabic."
- **Users:** blind and low-vision students. **Customers (who pay):**
  - schools for the blind and university disability offices
  - Ministry of Education inclusive-education programmes
  - NGOs and donors (education and disability grants, the AUF network)
- **Revenue:** free for students. Institutional licence per school per year, plus grant-funded pilots. The diagram library is a shared asset.
- **Costs:** about one AI call per diagram (one-time) plus a few cents of voice questions per student per day. Phones and cameras students already own.
- **Early adopters:** schools for the blind in the West Bank and Gaza, and BZU's student disability support office.

## Slide 7: Impact & sustainability (20 s)
- **Measure:** time to find a part, **quiz answers correct without help** (Basira logs them: `tools/report.py`), correct answers on diagram questions before vs. after, independence (no sighted helper needed).
- ⏳ Today's peer-test quiz numbers from `tools/report.py` (blindfolded testers: explore 60 s, then one quiz round).
- **Roadmap:**
  - **Today:** working prototype.
  - **3 months:** pilot with one school for the blind plus BZU's disability office, and 50 curriculum diagrams labelled.
  - **12 months:** the core grade 5–12 science diagrams library, Android app, glasses app.
- **Risks and mitigations:**
  - AI errors → teacher review.
  - Connectivity → tracking works offline and diagrams are cached.
  - Cost → phone-first, glasses optional.

## Slide 8: Team (15 s)
- Computer Engineering students at Birzeit, covering computer vision, AI/LLM and security/privacy, and full-stack development. ⏳ Add each person's one-line role.
- **Missing skill:** a special-education teacher. We'll bring one in as an advisor during the pilot.

## Slide 9: Thank you (5 s)
- "With Basira, no blind student has to skip the diagram again. Thank you."
- Repo / QR: github.com/ameer4k/basira

## AI disclosure slide
Use the table at the end of `docs/AI_ETHICS.md`.

## Backup: competitor benchmark
| | **Basira** | Image-description apps (Seeing AI, Be My Eyes AI, Meta AI) | Dot Pad X (tactile display) | Audio-tactile research systems (CamIO, TAURIS, Talking Tactile Tablet) | Today's alternative (a sighted helper) |
|---|---|---|---|---|---|
| Says what is **under the finger** | ✓ | ✗ (whole-picture description) | ✓ (by touch) | ✓ | ✓ |
| **Guides** to a named part | ✓ | ✗ | ✗ | partly | ✓ |
| Labels **any textbook diagram automatically** | ✓ (AI + teacher check) | ✓ (describes) | ✓ (AI tactile rendering) | ✗ (labels made by hand) | ✓ |
| Arabic dialect voice | ✓ | limited | n/a | ✗ | ✓ |
| Works with a phone + paper | ✓ | ✓ | ✗ ($5,900 device) | needs special paper / tablet | ✓ |
| Available any time, no other person needed | ✓ | ✓ | ✓ | ✓ | ✗ |

**Our edge:** we combine what research systems proved works (touch + audio labels) with AI auto-labelling, an Arabic voice and a phone-only setup. Honest weakness: on flat ink paper the student explores by audio and position; with a **raised-line (swell-paper) copy** they also feel the lines. Basira works with both.

## Backup: likely questions and short answers
- **"Isn't this like CamIO?"** Yes, same core insight: camera + finger + audio labels, validated by research. The difference is that CamIO needs someone to label every diagram by hand. Our AI does it in 25 s, and a teacher only checks it. We also add guidance-to-target and Arabic.
- **"The paper is flat, so how does a blind student follow it?"** Audio guidance plus position, and here is a raised-line copy we made today with a glue gun (`docs/TACTILE.md`). Schools for the blind print swell paper; Basira works on both.
- **"Isn't look mode just Meta AI / Be My Eyes?"** Those describe the scene in English-first, generic terms. Basira is a *study* tool: it reads slides in reading order, explains charts with numbers, plays the data as sound, keeps lecture notes for revision, works with Palestinian dialect, and only sends a frame when the student asks.
- **"Is the quiz AI? Can it be wrong?"** No AI: the quiz, connections and tour come only from the teacher-checked diagram data, so they can't invent anything, they cost no AI calls, and they work offline.
- **"How does it explain mistakes?"** The diagram is stored as parts and their connections. A wrong answer is explained by the shortest chain of parts between the question and the touched part (or by where the right part is and what it sits between). The same chain is drawn on screen, and the teacher gets a summary of what the student confuses.
- **"Did you test with blind users?"** Be honest: not yet today. We tested with blindfolded peers (numbers above), and the first step of the pilot is testing with BZU's disability support office and a school for the blind.
- **"What if the AI is wrong?"** A teacher reviews it once, the tutor has an "I'm not sure, ask your teacher" rule, and we measured 86% part detection.
- **"Cost?"** Free-tier AI today; at scale, about one call per diagram plus short questions. The hardware is phones and cameras students already have.
- **"Privacy?"** Video never leaves the laptop. Only the diagram (once) and the spoken question go to the AI. No names are stored.
