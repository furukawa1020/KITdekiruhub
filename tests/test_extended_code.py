from unittest import TestCase

from kit.commands.codebook import CASES
from kit.training.stress import extra
from tests.test_taskbank import check_reference


class Extended(TestCase):
    def verify(self, key, source):
        check_reference(self, key, source)
        # Check more examples against the reference solution without altering the bank.
        from kit.commands.judge import check
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"reference.py"
            path.write_text(source, encoding="utf-8")
            _, batch = extra(key, seed=981, count=6)
            self.assertFalse(set(dict(batch)) & set(dict(CASES[key])))
            for data, expected in batch:
                self.assertIsNone(check(path, data, expected), (key, data))

    def test_hash4(self):
        self.verify("hash4", """last = {}
best = None
for i, x in enumerate(map(int, input().split())):
    if x in last:
        gap = i-last[x]
        best = gap if best is None else min(gap, best)
    last[x] = i
print(-1 if best is None else best)""")

    def test_prefix4(self):
        self.verify("prefix4", """a = list(map(int, input().split()))
total = sum(a)
left = 0
best = None
for i, x in enumerate(a[:-1], 1):
    left += x
    candidate = (abs(total-2*left), i)
    if best is None or candidate < best:
        best = candidate
print(best[1])""")

    def test_pointer4(self):
        self.verify("pointer4", """k = int(input())
a = list(map(int,input().split()))
left = total = result = 0
for i, x in enumerate(a):
    total += x
    while total > k:
        total -= a[left]
        left += 1
    result += i-left+1
print(result)""")

    def test_binary4(self):
        self.verify("binary4", """k = int(input())
a = sorted(map(int, input().split()))
lo, hi = 0, a[-1]-a[0]+1
while hi-lo > 1:
    d = (lo+hi)//2
    last = a[0]
    count = 1
    for x in a[1:]:
        if x-last >= d:
            last = x
            count += 1
    if count >= k:
        lo = d
    else:
        hi = d
print(lo)""")

    def test_stack4(self):
        self.verify("stack4", """a = list(map(int, input().split()))
stack = []
best = 0
for i, height in enumerate(a+[0]):
    start = i
    while stack and stack[-1][1] >= height:
        start, old = stack.pop()
        best = max(best, old*(i-start))
    stack.append((start, height))
print(best)""")

    def test_paths4(self):
        self.verify("paths4", """from collections import deque
n,m = map(int,input().split())
queue = deque(map(int,input().split()))
edges = [[] for _ in range(n+1)]
d = [-1]*(n+1)
for v in queue:
    d[v] = 0
for _ in range(m):
    a,b = map(int,input().split())
    edges[a].append(b)
    edges[b].append(a)
while queue:
    v = queue.popleft()
    for u in edges[v]:
        if d[u] == -1:
            d[u] = d[v]+1
            queue.append(u)
print(*d[1:])""")

    def test_dp4(self):
        self.verify("dp4", """a,b = input(),input()
old = list(range(len(b)+1))
for i,x in enumerate(a,1):
    row = [i]
    for j,y in enumerate(b,1):
        row.append(min(old[j]+1,row[-1]+1,old[j-1]+(x!=y)))
    old = row
print(old[-1])""")

    def test_heap4(self):
        self.verify("heap4", """from heapq import heappush, heappop
k = int(input())
heap, ans = [], []
total = 0
for x in map(int,input().split()):
    heappush(heap,x)
    total += x
    if len(heap)>k:
        total -= heappop(heap)
    ans.append(total)
print(*ans)""")

    def test_greedy4(self):
        self.verify("greedy4", """ranges = [tuple(map(int,input().split())) for _ in range(int(input()))]
last = None
count = 0
for a,b in sorted(ranges,key=lambda pair:pair[1]):
    if last is None or last<a:
        count += 1
        last = b
print(count)""")

    def test_string4(self):
        self.verify("string4", """s,t = input(),input()
print(sum(s.startswith(t,i) for i in range(len(s))))""")

    def test_hash5(self):
        self.verify("hash5", """t = int(input())
count = {}
ans = 0
for x in map(int,input().split()):
    ans += count.get(t-x,0)
    count[x] = count.get(x,0)+1
print(ans)""")

    def test_prefix5(self):
        self.verify("prefix5", """k = int(input())
count = {0:1}
s = ans = 0
for x in map(int,input().split()):
    s = (s+x)%k
    ans += count.get(s,0)
    count[s] = count.get(s,0)+1
print(ans)""")

    def test_pointer5(self):
        self.verify("pointer5", """k = int(input())
a = list(map(int,input().split()))
counts = {}
left = best = 0
for i,x in enumerate(a):
    counts[x] = counts.get(x,0)+1
    while len(counts)>k:
        y = a[left]
        counts[y] -= 1
        if not counts[y]:
            del counts[y]
        left += 1
    best = max(best,i-left+1)
print(best)""")

    def test_binary5(self):
        self.verify("binary5", """h = int(input())
a = list(map(int,input().split()))
lo,hi = 0,max(a)
while hi-lo>1:
    mid = (hi+lo)//2
    if sum((x+mid-1)//mid for x in a)<=h:
        hi = mid
    else:
        lo = mid
print(hi)""")

    def test_stack5(self):
        self.verify("stack5", """a = list(map(int,input().split()))
s,ans = [],[]
for i,x in enumerate(a):
    while s and a[s[-1]]>=x:
        s.pop()
    ans.append(s[-1]+1 if s else 0)
    s.append(i)
print(*ans)""")

    def test_paths5(self):
        self.verify("paths5", """n,m = map(int,input().split())
g = [[] for _ in range(n)]
for _ in range(m):
    u,v = map(int,input().split())
    g[u-1].append(v-1)
    g[v-1].append(u-1)
seen = set()
count = 0
for i in range(n):
    if i in seen:
        continue
    count += 1
    stack = [i]
    seen.add(i)
    while stack:
        for j in g[stack.pop()]:
            if j not in seen:
                seen.add(j)
                stack.append(j)
print(count)""")

    def test_dp5(self):
        self.verify("dp5", """h,w = map(int,input().split())
dp = [0]*w
dp[0] = 1
for _ in range(h):
    for j,c in enumerate(input()):
        if c=="#":
            dp[j] = 0
        elif j:
            dp[j] += dp[j-1]
print(dp[-1])""")

    def test_heap5(self):
        self.verify("heap5", """from heapq import heapreplace
q = [0]*int(input())
for x in map(int,input().split()):
    heapreplace(q,q[0]+x)
print(max(q))""")

    def test_greedy5(self):
        self.verify("greedy5", """jobs = [tuple(map(int,input().split())) for _ in range(int(input()))]
elapsed = worst = 0
for x,d in sorted(jobs,key=lambda p:p[1]):
    elapsed += x
    worst = max(worst,elapsed-d)
print(worst)""")

    def test_string5(self):
        self.verify("string5", """s = input()
l,r = 0,len(s)-1
while l<r and s[l]==s[r]:
    l += 1
    r -= 1
a,b = s[l+1:r+1],s[l:r]
print("YES" if l>=r or a==a[::-1] or b==b[::-1] else "NO")""")

    def test_hash6(self):
        self.verify("hash6", """from collections import Counter
a = Counter(map(int,input().split()))
b = Counter(map(int,input().split()))
print(sum((a & b).values()))""")

    def test_dp6(self):
        self.verify("dp6", """def chain(a):
    prev = best = 0
    for x in a:
        prev,best = best,max(best,prev+x)
    return best
a = list(map(int,input().split()))
print(max(0,a[0]) if len(a)==1 else max(chain(a[1:]),chain(a[:-1])))""")
