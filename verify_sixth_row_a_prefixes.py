#!/usr/bin/env python3
"""Replay explicit A6 prefix templates using only integer arithmetic.

This verifier never enumerates candidate paths and never trusts search counts,
timeouts, or claims that a search was exhaustive.  Its mathematical bridge is
the two prefix extension rules in the paper.
Every finite exceptional branch of every selected template family is retained.
"""

from pathlib import Path
from collections import Counter
import hashlib
import json

ROOT = Path(__file__).resolve().parent
FILES = (
    "sixth-row-a-seven-prefix-templates.json",
    "sixth-row-a-seven-column-templates.json",
    "sixth-row-a-propagation-templates.json",
)
EXPECTED = {
    (5, 5),
    (5, 6),
    (5, 7),
    (5, 8),
    (6, 5),
    (6, 6),
    (6, 7),
    (7, 5),
    (7, 6),
    (8, 5),
}
counts = Counter()


def read(name):
    raw = (ROOT / name).read_bytes()
    print("SHA256", name, hashlib.sha256(raw).hexdigest())
    return json.loads(raw)


def key(u, v):
    return (tuple(u), tuple(v))


def family(u, v, templates, bad_name, joint):
    assert len(u) in (len(v), len(v) + 1)
    assert 6 <= len(u) <= 10, "m >= 11 ensures the required next row exists"
    for seq in (u, v):
        assert seq[0] == 0 and all(type(x) is int for x in seq)
        assert all(x < y for x, y in zip(seq, seq[1:]))
    balanced = len(u) == len(v)
    lower = u[-1] if balanced else v[-1]
    all_vertices = {f"A{i + 1}" for i in range(len(u))} | {
        f"B{i + 1}" for i in range(len(v))
    }
    assert templates, "a search with no witness proves no finite reduction"
    intersection = None
    for t in templates:
        path = t["path"]
        assert path[0] == "A6"
        assert len(path) == len(all_vertices) and set(path) == all_vertices
        assert path[-1][0] == ("B" if balanced else "A")
        colors = []
        for a, b in zip(path, path[1:]):
            assert a[0] != b[0]
            av, bv = (a, b) if a[0] == "A" else (b, a)
            colors.append(u[int(av[1:]) - 1] + v[int(bv[1:]) - 1])
        assert colors == t["colors"]
        assert len(set(colors)) == len(colors) and 0 in colors
        end = int(path[-1][1:]) - 1
        offset = v[end] if balanced else u[end]
        bad = {c - offset for c in colors if c - offset > lower}
        assert sorted(bad) == t[bad_name]
        intersection = bad if intersection is None else intersection & bad
        counts["templates"] += 1
        counts["edges"] += len(colors)
    assert sorted(intersection) == joint
    counts["nodes"] += 1
    counts["solved_nodes"] += not joint
    return {key(u + [z], v) if balanced else key(u, v + [z]) for z in joint}


def main():
    first, second, prop = [read(f) for f in FILES]
    assert {(r["p"], r["q"]) for r in first} == EXPECTED and len(first) == len(EXPECTED)
    frontier = set()
    for r in first:
        frontier |= family(
            [0, 1, 2, 3, 4, r["p"]],
            [0, 1, 2, 3, 4, r["q"]],
            r["chosen_templates"],
            "bad_u7",
            r["joint_bad_u7"],
        )
    print("After A7: residual states", len(frontier))
    expected = set(frontier)
    frontier = set()
    seen = set()
    for r in second:
        u = [0, 1, 2, 3, 4, r["p"], r["u7"]]
        v = [0, 1, 2, 3, 4, r["q"]]
        k = key(u, v)
        assert k in expected and k not in seen
        seen.add(k)
        frontier |= family(u, v, r["templates"], "bad_v7", r["joint_bad_v7"])
    assert seen == expected
    print("After B7: residual states", len(frontier))
    assert type(prop["levels"]) is int and prop["levels"] >= 0
    assert all(0 <= r["level"] < prop["levels"] for r in prop["records"])
    for level in range(prop["levels"]):
        expected = set(frontier)
        frontier = set()
        seen = set()
        for r in prop["records"]:
            if r["level"] != level:
                continue
            u, v = r["u"], r["v"]
            k = key(u, v)
            assert k in expected and k not in seen
            seen.add(k)
            assert r["next"] == ("u" if len(u) == len(v) else "v")
            frontier |= family(u, v, r["templates"], "bad", r["bad_values"])
        assert seen == expected, "every surviving branch must be processed exactly once"
        print("Propagation level", level, "residual states", len(frontier))
    declared = [key(r["u"], r["v"]) for r in prop["frontier"]]
    assert len(set(declared)) == len(declared) and set(declared) == frontier
    print("Verified counts", json.dumps(dict(counts), sort_keys=True))
    print("Final frontier (all still unresolved by this certificate):")
    for u, v in sorted(frontier):
        print("U =", u, "V =", v)
    print("PASS: exact all-real prefix implication; no full A6 theorem claimed.")


if __name__ == "__main__":
    main()
