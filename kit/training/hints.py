def ladder(q):
    if q.id.startswith("v-x-"):
        from kit.exam import worked
        return (("方針", q.hint), ("立式", worked(q.id).equation))
    if q.subject == "code" and q.answers[0] == "@self":
        return (("着眼点", q.hint), ("方針", q.answers[1]), ("境界・計算量", q.why))
    return (("ヒント", q.hint),)
