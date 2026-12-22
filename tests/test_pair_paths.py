from unittest import TestCase

from tests.test_taskbank import check_reference


class Reference(TestCase):
    def test_paths1(self):
        check_reference(self, "paths1", """n,m=map(int,input().split())
g=[[] for _ in range(n+1)]
for _ in range(m):
    a,b=map(int,input().split())
    g[a].append(b)
    g[b].append(a)
seen=set()
count=0
for u in range(1,n+1):
    if u in seen:
        continue
    count+=1
    stack=[u]
    while stack:
        v=stack.pop()
        if v not in seen:
            seen.add(v)
            stack.extend(g[v])
print(count)""")

    def test_paths2(self):
        check_reference(self, "paths2", """from collections import deque
h,w=map(int,input().split())
a=[input() for _ in range(h)]
d={(0,0):0}
q=deque([(0,0)])
while q:
    r,c=q.popleft()
    for i,j in [(r+1,c),(r-1,c),(r,c+1),(r,c-1)]:
        if 0<=i<h and 0<=j<w and a[i][j]=='.' and (i,j) not in d:
            d[i,j]=d[r,c]+1
            q.append((i,j))
print(d.get((h-1,w-1),-1))""")
