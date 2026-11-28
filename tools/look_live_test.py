"""LIVE check of look mode with the real Gemini key (needs internet). Run: python tools/look_live_test.py

Builds a realistic lecture slide (English title, bullets, bar chart) and uses the sample graph, asks Gemini
for a summary and a read-aloud, and prints what Basira would say + latency. Nothing is saved to the notes.
"""
import pathlib
import sys
import time

import cv2
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from look import Looker  # noqa: E402


def slide():
    img = np.full((900, 1600, 3), 255, np.uint8)
    cv2.rectangle(img, (0, 0), (1600, 140), (120, 60, 20), -1)
    cv2.putText(img, "Lecture 4: Ohm's Law", (60, 95), cv2.FONT_HERSHEY_SIMPLEX, 2.0, (255, 255, 255), 4)
    for i, t in enumerate(["Voltage V = I x R", "Current increases with voltage", "Resistance is measured in ohms"]):
        cv2.putText(img, "- " + t, (60, 240 + i * 80), cv2.FONT_HERSHEY_SIMPLEX, 1.3, (20, 20, 20), 3)
    x0, y0 = 950, 780
    cv2.line(img, (x0, y0), (x0 + 560, y0), (0, 0, 0), 3)
    cv2.line(img, (x0, y0), (x0, 300), (0, 0, 0), 3)
    for i, (v, lab) in enumerate(zip([2, 4, 6, 8, 10], ["1V", "2V", "3V", "4V", "5V"])):
        cv2.rectangle(img, (x0 + 30 + i * 105, y0 - v * 45), (x0 + 100 + i * 105, y0), (180, 90, 30), -1)
        cv2.putText(img, lab, (x0 + 40 + i * 105, y0 + 40), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2)
    cv2.putText(img, "Current (mA)", (x0 - 10, 280), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2)
    return img


L = Looker()
cases = [("slide", slide(), "summary"), ("slide", slide(), "read")]
graph = cv2.imread(str(ROOT / "sheets" / "sample_graph.diagram.png"))
if graph is not None:
    cases.append(("graph", graph, "summary"))
ok = True
for name, img, mode in cases:
    t0 = time.time()
    try:
        r = L.look(img, mode)
        print(f"\n== {name} / {mode}  ({time.time() - t0:.1f}s, {L.last_model})")
        print("kind:", r.get("kind"), "| title:", r.get("title"))
        print("speech:", r.get("speech"))
        print("series:", r.get("series"))
    except Exception as e:  # noqa: BLE001
        ok = False
        print(f"\n== {name} / {mode} FAILED: {str(e)[:300]}")
print("\nLOOK LIVE PASSED" if ok else "\nLOOK LIVE FAILED")
sys.exit(0 if ok else 1)
