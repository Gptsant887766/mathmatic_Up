"""Generators: structure, distinct options, and independent answer checks for a sample."""

import math
import random
import re
from fractions import Fraction

import pytest

from app import question_bank as QB
from app.curriculum import TOPICS


@pytest.mark.parametrize("topic", sorted(QB.GENERATORS))
@pytest.mark.parametrize("difficulty", QB.DIFFICULTIES)
def test_generator_structure(topic, difficulty):
    rng = random.Random(7)
    for _ in range(60):
        q = QB.generate(topic, difficulty, rng)
        assert len(q.options) == 4 and len(set(q.options)) == 4
        assert 0 <= q.correct_index < 4 and q.solution_steps
        assert q.option_explanations[q.correct_index].startswith("Sahi")
        assert all(e.startswith("Galat") for i, e in enumerate(q.option_explanations) if i != q.correct_index)
        assert "PYQ" not in q.stem


def test_generators_map_to_real_topics():
    codes = {t[0] for t in TOPICS}
    assert set(QB.GENERATORS) <= codes


def test_fingerprint_normalises_case_and_spaces():
    assert QB.fingerprint("Find  X ") == QB.fingerprint("find x")
    assert QB.fingerprint("find x") != QB.fingerprint("find y")


def test_compound_interest_answers_independently():
    rng = random.Random(1)
    for _ in range(80):
        q = QB.generate("compound_interest", "exam", rng)
        P, R, n = map(int, re.search(r"Rs (\d+) at (\d+)% per annum for (\d+) year", q.stem).groups())
        if "half-yearly" in q.stem:
            expected = Fraction(P) * (1 + Fraction(R, 200)) ** (2 * n) - P
        else:
            expected = Fraction(P) * (Fraction(100 + R, 100) ** n) - P
        assert q.options[q.correct_index] == QB.fmt(expected)


def test_quadratic_sum_of_roots_independently():
    rng = random.Random(2)
    for _ in range(50):
        q = QB.generate("quadratic_equations", "easy", rng)
        b_sign, b = re.search(r"x\^2 ([+-]) (\d+)x", q.stem).groups()
        b = int(b) * (1 if b_sign == "+" else -1)
        assert q.options[q.correct_index] == QB.fmt(Fraction(-b, 1))


def test_ncr_independently():
    rng = random.Random(3)
    for _ in range(50):
        q = QB.generate("permutations_combinations", "moderate", rng)
        r, n = map(int, re.search(r"committee of (\d+) be chosen from (\d+)", q.stem).groups())
        assert q.options[q.correct_index] == str(math.comb(n, r))


def test_determinant_3x3_independently():
    rng = random.Random(4)
    for _ in range(50):
        q = QB.generate("determinants", "exam", rng)
        nums = list(map(int, re.findall(r"-?\d+", q.stem.split("of", 1)[1])))
        m = [nums[0:3], nums[3:6], nums[6:9]]
        det = (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
               + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))
        assert q.options[q.correct_index] == str(det)


def test_dice_probability_independently():
    rng = random.Random(5)
    for _ in range(60):
        q = QB.generate("probability", "moderate", rng)
        m = re.search(r"sum is (\d+)", q.stem)
        if m:
            s = int(m.group(1))
            fav = sum(1 for a in range(1, 7) for b in range(1, 7) if a + b == s)
            assert q.options[q.correct_index] == QB.fmt(Fraction(fav, 36))
        else:
            r, b = map(int, re.search(r"(\d+) red and (\d+) blue", q.stem).groups())
            assert q.options[q.correct_index] == QB.fmt(Fraction(r, r + b))


def test_without_replacement_probability_independently():
    rng = random.Random(6)
    seen = 0
    for _ in range(60):
        q = QB.generate("probability", "exam", rng)
        m = re.search(r"(\d+) red and (\d+) blue", q.stem)
        if m:
            seen += 1
            r, b = map(int, m.groups())
            assert q.options[q.correct_index] == QB.fmt(Fraction(math.comb(r, 2), math.comb(r + b, 2)))
    assert seen
