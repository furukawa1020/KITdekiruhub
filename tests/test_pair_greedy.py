from unittest import TestCase

from tests.test_taskbank import check_reference


class Reference(TestCase):
    def test_greedy1(self):
        check_reference(self, "greedy1", """a=[tuple(map(int,input().split())) for _ in range(int(input()))]
last=None
ans=0
for s,e in sorted(a,key=lambda x:x[1]):
    if last is None or last<=s:
        ans+=1
        last=e
print(ans)""")

    def test_greedy2(self):
        check_reference(self, "greedy2", """s=out=0
for x in sorted(map(int,input().split())):
    out+=s
    s+=x
print(out)""")
