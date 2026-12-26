from unittest import TestCase

from tests.test_taskbank import check_reference


class Applied(TestCase):

    def test_hash3(self):
        check_reference(self, "hash3", """from collections import Counter
c = Counter(map(int, input().split()))
best = max(c.values())
print(min(x for x in c if c[x] == best))""")

    def test_prefix3(self):
        check_reference(self, "prefix3", """from itertools import accumulate
n,m = map(int,input().split())
d = [0]*(n+1)
for _ in range(m):
    l,r,v = map(int,input().split())
    d[l-1] += v
    d[r] -= v
print(*accumulate(d[:-1]))""")

    def test_binary3(self):
        check_reference(self, "binary3", """k=int(input())
a=list(map(int,input().split()))
lo,hi=0,min(a)*k
while hi-lo>1:
    mid=(lo+hi)//2
    if sum(mid//x for x in a)>=k:
        hi=mid
    else:
        lo=mid
print(hi)""")

    def test_stack3(self):
        check_reference(self, "stack3", """a=list(map(int,input().split()))
s=[]
ans=[0]*len(a)
for i,x in enumerate(a):
    while s and a[s[-1]]<x:
        j=s.pop()
        ans[j]=i-j
    s.append(i)
print(*ans)""")

    def test_paths3(self):
        check_reference(self, "paths3", """n,m=map(int,input().split())
g=[[] for _ in range(n+1)]
for _ in range(m):
    u,v=map(int,input().split())
    g[u].append(v)
    g[v].append(u)
color={}
for u in range(1,n+1):
    if u in color:
        continue
    color[u]=0
    todo=[u]
    while todo:
        x=todo.pop()
        for y in g[x]:
            if y not in color:
                color[y]=1-color[x]
                todo.append(y)
            elif color[y]==color[x]:
                print("NO")
                quit()
print("YES")""")

    def test_dp3(self):
        check_reference(self, "dp3", """n,w=map(int,input().split())
d=[0]*(w+1)
for _ in range(n):
    a,b=map(int,input().split())
    for j in range(w,a-1,-1):
        d[j]=max(d[j],d[j-a]+b)
print(d[w])""")

    def test_heap3(self):
        check_reference(self, "heap3", """from heapq import heappush,heappop
end=[]
best=0
slots=[tuple(map(int,input().split())) for _ in range(int(input()))]
for s,e in sorted(slots):
    while end and end[0]<=s:
        heappop(end)
    heappush(end,e)
    best=max(best,len(end))
print(best)""")

    def test_greedy3(self):
        check_reference(self, "greedy3", """slots=sorted(tuple(map(int,input().split())) for _ in range(int(input())))
ans=0
last=slots[0][0]
for x,y in slots:
    ans+=max(0,y-max(x,last))
    last=max(last,y)
print(ans)""")

    def test_pointer3(self):
        check_reference(self, "pointer3", """last={}
left=best=0
for i,c in enumerate(input()):
    left=max(left,last.get(c,-1)+1)
    last[c]=i
    best=max(best,i-left+1)
print(best)""")

    def test_string3(self):
        check_reference(self, "string3", """s=input()
i=0
ans=[]
while i<len(s):
    j=i+1
    while j<len(s) and s[j]==s[i]:
        j+=1
    ans.append(s[i]+str(j-i))
    i=j
print("".join(ans))""")
