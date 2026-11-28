"""Phase 4 (P1): pick the WhatsApp-call video area on screen for glasses mode.

Usage: python tools/pick_region.py      -> drag a box over the call video, press ENTER.
Saves cache/region.txt; tracker.py --source screen uses it automatically.
"""
import pathlib
import sys

import cv2
import mss
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from common import CACHE  # noqa: E402

with getattr(mss, "MSS", mss.mss)() as sct:
    mon = sct.monitors[1]
    shot = cv2.cvtColor(np.array(sct.grab(mon)), cv2.COLOR_BGRA2BGR)
scale = min(1.0, 1400 / shot.shape[1])
small = cv2.resize(shot, None, fx=scale, fy=scale)
x, y, w, h = cv2.selectROI("Drag over the WhatsApp video, then ENTER", small, showCrosshair=False)
cv2.destroyAllWindows()
if w == 0 or h == 0:
    raise SystemExit("Nothing selected")
region = f"{int(mon['left'] + x / scale)},{int(mon['top'] + y / scale)},{int(w / scale)},{int(h / scale)}"
(CACHE / "region.txt").write_text(region)
print("Saved region:", region)
