# Prompt & design iteration log (evidence for "Quality of AI use", 25 pts)

Record every meaningful change: what was wrong → what we changed → result. Keep it honest and short.

| # | Time | Component | Problem observed | Change | Result |
|---|---|---|---|---|---|
| 1 | 10:30 | design | A screen-reader-style "describe the whole image" approach loses the spatial structure of diagrams | Designed finger-guided exploration: the AI labels the parts once, and local hand tracking does the real-time work | Instant responses, works offline after labelling |
| 2 | 10:40 | annotate.py v1 | — | First prompt: elements + boxes + Arabic labels + spoken summary without visual words | (fill after first real diagram) |
| 3 | 10:45 | brain.py v1 | Risk of made-up answers | Added the rule: say "مش متأكد، الأحسن تسأل معلمك" instead of guessing | (fill after Phase 3 tests) |

## Voice-question test results (P2 Phase 3)
| Question | Expected intent | Got | ✓/✗ | Latency (s) |
|---|---|---|---|---|
