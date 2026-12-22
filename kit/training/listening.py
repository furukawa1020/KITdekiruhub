from .skills import skill


def transcript(q):
    group = skill(q.id, q.subject)
    if group == "listen":
        return q.hint
    return None
