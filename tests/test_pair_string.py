from unittest import TestCase

from tests.test_taskbank import check_reference


class Reference(TestCase):
    def test_string1(self):
        check_reference(self, "string1", """last=None
best=n=0
for ch in input():
    n=n+1 if ch==last else 1
    best=max(best,n)
    last=ch
print(best)""")

    def test_string2(self):
        check_reference(self, "string2", """a=iter(input())
print('YES' if all(c in a for c in input()) else 'NO')""")
