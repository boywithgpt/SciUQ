from fractions import Fraction
from functools import lru_cache
from itertools import product

import pytest

from src.sciuq.sample02 import tail, upper


ZERO = Fraction(0)
ONE = Fraction(1)
TAU = Fraction(1, 20)
P_VALUES = (Fraction(0), Fraction(1, 4), Fraction(1, 2), Fraction(3, 4), Fraction(1))


def _compositions4():
    result = []
    for a in range(5):
        for b in range(5 - a):
            for c in range(5 - a - b):
                result.append((a, b, c, 4 - a - b - c))
    return result


def _table1_blocks():
    blocks = [
        (1, 19),
        (0, 1, 0, 3),
        (3, 0, 1),
        (0, 2),
        (1, 0, 0, 1),
    ]
    for c0, c1, c9, c10 in _compositions4():
        values = [0] * 11
        values[0] = c0
        values[1] = c1
        values[9] = c9
        values[10] = c10
        blocks.append(tuple(values))
    return blocks


TABLE1_BLOCKS = _table1_blocks()
TABLE1_CASES = [(block, n) for block in TABLE1_BLOCKS for n in (1, 2, 4)]


def _ordered_product_mass(row_options):
    """Sum raw ordered outcomes, keeping every position/category sequence distinct."""
    masses = {}
    choice_ranges = [range(len(options)) for options in row_options]
    for picks in product(*choice_ranges):
        weight = 1
        score = 0
        for row_index, choice in enumerate(picks):
            outcome_score, outcome_weight = row_options[row_index][choice]
            if outcome_weight == 0:
                weight = 0
                break
            score += outcome_score
            weight *= outcome_weight
        if weight:
            masses[score] = masses.get(score, 0) + weight
    return masses


def _ordered_sum_mass(block, n):
    block_outcomes = tuple((score, mass) for score, mass in enumerate(block))
    return _ordered_product_mass([block_outcomes] * n)


@pytest.mark.parametrize(("block", "n"), TABLE1_CASES)
def test_tail_table_1(block, n):
    masses = _ordered_sum_mass(block, n)
    denominator = sum(block) ** n
    cumulative = 0
    mismatches = []
    for s in range(n * (len(block) - 1) + 1):
        cumulative += masses.get(s, 0)
        expected = Fraction(cumulative, denominator)
        got = tail(block, n, s)
        if type(got) is not Fraction or got != expected:
            mismatches.append((s, got, type(got).__name__, expected))
    assert not mismatches, mismatches


def test_tail_table_1_threshold_equality():
    got = tail((1, 19), 1, 0)
    assert type(got) is Fraction
    assert got == TAU


def _scores(design, n, a):
    if design in ("I", "M"):
        return tuple(range(n + 1))
    k = n // 2
    return tuple(sorted({a * u + v for u in range(k + 1) for v in range(k + 1)}))


def _search_combos():
    combos = []
    for scale in (4, 8):
        for n in (1, 2, 4):
            combos.append(("I", n, None, scale))
        for n in (1, 2, 4):
            for a in (1, 9):
                combos.append(("M", n, a, scale))
        for design in ("S", "C"):
            for n in (2, 4):
                for a in (1, 9):
                    combos.append((design, n, a, scale))
    return combos


SEARCH_COMBOS = _search_combos()
SEARCH_POINTS = [
    (design, n, a, scale, s)
    for design, n, a, scale in SEARCH_COMBOS
    for s in _scores(design, n, a)
]


def _sparse_tail(moves, k, s):
    moves = [(offset, weight) for offset, weight in moves if weight]
    max_offset = max(offset for offset, _ in moves)
    total = sum(weight for _, weight in moves)
    if s < 0:
        return 0
    if s >= k * max_offset:
        return total**k
    if s == 0:
        zero_weight = sum(weight for offset, weight in moves if offset == 0)
        return zero_weight**k
    if k >= 16:
        # Exact polynomial^k convolution packed in base 2**(8*slot_bytes).
        max_coefficient = total**k
        slot_bytes = (max_coefficient.bit_length() + 7) // 8
        slot_bits = 8 * slot_bytes
        encoded = sum(weight << (slot_bits * offset) for offset, weight in moves)
        packed = encoded**k
        max_degree = k * max_offset
        raw = packed.to_bytes((max_degree + 1) * slot_bytes, "little")
        return sum(
            int.from_bytes(
                raw[index * slot_bytes : (index + 1) * slot_bytes], "little"
            )
            for index in range(s + 1)
        )
    dist = [1]
    for _ in range(k):
        new_max = min((len(dist) - 1) + max_offset, s)
        new_dist = [0] * (new_max + 1)
        for index, coefficient in enumerate(dist):
            if coefficient:
                for offset, weight in moves:
                    new_index = index + offset
                    if new_index <= new_max:
                        new_dist[new_index] += coefficient * weight
        dist = new_dist
    return sum(dist)


@lru_cache(maxsize=None)
def _c9_grid_points(scale):
    denominator = 32 * scale
    points = set()
    for i in range(scale + 1):
        x_num = 32 * i
        for j in range(scale + 1):
            z_num = 32 * j
            if z_num > x_num:
                continue
            for y_num in range(z_num, x_num + 1):
                points.add((x_num, y_num, z_num))
    for j in range(scale + 1):
        z_num = 32 * j
        for y_num in range(z_num, denominator + 1):
            points.add((y_num, y_num, z_num))
    return tuple(sorted(points))


@lru_cache(maxsize=None)
def _small_grid_g_e(design, n, a, scale, s):
    """Table 2/3 small-case oracle: raw ordered outcomes summed directly."""
    L = scale
    best = None
    if design in ("I", "M"):
        denominator = L**n
        for t in range(L + 1):
            row = ((0, L - t), (1, t))
            grouped = _ordered_product_mass([row] * n)
            tail_num = sum(weight for score, weight in grouped.items() if score <= s)
            if 20 * tail_num >= denominator:
                theta = Fraction(t, L)
                if best is None or theta > best:
                    best = theta
        e = Fraction(1, L)
    elif design == "S":
        k = n // 2
        denominator = L ** (2 * k)
        for i in range(L + 1):
            group_a = ((0, L - i), (a, i))
            for j in range(L + 1):
                group_b = ((0, L - j), (1, j))
                grouped = _ordered_product_mass([group_a] * k + [group_b] * k)
                tail_num = sum(
                    weight for score, weight in grouped.items() if score <= s
                )
                if 20 * tail_num >= denominator:
                    theta = Fraction(a * i + j, L * (a + 1))
                    if best is None or theta > best:
                        best = theta
        e = Fraction(1, L)
    elif design == "C" and a == 1:
        k = n // 2
        denominator = L**k
        for m in range(L + 1):
            for d in range(L + 1 - m):
                pair = ((0, L - m - d), (1, 0), (1, m), (2, d))
                grouped = _ordered_product_mass([pair] * k)
                tail_num = sum(
                    weight for score, weight in grouped.items() if score <= s
                )
                if 20 * tail_num >= denominator:
                    theta = Fraction(m + 2 * d, 2 * L)
                    if best is None or theta > best:
                        best = theta
        e = Fraction(3, 2 * L)
    elif design == "C" and a == 9:
        k = n // 2
        denominator_base = 32 * L
        denominator = denominator_base**k
        for x_num, y_num, z_num in _c9_grid_points(L):
            pair = (
                (0, denominator_base - x_num),
                (1, x_num - y_num),
                (9, y_num - z_num),
                (10, z_num),
            )
            grouped = _ordered_product_mass([pair] * k)
            tail_num = sum(weight for score, weight in grouped.items() if score <= s)
            if 20 * tail_num >= denominator:
                theta = Fraction(x_num + 8 * y_num + z_num, 10 * denominator_base)
                if best is None or theta > best:
                    best = theta
        e = Fraction(9, 40 * L)
    else:
        raise AssertionError((design, n, a, scale, s))
    assert best is not None
    return best, e


@lru_cache(maxsize=None)
def _table4_grid_g_e(k, s):
    """Table 4 oracle: independent exact integer-weight convolution."""
    L = 4
    denominator_base = 32 * L
    denominator = denominator_base**k
    best = None
    for x_num, y_num, z_num in _c9_grid_points(L):
        moves = (
            (0, denominator_base - x_num),
            (1, x_num - y_num),
            (9, y_num - z_num),
            (10, z_num),
        )
        if 20 * _sparse_tail(moves, k, s) >= denominator:
            theta = Fraction(x_num + 8 * y_num + z_num, 10 * denominator_base)
            if best is None or theta > best:
                best = theta
    e = Fraction(9, 40 * L)
    assert best is not None
    return best, e


def _contract_errors(result, budget):
    errors = []
    lo = getattr(result, "lo", None)
    hi = getattr(result, "hi", None)
    complete = getattr(result, "complete", None)
    calls = getattr(result, "calls", None)
    if type(lo) is not Fraction:
        errors.append(("lo type", type(lo).__name__))
    if type(hi) is not Fraction:
        errors.append(("hi type", type(hi).__name__))
    if type(complete) is not bool:
        errors.append(("complete type", type(complete).__name__))
    if type(calls) is not int:
        errors.append(("calls type", type(calls).__name__))
    if errors:
        return errors
    if not (ZERO <= lo <= hi <= ONE):
        errors.append(("order/range", lo, hi))
    if not (0 <= calls <= budget):
        errors.append(("calls/budget", calls, budget))
    return errors


def _assert_contract(result, budget):
    errors = _contract_errors(result, budget)
    assert not errors, errors


@pytest.mark.parametrize(("design", "n", "a", "scale", "s"), SEARCH_POINTS)
def test_table2_complete_search(design, n, a, scale, s):
    result = upper(design, n, s, a=a, scale=scale, budget=10000)
    _assert_contract(result, 10000)
    assert result.complete is True
    if s == _scores(design, n, a)[-1]:
        assert result.lo == ONE
        assert result.hi == ONE
        assert result.calls == 0
    else:
        best, e = _small_grid_g_e(design, n, a, scale, s)
        expected_hi = min(ONE, best + e)
        assert result.lo == best
        assert result.hi == expected_hi
        assert result.hi - result.lo <= e


def _parameter_laws(design, n, a):
    if design == "I":
        for p in P_VALUES:
            row = ((0, ONE - p), (1, p))
            pmf = _ordered_product_mass([row] * n)
            yield f"p={p}", p, pmf
        return

    weight = Fraction(a, a + 1)
    if design == "M":
        for p_a in P_VALUES:
            for p_b in P_VALUES:
                theta = weight * p_a + (ONE - weight) * p_b
                row = (
                    (0, weight * (ONE - p_a)),
                    (1, weight * p_a),
                    (0, (ONE - weight) * (ONE - p_b)),
                    (1, (ONE - weight) * p_b),
                )
                pmf = _ordered_product_mass([row] * n)
                yield f"pA={p_a},pB={p_b}", theta, pmf
        return

    if design == "S":
        k = n // 2
        for p_a in P_VALUES:
            group_a = ((0, ONE - p_a), (a, p_a))
            for p_b in P_VALUES:
                group_b = ((0, ONE - p_b), (1, p_b))
                theta = weight * p_a + (ONE - weight) * p_b
                pmf = _ordered_product_mass([group_a] * k + [group_b] * k)
                yield f"pA={p_a},pB={p_b}", theta, pmf
        return

    k = n // 2
    for vector in _compositions4():
        pi00, pi10, pi01, pi11 = (Fraction(value, 4) for value in vector)
        pair = ((0, pi00), (1, pi01), (a, pi10), (a + 1, pi11))
        pmf = _ordered_product_mass([pair] * k)
        p_a = pi10 + pi11
        p_b = pi01 + pi11
        theta = weight * p_a + (ONE - weight) * p_b
        yield f"vector={vector}", theta, pmf


@pytest.mark.parametrize(("design", "n", "a", "scale"), SEARCH_COMBOS)
def test_table2_parameter_coverage(design, n, a, scale):
    scores = _scores(design, n, a)
    returned_hi = {}
    for s in scores:
        result = upper(design, n, s, a=a, scale=scale, budget=10000)
        _assert_contract(result, 10000)
        assert result.complete is True
        returned_hi[s] = result.hi

    failures = []
    for label, theta, pmf in _parameter_laws(design, n, a):
        missed = sum(
            (probability for s, probability in pmf.items() if returned_hi[s] < theta),
            ZERO,
        )
        if missed > TAU:
            failures.append((label, theta, missed))
    assert not failures, failures


def test_table2_budget_interruptions():
    design, n, s, a, scale = "C", 4, 9, 9, 8
    best, e = _small_grid_g_e(design, n, a, scale, s)
    expected_hi = min(ONE, best + e)
    full = upper(design, n, s, a=a, scale=scale, budget=10000)
    _assert_contract(full, 10000)
    assert full.complete is True
    assert full.lo == best
    assert full.hi == expected_hi
    Q = full.calls
    assert type(Q) is int and 0 <= Q <= 10000

    failures = []
    for budget in range(Q + 1):
        result = upper(design, n, s, a=a, scale=scale, budget=budget)
        if budget == Q and getattr(result, "complete", None) is not True:
            failures.append((budget, "Q endpoint must complete"))
        contract_errors = _contract_errors(result, budget)
        if contract_errors:
            failures.append((budget, "contract", contract_errors))
            continue
        if result.complete:
            if result.lo != best or result.hi != expected_hi:
                failures.append(
                    (budget, "complete endpoints", result.lo, result.hi, best, expected_hi)
                )
        else:
            if result.lo > best:
                failures.append((budget, "lo above G", result.lo, best))
            if result.hi < full.hi:
                failures.append((budget, "hi below full", result.hi, full.hi))
    assert not failures, failures


TABLE4_FULL = [
    (50, 0, Fraction(176, 1000), Fraction(164, 10000)),
    (200, 0, Fraction(88, 1000), Fraction(82, 10000)),
    (800, 0, Fraction(44, 1000), Fraction(41, 10000)),
    (50, 250, Fraction(176, 1000), Fraction(164, 10000)),
]

TABLE4_ZERO = [
    (50, 0, Fraction(176, 1000), Fraction(164, 10000)),
    (200, 0, Fraction(88, 1000), Fraction(82, 10000)),
    (800, 0, Fraction(44, 1000), Fraction(41, 10000)),
]


def _table4_bounds(k, s, a0, b):
    center = Fraction(s, 10 * k)
    lower = max(ZERO, center - b)
    upper_bound = min(ONE, center + a0)
    return lower, upper_bound


def _check_zero_score_endpoint_bracket(lo, hi, k):
    assert (ONE - lo) ** k >= TAU
    assert (ONE - hi) ** k <= TAU


@pytest.mark.parametrize(("k", "s", "a0", "b"), TABLE4_FULL)
def test_table4_full_budget(k, s, a0, b):
    lower, upper_bound = _table4_bounds(k, s, a0, b)
    result = upper("C", 2 * k, s, a=9, scale=4, budget=10000)
    _assert_contract(result, 10000)
    assert result.complete is True
    best, e = _table4_grid_g_e(k, s)
    expected_lo = max(lower, best)
    expected_hi = min(upper_bound, expected_lo + e)
    assert result.lo == expected_lo
    assert result.hi == expected_hi
    if s == 0:
        _check_zero_score_endpoint_bracket(result.lo, result.hi, k)


@pytest.mark.parametrize(("k", "s", "a0", "b"), TABLE4_ZERO)
def test_table4_zero_budget(k, s, a0, b):
    lower, upper_bound = _table4_bounds(k, s, a0, b)
    result = upper("C", 2 * k, s, a=9, scale=4, budget=0)
    _assert_contract(result, 0)
    assert result.complete is False
    assert result.calls == 0

    full = upper("C", 2 * k, s, a=9, scale=4, budget=10000)
    _assert_contract(full, 10000)
    assert full.complete is True
    best, e = _table4_grid_g_e(k, s)
    expected_lo = max(lower, best)
    expected_hi = min(upper_bound, expected_lo + e)
    assert full.lo == expected_lo
    assert full.hi == expected_hi
    assert result.lo <= full.lo
    assert result.hi >= full.hi
    _check_zero_score_endpoint_bracket(result.lo, result.hi, k)
