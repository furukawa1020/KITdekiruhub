from unittest import TestCase

from tests.test_taskbank import check_reference


class Applied(TestCase):

    def test_hash3(self):
        check_reference(self, "hash3", """from collections import Counter
c = Counter(map(int, input().split()))
best = max(c.values())
print(min(x for x in c if c[x] == best))""")
