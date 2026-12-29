"""Check generated answers against independent calculations on the displayed data."""
from fractions import Fraction as F
from itertools import combinations, product
from math import comb
from random import Random
from unittest import TestCase
import re

from kit.bank import lookup
from kit.exam import TOPICS, parse, question, worked
from kit.exam.plan import fresh
from kit.grading import grade
from kit.training.hints import ladder


def reference(key, prompt):
    nums = list(map(int, re.findall(r"[0-9]+", prompt)))
    if key == "project":
        x, y, a, b = nums
        return F((a*y-b*x)**2, a*a+b*b)
    if key == "solve":
        a, b, u, c, d, v = nums
        return (F(u,b)-F(v,d))/(F(a,b)-F(c,d))
    if key == "power":
        a, b, c, d, n = nums[:5]
        x, y = 0, 1
        for _ in range(n):
            x, y = a*x+b*y, c*x+d*y
        return x
    if key == "integral":
        a, n, _, b = nums
        return sum(F(comb(n,k)*a**(n-k)*b**(2*k+2), 2*k+2) for k in range(n+1))
    if key == "minimum":
        a, _, b, c, d = nums
        # Substitute y minimizing the function for fixed x, then minimize in x.
        return (F(c,2)-F(d,2*b))/(a-F(1,b))
    if key == "series":
        x = F(*nums[1:])
        # Shift the series once. S - xS is the geometric tail x + x² + ...
        tail = x/(1-x)
        return tail/(1-x)
    if key == "bayes":
        p, t, f = nums[:3]
        return 1/(1+F((100-p)*f,p*t))
    if key == "sampling":
        red, white, size, k = nums
        samples = list(combinations(range(red+white), size))
        return F(sum(sum(i < red for i in sample) == k for sample in samples), len(samples))
    if key == "variance":
        a, b, cov, c = map(int, re.findall(r"=?(-?[0-9]+)", prompt))
        return a+c*c*b-2*c*cov
    if key == "multiples":
        _, n, a, b = nums
        return sum((i%a == 0) != (i%b == 0) for i in range(1, n+1))
    if key == "onto":
        return sum(len(set(p)) == 3 for p in product(range(3), repeat=nums[0]))
    if key == "leaves":
        a, b, c = nums[-3:]
        return next(n for n in range(32) if n+2*a+3*b+4*c == 2*(n+a+b+c-1))
    if key == "calls":
        stack, count = [nums[-1]], 0
        while stack:
            n = stack.pop()
            count += 1
            if n >= 2:
                stack.extend([n-1, n-2])
        return count
    if key == "loops":
        _, _, n, _, step, _ = nums
        return sum(1 for i in range(1,n) for j in range(0,i,step))
    if key == "alias":
        a = [[nums[0]], [nums[1]]]
        b, c = a, list(a)
        b[0][0] += nums[4]
        c[1] = [nums[6]]
        return c[0][0]+a[1][0]
    if key == "shortest":
        edges = list(zip([0,0,1,1,2,0],[1,2,2,3,3,3], nums))
        dist = [0,100,100,100]
        for _ in range(3):
            for a,b,w in edges:
                dist[b] = min(dist[b], dist[a]+w)
        return dist[-1]
    if key == "lis":
        return max(n for n in range(1,9) for seq in combinations(nums,n)
                   if sorted(set(seq)) == list(seq))
    if key == "intervals":
        slots = list(zip(nums[::3], nums[1::3], nums[2::3]))
        return max(sum(s[2] for s in choice) for n in range(1,6)
                   for choice in combinations(slots,n)
                   if all(a[1] <= b[0] for a,b in zip(choice,choice[1:])))
    if key == "cache":
        size, *blocks = nums
        return sum(next((prev for prev in reversed(blocks[:i]) if (prev-b)%size == 0), None) != b
                   for i,b in enumerate(blocks))
    if key == "lru":
        size, *pages = nums
        return sum(x not in pages[:i] or len(set(pages[i-pages[:i][::-1].index(x):i])) >= size
                   for i,x in enumerate(pages))
    if key == "fcfs":
        arrival, burst = nums[1:5], nums[5:9]
        wait = [0]
        for i in range(1,4):
            wait.append(max(0, wait[-1]+burst[i-1]-(arrival[i]-arrival[i-1])))
        return F(sum(wait),4)
    if key == "loss":
        _, c, _, d, a, b, x, y = nums
        return x*c+y*d-(a*c+b*d)
    if key == "recovery":
        _, a, p, b, c, _ = nums
        # Integrate average unavailable fraction at each hourly midpoint.
        return a + F(100-p,100)*(b+sum(1-F(2*i+1,2*c) for i in range(c)))
    if key == "redundancy":
        _, _, a, b, x, y = nums
        common, p = F(a,b), F(x,y)
        return 1-(1-common)*((1-p)**3+3*p*(1-p)**2)
    if key == "singular":
        a, b, c = nums
        return b*F(c, a)
    if key == "orthogonal":
        a, b, c, d = nums
        # Project directly onto the perpendicular vector (b, -a).
        return F(b*(b*c-a*d), a*a+b*b)
    if key == "fit":
        points = list(zip(nums[::2], nums[1::2]))
        def error(t):
            return sum((y-t*x)**2 for x,y in points)
        return F(error(-1)-error(1), 2*(error(-1)+error(1)-2*error(0)))
    if key == "chain":
        a,b,k,x = nums
        return sum(comb(k,i)*a**i*b**(k-i)*i*x**(i-1) for i in range(1,k+1))
    if key == "triangle":
        _,_,h,a,b = nums
        # Integral of an affine function equals area times value at the centroid.
        return F(h*h,2)*(a+b)*F(h,3)
    if key == "taylor":
        a,n = nums
        c = F(1)
        for i in range(1,n+1):
            c = c*a/i
        return c
    if key == "waiting":
        p = F(*nums)
        return 1 + (1-p)/p
    if key == "stationary":
        a,d,b,e = nums
        return next(F(i,a+b) for i in range(a+b+1)
                    if i == F(i*(d-a),d)+F((a+b-i)*b,e))
    if key == "unbiased":
        return F(sum((x-y)**2 for x,y in combinations(nums,2)), len(nums)*(len(nums)-1))
    if key == "spacing":
        n,k = nums
        return sum(all(b-a>1 for a,b in zip(seq,seq[1:])) for seq in combinations(range(n),k))
    if key == "cycles":
        a,b,_ = nums
        walks = sum(i!=j and x!=y for i,j,x,y in product(range(a),range(a),range(b),range(b)))
        return walks//4
    if key == "bounded":
        n,cap = nums
        return sum(1 for x in range(cap+1) for y in range(n+1) if n-x-y>=0)
    if key == "unwind":
        _,b,a,_,n = nums
        return b*a**n+sum(i*a**(n-i) for i in range(1,n+1))
    if key == "queue":
        n,start,k,removed,_ = nums
        for _ in range(k):
            start = 0 if start+1 == n else start+1
        return start
    if key == "slice":
        *a,hi,lo,step = nums
        return sum(x for i,x in enumerate(a) if lo<i<=hi and (hi-i)%step==0)
    if key == "spanning":
        edges = list(zip(["AB","AC","BC","BD","CD"],nums))
        def spans(choice):
            seen = {"A"}
            for _ in range(3):
                for pair, _ in choice:
                    if set(pair) & seen:
                        seen.update(pair)
            return len(seen)==4
        return min(sum(w for _,w in s) for s in combinations(edges,3) if spans(s))
    if key == "coins":
        a,b,t = nums
        return min(i+(t-i*b)//a for i in range(t//b+1) if (t-i*b)%a==0)
    if key == "lcs":
        a,b = re.findall("[A-D]+",prompt)
        def subs(x):
            return {v for i in range(len(x)+1) for v in combinations(x,i)}
        return max(map(len, subs(a)&subs(b)))
    if key == "offset":
        size,addr = nums
        return addr & (size-1)
    if key == "pipeline":
        k,n,_,_,s = nums
        ready = [0]*k
        for _ in range(n):
            for j in range(k):
                ready[j] = max(ready[j],ready[j-1] if j else 0)+1
        return ready[-1]+s
    if key == "signed":
        bits = re.search("[01]+",prompt)[0]
        return -2**(len(bits)-1)+int(bits[1:],2)
    if key == "availability":
        up,down = nums
        return 1-F(down,up+down)
    if key == "net":
        damage,old,new,cost = nums
        before = F(old*damage,100)
        after = cost+F(new*damage,100)
        return before-after
    if key == "failover":
        d,s,r = nums
        return next(t for t in range(100) if t-d>=s or t-d>=r)
    raise AssertionError(key)


class Numbers(TestCase):
    def test_reference_answers(self):
        self.assertEqual(len(TOPICS), 48)
        for key in TOPICS:
            for seed in range(16):
                with self.subTest(key=key, seed=seed):
                    qid = f"v-x-{key}-{seed}"
                    q = lookup(qid)
                    expected = reference(key, q.prompt)
                    self.assertEqual(F(q.answers[0]), expected)
                    self.assertTrue(grade(q, str(expected)))
                    self.assertFalse(grade(q, str(expected+1)))
                    self.assertEqual(len(ladder(q)), 2)
                    self.assertEqual(worked(qid).feedback(str(expected)), "")
                    for value, tip in worked(qid).traps:
                        if value != expected:
                            self.assertTrue(worked(qid).feedback(str(value)))

    def test_id_and_repeatability(self):
        for key in TOPICS:
            qid = f"v-x-{key}-999999999"
            self.assertEqual(parse(qid), (key,999999999))
            self.assertEqual(worked(qid), TOPICS[key].generate(Random(999999999)))
            self.assertEqual(question(qid), lookup(qid))
        for bad in ("v-x-onto-00","v-x-onto--2","v-x-onto-1000000000","v-x-z-2","v-x-onto-0x"):
            with self.assertRaises(ValueError):
                lookup(bad)
        self.assertEqual(lookup("v-linear-1").subject, "linear")

    def test_prompt_exhaustion(self):
        rows = []
        for _ in range(8):
            q = fresh("onto", rows)
            self.assertIsNotNone(q)
            self.assertNotIn(q.prompt, [lookup(r["qid"]).prompt for r in rows])
            rows.append({"qid": q.id})
        self.assertIsNone(fresh("onto", rows))
