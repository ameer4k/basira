"""P3: second ready-to-print test sheet: a science LINE GRAPH (heating water), hand-checked elements.

Graphs are among the hardest things for blind students (no audio book can 'read' a curve).
Usage: python tools/make_sample_graph.py  ->  sheets/sample_graph.sheet.png (print A4 @100%)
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
X0, Y0, X1, Y1 = 220, 900, 1450, 150      # plot area: origin (X0,Y0), top-right (X1,Y1)
TMAX, TEMP_MIN, TEMP_MAX = 10, 0, 120      # minutes, degrees C
INK = (20, 20, 20)


def px(t, temp):
    return (int(X0 + (X1 - X0) * t / TMAX), int(Y0 - (Y0 - Y1) * (temp - TEMP_MIN) / (TEMP_MAX - TEMP_MIN)))


def box(x1, y1, x2, y2):
    return [round(min(y1, y2) / H * 1000), round(min(x1, x2) / W * 1000),
            round(max(y1, y2) / H * 1000), round(max(x1, x2) / W * 1000)]


def draw():
    img = np.full((H, W, 3), 255, np.uint8)
    f = cv2.FONT_HERSHEY_SIMPLEX
    cv2.arrowedLine(img, (X0, Y0), (X1 + 60, Y0), INK, 6, tipLength=0.02)   # x axis
    cv2.arrowedLine(img, (X0, Y0), (X0, Y1 - 60), INK, 6, tipLength=0.03)   # y axis
    for t in range(0, TMAX + 1, 2):
        x, y = px(t, 0)
        cv2.line(img, (x, y), (x, y + 18), INK, 4)
        cv2.putText(img, str(t), (x - 14, y + 58), f, 1.3, INK, 3)
    for temp in range(0, TEMP_MAX + 1, 20):
        x, y = px(0, temp)
        cv2.line(img, (x - 18, y), (x, y), INK, 4)
        cv2.putText(img, str(temp), (x - 95, y + 14), f, 1.2, INK, 3)
    cv2.putText(img, "t (min)", (X1 - 60, Y0 + 110), f, 1.4, INK, 3)
    cv2.putText(img, "T (C)", (X0 - 80, Y1 - 85), f, 1.4, INK, 3)
    # dashed guide at 100 C
    for x in range(X0, px(5, 100)[0], 30):
        cv2.line(img, (x, px(0, 100)[1]), (x + 14, px(0, 100)[1]), (120, 120, 120), 3)
    pts = [px(0, 20), px(5, 100), px(10, 100)]
    cv2.line(img, pts[0], pts[1], INK, 10)
    cv2.line(img, pts[1], pts[2], INK, 10)
    for p in pts[:2]:
        cv2.circle(img, p, 16, INK, -1)
    return img


def elements():
    s, b, e = px(0, 20), px(5, 100), px(10, 100)
    return {
        "title_ar": "تسخين الماء: درجة الحرارة مع الزمن",
        "summary_ar": ("هاد رسم بياني لتسخين الماء. الخط الأفقي تحت هو الزمن بالدقايق من صفر لعشرة، "
                       "والخط العمودي على الشمال هو درجة الحرارة من صفر لـ ١٢٠. الخط بيبلّش تحت على الشمال "
                       "عند ٢٠ درجة، وبيطلع لفوق باتجاه اليمين لحد ١٠٠ درجة بعد خمس دقايق، وبعدين بيصير أفقي "
                       "لأنه الماء بيغلي وحرارته بتضل ثابتة."),
        # the plotted data (time -> temperature) as a polyline in 0..1000 diagram coords: learn.py turns it into
        # sound (pitch follows the curve height under the finger, key G)
        "sonify": [[round(p[0] / W * 1000), round(p[1] / H * 1000)] for p in (s, b, e)],
        "elements": [
            {"id": "x_axis", "label_ar": "محور الزمن", "label_en": "time axis",
             "box_2d": box(X0 + 60, Y0 - 25, X1 + 60, Y0 + 25),
             "description_ar": "هاد المحور الأفقي، بيمثل الزمن بالدقايق، من صفر على الشمال لعشرة على اليمين.",
             "neighbors": ["origin", "x_label"]},
            {"id": "y_axis", "label_ar": "محور درجة الحرارة", "label_en": "temperature axis",
             "box_2d": box(X0 - 25, Y1 - 60, X0 + 25, Y0 - 60),
             "description_ar": "هاد المحور العمودي، بيمثل درجة الحرارة، كل ما تطلع لفوق الحرارة بتزيد.",
             "neighbors": ["origin", "y_label"]},
            {"id": "origin", "label_ar": "نقطة الأصل", "label_en": "origin",
             "box_2d": box(X0 - 50, Y0 - 50, X0 + 50, Y0 + 50),
             "description_ar": "هون بيلتقي المحورين، يعني الزمن صفر ودرجة الحرارة صفر.",
             "neighbors": ["x_axis", "y_axis"]},
            {"id": "start_point", "label_ar": "نقطة البداية، ٢٠ درجة", "label_en": "start point (0 min, 20 C)",
             "box_2d": box(s[0] - 40, s[1] - 40, s[0] + 40, s[1] + 40),
             "description_ar": "بداية التجربة: الماء كانت حرارته ٢٠ درجة عند الدقيقة صفر.",
             "neighbors": ["heating_line"]},
            {"id": "heating_line", "label_ar": "خط التسخين", "label_en": "heating line (rising)",
             "box_2d": box(s[0] + 40, b[1] + 40, b[0] - 40, s[1] - 40),
             "line": [[round(s[0] / W * 1000), round(s[1] / H * 1000)], [round(b[0] / W * 1000), round(b[1] / H * 1000)]],
             "description_ar": "هون الخط طالع لفوق، يعني الحرارة عم تزيد بانتظام، تقريبًا ١٦ درجة كل دقيقة.",
             "neighbors": ["start_point", "boiling_point"]},
            {"id": "boiling_point", "label_ar": "نقطة الغليان، ١٠٠ درجة", "label_en": "boiling point (5 min, 100 C)",
             "box_2d": box(b[0] - 40, b[1] - 40, b[0] + 40, b[1] + 40),
             "description_ar": "بعد خمس دقايق وصل الماء لـ ١٠٠ درجة وبلّش يغلي.",
             "neighbors": ["heating_line", "boiling_line"]},
            {"id": "boiling_line", "label_ar": "خط الغليان الثابت", "label_en": "boiling line (flat)",
             "box_2d": box(b[0] + 40, b[1] - 30, e[0] + 10, b[1] + 30),
             "description_ar": "هون الخط أفقي: الماء بيغلي والحرارة ثابتة على ١٠٠ درجة، والطاقة بتروح لتحويل الماء لبخار.",
             "neighbors": ["boiling_point"]},
            {"id": "guide_100", "label_ar": "خط ١٠٠ درجة", "label_en": "100 C guide line",
             "box_2d": box(X0 + 30, b[1] - 20, b[0] - 50, b[1] + 20),
             "description_ar": "خط منقط بيوصل من محور الحرارة لنقطة الغليان، عشان نعرف إنها ١٠٠ درجة.",
             "neighbors": ["y_axis", "boiling_point"]},
            {"id": "x_label", "label_ar": "الزمن بالدقائق", "label_en": "time label",
             "box_2d": box(X1 - 70, Y0 + 70, X1 + 120, Y0 + 125),
             "description_ar": "مكتوب هون: الزمن بالدقايق.", "neighbors": ["x_axis"]},
            {"id": "y_label", "label_ar": "درجة الحرارة بالسيلسيوس", "label_en": "temperature label",
             "box_2d": box(X0 - 90, Y1 - 125, X0 + 50, Y1 - 70),
             "description_ar": "مكتوب هون: درجة الحرارة بالسيلسيوس.", "neighbors": ["y_axis"]},
        ],
    }


if __name__ == "__main__":
    img = draw()
    make_sheet.build(img, "sample_graph")
    with open(sheet_paths("sample_graph")["elements"], "w", encoding="utf-8") as fh:
        json.dump(elements(), fh, ensure_ascii=False, indent=2)
    print("Sample ready -> sheets/sample_graph.sheet.png (print A4 @100%)")
    print("Run: python tracker.py --sheet sample_graph")
