"""Affine verification of family I in row five."""

from fractions import Fraction as F
from itertools import combinations, product
from math import gcd, lcm
import json
import re


def canonical(row):
    row = tuple(F(x) for x in row)
    scale = lcm(*(x.denominator for x in row))
    ints = [int(x * scale) for x in row]
    divisor = gcd(*ints)
    assert divisor
    ints = [x // divisor for x in ints]
    if next(x for x in ints if x) < 0:
        ints = [-x for x in ints]
    return tuple(ints)


def affine_colors(u, v, path, kind):
    a, b = path
    t = len(u)
    term = kind == "terminal"
    assert a[0] == 5
    assert sorted(a) == list(range(1, t + 1 + (not term)))
    assert sorted(b) == list(range(1, t + 1))
    assert len(v) == t - (kind != "initial")
    assert all(x < y for x, y in zip(u, u[1:]))
    assert all(x < y for x, y in zip(v, v[1:]))
    assert u[:4] == v[:4] == (0, 1, 2, 3)
    if not term:
        assert a[-1] == t + 1
    edges = [(a[i], b[i]) for i in range(len(b))]
    edges += [(a[i + 1], b[i]) for i in range(len(a) - 1)]
    assert (1, 1) in edges
    if term:
        assert (t, t) in edges
    colors = []
    # Construct in actual path order rather than the edge order above.
    vertices = []
    for i in range(len(a)):
        vertices.append(("A", a[i]))
        if i < len(b):
            vertices.append(("B", b[i]))
    assert len(vertices) == len(set(vertices))
    for s, w in zip(vertices, vertices[1:]):
        assert s[0] != w[0]
        i = s[1] if s[0] == "A" else w[1]
        j = s[1] if s[0] == "B" else w[1]
        cy, cz = int(i == t + 1), int(kind != "initial" and j == t)
        colors.append((cy, cz, (0 if cy else u[i - 1]) + (0 if cz else v[j - 1])))
    return tuple(colors)


def line_feasible(eq, low_y, low_z):
    a, b, c = map(F, eq)
    if not b:
        assert a
        return -c / a > low_y
    slope, offset = -a / b, -c / b - low_z
    if slope > 0:
        return True
    if slope == 0:
        return offset > 0
    return F(low_y) < -offset / slope


def collision_set(colors, low_y, low_z):
    result = set()
    for x, y in combinations(colors, 2):
        diff = tuple(a - b for a, b in zip(x, y))
        assert diff != (0, 0, 0), ("Identical affine colors", x)
        if not (diff[0] or diff[1]):
            continue
        eq = canonical(diff)
        if line_feasible(eq, low_y, low_z):
            result.add(eq)
    return frozenset(result)


def solve_equations(equations, low_y, low_z):
    """Independent 2-variable rational RREF, including strict-domain check."""
    rows = [[F(a), F(b), F(-c)] for a, b, c in equations]
    rank = 0
    for col in range(2):
        pivot = next((i for i in range(rank, len(rows)) if rows[i][col]), None)
        if pivot is None:
            continue
        rows[rank], rows[pivot] = rows[pivot], rows[rank]
        lead = rows[rank][col]
        rows[rank] = [x / lead for x in rows[rank]]
        for i in range(len(rows)):
            if i != rank and rows[i][col]:
                factor = rows[i][col]
                rows[i] = [x - factor * y for x, y in zip(rows[i], rows[rank])]
        rank += 1
    if any(not a and not b and c for a, b, c in rows):
        return None
    assert rank >= 1
    if rank == 1:
        a, b, c = next(row for row in rows if row[0] or row[1])
        eq = canonical((a, b, -c))
        return ("L", eq) if line_feasible(eq, low_y, low_z) else None
    y = next(row[2] for row in rows if row[:2] == [F(1), F(0)])
    z = next(row[2] for row in rows if row[:2] == [F(0), F(1)])
    return ("P", (y, z)) if y > low_y and z > low_z else None


def simultaneous(lists, low_y, low_z):
    if any(not ls for ls in lists):
        return set(), 0
    out, branches = set(), 0
    for chosen in product(*lists):
        branches += 1
        component = solve_equations(chosen, low_y, low_z)
        if component:
            out.add(component)
    # Remove point components already lying on surviving lines.
    lines = [obj for tag, obj in out if tag == "L"]
    out = {
        (tag, obj)
        for tag, obj in out
        if tag == "L" or not any(a * obj[0] + b * obj[1] + c == 0 for a, b, c in lines)
    }
    return out, branches


def format_color(c):
    parts = []
    if c[0]:
        parts.append("y")
    if c[1]:
        parts.append("z")
    if c[2] or not parts:
        parts.append(str(c[2]))
    return "+".join(parts)


def main():
    from row5_data import initial, states, terminal, transitions

    assert len(initial) == 8 and len(states) == 29 and len(terminal) == 9
    seen_paths, appendix, branches = 0, [], 0

    def check(u, v, item, kind):
        nonlocal seen_paths
        cs = affine_colors(u, v, item["path"], kind)
        actual = collision_set(cs, u[-1], v[-1])
        assert actual == item["bad"], (item["name"], actual, item["bad"])
        seen_paths += 1
        appendix.append((item["name"], ", ".join(map(format_color, cs))))
        return actual, cs

    keys = {(s["u"], s["v"]): name for name, s in states.items()}
    assert len(keys) == len(states)
    starting, grouped = set(), {}
    for item in initial:
        pair = (item["u"], item["v"])
        grouped.setdefault(pair, []).append(check(*pair, item, "initial")[0])
    assert {(u[4], v[4]) for u, v in grouped} == {
        (4, 4),
        (4, 5),
        (5, 4),
        (4, 6),
        (5, 5),
        (6, 4),
    }
    for (u, v), lists in grouped.items():
        components, count = simultaneous(lists, u[-1], v[-1])
        branches += count
        for tag, obj in components:
            assert tag == "L" and obj[:2] == (1, 0)
            key = (u + (-obj[2],), v)
            assert key in keys
            starting.add(keys[key])
    assert starting == {f"6{x}" for x in "abcdefgh"}
    adjacency, interfaces, arrows, derived_transitions = {}, set(), 0, set()
    for name, s in states.items():
        u, v = s["u"], s["v"]
        t = len(u)
        assert t == int(re.match(r"\d+", name)[0]) and len(v) == t - 1
        lists = [check(u, v, item, "extension")[0] for item in s["templates"]]
        components, count = simultaneous(lists, u[-1], v[-1])
        branches += count
        expected = {("P", (F(y), F(z))) for y, z in s["exceptions"]}
        assert components == expected, (name, components, expected)
        adjacency[name] = []
        for y, z in sorted(s["exceptions"]):
            arrows += 1
            nu, nv = u + (y,), v + (z,)
            assert y > u[-1] and z > v[-1]
            js = [j for j in range(7, min(10, len(nu)) + 1) if nu[j - 1] == 9]
            if nu[:6] == nv[:6] == tuple(range(6)) and js:
                j = js[0]
                assert 1 <= j - 5 <= 5 and j <= t + 1
                assert 8 < nu[j - 1] < nu[5] + nv[5] == 10
                interfaces.add((name, y, z, j))
                derived_transitions.add((name, y, z, ("I", j)))
            else:
                assert (nu, nv) in keys, ("Uncovered failure", name, y, z)
                nxt = keys[nu, nv]
                assert len(states[nxt]["u"]) == t + 1
                adjacency[name].append(nxt)
                derived_transitions.add((name, y, z, ("S", nxt)))
        if t >= 9:
            assert name in terminal
            item = terminal[name]
            assert item["domain"] == (v[-1],)
            actual, cs = check(u, v, item, "terminal")
            assert not actual
            const = sorted(c for a, b, c in cs if not a and not b)
            shifted = sorted(c for a, b, c in cs if not a and b == 1)
            assert const == list(range(2 * t - 3))
            assert shifted == sorted(item["shifts"]) and len(shifted) == 2
            assert shifted[0] != shifted[1] and v[-1] + shifted[0] >= 2 * t - 4
    visited, stack = set(), list(starting)
    while stack:
        name = stack.pop()
        if name not in visited:
            visited.add(name)
            stack.extend(adjacency[name])
    assert visited == set(states)
    assert set(terminal) == {name for name, s in states.items() if len(s["u"]) >= 9}
    assert max(map(lambda s: len(s["u"]), states.values())) == 11
    assert not states["11a"]["exceptions"]
    assert seen_paths == 84 and arrows == 28 and len(interfaces) == 7
    assert derived_transitions == transitions
    report = {
        "paths": seen_paths,
        "initial_paths": len(initial),
        "extension_paths": sum(len(s["templates"]) for s in states.values()),
        "terminal_paths": len(terminal),
        "states": len(states),
        "failure_transitions": arrows,
        "color_9_interfaces": len(interfaces),
        "state_to_state_transitions": arrows - len(interfaces),
        "rational_equation_products": branches,
        "max_state_index": 11,
    }
    print("PASS: every collision locus is exact over the full open real domain.")
    print(
        "PASS: all reachable branches close, and all m=t terminals preserve both corners."
    )
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
