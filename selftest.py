"""Offline check of the page-tracking math (no camera, no API keys). Run: python selftest.py"""
import cv2
import numpy as np

import make_sheet
from common import box_center, sheet_paths
from tracker import PageTracker

img = np.full((600, 900, 3), 255, np.uint8)
cv2.rectangle(img, (100, 100), (300, 250), (0, 0, 0), 4)
cv2.circle(img, (650, 400), 90, (0, 0, 0), 4)
sheet, meta = make_sheet.build(img, "_selftest")
H, W = sheet.shape[:2]

# fake a camera looking at the sheet in perspective
src = np.float32([[0, 0], [W, 0], [W, H], [0, H]])
dst = np.float32([[180, 90], [1120, 140], [1060, 690], [140, 640]])
M = cv2.getPerspectiveTransform(src, dst)
frame = cv2.warpPerspective(sheet, M, (1280, 720), borderValue=(90, 90, 90))

pt = PageTracker(meta)
pt.update(frame)
assert pt.H is not None, "markers not detected"
print("markers detected:", pt.n_markers)

errs = []
for diag_pt in [(222, 292), box_center([500, 622, 833, 822]), (10, 990), (990, 10)]:
    f = pt.diagram_to_frame(diag_pt)
    back = pt.frame_to_diagram(f)
    errs.append(np.hypot(back[0] - diag_pt[0], back[1] - diag_pt[1]))
print("round-trip error (0..1000 units):", [round(e, 1) for e in errs])

# occlude one marker (finger covering it) -> still tracks with 3
x, y, s = meta["markers"]["1"]
occ = sheet.copy()
occ[y:y + s, x:x + s] = 255
pt2 = PageTracker(meta)
pt2.update(cv2.warpPerspective(occ, M, (1280, 720), borderValue=(90, 90, 90)))
print("with one marker hidden -> markers:", pt2.n_markers, "pose:", pt2.H is not None)
assert max(errs) < 8
for _p in sheet_paths("_selftest").values():  # clean up temporary files
    _p.unlink(missing_ok=True)
print("SELFTEST PASSED")
