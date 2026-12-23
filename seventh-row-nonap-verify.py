#!/usr/bin/env python3
"""Verify all-real A7 non-AP templates; no discovery/search imports.
All pairwise affine equalities are solved over the strict quadrant exactly.
"""

from pathlib import Path
from fractions import Fraction as F
from itertools import combinations
from collections import defaultdict
import json, hashlib

BASE = Path(__file__).resolve().parent


def cases():
    P = (0, 1, 2, 3, 4, 5)
    Q = (0, 1, 2, 3, 4, 6)
    W = (0, 1, 2, 3, 5, 6)
    d = {}
    for label, u, v in [("B", P, Q), ("C", Q, P)]:
        for a in range(1, 4):
            for b in range(1, 4):
                if a + b <= 4:
                    d[f"{label}-{a}-{b}"] = (u + (u[-1] + a,), v + (v[-1] + b,))
    d["D-1-1"] = (P + (6,), W + (7,))
    d["E-1-1"] = (W + (7,), P + (6,))
    assert len(d) == 14
    return d


def edges(rows, cols, last):
    rows = list(map(int, rows))
    cols = list(map(int, cols))
    assert sorted(rows) == list(range(1, last + 1)) and sorted(cols) == list(
        range(1, last)
    )
    assert rows[0] == 7 and rows[-1] == last
    out = []
    for a, b, c in zip(rows, rows[1:], cols):
        out += [(a, c), (b, c)]
    assert (1, 1) in out and len(out) == 2 * last - 2
    return out


def normalized(eq):
    p = next(t for t in eq if t)
    return tuple(x / p for x in eq)


def feasible(eq, Y, Z):
    # Translate y=Y+s,z=Z+t with s,t>0. The linear image of the
    # open positive quadrant is R, (0,infty), (-infty,0), or {0}.
    a, b, c = eq
    C = a * Y + b * Z + c
    if a * b < 0:
        return True
    if a >= 0 and b >= 0 and (a or b):
        return C < 0
    if a <= 0 and b <= 0 and (a or b):
        return C > 0
    return C == 0


def collisions(colors, Y, Z):
    result = set()
    for one, two in combinations(colors, 2):
        eq = tuple(x - y for x, y in zip(one, two))
        assert any(eq), "identically repeated affine colors"
        if feasible(eq, Y, Z):
            result.add(normalized(eq))
    return result


def intersections(lines1, lines2, Y, Z):
    points = set()
    lines = set()
    for a, b, c in lines1:
        for d, e, f in lines2:
            determinant = a * e - b * d
            if determinant == 0:
                if (a, b, c) == (d, e, f):
                    lines.add((a, b, c))
            else:
                y, z = (b * f - c * e) / determinant, (c * d - a * f) / determinant
                if y > Y and z > Z:
                    points.add((y, z))
    return points, lines


def main():
    data = json.loads((BASE / "seventh-row-nonap-certificates.json").read_text())
    assert (
        data["root"] == "A7"
        and data["minimum_order"] == 7
        and data["direct_template_minimum_order"] == 9
    )
    case = cases()
    initial = defaultdict(list)
    terminal = defaultdict(list)
    count = 0
    for item in data["first"]:
        u, v = case[item["case"]]
        edge = edges(item["rows"], item["cols"], 8)
        color = [(F(i == 8), F(0 if i == 8 else u[i - 1]) + v[j - 1]) for i, j in edge]
        assert all(a == 0 for a, b in color[:-1]) and color[-1][0] == 1
        assert [int(b) for a, b in color[:-1]] == item["fixed_colors"] and color[-1][
            1
        ] == item["last_offset"]
        bad = set()
        for (a, b), (c, d) in combinations(color, 2):
            A, B = a - c, b - d
            assert A or B
            if A and -B / A > u[-1]:
                bad.add(-B / A)
        assert bad == set(map(F, item["bad_x"]))
        initial[item["case"]].append(bad)
        count += 91
        print(
            "FIRST",
            item["name"],
            "rows",
            item["rows"],
            "cols",
            item["cols"],
            "exact bad x",
            sorted(bad),
        )
    assert set(initial) == set(case) and len(data["first"]) == 18
    remains = {key: set.intersection(*sets) for key, sets in initial.items()}
    assert {k: v for k, v in remains.items() if v} == {
        "B-1-1": {F(7), F(8)},
        "C-1-1": {F(8), F(9)},
    }
    for item in data["second"]:
        u, v = case[item["case"]]
        x = F(item["x"])
        assert x in remains[item["case"]]
        u = tuple(map(F, u)) + (x,)
        Y, Z = x, F(v[-1])
        color = []
        for i, j in edges(item["rows"], item["cols"], 9):
            color.append(
                (
                    F(i == 9),
                    F(j == 8),
                    F((0 if i == 9 else u[i - 1]) + (0 if j == 8 else v[j - 1])),
                )
            )
        assert color == [tuple(map(F, a)) for a in item["colors"]]
        lines = collisions(color, Y, Z)
        assert lines == {normalized(tuple(map(F, a))) for a in item["bad_lines"]}
        terminal[item["case"], x].append(lines)
        count += 120
        print(
            "SECOND",
            item["name"],
            "rows",
            item["rows"],
            "cols",
            item["cols"],
            "exact bad lines",
            sorted(lines),
        )
    assert len(data["second"]) == 8
    assert set(terminal) == {(k, x) for k, values in remains.items() for x in values}
    for (key, x), sets in terminal.items():
        assert len(sets) == 2
        points, lines = intersections(*sets, x, F(case[key][1][-1]))
        assert not points and not lines, (key, x, points, lines)
        print("CLOSED", key, "u8", x, "over all y>u8,z>v7: exact common failure empty.")
    assert count == 2598
    print(
        "VERIFIED: 14 cases, 18 one-variable instances, 8 two-variable templates, 2598 exact edge-pair equalities."
    )
    print(
        "VERIFIED: all branches finish by A9; append increasing tail. m7/8 use maximum root / reflected A2."
    )
    print(
        hashlib.sha256(
            (BASE / "seventh-row-nonap-certificates.json").read_bytes()
        ).hexdigest(),
        "seventh-row-nonap-certificates.json",
    )
    print(hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), Path(__file__).name)


if __name__ == "__main__":
    main()
