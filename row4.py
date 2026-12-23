"""Exact verification of the fourth-row templates and transitions."""

from fractions import Fraction
from functools import reduce
from itertools import combinations
from math import gcd
from pathlib import Path
import re


MODELS = {
    "6a": (list(range(6)), list(range(5))),
    "6b": (list(range(5)) + [6], list(range(5))),
    "6c": (list(range(6)), list(range(4)) + [5]),
    "7a": (list(range(7)), list(range(6))),
    "7b": (list(range(7)), list(range(5)) + [6]),
    "7c": (list(range(6)) + [8], list(range(6))),
    "8a": (list(range(7)) + [8], list(range(7))),
    "8b": (list(range(7)) + [9], list(range(7))),
}

EXPECTED_GROUP_COUNTS = {
    "I4": 3,
    "I5": 3,
    "I6": 2,
    "II5": 3,
    "II7": 1,
    "III4": 3,
    "III6": 1,
    "III7": 1,
    "6a": 4,
    "6b": 2,
    "6c": 1,
    "7a": 3,
    "7b": 1,
    "7c": 2,
    "8a": 2,
    "8b": 3,
    "T7a": 1,
    "T7b": 1,
    "T7c": 2,
    "T8a": 2,
    "T8b": 1,
}

EXPECTED_RESIDUALS = {
    "I4": {(5, 4), (6, 4), (7, 4), (5, 5)},
    "6a": {(6, 5), (7, 5), (8, 5), (6, 6)},
    "7a": {(7, 6), (8, 6), (9, 6), (7, 7)},
}


def canonical(coefficients):
    """Primitive signed-normalized integer equation a*y+b*z+c=0."""
    divisor = reduce(gcd, (abs(x) for x in coefficients))
    if not divisor:
        return coefficients
    result = tuple(x // divisor for x in coefficients)
    if next(x for x in result if x) < 0:
        result = tuple(-x for x in result)
    return result


def feasible_line(equation, lower_bounds):
    """Whether an affine equality meets y>Y0, z>Z0, exactly.

    Substitute y=Y0+s,z=Z0+t with s,t>0. Opposite nonzero coefficients
    attain every real value. Nonnegative coefficients, not both zero, attain
    exactly (0,infinity); nonpositive coefficients attain (-infinity,0).
    """
    a, b, c = equation
    c += a * lower_bounds[0] + b * lower_bounds[1]
    if a == b == 0:
        return c == 0
    if a * b < 0:
        return True
    if a >= 0 and b >= 0:
        return c < 0
    return c > 0


def intersect(state, equation, lower_bounds):
    """Intersect a plane/line/point with one feasible collision line."""
    if state[0] == "all":
        return ("line",) + equation
    a, b, c = equation
    if state[0] == "point":
        y, z = state[1:]
        return state if a * y + b * z + c == 0 else None
    aa, bb, cc = state[1:]
    determinant = aa * b - a * bb
    if determinant == 0:
        return state if state[1:] == equation else None
    y = Fraction(bb * c - b * cc, determinant)
    z = Fraction(a * cc - aa * c, determinant)
    if y > lower_bounds[0] and z > lower_bounds[1]:
        return ("point", y, z)
    return None


def joint_failures(failure_sets, lower_bounds):
    states = {("all",)}
    for lines in failure_sets:
        states = {
            result
            for state in states
            for line in lines
            if (result := intersect(state, line, lower_bounds)) is not None
        }
    return states


def integers(cell):
    return set(map(int, re.findall(r"-?\d+", cell)))


def add(left, right):
    return tuple(x + y for x, y in zip(left, right))


def verify():
    proof = Path(__file__).with_name("row4.tbl")
    text = proof.read_text(encoding="utf-8")
    counts = {"prefix": 0, "terminal": 0}
    groups, bounds = {}, {}
    for line in text.splitlines():
        if not line.startswith("|") or not re.search(r"`\d+ ; \d+`", line):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        label = cells[0]
        match = re.search(r"`(\d+) ; (\d+)`", cells[1])
        rows, columns = [list(map(int, word)) for word in match.groups()]
        terminal = "m=" in label
        if label.startswith(("I,", "II,", "III,")):
            family = label.split(",")[0]
            configurations = []
            for q in sorted(integers(label)):
                u = [0, 1, 2, 4 if family == "II" else 3, q]
                v = [0, 1, 2, 4 if family == "III" else 3]
                configurations.append((family + str(q), u, v))
        else:
            model = re.search(r"[678][abc]", label).group()
            u, v = MODELS[model]
            configurations = [(("T" if terminal else "") + model, u, v)]

        for key, u, v in configurations:
            counts["terminal" if terminal else "prefix"] += 1
            m = len(u)
            if terminal:
                row_colors = [(0, 0, x) for x in u]
                col_colors = [(0, 0, x) for x in v] + [(0, 1, 0)]
                # No expression depends on y in the terminal case.
                lower = (0, v[-1])
                wanted_rows = list(range(1, m + 1))
                wanted_columns = wanted_rows
            else:
                row_colors = [(0, 0, x) for x in u] + [(1, 0, 0)]
                col_colors = [(0, 0, x) for x in v] + [(0, 1, 0)]
                lower = (u[-1], v[-1])
                wanted_rows = list(range(1, m + 2))
                wanted_columns = list(range(1, m + 1))
            assert sorted(rows) == wanted_rows, (key, "row coverage")
            assert sorted(columns) == wanted_columns, (key, "column coverage")
            assert rows[0] == 4, (key, "root")
            if not terminal:
                assert rows[-1] == m + 1, (key, "prefix endpoint")
            edges = []
            for i, column in enumerate(columns):
                edges.append((rows[i], column))
                if i + 1 < len(rows):
                    edges.append((rows[i + 1], column))
            assert (1, 1) in edges, (key, "minimum corner")
            if terminal:
                assert (m, m) in edges, (key, "maximum corner")

            colors = [add(row_colors[r - 1], col_colors[c - 1]) for r, c in edges]
            actual = set()
            for left, right in combinations(colors, 2):
                equation = canonical(tuple(a - b for a, b in zip(left, right)))
                assert equation != (0, 0, 0), (key, "identical colors", rows, columns)
                if feasible_line(equation, lower):
                    actual.add(equation)
            if terminal:
                expected = {(0, 1, -z) for z in integers(cells[2])}
            else:
                expected = (
                    {(0, 1, -z) for z in integers(cells[2])}
                    | {(1, -1, -d) for d in integers(cells[3])}
                    | {(1, 0, -y) for y in integers(cells[4])}
                )
            assert actual == expected, (
                key,
                rows,
                columns,
                "collision table mismatch",
                sorted(actual - expected),
                sorted(expected - actual),
            )
            groups.setdefault(key, []).append(actual)
            bounds[key] = lower

    assert counts == {"prefix": 35, "terminal": 7}, counts
    assert {key: len(value) for key, value in groups.items()} == EXPECTED_GROUP_COUNTS
    print("Exact symbolic checks:", counts)
    print("Coverage, root, required corner and all collision-table checks: PASS")
    for key, failure_sets in groups.items():
        result = joint_failures(failure_sets, bounds[key])
        expected = {
            ("point", Fraction(y), Fraction(z))
            for y, z in EXPECTED_RESIDUALS.get(key, set())
        }
        assert result == expected, (key, "joint failure mismatch", result, expected)
        if result:
            print("Joint failures", key, sorted((str(s[1]), str(s[2])) for s in result))
    for key, points in EXPECTED_RESIDUALS.items():
        t = 5 if key == "I4" else int(key[0])
        u, v = (list(range(5)), list(range(4))) if t == 5 else MODELS[key]
        for y, z in points:
            rows, cols = u + [y], v + [z]
            if rows[:5] == cols[:5] == list(range(5)) and 7 in rows[5:8]:
                assert rows.index(7) + 1 - 4 in (2, 3, 4)
            else:
                assert (rows, cols) in MODELS.values()
    for label in MODELS:
        if label[0] in "78":
            assert "T" + label in groups
    print("All joint-failure classifications: PASS")
    print("ALL 42 TEMPLATE INSTANCES VERIFIED EXACTLY; NO NUMERIC SAMPLING")


if __name__ == "__main__":
    verify()
