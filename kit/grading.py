import re
import unicodedata
from fractions import Fraction


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split()).replace("−", "-")


def number(text):
    if re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+|\d+/\d+)", text) and len(text) <= 80:
        try:
            return Fraction(text)
        except (ValueError, ZeroDivisionError):
            pass
    return None


def correct(raw, answers):
    value = normalize(raw)
    if not value:
        return False
    numeric = number(value)
    return any(value == normalize(a) or numeric is not None and numeric == number(normalize(a))
               for a in answers)


def grade(q, answer):
    from kit.training.skills import skill
    if skill(q.id, q.subject) == "dict":
        from kit.training.listening import words
        return words(answer) == words(q.answers[0])
    return correct(answer, q.answers)
