# Annotation accuracy log (P2)
AI boxes vs. the hand-checked sample circuit. 'found' = IoU >= 0.3 or the AI box contains the part's centre.

## 2026-11-28 11:39 · model `gemini-3.6-flash` · prompt `ecdf1b` · 14.4s
Ground-truth parts found: **6/14 (43%)**, AI returned 4 elements.

| part (ground truth) | AI label (best match) | IoU | found |
|---|---|---|---|
| battery (`battery`) | البطارية (مصدر الجهد) | 0.72 | ✓ |
| positive terminal (`battery_pos`) | البطارية (مصدر الجهد) | 0.09 | ✓ |
| negative terminal (`battery_neg`) | البطارية (مصدر الجهد) | 0.08 | ✓ |
| bulb (`bulb`) | المصباح الكهربائي | 0.90 | ✓ |
| resistor (`resistor`) | المقاومة الكهربائية | 0.83 | ✓ |
| switch (`switch`) | المفتاح الكهربائي | 0.71 | ✓ |
| wire (`wire_top_left`) | البطارية (مصدر الجهد) | 0.00 | ✗ |
| wire (`wire_top_right`) | البطارية (مصدر الجهد) | 0.00 | ✗ |
| wire (`wire_right_top`) | البطارية (مصدر الجهد) | 0.00 | ✗ |
| wire (`wire_right_bottom`) | البطارية (مصدر الجهد) | 0.00 | ✗ |
| wire (`wire_bottom_right`) | البطارية (مصدر الجهد) | 0.00 | ✗ |
| wire (`wire_bottom_left`) | البطارية (مصدر الجهد) | 0.00 | ✗ |
| wire (`wire_left_top`) | البطارية (مصدر الجهد) | 0.01 | ✗ |
| wire (`wire_left_bottom`) | البطارية (مصدر الجهد) | 0.00 | ✗ |

## 2026-11-28 11:43 · model `gemini-3.6-flash` · prompt `c7e000` · 25.7s
Ground-truth parts found: **12/14 (86%)**, AI returned 12 elements.

| part (ground truth) | AI label (best match) | IoU | found |
|---|---|---|---|
| battery (`battery`) | البطارية | 0.79 | ✓ |
| positive terminal (`battery_pos`) | البطارية | 0.08 | ✓ |
| negative terminal (`battery_neg`) | البطارية | 0.09 | ✓ |
| bulb (`bulb`) | المصباح الكهربائي | 0.80 | ✓ |
| resistor (`resistor`) | المقاومة الكهربائية | 0.79 | ✓ |
| switch (`switch`) | المفتاح الكهربائي | 0.71 | ✓ |
| wire (`wire_top_left`) | سلك أفقي علوي أيسر | 0.07 | ✓ |
| wire (`wire_top_right`) | سلك أفقي علوي أيمن | 0.07 | ✓ |
| wire (`wire_right_top`) | سلك عمودي أيمن علوي | 0.05 | ✗ |
| wire (`wire_right_bottom`) | سلك عمودي أيمن سفلي | 0.05 | ✗ |
| wire (`wire_bottom_right`) | سلك أفقي سفلي أيمن | 0.07 | ✓ |
| wire (`wire_bottom_left`) | سلك أفقي سفلي أيسر | 0.07 | ✓ |
| wire (`wire_left_top`) | سلك عمودي أيسر علوي | 0.11 | ✓ |
| wire (`wire_left_bottom`) | سلك عمودي أيسر سفلي | 0.11 | ✓ |
