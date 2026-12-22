from kit.db import home
from tests.base import Case


SOLUTIONS = {
    "code1": "print(sum(x for x in map(int, input().split()) if x%2 == 0))",
    "code2": """from collections import Counter
s = input()
count = Counter(s)
print(next((x for x in s if count[x] == 1), -1))""",
    "code3": """k = int(input())
a = list(map(int, input().split()))
best = current = sum(a[:k])
for i in range(k, len(a)):
    current += a[i] - a[i-k]
    best = max(current, best)
print(best)""",
    "code4": """s = []
for c in input():
    if c in '([':
        s.append(c)
    elif not s or s.pop()+c not in ('()', '[]'):
        print('NO')
        break
else:
    print('NO' if s else 'YES')""",
    "code5": """n = int(input())
d = [0]
for i in range(1, n+1):
    d.append(1+min(d[i-x] for x in (1,4,6) if x<=i))
print(d[n])""",
    "code6": """from collections import deque
n,m = map(int, input().split())
g = [[] for _ in range(n+1)]
for _ in range(m):
    a,b = map(int, input().split())
    g[a].append(b)
    g[b].append(a)
d = [-1]*(n+1)
d[1] = 0
q = deque([1])
while q:
    x = q.popleft()
    for y in g[x]:
        if d[y] == -1:
            d[y] = d[x]+1
            q.append(y)
print(d[n])""",
}


class Solutions(Case):
    def test_all_submissions(self):
        program = home() / "trusted.py"
        for key, source in SOLUTIONS.items():
            with self.subTest(key=key):
                program.write_text(source, encoding="utf-8")
                self.assertIn("通過", self.cli("judge", key, str(program)))
