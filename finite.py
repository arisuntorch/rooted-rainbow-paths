"""Reconstruct all necessary prefix lists and all terminal keys for orders 13 to 21."""

import json, runpy, central11
from pathlib import Path
from fractions import Fraction
from itertools import product

if not __debug__:
    raise RuntimeError("Run without -O")
base = Path(__file__).resolve().parent
stop = 21


def read(name):
    return json.loads((base / (name + ".json")).read_text(encoding="utf-8"))


def path(u, v, p, r, kind):
    assert u[0] == v[0] == 0 and all(i < j for t in (u, v) for i, j in zip(t, t[1:]))
    n = len(u)
    m = len(v)
    assert (
        p[0] == r - 1
        and sorted(p[::2]) == list(range(n))
        and sorted(p[1::2]) == list(range(n, n + m))
    )
    # Rebuild edge colours from path positions; corner colours unique by strict order
    w = u + v
    C = {w[i] + w[j] for i, j in zip(p, p[1:])}
    assert len(C) == n + m - 1 and 0 in C
    if kind == "full":
        assert u[-1] + v[-1] in C
    if kind == "corner":
        assert p[-1] == 2 * n - 1
    return C


def E(u, v):
    return {a + b - u[-1] for a, b in [*zip(u, v), *zip(u, v[1:])] if a + b > u[-1]}


def succ(u, v):
    e, f = E(u, v), E(v, u)
    return {
        (u + (u[-1] + a,), v + (v[-1] + b,))
        for a, b in [
            *product(e, f),
            *((a, u[-1] + a) for a in e),
            *((v[-1] + b, b) for b in f),
        ]
    }


def small(u, v):
    n = len(u)
    w = u + v

    def dfs(p, used):
        if len(p) == 2 * n:
            return True
        i = p[-1]
        lo = n if i < n else 0
        for j in range(lo, lo + n):
            if j in p or ((j == 2 * n - 1) != (len(p) == 2 * n - 1)):
                continue
            if i in (0, n) and n - i not in p and j != n - i:
                continue
            z = w[i] + w[j]
            if z not in used and dfs(p + [j], used | {z}):
                return True
        return False

    return dfs([n - 1], set())


def pair(x):
    return tuple(x["u"]), tuple(x["v"])


S = {2: [((0, 1), (0, 1))]}
for k in range(3, stop - 8):
    cand = set().union(*(succ(*x) for x in S[k - 1]))
    anchors = {
        (u, v)
        for u, v in cand
        if u[:-1] == v[:-1] == tuple(range(k - 1)) and u[-1] + v[-1] - 2 * (k - 2) >= k
    }
    low = {
        (u, v)
        for u, v in cand
        if 2 * (sum(u) + sum(v)) - u[-1] - v[-1] < (k - 1) * (2 * k - 1)
    }
    if k == 7:
        anchors &= low  # prefer paths at length seven
    for U, V in anchors:
        a, b = U[-1] - k + 2, V[-1] - k + 2
        i = max(1, k - b)
        j = k - i
        assert 1 <= i <= min(k - 1, a) and 1 <= j <= min(k - 1, b)
        assert U[-1] + j - 1 >= 2 * k - 3 and V[-1] + i - 1 >= 2 * k - 3
    low -= anchors
    if k == 5:
        retained = cand - anchors
    elif k <= 7:
        left = cand - anchors - low
        assert all(small(*x) for x in left)
        retained = low
    else:
        positive = read("S" + str(k))
        for x in positive:
            path(*pair(x), x["path"], k, "corner")
        ok = set(map(pair, positive))
        assert len(ok) == len(positive) and ok <= cand and not ok & (anchors | low)
        retained = cand - anchors - ok
        assert low <= retained
    S[k] = sorted(retained)
    print(
        "S",
        k,
        len(cand),
        len(cand - anchors - retained),
        len(anchors),
        len(retained),
        len(low),
        flush=True,
    )
    assert len(retained) == {
        3: 1,
        4: 3,
        5: 28,
        6: 16,
        7: 29,
        8: 53,
        9: 83,
        10: 131,
        11: 274,
        12: 365,
    }.get(k)
ap = tuple(range(5))
removed = {(ap + (4 + a,), (0, 1, 2, 3, 5, 5 + b)) for a, b in [(1, 1), (1, 2), (2, 1)]}
assert set(S[6]) == set(central11.prefixes()) | removed
ap = tuple(range(6))
familyA = {(ap + (5 + a,), ap + (5 + b,)) for a in range(1, 6) for b in range(1, 7 - a)}
others = runpy.run_path(str(base / "seventh-row-nonap-verify.py"))["cases"]()
assert set(S[7]) == familyA | set(others.values())


def gaps(u, v, ps, r):
    out = []
    for p in ps:
        C = path(u, v, p, r, "partial")
        offset = (u + v)[p[-1]] + (v[-1] if p[-1] < len(u) else u[-1])
        out.append({c - offset for c in C if c > offset})
    return set.intersection(*out)


stages = {}
for r, name in [(8, "frontier-n16-gap"), (9, "frontier-n17-m18-central-gap")]:
    pool = {
        (i, x): (u + (u[-1] + x,), v) for i, (u, v) in enumerate(S[r]) for x in E(u, v)
    }
    for col, label in [("y", name)] + (
        [("z", "frontier-n17-near-prefix"), ("w", "frontier-n18-near-gap")]
        if r == 8
        else []
    ):
        new = {}
        for e in read(label + "-certificates")["cases"]:
            if col == "y":
                key = (S[r].index(pair(e)), e["x"])
            else:
                key = tuple(e[j] for j in ("left", "x", "y", "z") if j != col)
            u, v = pool.pop(key)
            for g in gaps(u, v, e["paths"], r):
                new[key + (g,)] = (
                    (u, v + (v[-1] + g,)) if len(u) > len(v) else (u + (u[-1] + g,), v)
                )
        assert not pool
        pool = new
        print("layer", r, col, len(pool), flush=True)
        if r == 8 and col == "y":
            nine = pool.copy()
        if col == "z":
            G9 = {key: set() for key in nine}
            for t in new:
                G9[t[:-1]].add(t[-1])
    stages[r] = {}
    for e in read("frontier-n19-prefix%d-certificates" % r)["cases"]:
        key = tuple(e["key"])
        u, v = pool.pop(key)
        assert (u, v) == pair(e)
        stages[r][key] = u, v, gaps(u, v, e["paths"], r)
    assert not pool
    print(
        "left",
        r,
        len(stages[r]),
        sum(len(t[2]) for t in stages[r].values()),
        flush=True,
    )


def norm(key):
    return (*key[:-1], Fraction(key[-1]))


def join(u, v, R, T, h):
    a, b = h.numerator, h.denominator

    def add(s, t):
        return tuple(i * b for i in s) + tuple(
            s[-1] * b + a * (t[-1] - x) for x in t[-2::-1]
        )

    return add(u, R), add(v, T)


def seventh(m):
    k = max(7, m - 9)
    l = m + 1 - k
    answers = {}
    for R, T in S[k]:
        h = Fraction(1, R[-1] - R[-2])
        u, v = join(tuple(range(l)), tuple(range(l)), R, T, h)
        d = h.denominator
        if u[:13] != tuple(i * d for i in range(13)) or v[:10] != u[:10]:
            continue
        if v[10:12] not in [
            (a * d, b * d) for a, b in [(10, 11), (10, 12), (10, 13), (11, 12)]
        ]:
            continue
        if m == 13 and any(v[-1] - v[-i - 1] != i * d for i in range(10)):
            continue
        answers[tuple(Fraction(i, d) for i in u + v)] = (u, v)
    count = len(answers)
    if m <= 16:
        for coords in answers:
            assert coords[:m] == tuple(range(m))
            gaps = [j - i for i, j in zip(coords[m:], coords[m + 1 :])]
            assert all(x in (1, 2) for x in gaps) and gaps.count(2) <= 1
    else:
        for u, v, p in read(f"M{m}-7"):
            path(*answers.pop(tuple(map(Fraction, u + v))), p, 7, "full")
        assert not answers
    return count


def witnesses(m, r):
    if m == 15:
        lookup = lambda t: S[8].index(tuple(map(tuple, t)))
        entries = read("m15")
        cases = {(lookup(l), lookup(q), Fraction(h)): p for l, q, h, p in entries}
    else:
        paths, entries = read(f"M{m}-{r}")
        cases = {norm(e[:-1]): paths[e[-1]] for e in entries}
    assert len(cases) == len(entries)
    return cases


def scales(key, G, R, T, D, F):
    if G is not None:
        for g in G:
            yield g, R[-1] - R[-2]
        return
    # No further left bridge is imposed at orders 16 and 18.
    x, y = key[1:3]
    if len(key) == 3:
        hs = {Fraction(x, e) for e in D} | {Fraction(y, e) for e in F}
    else:
        z, w = key[3:]
        hs = {Fraction(x + z, e) for e in D} | {
            Fraction(n, T[-1]) for n in (x + z - w, x - w, x - w - y)
        }
    for h in hs:
        if h > 0:
            yield h.numerator, h.denominator


def verify_order(m, r):
    cert = witnesses(m, r)
    count = len(cert)
    if (m, r) in [(15, 8), (17, 9), (19, 10), (20, 10), (21, 10), (21, 11)]:
        size = r
        src = {(i,): (u, v, E(u, v)) for i, (u, v) in enumerate(S[r])}
    elif m <= 17:
        size = 9
        src = {t: (u, v, G9[t] if m == 17 else None) for t, (u, v) in nine.items()}
    else:
        size = 10
        src = {t: (u, v, G if m >= 19 else None) for t, (u, v, G) in stages[r].items()}
    assert 2 <= m + 1 - size <= min(12, m + 1 - r)
    for i, (R, T) in enumerate(S[m + 1 - size]):
        P, Q = R[-1], T[-1]
        D, F = E(R, T), E(T, R)
        for key, (u, v, G) in src.items():
            for a, b in scales(key, G, R, T, D, F):
                delta = (u[r - 1] - u[r - 2]) * b
                if size == r:
                    if delta % a or delta // a not in D:
                        continue
                else:
                    # Cross-multiply by b. Append z,w if present, then x,y.
                    two = size == r + 2
                    x, y = key[1] * b, key[2] * b
                    z, w = (key[3] * b, key[4] * b) if two else (0, 0)
                    if not (
                        (x + z) % a == 0
                        and (x + z) // a in D
                        or (two and (x + z == a * Q + w or x == a * Q + w))
                        or x == a * Q + w + y
                    ):
                        continue
                    if not (
                        (y + w) % a == 0
                        and (y + w) // a in F
                        or (two and (y + w == a * P + z or y == a * P + z))
                        or y == a * P + z + x
                    ):
                        continue
                    if not (
                        (delta + x + z) % a == 0
                        and (delta + x + z) // a in D
                        or (two and delta + x + z == a * Q + w)
                        or (two and delta + x == a * Q + w)
                        or delta + x == a * Q + w + y
                        or delta == a * Q + w + y
                    ):
                        continue
                h = Fraction(a, b)
                witness = cert.pop((*key, i, h))
                path(*join(u, v, R, T, h), witness, r, "full")
    assert not cert, (m, r, len(cert), next(iter(cert)))
    return count


for m in range(13, 22):
    counts = [seventh(m)]
    for r in range(8, (m + 1) // 2 + 1):
        counts.append(verify_order(m, r))
    assert (
        counts
        == [
            [1],
            [2],
            [3, 4166],
            [4, 19235],
            [6, 7742, 9098],
            [8, 31904, 70316],
            [12, 9026, 29864, 30484],
            [13, 18397, 58565, 57458],
            [20, 29908, 93134, 83155, 111624],
        ][m - 13]
    )
    print("order", m, counts, "total", sum(counts), flush=True)
print("PASS: all orders 13 to 21.")
