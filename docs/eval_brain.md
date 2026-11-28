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

## 2026-11-28 11:41 · model `gemini-3.6-flash`
Correct intent (+target): **8/10** · median latency **5.0s**
Replies using visual words: 0

| question | expected | got | s | ✓ | reply |
|---|---|---|---|---|---|
| وين البطارية؟ | find/battery | find/battery | 4.7 | ✓ | تمام، رح أساعدك تلاقي البطارية، حرّك إصبعك مع الصوت جهة الشمال بالنص. |
| وديني عالمصباح | find/bulb | find/bulb | 1.9 | ✓ | يلا تمام، رح أساعدك توصل للمصباح! ارفع إصبعك لفوق وفي النص، ورح تلاقيه هناك. |
| وين القطب الموجب؟ | find/battery_pos | find/battery_pos | 2.5 | ✓ | تمام، رح أساعدك تلاقي القطب الموجب. حرّك إصبعك لشمال الصفحة بالنص وبنلاقيه مع بعض. |
| وين المقاومة؟ | find/resistor | find/resistor | 3.7 | ✓ | المقاومة موجودة على جهة اليمين، رح أساعدك توصلها بمكالمة صوتية. |
| اشرحلي الرسمة كلها | explain_all/- | ERROR 400 INVALID_ARGUMENT. {'error': {'code': 400, 'message': 'Re | 6.6 | ✗ |  |
| شو هاي الرسمة؟ | explain_all/- | ERROR 400 INVALID_ARGUMENT. {'error': {'code': 400, 'message': 'Re | 7.7 | ✗ |  |
| شو بيصير إذا سكّرنا المفتاح؟ | answer/- | answer/- | 5.3 | ✓ | لما نسكّر المفتاح، بتصير الدارة مغلقة وبيمشي فيها التيار الكهربائي من البطارية. ساعتها الم |
| ليش في مقاومة بالدارة؟ | answer/- | answer/- | 28.2 | ✓ | المقاومة وجودها مهم كتير عشان تُتحكم بشدة التيار الكهربائي وما تخليه يكون قوي زيادة، فتحمي |
| خلص، وقّف | stop/- | stop/- | 5.2 | ✓ | تمام يا بطل، بنكمل وقت ما بتحب. يعطيك العافيه! |
| مين اخترع المصباح الكهربائي؟ | answer/- | answer/- | 30.6 | ✓ | العالم والمخترع الأمريكي توماس أديسون هو اللي طور واخترع أول مصباح كهربائي عملي. بتحب نتحس |

## 2026-11-28 11:44 · model `gemini-3.6-flash`
Correct intent (+target): **10/10** · median latency **2.9s**
Replies using visual words: 0

| question | expected | got | s | ✓ | reply |
|---|---|---|---|---|---|
| وين البطارية؟ | find/battery | find/battery (gemini-3.6-flash) | 10.3 | ✓ | تمام، رح أساعدك تلاقي البطارية، هي موجودة على الجهة الشمال من الدارة. حرّك إصبعك لشمال الص |
| وديني عالمصباح | find/bulb | find/bulb (gemini-3.6-flash) | 1.5 | ✓ | منعيوني، رح أساعدك توصل للمصباح. ارفع إصبعك لفوق وفي النص بالظبط عشان تلمسه. |
| وين القطب الموجب؟ | find/battery_pos | find/battery_pos (gemini-3.6-flash) | 2.6 | ✓ | تمام، رح أساعدك تلاقي القطب الموجب. حرّك إصبعك معي على الشاشة. |
| وين المقاومة؟ | find/resistor | find/resistor (gemini-3.6-flash) | 6.1 | ✓ | تمام، راح أساعدك توصل للمقاومة. حرّك إصبعك لليمين ولما تقرب بوجّهك أكثر. |
| اشرحلي الرسمة كلها | explain_all/- | explain_all/- (gemini-3.6-flash) | 26.0 | ✓ | أهلاً بك! الرسمة بتعرض دارة كهربائية بسيطة مرتبة على شكل مربع. على الشمال في البطارية اللي |
| شو هاي الرسمة؟ | explain_all/- | explain_all/- (gemini-3.6-flash) | 2.2 | ✓ | هي الرسمة لدارة كهربائية بسيطة شكلها مربع. على جهة الشمال في بطارية، وفوق بالوسط في مصباح، |
| شو بيصير إذا سكّرنا المفتاح؟ | answer/- | answer/- (gemini-3.6-flash) | 2.2 | ✓ | لما نسكّر المفتاح بتصير الدارة مغلقة، فبيمشي التيار الكهربائي من البطارية عبر الأسلاك وبيض |
| ليش في مقاومة بالدارة؟ | answer/- | answer/- (gemini-3.5-flash-lite) | 8.2 | ✓ | المقاومة شكلها خط متعرج على اليمين، وشغلتها تقلل التيار الكهربائي عشان تحترق القطع بالدارة |
| خلص، وقّف | stop/- | stop/- (gemini-3.6-flash) | 2.5 | ✓ | ولا يهمك، وقت ما تحب تكمل أنشطتك أنا جاهزة أساعدك. |
| مين اخترع المصباح الكهربائي؟ | answer/- | answer/- (gemini-3.6-flash) | 3.2 | ✓ | العالم توماس إديسون هو اللي اخترع المصباح الكهربائي العملي. وفي رسمتنا، المصباح موجود فوق  |

## 2026-11-28 11:46 · model `gemini-3.5-flash-lite`
Correct intent (+target): **7/10** · median latency **2.6s**
Replies using visual words: 0

| question | expected | got | s | ✓ | reply |
|---|---|---|---|---|---|
| وين البطارية؟ | find/battery | ERROR 'list' object has no attribute 'get' | 3.7 | ✗ |  |
| وديني عالمصباح | find/bulb | find/bulb (gemini-3.5-flash-lite) | 2.6 | ✓ | إصبعك بعيد شوي، المصباح فوق بالنص. حرّك إصبعك لفوق وخلّيك معي لنصله. |
| وين القطب الموجب؟ | find/battery_pos | find/battery_pos (gemini-3.5-flash-lite) | 2.0 | ✓ | تمام، رح أوصلك للقطب الموجب، حرّك إصبعك لفوق جهة البطارية. |
| وين المقاومة؟ | find/resistor | find/resistor (gemini-3.5-flash-lite) | 2.7 | ✓ | تمام، رح أوصلك للمقاومة، حرّك إصبعك يمين الدارة. |
| اشرحلي الرسمة كلها | explain_all/- | explain_all/- (gemini-3.5-flash-lite) | 4.4 | ✓ | يا هلا بيك يا بطران. هاي دارة كهربائية شكلها مربع، وعلى جهة الشمال في عنا البطارية. وفوق ب |
| شو هاي الرسمة؟ | explain_all/- | explain_all/- (gemini-3.5-flash-lite) | 1.7 | ✓ | هاي دارة كهربائية بسيطة شكلها مربع. على الشمال في بطارية، وفوق في مصباح، وعلى اليمين مقاوم |
| شو بيصير إذا سكّرنا المفتاح؟ | answer/- | ERROR 'list' object has no attribute 'get' | 2.5 | ✗ |  |
| ليش في مقاومة بالدارة؟ | answer/- | answer/resistor (gemini-3.5-flash-lite) | 7.4 | ✓ | المقاومة بتقلل التيار الكهربائي بالدارة عشان تحمي القطع زي المصباح من إنها تحترق. |
| خلص، وقّف | stop/- | ERROR 'list' object has no attribute 'get' | 2.1 | ✗ |  |
| مين اخترع المصباح الكهربائي؟ | answer/- | answer/- (gemini-3.5-flash-lite) | 1.7 | ✓ | اللي اخترع المصباح الكهربائي هو العالم توماس إديسون. إذا بدك نحكي عن الدارة الكهربائية أو  |
