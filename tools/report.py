"""Phase 5 (P1): summarise test sessions into evidence for the pitch (time-to-find, success rate, latency).

Usage: python tools/report.py            # all logs/session-*.jsonl
"""
import glob
import json
import pathlib
import statistics as st

root = pathlib.Path(__file__).resolve().parents[1]
files = sorted(glob.glob(str(root / "logs" / "session-*.jsonl")))
finds, started, lat, announces = [], 0, [], 0
quiz_answers, quiz_rounds, tours, connections = [], [], 0, 0
for f in files:
    for line in open(f, encoding="utf-8"):
        e = json.loads(line)
        if e["ev"] == "find_start":
            started += 1
        elif e["ev"] == "find_success":
            finds.append(e["seconds"])
        elif e["ev"] == "answer":
            lat.append(e["latency"])
        elif e["ev"] == "announce":
            announces += 1
        elif e["ev"] == "quiz_answer":
            quiz_answers.append(e)
        elif e["ev"] == "quiz_end" and not e.get("stopped"):
            quiz_rounds.append(e)
        elif e["ev"] == "tour_start":
            tours += 1
        elif e["ev"] == "connections":
            connections += 1
print(f"sessions: {len(files)}   elements announced: {announces}")
if started:
    print(f"guided finds: {len(finds)}/{started} succeeded ({100 * len(finds) / started:.0f}%)")
if finds:
    print(f"time to find a part: median {st.median(finds):.1f}s, mean {st.mean(finds):.1f}s, best {min(finds):.1f}s")
if lat:
    print(f"voice answer latency: median {st.median(lat):.1f}s over {len(lat)} questions")
if quiz_answers:  # learning evidence (learn.py quiz: the student answers by touch)
    alone = [q for q in quiz_answers if q["correct"] and not q["helped"]]
    first_try = [q for q in alone if q["attempts"] == 0]
    print(f"quiz answers: {len(alone)}/{len(quiz_answers)} correct without help "
          f"({100 * len(alone) / len(quiz_answers):.0f}%), {len(first_try)} on the first try")
    if alone:
        print(f"quiz time to the right answer: median {st.median(q['seconds'] for q in alone):.1f}s")
    if quiz_rounds:
        print("quiz rounds finished: " + ", ".join(f"{r['ok']}/{r['total']}" for r in quiz_rounds))
if tours or connections:
    print(f"guided tours: {tours}   'connected to' questions: {connections}")
