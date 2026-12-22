from unittest import TestCase

from tests.test_taskbank import check_reference


class Reference(TestCase):
    def test_hash1(self):
        check_reference(self, "hash1", """t = int(input())
seen = set()
for x in map(int, input().split()):
    if t-x in seen:
        print('YES')
        break
    seen.add(x)
else:
    print('NO')""")

    def test_hash2(self):
        check_reference(self, "hash2", """from collections import Counter
print(sum(c*(c-1)//2 for c in Counter(input().split()).values()))""")
