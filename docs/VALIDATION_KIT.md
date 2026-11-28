# Validation kit (P3): ready to send / run today

The rubric: *"Lived experience, observations, informal conversations … can support full marks."* What matters is that it's **real** and **honestly reported**.

## 1. Message to a blind/low-vision student or a teacher at a school for the blind (WhatsApp)
> مرحبا، أنا [الاسم] طالب هندسة حاسوب ببيرزيت. إحنا مشاركين اليوم بهاكاثون عن الذكاء الاصطناعي بالتعليم، وعم نبني أداة بتساعد الطلاب المكفوفين يفهموا الرسومات العلمية (دوائر كهربائية، رسوم بيانية، خرائط) بإصبعهم وبصوت عربي. ممكن آخد من وقتك ٥ دقايق بس؟ عندي ٣ أسئلة:
> ١) كيف بتدرس الرسومات والرسوم البيانية هلأ؟
> ٢) شو أصعب إشي فيها، خصوصًا بالامتحانات؟
> ٣) لو في أداة بتحكيلك شو تحت إصبعك على الرسمة وبتوصلك لأي جزء بتسأل عنه، بتفيدك؟
> وممكن آخد جملة منك (بدون اسم، بس "طالب كفيف" مثلًا) نحطها بالعرض؟ شكرًا كتير 🙏

## 2. Message to Birzeit's student disability support office (email or visit)
> **Subject:** Short question for an AI Educathon project: accessible science diagrams
>
> Dear colleagues,
> We are a Computer Engineering team in today's BZU–AUF AI Educathon. We are prototyping "Basira", a tool that helps blind and low-vision students explore printed science diagrams by touch, with Arabic voice guidance.
> Could you help us with two quick answers (by email or in 5 minutes in person)?
> 1. Roughly how many blind or low-vision students do you support, and in which majors?
> 2. How are diagrams, graphs and figures in courses and exams made accessible today?
> If you agree, we would quote your answer anonymously (e.g. "BZU disability support office"). Thank you!

## 3. Four-question Google Form (classmates; even 15 answers count)
1. How often do science or engineering exams you've taken include diagrams or graphs? (never / some / most questions)
2. Without seeing a diagram, could you answer those questions? (yes / partly / no)
3. Do you know a blind or low-vision student? Do they have access to diagrams? (free text)
4. Would a tool that speaks what is under your finger on a diagram help a blind student? (1–5)

Report honestly: "N classmates answered; X% said …".

## 4. Blindfolded peer test (with P1), 5+ people
1. Blindfold the tester. Sit them at `sample_circuit` (then `sample_graph`) with the tracker running.
2. **Task A (explore):** "Find out what is on this page." Stop after 60 s and ask them to name the parts they found.
3. **Task B (guide):** press `2` (or ask by voice "وين القطب الموجب؟"). The time is logged automatically.
4. Ask: "On a scale of 1–5, how easy was it? What would you change?" Write down one sentence.
5. After all testers: `python tools/report.py`, then copy the numbers into `EVIDENCE.md`.

Fill in after testing:
| Tester | Task A: parts named | Task B: time (s) | Ease 1–5 | Comment |
|---|---|---|---|---|
