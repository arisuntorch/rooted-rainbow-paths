#!/usr/bin/env python3
"""Independently check the finite-cover proof, using ONLY Python's standard library.

Run: python3 check_exact.py

All arithmetic is exact (fractions.Fraction).  No search, numerical solver,
SMT solver, external package, or coordinate sampling is used by this checker.
The certificate is a finite DAG of cases in affine linear forms.
"""

from __future__ import annotations
from fractions import Fraction as Q
from itertools import combinations
from pathlib import Path
import gzip
import json
import math

ROOT = Path(__file__).resolve().parent


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def neg(a):
    return tuple(-x for x in a)


def sub(a, b):
    return add(a, neg(b))


def scale(k, a):
    return tuple(k * x for x in a)


def nonnegative(a):
    return all(x >= 0 for x in a)


def fixed_sign(a):
    """Such a nonzero affine form never vanishes when every gap is > 0."""
    return any(a) and (nonnegative(a) or nonnegative(neg(a)))


def primitive(a):
    a = tuple(Q(x) for x in a)
    if not any(a):
        return tuple(0 for _ in a)
    denominator = math.lcm(*(x.denominator for x in a))
    aa = [int(x * denominator) for x in a]
    divisor = math.gcd(*aa)
    if next(x for x in aa if x) < 0:
        divisor = -divisor
    return tuple(x // divisor for x in aa)


def remainder(a, rows):
    """Reduce an affine form modulo the current row space, exactly."""
    a = tuple(Q(x) for x in a)
    for row in rows:
        pivot = next(i for i, x in enumerate(row) if x)
        if a[pivot]:
            a = sub(a, scale(a[pivot] / row[pivot], row))
    return a


def add_equation(rows, a):
    """RREF basis after adding the equation a(gaps,1)=0."""
    a = remainder(a, rows)
    if not any(a):
        return rows
    pivot = next(i for i, x in enumerate(a) if x)
    a = scale(1 / a[pivot], a)
    rr = [sub(row, scale(row[pivot], a)) if row[pivot] else row for row in rows]
    rr.append(a)
    return tuple(sorted(rr, key=lambda row: next(i for i, x in enumerate(row) if x)))


def coordinates(n, c):
    # x = (u4-c,u5-u4,...,un-u[n-1],v3-2,v4-v3,...,vn-v[n-1]).
    # Every x_i is strictly positive.  Last vector component is the constant.
    dimension = 2 * n - 4
    z = (0,) * dimension

    def const(x):
        return (0,) * (dimension - 1) + (x,)

    def unit(i):
        return tuple(int(j == i) for j in range(dimension))

    u = [z, z, const(1), const(c)]
    v = [z, z, const(2)]
    i = 0
    for _ in range(4, n + 1):
        u.append(add(u[-1], unit(i)))
        i += 1
    for _ in range(3, n + 1):
        v.append(add(v[-1], unit(i)))
        i += 1
    require(i == dimension - 1, "Incorrect coordinate dimension")
    return u, v


def path_edges(p, n, local):
    a, b = p["a"], p["b"]
    k = len(a)
    require(len(b) == k and 3 <= k <= n, "Invalid path length")
    require(sorted(a) == sorted(b) == list(range(1, k + 1)), "Not a vertex permutation")
    require(a[0] == 3, "Incorrect starting vertex")
    edges = []
    for i in range(k):
        edges.append((a[i], b[i]))
        if i + 1 < k:
            edges.append((a[i + 1], b[i]))
    require((1, 1) in edges and (k, k) in edges, "Missing corner")
    require((2, 1) not in edges, "Forbidden edge")
    if local:
        require(4 <= k <= 7 and a[-1] == b[-1] == k, "Invalid extendible prefix")
    else:
        require(k == n, "Not a Hamilton path on all base-case vertices")
    return edges


class Checker:
    def __init__(self, kind, n, c, entry, certificate):
        self.kind, self.n, self.c = kind, n, c
        self.local = kind == "local"
        self.entry = entry
        self.paths = entry["paths"] if self.local else entry
        self.u, self.v = coordinates(n, c)
        self.dimension = len(self.u[1])
        self.collisions = []
        for p in self.paths:
            colors = [
                add(self.u[i], self.v[j]) for i, j in path_edges(p, n, self.local)
            ]
            forms = {primitive(sub(x, y)) for x, y in combinations(colors, 2)}
            # Every discarded equation is impossible under strict gap positivity.
            self.collisions.append(tuple(sorted(h for h in forms if not fixed_sign(h))))
        require(
            certificate["kind"] == kind
            and certificate["n"] == n
            and certificate["case"] == c,
            "Mismatched certificate",
        )
        self.nodes = certificate["nodes"]
        self.root = certificate["root"]
        self.visited = set()

    def vector(self, x):
        require(isinstance(x, list) and len(x) == self.dimension, "Wrong vector length")
        require(all(isinstance(y, (int, str)) for y in x), "Non-exact coefficient")
        return tuple(Q(y) for y in x)

    def check_pattern(self, node, rows):
        patterns = {
            "I": ([0, 1, 2, 3, 4, 5], [0, 2, 3, 4, 5]),
            "II": ([0, 1, 3, 5, 7, 9], [0, 2, 4, 6, 8]),
            "III": ([0, 1, 2, 3, 5, 7], [0, 2, 4, 6, 8]),
        }
        label = node["pattern"]
        require(label in self.entry["patterns"], "Pattern not in this local lemma")
        uu, vv = patterns[label]
        for actual, values in ((self.u, uu), (self.v, vv)):
            for i, value in enumerate(values, 1):
                h = sub(actual[i], scale(value, self.u[2]))
                require(not any(remainder(h, rows)), "Unproved exceptional pattern")

    def check_node(self, node_id, rows):
        key = (node_id, rows)
        if key in self.visited:
            return
        require(
            isinstance(node_id, int) and 0 <= node_id < len(self.nodes),
            "Invalid node id",
        )
        node = self.nodes[node_id]
        typ = node["type"]
        if typ == "impossible":
            w = self.vector(node["w"])
            require(nonnegative(w) and any(w), "Contradiction form is not positive")
            require(
                not any(remainder(w, rows)),
                "Contradiction form is not in the row space",
            )
        elif typ == "pattern":
            require(self.local, "Pattern cannot close a base case")
            self.check_pattern(node, rows)
        elif typ == "path":
            p = node["path"]
            require(isinstance(p, int) and 0 <= p < len(self.paths), "Invalid path id")
            equations = set()
            for h in self.collisions[p]:
                hh = primitive(remainder(h, rows))
                require(any(hh), "Selected path has a forced color collision")
                if not fixed_sign(hh):
                    equations.add(hh)
            equations = sorted(equations)
            require(
                len(node["children"]) == len(equations),
                "Not all collision cases covered",
            )
            for h, child in zip(equations, node["children"]):
                require(
                    isinstance(child, int) and 0 <= child < node_id,
                    "Not a finite proof DAG",
                )
                self.check_node(child, add_equation(rows, h))
        else:
            raise ValueError(f"Unknown certificate node type: {typ}")
        self.visited.add(key)

    def check(self):
        self.check_node(self.root, ())
        return len(self.visited)


def main():
    data = json.loads((ROOT / "paths.json").read_text())
    expected = {f"{n}_{c}" for n in (5, 6, 7) for c in (2, 3)}
    require(set(data["base"]) == expected, "Missing or extra base-case statement")
    require(set(data["local"]) == {"2", "3"}, "Missing or extra local statement")
    specifications = [
        ("base", n, c, data["base"][f"{n}_{c}"]) for n in (5, 6, 7) for c in (2, 3)
    ]
    specifications += [("local", 7, c, data["local"][str(c)]) for c in (2, 3)]
    total = 0
    for kind, n, c, entry in specifications:
        filename = ROOT / "certificates" / f"{kind}_{n}_{c}.json.gz"
        with gzip.open(filename, "rt") as f:
            certificate = json.load(f)
        checked = Checker(kind, n, c, entry, certificate).check()
        total += checked
        print(f"PASS {kind}_{n}_{c}: {checked} exact proof nodes", flush=True)
    print(f"VERIFIED: all 8 universal finite-cover statements ({total} exact nodes).")


if __name__ == "__main__":
    main()
