from unittest import TestCase

from tests.test_taskbank import check_reference


class Reference(TestCase):
    def test_stack1(self):
        check_reference(self, "stack1", """s=[]
for c in input():
    if s and s[-1]==c:
        s.pop()
    else:
        s.append(c)
print(''.join(s) or 'EMPTY')""")

    def test_stack2(self):
        check_reference(self, "stack2", """from collections import deque
d=deque()
for _ in range(int(input())):
    cmd=input().split()
    if cmd[0]=='+':
        d.append(cmd[1])
    else:
        print(d.popleft() if d else 'EMPTY')""")
