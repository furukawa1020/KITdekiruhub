from .skills import skill


def transcript(q):
    group = skill(q.id, q.subject)
    if group in ("listen", "dict"):
        return q.hint
    return None


def words(raw):
    from kit.grading import normalize
    return normalize(raw).replace("’", "'").replace("‘", "'").rstrip(".!?。！？").split()


def differences(answer, solution):
    from difflib import SequenceMatcher
    actual, wanted = words(answer), words(solution)
    notes = []
    for action, i, j, k, l in SequenceMatcher(None, actual, wanted, autojunk=False).get_opcodes():
        before, after = " ".join(actual[i:j]), " ".join(wanted[k:l])
        if action == "insert":
            notes.append(f"抜けた語　{after}")
        elif action == "delete":
            notes.append(f"余分な語　{before}")
        elif action == "replace":
            notes.append(f"聞き違い　{before} → {after}")
    return notes
