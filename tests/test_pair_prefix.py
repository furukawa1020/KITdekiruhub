from unittest import TestCase

from tests.test_taskbank import check_reference


class Reference(TestCase):
    def test_prefix1(self):
        check_reference(self, "prefix1", """from itertools import accumulate
n,q=map(int,input().split())
p=list(accumulate(map(int,input().split()),initial=0))
for _ in range(q):
    a,b=map(int,input().split())
    print(p[b]-p[a-1])""")

    def test_prefix2(self):
        check_reference(self, "prefix2", """from collections import Counter
k=int(input())
d=Counter({0:1})
s=out=0
for x in map(int,input().split()):
    s+=x
    out+=d[s-k]
    d[s]+=1
print(out)""")
