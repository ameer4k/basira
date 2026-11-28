"""Phase 2 (P1): generate a ready-to-print SAMPLE electric-circuit sheet with hand-verified elements.

Lets P1 test tracking end-to-end WITHOUT an API key or a real textbook page.
Usage (from repo root):  python tools/make_sample.py
Output: sheets/sample_circuit.sheet.png (print A4 at 100%), .sheet.json, .diagram.png, .elements.json
"""
import json
import pathlib
import sys

import cv2
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import make_sheet  # noqa: E402
from common import sheet_paths  # noqa: E402

W, H = 1600, 1100
L, T, R, B = 250, 230, 1350, 870  # circuit loop
INK = (20, 20, 20)
TH = 10


def box(x1, y1, x2, y2):
    """pixel rect -> box_2d [ymin,xmin,ymax,xmax] in 0..1000"""
    return [round(y1 / H * 1000), round(x1 / W * 1000), round(y2 / H * 1000), round(x2 / W * 1000)]


def draw():
    img = np.full((H, W, 3), 255, np.uint8)
    cy, cx = (T + B) // 2, (L + R) // 2
    # wires (leave gaps for components)
    segs = [((L, T), (cx - 90, T)), ((cx + 90, T), (R, T)),               # top, gap for bulb
            ((R, T), (R, cy - 140)), ((R, cy + 140), (R, B)),             # right, gap for resistor
            ((R, B), (cx + 110, B)), ((cx - 110, B), (L, B)),             # bottom, gap for switch
            ((L, B), (L, cy + 40)), ((L, cy - 40), (L, T))]               # left, gap for battery
    for a, b in segs:
        cv2.line(img, a, b, INK, TH)
    # battery (vertical on left wire): long plate (+) on top, short plate (-) below
    cv2.line(img, (L - 90, cy - 40), (L + 90, cy - 40), INK, TH + 4)
    cv2.line(img, (L - 45, cy + 40), (L + 45, cy + 40), INK, TH + 8)
    cv2.putText(img, "+", (L + 105, cy - 25), cv2.FONT_HERSHEY_SIMPLEX, 2.2, INK, 6)
    cv2.putText(img, "-", (L + 70, cy + 70), cv2.FONT_HERSHEY_SIMPLEX, 2.2, INK, 6)
    # bulb (circle with X) on top wire
    cv2.circle(img, (cx, T), 90, INK, TH)
    d = int(90 * 0.7)
    cv2.line(img, (cx - d, T - d), (cx + d, T + d), INK, TH)
    cv2.line(img, (cx - d, T + d), (cx + d, T - d), INK, TH)
    # resistor (zigzag) on right wire
    pts, n = [], 8
    for i in range(n + 1):
        y = cy - 140 + i * 280 // n
        x = R if i in (0, n) else R + (45 if i % 2 else -45)
        pts.append((x, y))
    cv2.polylines(img, [np.int32(pts)], False, INK, TH)
    # open switch on bottom wire
    cv2.circle(img, (cx - 110, B), 16, INK, -1)
    cv2.circle(img, (cx + 110, B), 16, INK, -1)
    cv2.line(img, (cx - 110, B), (cx + 95, B - 95), INK, TH)
    return img, cx, cy


def elements(cx, cy):
    return {
        "title_ar": "دارة كهربائية بسيطة",
        "summary_ar": ("هاي دارة كهربائية بسيطة شكلها مربع. على الجهة الشمال في بطارية، "
                       "وفوق في النص في مصباح، وعلى اليمين في مقاومة، وتحت في النص في مفتاح مفتوح. "
                       "الأسلاك بتوصل كل القطع مع بعض. لما نسكّر المفتاح، التيار بيمشي من البطارية وبيضوّي المصباح."),
        "elements": [
            {"id": "battery", "label_ar": "البطارية", "label_en": "battery",
             "box_2d": box(L - 100, cy - 60, L + 100, cy + 60),
             "description_ar": "البطارية هي مصدر الطاقة بالدارة، هي اللي بتدفع التيار الكهربائي بالأسلاك.",
             "neighbors": ["battery_pos", "battery_neg", "wire_left_top", "wire_left_bottom"]},
            {"id": "battery_pos", "label_ar": "القطب الموجب", "label_en": "positive terminal",
             "box_2d": box(L + 95, cy - 90, L + 170, cy - 10),
             "description_ar": "القطب الموجب هو الخط الطويل بالبطارية، ومنه بيطلع التيار.",
             "neighbors": ["battery"]},
            {"id": "battery_neg", "label_ar": "القطب السالب", "label_en": "negative terminal",
             "box_2d": box(L + 60, cy + 20, L + 130, cy + 90),
             "description_ar": "القطب السالب هو الخط القصير بالبطارية، والتيار بيرجعله.",
             "neighbors": ["battery"]},
            {"id": "bulb", "label_ar": "المصباح", "label_en": "bulb",
             "box_2d": box(cx - 105, T - 105, cx + 105, T + 105),
             "description_ar": "المصباح بيضوّي لما يمر فيه تيار كهربائي، يعني لما تكون الدارة مسكّرة.",
             "neighbors": ["wire_top_left", "wire_top_right"]},
            {"id": "resistor", "label_ar": "المقاومة", "label_en": "resistor",
             "box_2d": box(R - 65, cy - 150, R + 65, cy + 150),
             "description_ar": "المقاومة شكلها خط متعرج، وشغلتها تقلل التيار عشان ما تحترق القطع.",
             "neighbors": ["wire_right_top", "wire_right_bottom"]},
            {"id": "switch", "label_ar": "المفتاح", "label_en": "switch",
             "box_2d": box(cx - 135, B - 115, cx + 135, B + 35),
             "description_ar": "المفتاح هلأ مفتوح، يعني الدارة مقطوعة والمصباح طافي. لما نسكّره بيمشي التيار.",
             "neighbors": ["wire_bottom_left", "wire_bottom_right"]},
            {"id": "wire_top_left", "label_ar": "سلك التوصيل", "label_en": "wire",
             "box_2d": box(L + 20, T - 30, cx - 110, T + 30),
             "description_ar": "سلك بيوصل البطارية بالمصباح.", "neighbors": ["bulb"]},
            {"id": "wire_top_right", "label_ar": "سلك التوصيل", "label_en": "wire",
             "box_2d": box(cx + 110, T - 30, R - 20, T + 30),
             "description_ar": "سلك بيوصل المصباح بالمقاومة.", "neighbors": ["bulb", "resistor"]},
            {"id": "wire_right_top", "label_ar": "سلك التوصيل", "label_en": "wire",
             "box_2d": box(R - 30, T + 20, R + 30, cy - 155),
             "description_ar": "سلك بيوصل للمقاومة من فوق.", "neighbors": ["resistor"]},
            {"id": "wire_right_bottom", "label_ar": "سلك التوصيل", "label_en": "wire",
             "box_2d": box(R - 30, cy + 155, R + 30, B - 20),
             "description_ar": "سلك نازل من المقاومة لتحت.", "neighbors": ["resistor"]},
            {"id": "wire_bottom_right", "label_ar": "سلك التوصيل", "label_en": "wire",
             "box_2d": box(cx + 140, B - 30, R - 20, B + 30),
             "description_ar": "سلك بيوصل المقاومة بالمفتاح.", "neighbors": ["switch"]},
            {"id": "wire_bottom_left", "label_ar": "سلك التوصيل", "label_en": "wire",
             "box_2d": box(L + 20, B - 30, cx - 140, B + 30),
             "description_ar": "سلك بيوصل المفتاح بالبطارية.", "neighbors": ["switch"]},
            {"id": "wire_left_top", "label_ar": "سلك التوصيل", "label_en": "wire",
             "box_2d": box(L - 30, T + 20, L + 30, cy - 65),
             "description_ar": "سلك طالع من القطب الموجب للبطارية لفوق.", "neighbors": ["battery"]},
            {"id": "wire_left_bottom", "label_ar": "سلك التوصيل", "label_en": "wire",
             "box_2d": box(L - 30, cy + 65, L + 30, B - 20),
             "description_ar": "سلك نازل من القطب السالب للبطارية لتحت.", "neighbors": ["battery"]},
        ],
    }


if __name__ == "__main__":
    img, cx, cy = draw()
    _, meta = make_sheet.build(img, "sample_circuit")
    with open(sheet_paths("sample_circuit")["elements"], "w", encoding="utf-8") as f:
        json.dump(elements(cx, cy), f, ensure_ascii=False, indent=2)
    print("Sample ready -> sheets/sample_circuit.sheet.png (print A4 @100%)")
    print("Run: python tracker.py --sheet sample_circuit")
