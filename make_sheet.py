"""Turn a diagram image into a printable A4 sheet with 4 ArUco corner markers.

Usage:  python make_sheet.py path/to/heart.png --name heart
Output: sheets/heart.sheet.png  (PRINT THIS at 100% scale, no "fit to page" cropping)
        sheets/heart.sheet.json (geometry), sheets/heart.diagram.png (clean copy for annotate.py)
"""
import argparse
import json

import cv2
import numpy as np

from common import ARUCO_DICT, MARKER_IDS, sheet_paths

A4 = (2480, 3508)  # 300 dpi portrait
MARGIN = 110
MARKER = 380       # ~3.2 cm at 300 dpi; big enough for glasses at arm's length
GAP = 50


def fit(img_w, img_h, box_w, box_h):
    s = min(box_w / img_w, box_h / img_h)
    return int(img_w * s), int(img_h * s)


def build(img, name):
    ih, iw = img.shape[:2]
    landscape = iw >= ih
    W, H = (A4[1], A4[0]) if landscape else A4
    sheet = np.full((H, W, 3), 255, np.uint8)

    # markers at the 4 corners
    pos = {
        MARKER_IDS[0]: (MARGIN, MARGIN),
        MARKER_IDS[1]: (W - MARGIN - MARKER, MARGIN),
        MARKER_IDS[2]: (W - MARGIN - MARKER, H - MARGIN - MARKER),
        MARKER_IDS[3]: (MARGIN, H - MARGIN - MARKER),
    }
    dic = cv2.aruco.getPredefinedDictionary(ARUCO_DICT)
    for mid, (x, y) in pos.items():
        m = cv2.aruco.generateImageMarker(dic, mid, MARKER)
        sheet[y:y + MARKER, x:x + MARKER] = cv2.cvtColor(m, cv2.COLOR_GRAY2BGR)

    # free area for the diagram: either between marker columns or between marker rows
    side = MARGIN + MARKER + GAP
    cand = [
        (side, MARGIN, W - 2 * side, H - 2 * MARGIN),  # between columns
        (MARGIN, side, W - 2 * MARGIN, H - 2 * side),  # between rows
    ]
    best = max(cand, key=lambda r: np.prod(fit(iw, ih, r[2], r[3])))
    dw, dh = fit(iw, ih, best[2], best[3])
    dx = best[0] + (best[2] - dw) // 2
    dy = best[1] + (best[3] - dh) // 2
    resized = cv2.resize(img, (dw, dh), interpolation=cv2.INTER_AREA)
    sheet[dy:dy + dh, dx:dx + dw] = resized

    p = sheet_paths(name)
    cv2.imwrite(str(p["sheet_png"]), sheet)
    cv2.imwrite(str(p["diagram"]), resized)
    meta = {
        "name": name,
        "size": [W, H],
        "markers": {str(k): [x, y, MARKER] for k, (x, y) in pos.items()},
        "diagram_rect": [dx, dy, dw, dh],
    }
    with open(p["meta"], "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    return sheet, meta


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--name", required=True)
    a = ap.parse_args()
    img = cv2.imread(a.image)
    if img is None:
        raise SystemExit(f"Cannot read {a.image}")
    build(img, a.name)
    print(f"Done -> {sheet_paths(a.name)['sheet_png']}  (print at 100%, A4)")
