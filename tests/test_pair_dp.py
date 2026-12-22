from unittest import TestCase

from tests.test_taskbank import check_reference


class Reference(TestCase):
    def test_dp1(self):
        check_reference(self, "dp1", """a=b=0
for x in map(int,input().split()):
    a,b=b,max(b,a+x)
print(b)""")

    def test_dp2(self):
        check_reference(self, "dp2", """a=list(map(int,input().split()))
d=[0]
for i in range(1,len(a)):
    d.append(min(d[j]+abs(a[i]-a[j]) for j in range(max(0,i-2),i)))
print(d[-1])""")
