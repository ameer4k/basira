"""P2 evidence: voice-question accuracy and latency. Synthesises 10 spoken Arabic questions
(a different voice from Basira's), sends each to the real Brain, and scores intent/target.
Appends results to docs/eval_brain.md.

Usage: python tools/eval_brain.py
"""
import asyncio
import os
import pathlib
import statistics as st
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.stdout.reconfigure(line_buffering=True)
sys.path.insert(0, str(ROOT))
from brain import Brain  # noqa: E402
from common import CACHE, load_elements  # noqa: E402

TESTS = [
    ("وين البطارية؟", "find", "battery"),
    ("وديني عالمصباح", "find", "bulb"),
    ("وين القطب الموجب؟", "find", "battery_pos"),
    ("وين المقاومة؟", "find", "resistor"),
    ("اشرحلي الرسمة كلها", "explain_all", None),
    ("شو هاي الرسمة؟", "explain_all", None),
    ("شو بيصير إذا سكّرنا المفتاح؟", "answer", None),
    ("ليش في مقاومة بالدارة؟", "answer", None),
    ("خلص، وقّف", "stop", None),
    ("مين اخترع المصباح الكهربائي؟", "answer", None),
]
VISUAL = ["شوف", "شايف", "تشوف", "بتشوف"]
VOICE = "ar-JO-TaimNeural"


async def synth(text, path):
    import edge_tts
    await edge_tts.Communicate(text, VOICE).save(str(path))


if "--model" in sys.argv:  # compare models fairly: python tools/eval_brain.py --model gemini-3.5-flash-lite
    os.environ["GEMINI_MODEL"] = sys.argv[sys.argv.index("--model") + 1]
qdir = CACHE / "eval"
qdir.mkdir(exist_ok=True)
brain = Brain(load_elements("sample_circuit"))
rows, lat = [], []
for i, (q, intent, target) in enumerate(TESTS, 1):
    path = qdir / f"q{i}.mp3"
    if not path.exists():
        asyncio.run(synth(q, path))
    t0 = time.time()
    try:
        r = brain.ask(path.read_bytes(), None, mime="audio/mp3")
        dt = time.time() - t0
        lat.append(dt)
        ok = r.get("intent") == intent and (target is None or r.get("target_id") == target)
        visual = any(v in (r.get("speech") or "") for v in VISUAL)
        used = getattr(brain, "last_model", "?")
        rows.append((q, f"{intent}/{target or '-'}", f"{r.get('intent')}/{r.get('target_id') or '-'} ({used})", dt, ok,
                     visual, (r.get("speech") or "").replace("\n", " ")[:90]))
    except Exception as e:  # noqa: BLE001
        rows.append((q, f"{intent}/{target or '-'}", f"ERROR {str(e)[:160]}", time.time() - t0, False, False, ""))
    time.sleep(4.0)  # stay inside free-tier per-minute limits

correct = sum(r[4] for r in rows)
model = getattr(brain, "last_model", None) or os.environ.get("GEMINI_MODEL", "?")
lines = [f"\n## {time.strftime('%Y-%m-%d %H:%M')} · model `{model}`",
         f"Correct intent (+target): **{correct}/{len(rows)}** · median latency **{st.median(lat):.1f}s**"
         if lat else f"Correct: {correct}/{len(rows)} (no successful calls)",
         f"Replies using visual words: {sum(r[5] for r in rows)}", "",
         "| question | expected | got | s | ✓ | reply |", "|---|---|---|---|---|---|"]
lines += [f"| {q} | {e} | {g} | {dt:.1f} | {'✓' if ok else '✗'}{' 👁' if vis else ''} | {sp} |"
          for q, e, g, dt, ok, vis, sp in rows]
out = ROOT / "docs" / "eval_brain.md"
if not out.exists():
    out.write_text("# Voice-question evaluation log (P2)\nSpoken questions are synthesised with a different "
                   "Arabic voice and sent to the real Brain on the sample circuit.\n", encoding="utf-8")
with open(out, "a", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))
