"""Glasses-mode check (P1): can Basira read the page from the SCREEN (the WhatsApp call video)?

Usage: python tools/screen_check.py                 # self-test: shows the sample sheet on screen, captures it, finds markers
       python tools/screen_check.py --live          # live preview of the saved region (cache/region.txt) with markers
"""
import argparse
import pathlib
import sys
import time

import cv2
import mss
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from common import ARUCO_DICT, CACHE  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--live", action="store_true")
ap.add_argument("--sheet", default="sample_circuit")
a = ap.parse_args()
det = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(ARUCO_DICT), cv2.aruco.DetectorParameters())


def detect(img):
    corners, ids, _ = det.detectMarkers(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
    sizes = [float(np.linalg.norm(c[0][0] - c[0][1])) for c in corners] if ids is not None else []
    return corners, ids, sizes


sct = getattr(mss, "MSS", mss.mss)()
saved = CACHE / "region.txt"
if saved.exists():
    x, y, w, h = [int(v) for v in saved.read_text().split(",")]
    mon = {"left": x, "top": y, "width": w, "height": h}
else:
    mon = sct.monitors[1]

if a.live:
    print("Live preview of", mon, "- Q to quit")
    while True:
        img = cv2.cvtColor(np.array(sct.grab(mon)), cv2.COLOR_BGRA2BGR)
        corners, ids, sizes = detect(img)
        if ids is not None:
            cv2.aruco.drawDetectedMarkers(img, corners, ids)
        txt = f"markers:{len(sizes)} min_px:{min(sizes) if sizes else 0:.0f} (want 4 and >=25)"
        cv2.putText(img, txt, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        small = cv2.resize(img, None, fx=min(1.0, 900 / img.shape[1]), fy=min(1.0, 900 / img.shape[1]))
        cv2.imshow("screen_check (Q quits)", small)
        if cv2.waitKey(30) & 0xFF in (ord("q"), 27):
            break
    sys.exit()

# self-test: put the sheet on screen, capture the whole primary monitor, look for the markers
sheet = cv2.imread(str(ROOT / "sheets" / f"{a.sheet}.sheet.png"))
if sheet is None:
    raise SystemExit(f"Run tools/make_sample.py first (missing sheets/{a.sheet}.sheet.png)")
full = sct.monitors[1]
scale = 0.8 * min(full["width"] / sheet.shape[1], full["height"] / sheet.shape[0])
shown = cv2.resize(sheet, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
win = "screen_check"
cv2.namedWindow(win, cv2.WINDOW_AUTOSIZE)
cv2.moveWindow(win, 20, 20)
try:
    cv2.setWindowProperty(win, cv2.WND_PROP_TOPMOST, 1)
except Exception:  # noqa: BLE001
    pass
t0 = time.time()
while time.time() - t0 < 2.0:
    cv2.imshow(win, shown)
    cv2.waitKey(50)
img = cv2.cvtColor(np.array(sct.grab(full)), cv2.COLOR_BGRA2BGR)
cv2.destroyAllWindows()
corners, ids, sizes = detect(img)
found = sorted(int(i) for i in ids.flatten()) if ids is not None else []
print(f"screen {full['width']}x{full['height']}: markers found {found}, min size {min(sizes) if sizes else 0:.0f}px")
print("SCREEN CHECK PASSED" if len(set(found) & {0, 1, 2, 3}) >= 3 else "SCREEN CHECK FAILED")
