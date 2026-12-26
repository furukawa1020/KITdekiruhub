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
