#!/usr/bin/env python3
"""Exact verifier for the two non-AP A5 families and the 6+11+11 cover.

This performs no Hamilton-path search or numerical parameter sampling.
For each supplied path it enumerates every affine color equality in x=u6,
solves it over Q, and intersects the resulting finite sets in the full
open real domain x>u5. Arbitrary later coordinates are covered by the
ascending-tail lemma of the paper.
"""

from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations
from pathlib import Path

I_EXPECTED = {(4, 4), (4, 5), (5, 4), (4, 6), (5, 5), (6, 4)}
II_EXPECTED = {
    (5, 4),
    (5, 6),
    (5, 7),
    (5, 8),
    (7, 4),
    (7, 6),
    (7, 7),
    (7, 10),
    (8, 4),
    (10, 6),
    (11, 7),
}
III_EXPECTED = {
    (4, 5),
    (4, 7),
    (4, 8),
    (6, 5),
    (6, 7),
    (6, 10),
    (7, 5),
    (7, 7),
    (7, 11),
    (8, 5),
    (10, 7),
}

# Each template has six rows and five columns. The last row is A6.
TEMPLATES = {
    "F": ("512436", "41235"),
    "G": ("512436", "31425"),
    "H": ("512346", "12354"),
    "J": ("531426", "51234"),
    "Q1": ("512346", "31425"),
    "Q2": ("512436", "12345"),
    "Q3": ("512436", "12354"),
    "Q4": ("512346", "41253"),
    "Q5": ("542136", "45132"),
}


def staircase(u, v):
    k = len(u)
    d = {u[i] + v[i] for i in range(k)}
    d.update(u[i] + v[i + 1] for i in range(k - 1))
    dp = {u[i] + v[i] for i in range(k)}
    dp.update(u[i + 1] + v[i] for i in range(k - 1))
    return d, dp


def verify_cover():
    assert {
        (3 + p, 3 + q) for p in range(1, 4) for q in range(1, 4) if p + q <= 4
    } == I_EXPECTED
    u, v = (0, 1, 2, 4), (0, 1, 2, 3)
    d, dp = staircase(u, v)
    assert d == {0, 1, 2, 3, 4, 5, 7}
    assert dp == {0, 1, 2, 3, 4, 6, 7}
    e = {z - u[-1] for z in d if z > u[-1]}
    ep = {z - v[-1] for z in dp if z > v[-1]}
    assert e == {1, 3} and ep == {1, 3, 4}
    product = {(p, q) for p in e for q in ep}
    line1 = {(p, u[-1] + p) for p in e}
    line2 = {(v[-1] + q, q) for q in ep}
    assert len(product) == 6 and len(line1) == 2 and len(line2) == 3
    assert not (product & line1 or product & line2 or line1 & line2)
    candidates = {(u[-1] + p, v[-1] + q) for p, q in product | line1 | line2}
    assert candidates == II_EXPECTED
    assert {(q, p) for p, q in candidates} == III_EXPECTED
    print("COVER: I=6, II=6+2+3=11, III=11; total=28.")
    print(f"COVER: D={sorted(d)}, D'={sorted(dp)}, E={sorted(e)}, E'={sorted(ep)}")


def colors_and_bad(group, p, q, name):
    u = (0, 1, 2, 4, p) if group == "II" else (0, 1, 2, 3, p)
    v = (0, 1, 2, 3, q) if group == "II" else (0, 1, 2, 4, q)
    assert all(a < b for a, b in zip(u, u[1:]))
    assert all(a < b for a, b in zip(v, v[1:]))
    rows, cols = ([int(z) for z in word] for word in TEMPLATES[name])
    assert sorted(rows) == list(range(1, 7))
    assert sorted(cols) == list(range(1, 6))
    assert rows[0] == 5 and rows[-1] == 6
    edges = []
    for r1, r2, c in zip(rows, rows[1:], cols):
        edges.extend(((r1, c), (r2, c)))
    assert len(edges) == 10 and (1, 1) in edges
    # An affine color is represented by (coefficient of x, constant).
    color = [
        (F(1), F(v[c - 1])) if r == 6 else (F(0), F(u[r - 1] + v[c - 1]))
        for r, c in edges
    ]
    assert all(a == 0 for a, b in color[:-1]) and color[-1][0] == 1
    forbidden = set()
    # All 45 unordered pairs of actual edge colors are checked.
    for e1, e2 in combinations(color, 2):
        a, b = e1[0] - e2[0], e1[1] - e2[1]
        if a == 0:
            assert b != 0, (group, p, q, name, "identical colors")
        else:
            x = -b / a
            if x > p:
                forbidden.add(x)
    # Independently reduce the same collision condition to the last connector.
    last = v[cols[-1] - 1]
    fixed = [int(b) for a, b in color[:-1]]
    assert forbidden == {F(c - last) for c in fixed if c - last > p}
    assert max(fixed) <= p + q
    assert last <= q
    print(
        f"{group} {(p, q)} {name}: fixed={tuple(fixed)}; "
        f"last=x+{last}; forbidden={sorted(str(x) for x in forbidden)}"
    )
    return forbidden


def main():
    verify_cover()
    instances = 0
    for p, q in sorted(II_EXPECTED):
        if (p, q) == (5, 6):
            h = colors_and_bad("II", p, q, "H")
            j = colors_and_bad("II", p, q, "J")
            assert h == {F(7)} and j == {F(8)}
            assert not h & j
            instances += 2
        else:
            name = "H" if (p, q) == (5, 4) else "G" if q == 4 else "F"
            assert colors_and_bad("II", p, q, name) == set()
            instances += 1
    for p, q in sorted(III_EXPECTED):
        if (p, q) == (6, 5):
            q4 = colors_and_bad("III", p, q, "Q4")
            q5 = colors_and_bad("III", p, q, "Q5")
            assert q4 == {F(8)} and q5 == {F(7), F(9)}
            assert not q4 & q5 and F(8) not in q5
            instances += 2
        else:
            name = "Q3" if (p, q) == (4, 5) else "Q2" if p == 4 else "Q1"
            assert colors_and_bad("III", p, q, name) == set()
            instances += 1
    assert instances == 24
    print("VERIFIED: 24 supplied template instances, 1080 exact edge-pair checks.")
    print("VERIFIED: both non-AP families, every real x>p, always rooted at A5.")
    print("SHA256:", sha256(Path(__file__).read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
