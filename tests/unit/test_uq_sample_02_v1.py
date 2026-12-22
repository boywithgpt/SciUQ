"""Developer unit checks, separate from the frozen independent reference."""

from fractions import Fraction as F
from unittest import TestCase
from unittest.mock import patch

from src.sciuq import sample02 as core


class TailTests(TestCase):
    def test_support_and_ties(self):
        for s in (-1, 0, 3, 4, 5):
            with self.subTest(s=s):
                value = core.tail((0, 2, 0), 4, s)
                self.assertIsInstance(value, F)
                self.assertEqual(value, int(s >= 4))
        self.assertEqual(core.tail((1, 19), 1, 0), F(1, 20))
        self.assertEqual(core.tail((3, 0, 1), 2, 2), F(15, 16))
        self.assertEqual(core.tail((0, 1, 0, 3), 4, 10), 1 - F(3, 4)**4)
        self.assertEqual(core.tail((1, 0, 0, 1), 4, 5), F(5, 16))
        self.assertEqual(core.tail((1, 1), 4, 2), F(11, 16))

    def test_bad_arguments(self):
        for args in [([1], 1, 0), ((True,), 1, 0), ((1.0,), 1, 0),
                     ((1,), False, 0), ((1,), 1, True), ((1,), 1, 0.0)]:
            with self.subTest(args=args), self.assertRaises(TypeError):
                core.tail(*args)
        for args in [((), 1, 0), ((0, 0), 1, 0), ((2, -1), 1, 0), ((1,), 0, 0)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                core.tail(*args)


class UpperTests(TestCase):
    def test_bad_arguments(self):
        valid = dict(design="C", N=4, s=9, a=9, scale=4, budget=10000)
        for key in ("N", "s", "a", "scale", "budget"):
            for value in (True, 1.0, "1"):
                with self.subTest(key=key, value=value), self.assertRaises(TypeError):
                    core.upper(**{**valid, key: value})
        for change in [dict(design=None), dict(a=None)]:
            with self.subTest(change=change), self.assertRaises(TypeError):
                core.upper(**{**valid, **change})
        for change in [dict(design="c"), dict(design="I", a=1, s=0),
                       dict(design="M", a=2, s=0), dict(a=0), dict(N=0),
                       dict(N=3), dict(design="S", N=3), dict(s=-1),
                       dict(s=3), dict(design="S", s=17), dict(s=21),
                       dict(design="I", a=None, s=5), dict(scale=0), dict(budget=-1)]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                core.upper(**{**valid, **change})

    def test_top_score_and_empty_budget(self):
        for design, a, top in [("I", None, 4), ("M", 9, 4), ("S", 1, 4),
                               ("S", 9, 20), ("C", 1, 4), ("C", 9, 20)]:
            with self.subTest(design=design, a=a):
                args = dict(a=a, scale=1, budget=0)
                result = core.upper(design, 4, top, **args)
                self.assertEqual(result, core.Result(F(1), F(1), True, 0))
                result = core.upper(design, 4, 0, **args)
                self.assertEqual(result, core.Result(F(0), F(1), False, 0))

    def test_threshold_is_feasible(self):
        for design, a in [("I", None), ("M", 1), ("M", 9)]:
            result = core.upper(design, 1, 0, a=a, scale=20, budget=5)
            self.assertTrue(result.complete)
            self.assertEqual((result.lo, result.hi), (F(19, 20), F(1)))
            self.assertLessEqual(result.calls, 5)

    def test_one_block(self):
        # At s=0 both independent margins can reach 3/4 together.
        # At s=1 with a=9 only A is constrained. For paired zero scores
        # maximize double hits, or put X=Y=121/128 on the added face.
        for design, a, s, lo, hi in [
            ("S", 1, 0, F(3, 4), F(1)),
            ("S", 9, 1, F(31, 40), F(1)),
            ("C", 1, 0, F(3, 4), F(1)),
            ("C", 9, 0, F(9 * 121 + 96, 1280), F(9 * 121 + 96 + 72, 1280)),
        ]:
            with self.subTest(design=design, a=a):
                result = core.upper(design, 2, s, a=a, scale=4, budget=10000)
                self.assertIs(result.complete, True)
                self.assertIsInstance(result.lo, F)
                self.assertIsInstance(result.hi, F)
                self.assertEqual((result.lo, result.hi), (lo, hi))

    def test_each_interruption(self):
        def run(budget):
            with patch.object(core, "_counts", wraps=core._counts) as counter:
                result = core.upper("C", 4, 9, a=9, scale=8, budget=budget)
                self.assertEqual(counter.call_count, result.calls)
                self.assertLessEqual(result.calls, budget)
                return result

        full = run(10000)
        self.assertIs(full.complete, True)
        self.assertGreater(full.calls, 0)
        self.assertEqual(run(full.calls), full)
        for budget in range(full.calls):
            with self.subTest(budget=budget):
                partial = run(budget)
                self.assertIs(partial.complete, False)
                self.assertEqual(partial.calls, budget)
                self.assertTrue(0 <= partial.lo <= full.lo <= full.hi <= partial.hi <= 1)

    def test_analytic_start(self):
        for k, cap in [(50, 176), (200, 88), (800, 44)]:
            result = core.upper("C", 2 * k, 0, a=9, scale=4, budget=0)
            self.assertEqual(result, core.Result(F(0), F(cap, 1000), False, 0))
            full = core.upper("C", 2 * k, 0, a=9, scale=4, budget=10000)
            self.assertIs(full.complete, True)
            self.assertTrue(result.lo <= full.lo <= full.hi <= result.hi)
            self.assertGreaterEqual((1 - full.lo)**k, F(1, 20))
            self.assertLessEqual((1 - full.hi)**k, F(1, 20))
        start = core.upper("C", 100, 250, a=9, scale=4, budget=0)
        self.assertEqual(start, core.Result(F(4836, 10000), F(676, 1000), False, 0))
