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
print(f"sessions: {len(files)}   elements announced: {announces}")
if started:
    print(f"guided finds: {len(finds)}/{started} succeeded ({100 * len(finds) / started:.0f}%)")
if finds:
    print(f"time to find a part: median {st.median(finds):.1f}s, mean {st.mean(finds):.1f}s, best {min(finds):.1f}s")
if lat:
    print(f"voice answer latency: median {st.median(lat):.1f}s over {len(lat)} questions")
