from unittest import TestCase

from tests.test_taskbank import check_reference


class Reference(TestCase):
    def test_pointer1(self):
        check_reference(self, "pointer1", """d=int(input())
a=list(map(int,input().split()))
l=z=0
for r,x in enumerate(a):
    while x-a[l]>d:
        l+=1
    z+=r-l
print(z)""")

    def test_pointer2(self):
        check_reference(self, "pointer2", """s=int(input())
a=list(map(int,input().split()))
best=len(a)+1
l=t=0
for r,x in enumerate(a):
    t+=x
    while t>=s:
        best=min(best,r-l+1)
        t-=a[l]
        l+=1
print(best if best<=len(a) else 0)""")
