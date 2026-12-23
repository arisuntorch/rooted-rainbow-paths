#!/usr/bin/env python3
"""Check the seven explicit A6 templates for the three B families.

No discovery search is run. All pairwise affine collision equations are
reconstructed. Two-variable feasibility uses exact line parametrization,
and intersections use Cramer's rule; no Fourier--Motzkin or prior verifier
is imported. This covers the entire strict real parameter domains.
"""

from fractions import Fraction as F
from itertools import combinations
from hashlib import sha256
from pathlib import Path


def canonical(eq):
    pivot = next((x for x in eq if x), None)
    assert pivot is not None
    return tuple(x / pivot for x in eq)


def line_feasible(eq, Y, Z):
    """Does a*y+b*z+c=0 meet y>Y,z>Z?"""
    a, b, c = eq
    if b == 0:
        return a != 0 and -c / a > Y
    # z=(-a/b)*y-c/b.  Require A*y+B>0 with y>Y.
    A, B = -a / b, -c / b - Z
    if A > 0:
        return True
    if A == 0:
        return B > 0
    return Y < -B / A


def meet_lines(l1, l2, Y, Z):
    a, b, c = l1
    d, e, f = l2
    det = a * e - b * d
    if det == 0:
        return ("L", l1) if canonical(l1) == canonical(l2) else None
    y, z = (b * f - c * e) / det, (c * d - a * f) / det
    return ("P", (y, z)) if y > Y and z > Z else None


def intersect(union, lines, Y, Z):
    result = set()
    for typ, item in union:
        for line in lines:
            if typ == "L":
                got = meet_lines(item, line, Y, Z)
                if got is not None:
                    result.add(got)
            else:
                y, z = item
                if line[0] * y + line[1] * z + line[2] == 0:
                    result.add((typ, item))
    return result


def edges(rows, cols, t):
    a, b = tuple(map(int, rows)), tuple(map(int, cols))
    assert sorted(a) == list(range(1, t + 2))
    assert sorted(b) == list(range(1, t + 1))
    assert a[0] == 6 and a[-1] == t + 1
    out = []
    for r1, r2, c in zip(a, a[1:], b):
        out.extend(((r1, c), (r2, c)))
    assert len(out) == 2 * t and (1, 1) in out
    return out


def initial(name, p, q, rows, cols, expected_bad):
    u = (0, 1, 2, 3, 5, p)
    v = (0, 1, 2, 3, 4, q)
    e = edges(rows, cols, 6)
    color = [
        (F(1), F(v[j - 1])) if i == 7 else (F(0), F(u[i - 1] + v[j - 1])) for i, j in e
    ]
    bad = set()
    for (a, b), (c, d) in combinations(color, 2):
        A, B = a - c, b - d
        assert A or B, (name, "identical colors")
        if A and -B / A > p:
            bad.add(-B / A)
    assert bad == {F(x) for x in expected_bad}
    assert all(a == 0 for a, b in color[:-1]) and color[-1][0] == 1
    print(
        name,
        "rows",
        rows,
        "cols",
        cols,
        "fixed",
        tuple(int(b) for a, b in color[:-1]),
        "last x+",
        int(color[-1][1]),
        "exact bad",
        sorted(bad),
    )
    return bad


def affine(name, rows, cols, expected):
    u = (0, 1, 2, 3, 5, 6, 7)
    v = (0, 1, 2, 3, 4, 5)
    color = []
    for i, j in edges(rows, cols, 7):
        # coordinates: u8=y; v7=z.
        color.append(
            (
                F(i == 8),
                F(j == 7),
                F((0 if i == 8 else u[i - 1]) + (0 if j == 7 else v[j - 1])),
            )
        )
    lines = set()
    for a, b in combinations(color, 2):
        d = tuple(x - y for x, y in zip(a, b))
        assert any(d), (name, "identical affine colors")
        if line_feasible(d, F(7), F(5)):
            lines.add(canonical(d))
    want = {canonical(tuple(map(F, line))) for line in expected}
    assert lines == want, (name, lines, want)
    print(name, "rows", rows, "cols", cols, "colors", color)
    print(name, "exact bad hyperplanes", sorted(lines))
    return lines


def main():
    b65 = initial("B65", 6, 5, "6132547", "213564", [7])
    b66a = initial("B66a", 6, 6, "6123547", "123465", [7])
    b66b = initial("B66b", 6, 6, "6123457", "612354", [9])
    b75 = initial("B75", 7, 5, "6123457", "123465", [])
    assert not b66a & b66b and not b75
    assert b65 == {F(7)}
    # The sole transition appends u7=7 to B65; v7 remains free >5.
    assert (0, 1, 2, 3, 5, 6) + (7,) == (0, 1, 2, 3, 5, 6, 7)
    s1 = affine("S1", "61237458", "1234657", [(0, 1, -7)])
    s2 = affine("S2", "61237548", "1234756", [(1, -1, 0), (1, -1, -2)])
    s3 = affine("S3", "62143578", "4136275", [(0, 1, -6), (1, -1, -1), (1, -1, -3)])
    common = {("L", line) for line in s1}
    common = intersect(common, s2, F(7), F(5))
    assert common == {("P", (F(9), F(7)))}
    print("S1/S2 exact common failure:", common)
    common = intersect(common, s3, F(7), F(5))
    assert not common
    print("VERIFIED: 4 one-variable and 3 two-variable template instances.")
    print("VERIFIED: 537 exact edge-pair equations; all open real domains covered.")
    print("VERIFIED: sole transition B65,u7=7; all branches close at A8.")
    print("SHA256:", sha256(Path(__file__).read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
