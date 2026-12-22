from unittest import TestCase

from tests.test_taskbank import check_reference


class Reference(TestCase):
    def test_heap1(self):
        check_reference(self, "heap1", """from heapq import nlargest
k=int(input())
print(sum(nlargest(k,map(int,input().split()))))""")

    def test_heap2(self):
        check_reference(self, "heap2", """import heapq as h
a=list(map(int,input().split()))
h.heapify(a)
ans=0
while len(a)>1:
    x=h.heappop(a)+h.heappop(a)
    ans+=x
    h.heappush(a,x)
print(ans)""")
