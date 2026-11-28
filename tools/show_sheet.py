"""Show a sheet on screen at a fixed place (test without a printer: the camera/glasses look at the screen).

Usage: python tools/show_sheet.py [sheet] [x y width]   (physical screen pixels; default: right side of the screen)
"""
import ctypes
import pathlib
import sys

import cv2

ROOT = pathlib.Path(__file__).resolve().parents[1]
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)  # physical pixels, same as screen capture
except Exception:  # noqa: BLE001
    pass
name = sys.argv[1] if len(sys.argv) > 1 else "sample_circuit"
x, y, w = (int(v) for v in sys.argv[2:5]) if len(sys.argv) >= 5 else (1250, 55, 665)
img = cv2.imread(str(ROOT / "sheets" / f"{name}.sheet.png"))
img = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)  # portrait: biggest markers in the free strip beside the call
h = int(img.shape[0] * w / img.shape[1])
win = "SHEET (press Q to close)"
cv2.namedWindow(win, cv2.WINDOW_NORMAL)
cv2.imshow(win, cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA))
cv2.resizeWindow(win, w, h)
cv2.moveWindow(win, x, y)
while cv2.getWindowProperty(win, cv2.WND_PROP_VISIBLE) >= 1:
    if cv2.waitKey(100) & 0xFF in (ord("q"), 27):
        break
cv2.destroyAllWindows()
