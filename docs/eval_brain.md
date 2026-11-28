# Voice-question evaluation log (P2)
Spoken questions are synthesised with a different Arabic voice and sent to the real Brain on the sample circuit.

## 2026-11-28 11:19 · model `gemini-flash-latest`
Correct: 0/10 (no successful calls)
Replies using visual words: 0

| question | expected | got | s | ✓ | reply |
|---|---|---|---|---|---|
| وين البطارية؟ | find/battery | ERROR 404 NOT_FOUND. {'error': {'code': 404, 'message': 'models/ge | 1.9 | ✗ |  |
| وديني عالمصباح | find/bulb | ERROR 404 NOT_FOUND. {'error': {'code': 404, 'message': 'models/ge | 0.3 | ✗ |  |
| وين القطب الموجب؟ | find/battery_pos | ERROR 404 NOT_FOUND. {'error': {'code': 404, 'message': 'models/ge | 0.2 | ✗ |  |
| وين المقاومة؟ | find/resistor | ERROR 404 NOT_FOUND. {'error': {'code': 404, 'message': 'models/ge | 0.2 | ✗ |  |
| اشرحلي الرسمة كلها | explain_all/- | ERROR 404 NOT_FOUND. {'error': {'code': 404, 'message': 'models/ge | 0.2 | ✗ |  |
| شو هاي الرسمة؟ | explain_all/- | ERROR 404 NOT_FOUND. {'error': {'code': 404, 'message': 'models/ge | 0.2 | ✗ |  |
| شو بيصير إذا سكّرنا المفتاح؟ | answer/- | ERROR 404 NOT_FOUND. {'error': {'code': 404, 'message': 'models/ge | 0.2 | ✗ |  |
| ليش في مقاومة بالدارة؟ | answer/- | ERROR 404 NOT_FOUND. {'error': {'code': 404, 'message': 'models/ge | 0.2 | ✗ |  |
| خلص، وقّف | stop/- | ERROR 404 NOT_FOUND. {'error': {'code': 404, 'message': 'models/ge | 0.2 | ✗ |  |
| مين اخترع المصباح الكهربائي؟ | answer/- | ERROR 404 NOT_FOUND. {'error': {'code': 404, 'message': 'models/ge | 0.2 | ✗ |  |
