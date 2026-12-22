from unittest import TestCase

from tests.test_taskbank import check_reference


class Reference(TestCase):
    def test_binary1(self):
        check_reference(self, "binary1", """from bisect import bisect_left
x=int(input())
print(bisect_left(list(map(int,input().split())),x))""")

    def test_binary2(self):
        check_reference(self, "binary2", """days=int(input())
a=list(map(int,input().split()))
l,r=max(a),sum(a)
while l<r:
    m=(l+r)//2
    used=1
    w=0
    for x in a:
        if w+x>m:
            w=0
            used+=1
        w+=x
    if used<=days:
        r=m
    else:
        l=m+1
print(l)""")
