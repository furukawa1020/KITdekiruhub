"""Small, deterministic cross-checks. Prefer exhaustive answers to a second fast solution."""
from functools import lru_cache
from itertools import combinations, permutations
from random import Random


def line(a):
    return " ".join(map(str, a))


def subsets(a):
    return (c for n in range(len(a)+1) for c in combinations(a, n))


@lru_cache(maxsize=256)
def merge_cost(values):
    if len(values) == 1:
        return 0
    return min(a+b+merge_cost(tuple(sorted([a+b]+[x for k, x in enumerate(values)
                                               if k not in {i, j}])))
               for (i, a), (j, b) in combinations(enumerate(values), 2))


def sample(key, r):
    n = r.randint(2, 6)
    a = [r.randint(-3, 5) for _ in range(n)]
    b = [abs(x)+1 for x in a]
    t = r.randint(-3, 7)
    k = r.randint(1, n)
    text = "".join(r.choices("abcde", k=n))
    segments = [a[i:j] for i in range(n) for j in range(i+1, n+1)]
    if key == "code1":
        return line(a), sum(x for x in a if not x % 2)
    if key == "code2":
        return text, next((x for x in text if text.count(x) == 1), "-1")
    if key == "code3":
        return f"{k}\n{line(a)}", max(sum(x) for x in segments if len(x) == k)
    if key == "code4":
        source = rest = "".join(r.choices("()[]", k=n*2))
        while "()" in rest or "[]" in rest:
            rest = rest.replace("()", "").replace("[]", "")
        return source, "NO" if rest else "YES"
    if key == "code5":
        value = r.randint(1, 60)
        best = min(i+j+value-6*i-4*j for i in range(value//6+1)
                   for j in range(value//4+1) if 6*i+4*j <= value)
        return str(value), best
    if key in {"code6", "paths1"}:
        edges = [pair for pair in combinations(range(n), 2) if r.random() < .38]
        data = "\n".join([f"{n} {len(edges)}"] + [f"{u+1} {v+1}" for u, v in edges])
        d = [[0 if u == v else n for u in range(n)] for v in range(n)]
        for u, v in edges:
            d[u][v] = d[v][u] = 1
        for mid in range(n):
            for i in range(n):
                for j in range(n):
                    d[i][j] = min(d[i][j], d[i][mid]+d[mid][j])
        if key == "code6":
            return data, d[0][-1] if d[0][-1] < n else -1
        return data, len({tuple(x < n for x in row) for row in d})
    if key == "paths2":
        grid = ["".join(r.choices("..#", k=n)) for _ in range(n)]
        grid[0], grid[-1] = "."+grid[0][1:], grid[-1][:-1]+"."
        d = {(0, 0): 0}
        for _ in range(n*n):
            for (i, j), dist in list(d.items()):
                for y, x in ((i+1,j), (i-1,j), (i,j+1), (i,j-1)):
                    if 0 <= y < n and 0 <= x < n and grid[y][x] == ".":
                        d[y, x] = min(d.get((y, x), n*n), dist+1)
        return "\n".join([f"{n} {n}", *grid]), d.get((n-1, n-1), -1)
    if key == "hash1":
        return f"{t}\n{line(a)}", "YES" if any(sum(p) == t for p in combinations(a, 2)) else "NO"
    if key == "hash2":
        return line(a), sum(x == y for x, y in combinations(a, 2))
    if key == "prefix1":
        return f"{n} 2\n{line(a)}\n1 {k}\n{k} {n}", f"{sum(a[:k])}\n{sum(a[k-1:])}"
    if key == "prefix2":
        return f"{t}\n{line(a)}", sum(sum(x) == t for x in segments)
    if key == "pointer1":
        return f"{k}\n{line(sorted(a))}", sum(abs(x-y) <= k for x, y in combinations(a, 2))
    if key == "pointer2":
        return f"{3*k}\n{line(b)}", min((j-i for i, j in combinations(range(n+1), 2)
                                          if sum(b[i:j]) >= 3*k), default=0)
    if key == "binary1":
        return f"{t}\n{line(sorted(a))}", sum(x < t for x in a)
    if key == "binary2":
        cuts = combinations(range(1, n), k-1)
        return f"{k}\n{line(b)}", min(max(sum(b[i:j]) for i, j in zip((0, *c), (*c, n))) for c in cuts)
    if key == "stack1":
        rest = text
        while True:
            i = next((i for i in range(len(rest)-1) if rest[i] == rest[i+1]), None)
            if i is None:
                return text, rest or "EMPTY"
            rest = rest[:i]+rest[i+2:]
    if key == "stack2":
        return "\n".join([str(2*n+1)]+[f"+ {x}" for x in b]+["-"]*(n+1)), "\n".join(map(str, b))+"\nEMPTY"
    if key == "greedy1":
        intervals = sorted((x, x+r.randint(1, 5)) for x in a)
        data = "\n".join([str(n)] + [line(p) for p in intervals])
        return data, max(len(s) for s in subsets(intervals) if all(x[1] <= y[0] for x, y in zip(s, s[1:])))
    if key == "greedy2":
        return line(b), min(sum(sum(p[:i]) for i in range(n)) for p in permutations(b))
    if key == "dp1":
        return line(a), max(sum(a[i] for i in s) for s in subsets(range(n))
                            if all(j-i > 1 for i, j in zip(s, s[1:])))
    if key == "dp2":
        routes = [(0, *s, n-1) for s in subsets(range(1, n-1))]
        return line(b), min(sum(abs(b[i]-b[j]) for i, j in zip(s, s[1:]))
                            for s in routes if all(j-i <= 2 for i, j in zip(s, s[1:])))
    if key == "heap1":
        return f"{k}\n{line(a)}", max(map(sum, combinations(a, k)))
    if key == "heap2":
        return line(b), merge_cost(tuple(b))
    if key == "string1":
        return text, max(j-i for i, j in combinations(range(n+1), 2) if len(set(text[i:j])) == 1)
    if key == "string2":
        target = "".join(r.choices(text, k=k))
        return f"{text}\n{target}", "YES" if tuple(target) in subsets(text) else "NO"
    if key == "hash3":
        return line(a), min(a, key=lambda x: (-a.count(x), x))
    if key == "prefix3":
        ops = [(1, k, t), (k, n, a[0]), (n, n, a[-1])]
        data = "\n".join([f"{n} 3"]+[line(op) for op in ops])
        return data, line(sum(x for l, h, x in ops if l <= i <= h) for i in range(1, n+1))
    if key == "binary3":
        goal = n+k
        answer = next(x for x in range(1, goal*min(b)+1) if sum(x//d for d in b) >= goal)
        return f"{goal}\n{line(b)}", answer
    if key == "stack3":
        return line(a), line(next((j-i for j in range(i+1, n) if a[j] > x), 0)
                             for i, x in enumerate(a))
    if key == "paths3":
        edges = [(x, y) for x, y in combinations(range(n), 2) if r.random() < .56]
        data = "\n".join([f"{n} {len(edges)}"]+[f"{x+1} {y+1}" for x, y in edges])
        possible = any(all((x in s) != (y in s) for x, y in edges) for s in subsets(range(n)))
        return data, "YES" if possible else "NO"
    if key == "dp3":
        goods = list(zip(b, reversed(b)))
        data = "\n".join([f"{n} {2*k}"]+[line(g) for g in goods])
        return data, max(sum(v for _, v in s) for s in subsets(goods) if sum(w for w, _ in s) <= 2*k)
    if key == "heap3":
        slots = [(x, x+r.randint(1, 5)) for x in a]
        return "\n".join([str(n)]+[line(p) for p in slots]), max(
            sum(u <= x < v for u, v in slots) for x in a)
    if key == "greedy3":
        slots = [(x, x+r.randint(1, 5)) for x in a]
        data = "\n".join([str(n)]+[line(p) for p in slots])
        return data, len({y for x, end in slots for y in range(x, end)})
    if key == "pointer3":
        return text, max(j-i for i, j in combinations(range(n+1), 2)
                         if len(set(text[i:j])) == j-i)
    if key == "string3":
        from itertools import groupby
        return text, "".join(c+str(len(list(run))) for c, run in groupby(text))
    if key == "hash4":
        return line(a), min((j-i for i, j in combinations(range(n), 2) if a[i] == a[j]), default=-1)
    if key == "prefix4":
        return line(a), min(range(1, n), key=lambda i: abs(sum(a[:i])-sum(a[i:])))
    if key == "pointer4":
        values = [abs(x) for x in a]
        limit = abs(t)
        return f"{limit}\n{line(values)}", sum(sum(values[i:j]) <= limit
                for i, j in combinations(range(n+1), 2))
    if key == "binary4":
        points = r.sample(range(-15, 16), n)
        count = r.randint(2, n)
        best = max(min(abs(x-y) for x, y in combinations(chosen, 2))
                   for chosen in combinations(points, count))
        return f"{count}\n{line(points)}", best
    if key == "stack4":
        heights = [abs(x) for x in a]
        return line(heights), max(min(heights[i:j])*(j-i) for i, j in combinations(range(n+1), 2))
    if key == "paths4":
        edges = [e for e in combinations(range(n), 2) if r.random() < .4]
        sources = sorted(r.sample(range(n), k))
        dist = [0 if i in sources else n for i in range(n)]
        for _ in range(n-1):
            for u, v in edges:
                dist[u], dist[v] = min(dist[u], dist[v]+1), min(dist[v], dist[u]+1)
        data = [f"{n} {len(edges)}", line(i+1 for i in sources)]
        return "\n".join(data+[f"{u+1} {v+1}" for u, v in edges]), line(-1 if d == n else d for d in dist)
    if key == "dp4":
        other = "".join(r.choices("abcde", k=k))
        @lru_cache(None)
        def cost(i, j):
            if not i or not j:
                return i+j
            return min(cost(i-1, j)+1, cost(i, j-1)+1,
                       cost(i-1, j-1)+(text[i-1] != other[j-1]))
        return text+"\n"+other, cost(len(text), len(other))
    if key == "heap4":
        return f"{k}\n{line(a)}", line(sum(sorted(a[:i], reverse=True)[:k]) for i in range(1,n+1))
    if key == "greedy4":
        ranges = [(x, x+r.randrange(5)) for x in a]
        points = sorted({hi for _, hi in ranges})
        best = next(len(s) for s in subsets(points)
                    if all(any(lo <= p <= hi for p in s) for lo, hi in ranges))
        return "\n".join([str(n)]+[line(pair) for pair in ranges]), best
    if key == "string4":
        needle = text[:k] if r.random() < .6 else "".join(r.choices("abcde", k=k))
        return text+"\n"+needle, sum(text[i:i+k] == needle for i in range(n-k+1))
    if key == "hash5":
        return f"{t}\n{line(a)}", sum(x+y==t for x,y in combinations(a,2))
    if key == "prefix5":
        return f"{k}\n{line(a)}", sum(sum(part)%k==0 for part in segments)
    if key == "pointer5":
        limit = r.randint(0,n)
        return f"{limit}\n{line(a)}", max((len(p) for p in segments if len(set(p))<=limit), default=0)
    if key == "binary5":
        h = r.randint(n,n*3)
        v = next(v for v in range(1,max(b)+1) if sum(1+(x-1)//v for x in b)<=h)
        return f"{h}\n{line(b)}", v
    if key == "stack5":
        return line(a), line(max((j+1 for j in range(i) if a[j]<x),default=0) for i,x in enumerate(a))
    if key == "paths5":
        edges = [e for e in combinations(range(n),2) if r.random()<.5]
        labels = list(range(n))
        for u,v in edges:
            labels = [labels[u] if x==labels[v] else x for x in labels]
        data = [f"{n} {len(edges)}"]+[f"{u+1} {v+1}" for u,v in edges]
        return "\n".join(data), len(set(labels))
    if key == "dp5":
        grid = ["".join(r.choices("...#",k=k)) for _ in range(n)]
        ways = 0
        for down in combinations(range(n+k-2),n-1):
            y = x = 0
            clear = grid[0][0]=="."
            for i in range(n+k-2):
                if i in down:
                    y += 1
                else:
                    x += 1
                clear &= grid[y][x]=="."
            ways += clear
        return "\n".join([f"{n} {k}",*grid]),ways
    if key == "heap5":
        servers = r.randint(1,n+1)
        ready = [0]*servers
        for x in b:
            ready[ready.index(min(ready))] += x
        return f"{servers}\n{line(b)}", max(ready)
    if key == "greedy5":
        jobs = [(x,r.randint(1,14)) for x in b]
        def delay(order):
            elapsed = worst = 0
            for work,limit in order:
                elapsed += work
                worst = max(worst,elapsed-limit)
            return worst
        return "\n".join([str(n)]+[line(job) for job in jobs]), min(map(delay,permutations(jobs)))
    if key == "string5":
        choices = [text]+[text[:i]+text[i+1:] for i in range(n)]
        return text, "YES" if any(v==v[::-1] for v in choices) else "NO"
    if key == "hash6":
        other = [r.randint(-3,5) for _ in range(k)]
        left = list(a)
        for x in other:
            if x in left:
                left.remove(x)
        return line(a)+"\n"+line(other), n-len(left)
    if key == "dp6":
        def legal(indices):
            return all(j-i not in (1,n-1) for i,j in combinations(indices,2))
        return line(a), max(sum(a[i] for i in group) for group in subsets(range(n)) if legal(group))
    raise KeyError(key)


def expand(cases, seed=724, count=4):
    expanded = {}
    for key, original in cases.items():
        r = Random(f"{seed}/{key}")
        pool = dict(original)
        for _ in range(count*20):
            data, answer = sample(key, r)
            if data in pool and str(answer) != pool[data]:
                raise ValueError("期待値の矛盾 " + key)
            pool[data] = str(answer)
            if len(pool) >= len(original)+count:
                break
        expanded[key] = list(pool.items())
    return expanded
