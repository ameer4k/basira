"""Phase 1 (P1): camera + marker + finger diagnostics. Run BEFORE tracker.py.

Usage: python tools/camera_check.py --list            # which camera indexes work
       python tools/camera_check.py --source 0        # live check with a printed sheet in view
Shows FPS, markers found, marker size in pixels (want >= 35 px), and the fingertip.
"""
import argparse
import pathlib
import sys
import time

import cv2
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from common import ARUCO_DICT, open_camera  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--list", action="store_true")
ap.add_argument("--source", default="0")
a = ap.parse_args()

if a.list:
    for i in range(6):
        cap = open_camera(str(i))
        ok, f = cap.read()
        print(f"camera {i}: {'OK ' + str(f.shape[1]) + 'x' + str(f.shape[0]) if ok else 'none'}")
        cap.release()
    sys.exit()

from tracker import FingerTracker, Source  # noqa: E402

src = Source(a.source)
det = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(ARUCO_DICT), cv2.aruco.DetectorParameters())
finger = FingerTracker()
t_prev, fps = time.time(), 0.0
while True:
    frame = src.read()
    if frame is None:
        continue
    corners, ids, _ = det.detectMarkers(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
    sizes = [float(np.linalg.norm(c[0][0] - c[0][1])) for c in corners] if ids is not None else []
    tips = finger.tips(frame)
    if ids is not None:
        cv2.aruco.drawDetectedMarkers(frame, corners, ids)
    for t in tips:
        cv2.circle(frame, (int(t["x"]), int(t["y"])), 10, (0, 0, 255) if t["pointing"] else (0, 200, 255), -1)
    now = time.time()
    fps = 0.9 * fps + 0.1 / max(now - t_prev, 1e-3)
    t_prev = now
    msz = min(sizes) if sizes else 0
    hint = "OK" if msz >= 35 else ("move closer / more light" if sizes else "no markers")
    txt = f"{frame.shape[1]}x{frame.shape[0]} fps:{fps:4.1f} markers:{len(sizes)} min_px:{msz:4.0f} ({hint}) hands:{len(tips)}"
    cv2.rectangle(frame, (0, 0), (frame.shape[1], 36), (0, 0, 0), -1)
    cv2.putText(frame, txt, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)
    cv2.imshow("camera_check (Q to quit)", frame)
    if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
        break
