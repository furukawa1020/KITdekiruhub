"""Original two-part reading questions. Each has one directly supporting sentence."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    topic: str
    title: str
    lines: tuple
    prompt: str
    choices: tuple
    answer: str
    citation: int
    feedback: tuple

    def grade(self, choice, line):
        if choice not in ("A", "B", "C") or not 1 <= line <= len(self.lines):
            raise ValueError("答えと、その根拠となる文番号を一つずつ選んでください。")
        return choice == self.answer, line == self.citation


ITEMS = {}


def passage(key, title, lines, questions):
    for i, (prompt, choices, answer, citation, reasons) in enumerate(questions, 1):
        qid = f"{key}-{i}"
        if (qid in ITEMS or len(set(choices)) != 3 or len(reasons) != 3 or
                answer not in ("A", "B", "C") or not 1 <= citation <= len(lines)
                or not all((*lines, *choices, *reasons, prompt))):
            raise ValueError(f"読解教材を確認してください {qid}")
        ITEMS[qid] = Item(key, title, lines, prompt, choices, answer, citation, reasons)


passage("visit", "見学会の案内", (
    'Thank you for signing up for our lab tour.',
    'The tour begins at 10 a.m. in the main hall.',
    'Please collect your badge at the library desk before the tour.',
    'Visitors without a student card can show a passport instead.',
    'After the tour, lunch is available in the garden.',
), (
    ('Where should visitors pick up their badges?',
     ('In the main hall', 'At the library desk', 'In the garden'), 'B', 3,
     (
         'main hall はツアーの集合場所です。受け取る動作を探します。',
         'collect と pick up はどちらも受け取る意味です。',
         'garden は昼食の場所です。before と after に注目しましょう。',
     )),
    ('What may replace a student card?',
     ('A badge', 'A lunch ticket', 'A passport'), 'C', 4,
     (
         '名札は受け取るものです。身分証の代わりに何を示せるかを探します。',
         '昼食への言及はありますが、食券については書かれていません。',
         'instead は学生証の代わりに使えるものを示しています。',
     )),
))
