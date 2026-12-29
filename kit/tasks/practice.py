"""Five examples per task, including edge cases and ties."""
CASES = {}

CASES["hash5"] = [
    ('4\n2 1 3 2', '2'),
    ('6\n3', '0'),
    ('0\n-1 1 0 0 1', '3'),
    ('4\n2 2 2 2', '6'),
    ('8\n1 2 4', '0'),
]

CASES["prefix5"] = [
    ('3\n1 2 3', '3'),
    ('4\n0 0', '3'),
    ('1\n-1 5 4', '6'),
    ('2\n-3 -1', '1'),
    ('5\n4', '0'),
]
