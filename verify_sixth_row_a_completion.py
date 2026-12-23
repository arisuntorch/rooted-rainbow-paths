#!/usr/bin/env python3
"""Exact replay of the conditional, strictly order-decreasing A-family closure.

No search, sampling, symbolic-solver package, or floating point is used.
The mathematical conclusion is an exclusion from a smallest A6 counterexample,
not an unconditional assertion that arbitrary-root submatrices are available.
"""

from pathlib import Path
from fractions import Fraction as Q
import itertools, json, math, hashlib
import verify_sixth_row_a_four_states as earlier

ROOT = Path(__file__).resolve().parent


def key(u, v):
    return tuple(u), tuple(v)


def constant_family(r):
    u, v = r["u"], r["v"]
    na, nb = len(u), len(v)
    assert na == 11 and nb in (10, 11)
    assert all(a < b for w in (u, v) for a, b in zip(w, w[1:]))
    assert u[0] == v[0] == 0 and r["next"] == ("u" if na == nb else "v")
    vertices = {f"A{i}" for i in range(1, na + 1)} | {f"B{j}" for j in range(1, nb + 1)}
    joint = None
    for t in r["templates"]:
        p = t["path"]
        assert p[0] == "A6" and set(p) == vertices and len(p) == len(vertices)
        assert p[-1][0] == ("B" if na == nb else "A")
        cs = []
        for x, y in zip(p, p[1:]):
            assert x[0] != y[0]
            x, y = (x, y) if x[0] == "A" else (y, x)
            cs.append(u[int(x[1:]) - 1] + v[int(y[1:]) - 1])
        assert cs == t["colors"] and len(cs) == len(set(cs)) and 0 in cs
        end = int(p[-1][1:]) - 1
        shift = v[end] if na == nb else u[end]
        lower = u[-1] if na == nb else v[-1]
        bad = {c - shift for c in cs if c - shift > lower}
        assert sorted(bad) == t["bad"]
        joint = bad if joint is None else joint & bad
    assert joint is not None and sorted(joint) == r["bad_values"]
    return {key(u + [z], v) if na == nb else key(u, v + [z]) for z in joint}


def normalize(v):
    g = math.gcd(*v)
    assert g
    v = tuple(t // g for t in v)
    if next(t for t in v if t) < 0:
        v = tuple(-t for t in v)
    return v


def feasible(line):
    a, b, c = line
    if not a:
        return Q(-c, b) > 10
    if not b:
        return Q(-c, a) > 9
    d = -(9 * a + 10 * b + c)
    return a * b < 0 or (d > 0 if a > 0 else d < 0)


def affine(t):
    p = t["path"]
    vertices = {f"A{i}" for i in range(1, 13)} | {f"B{j}" for j in range(1, 12)}
    assert p[0] == "A6" and p[-1] == "A12" and len(p) == 23 and set(p) == vertices
    cs = []
    for x, y in zip(p, p[1:]):
        assert x[0] != y[0]
        x, y = (x, y) if x[0] == "A" else (y, x)
        i, j = int(x[1:]) - 1, int(y[1:]) - 1
        cs.append(
            (int(j == 10), int(i == 11), (i if i < 11 else 0) + (j if j < 10 else 0))
        )
    assert list(map(list, cs)) == t["colors"] and (0, 0, 0) in cs
    assert len(cs) == len(set(cs))
    lines = set()
    for a, b in itertools.combinations(cs, 2):
        line = normalize(tuple(x - y for x, y in zip(a, b)))
        if line[:2] != (0, 0):
            lines.add(line)
    assert sorted(lines) == list(map(tuple, t["bad_lines"]))
    return {line for line in lines if feasible(line)}


def bad_points(families):
    # All common failures lie on a line of the first union. For each such
    # line, one other union contains no coincident line; intersect its finitely
    # many lines with the first line. Filtering gives exact equality of sets.
    points = set()
    for a, b, c in families[0]:
        other = next((s for s in families if (a, b, c) not in s), None)
        assert other is not None, "a feasible common whole line remains unresolved"
        for A, B, C in other:
            det = a * B - A * b
            if not det:
                continue
            y = Q(b * C - B * c, det)
            z = Q(c * A - C * a, det)
            if y > 9 and z > 10:
                points.add((y, z))
    return {
        p
        for p in points
        if all(any(a * p[0] + b * p[1] + c == 0 for a, b, c in s) for s in families)
    }


def ap_seeds(data):
    seeds = {}
    for t in data:
        k = t["k"]
        p = t["path"]
        assert 6 <= k <= 10 and k not in seeds
        vertices = {f"{s}{i}" for s in ("A", "B") for i in range(1, k + 1)}
        assert (
            len(p) == 2 * k
            and set(p) == vertices
            and p[0] == "A6"
            and p[-1] == f"B{k - 5}"
        )
        cs = []
        for x, y in zip(p, p[1:]):
            assert x[0] != y[0]
            cs.append(int(x[1:]) + int(y[1:]) - 2)
        assert cs == t["colors"] and sorted(cs) == list(range(2 * k - 1))
        seeds[k] = p
    assert set(seeds) == set(range(6, 11))


def bridge(u, v, z):
    # Here A12 has coordinate z. The prefix length k=z-5 yields bridge
    # color 2k-1; suffix root rank 12-k lies in 2..6, and its order m-k<m.
    assert z.denominator == 1
    k = int(z) - 5
    assert 6 <= k <= 10
    assert u[:k] == v[:k] == list(range(k))
    assert u[k] + v[k] > 2 * k - 1
    assert 1 <= 12 - k <= 6


def main():
    earlier.main()
    raw = (ROOT / "sixth-row-a-completion-templates.json").read_bytes()
    data = json.loads(raw)
    print(
        "SHA256 sixth-row-a-completion-templates.json", hashlib.sha256(raw).hexdigest()
    )
    ap_seeds(data["ap_seeds"])
    expected = {
        key(list(range(11)), list(range(8)) + list(tail))
        for tail in ((8, 10), (8, 11), (9, 10))
    }
    seen = set()
    frontier = set()
    for r in data["unbalanced"]:
        state = key(r["u"], r["v"])
        assert state in expected and state not in seen
        seen.add(state)
        frontier |= constant_family(r)
    assert seen == expected
    seen = set()
    next_frontier = set()
    for r in data["balanced"]:
        state = key(r["u"], r["v"])
        assert state in frontier and state not in seen
        seen.add(state)
        next_frontier |= constant_family(r)
    assert seen == frontier
    for u, v in next_frontier:
        bridge(list(u[:-1]), list(v), Q(u[-1]))
    print(
        "Non-AP states:",
        len(expected),
        "->",
        len(frontier),
        "->",
        len(next_frontier),
        "-> AP bridges",
    )
    fs = [affine(t) for t in data["affine_templates"]]
    assert len(fs) == 4
    points = bad_points(fs)
    assert points == {tuple(map(Q, p)) for p in data["joint_bad_points"]}
    assert points == {(Q(10), Q(z)) for z in range(11, 16)} | {
        (Q(11), Q(z)) for z in range(11, 14)
    } | {(Q(12), Q(11))}
    for y, z in points:
        bridge(list(range(11)), list(range(10)) + [y], z)
    print(
        "Four affine paths: exact nine common failures",
        [(str(y), str(z)) for y, z in sorted(points)],
    )
    print(
        "All nine covered by AP bridges with suffix root rank <=6 and strictly smaller order."
    )
    print(
        "PASS: all ten A-family prefixes excluded from a smallest A6 counterexample of order m >= 12."
    )


if __name__ == "__main__":
    main()
