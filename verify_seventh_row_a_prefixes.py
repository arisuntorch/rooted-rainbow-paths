#!/usr/bin/env python3
"""Replay finite A7 all-real prefix implications; never trusts search failure.

Each positive path is checked directly. Every exception survives either as a
next node, a final state, or an explicitly unresolved shorter prefix. AP bridges
only invoke already proved roots <=6, using AP paths also checked in this file.
"""

from pathlib import Path
from collections import Counter
import json, hashlib

ROOT = Path(__file__).resolve().parent
COUNTS = Counter()
SEEDS = {}
BRIDGES = []


def key(u, v):
    return tuple(u), tuple(v)


def path_colors(u, v, path):
    vertices = {f"A{i}" for i in range(1, len(u) + 1)} | {
        f"B{j}" for j in range(1, len(v) + 1)
    }
    assert len(path) == len(vertices) and set(path) == vertices and path[0] == "A7"
    assert path[-1][0] == ("B" if len(u) == len(v) else "A")
    cs = []
    for a, b in zip(path, path[1:]):
        assert a[0] != b[0]
        a, b = (a, b) if a[0] == "A" else (b, a)
        cs.append(u[int(a[1:]) - 1] + v[int(b[1:]) - 1])
    assert len(cs) == len(set(cs)) and 0 in cs
    return cs


def family(r):
    u, v = r["u"], r["v"]
    na, nb = len(u), len(v)
    assert na in (nb, nb + 1) and 7 <= na <= 12
    for seq in (u, v):
        assert seq[0] == 0 and all(type(x) is int for x in seq)
        assert all(a < b for a, b in zip(seq, seq[1:]))
    balanced = na == nb
    assert r["next"] == ("u" if balanced else "v")
    assert r["templates"]
    lower = u[-1] if balanced else v[-1]
    joint = None
    for t in r["templates"]:
        cs = path_colors(u, v, t["path"])
        assert cs == t["colors"]
        end = int(t["path"][-1][1:]) - 1
        shift = v[end] if balanced else u[end]
        bad = {c - shift for c in cs if c - shift > lower}
        assert sorted(bad) == t["bad"]
        joint = bad if joint is None else joint & bad
        COUNTS["templates"] += 1
        COUNTS["edges"] += len(cs)
        if balanced and u == v == list(range(na)):
            assert sorted(cs) == list(range(2 * na - 1))
            assert t["path"][-1] == f"B{na - 6}"
            SEEDS[na] = t["path"]
    assert sorted(joint) == r["bad_values"]
    COUNTS["nodes"] += 1
    COUNTS["solved_nodes"] += not joint
    return {key(u + [x], v) if balanced else key(u, v + [x]) for x in joint}


def bridge(r):
    u, v = r["u"], r["v"]
    k, j = r["ap_bridge"]["k"], r["ap_bridge"]["j"]
    assert 7 <= k < min(len(u), len(v))
    assert u[:k] == v[:k] == list(range(k))
    assert k + 1 <= j <= min(k + 6, len(u)) and u[j - 1] == k + 6
    assert u[k] + v[k] > 2 * k - 1
    # The checked AP root path ends at B_(k-6), coordinate k-7.
    # Thus the bridge has color (k-7)+(k+6)=2k-1.
    # Suffix root j-k <=6 is already known for arbitrary order.
    BRIDGES.append(k)
    COUNTS["ap_bridges"] += 1


def main():
    raw = (ROOT / "seventh-row-a-prefix-templates.json").read_bytes()
    data = json.loads(raw)
    print("SHA256 seventh-row-a-prefix-templates.json", hashlib.sha256(raw).hexdigest())
    assert 1 <= data["levels"] <= 11
    initial = {
        key(list(range(6)) + [5 + a], list(range(6)) + [5 + b])
        for a in range(1, 6)
        for b in range(1, 7 - a)
    }
    assert len(initial) == 15
    frontier = initial
    unresolved = set()
    assert all(0 <= r["level"] < data["levels"] for r in data["records"])
    for level in range(data["levels"]):
        expected = frontier
        frontier = set()
        seen = set()
        for r in data["records"]:
            if r["level"] != level:
                continue
            state = key(r["u"], r["v"])
            assert state in expected and state not in seen
            seen.add(state)
            if "ap_bridge" in r:
                bridge(r)
            elif r["bad_values"] is None:
                assert not r["templates"]
                unresolved.add((state, level))
            else:
                frontier |= family(r)
        assert seen == expected, "an entire exceptional branch was omitted"
        print("LEVEL", level, "RESIDUAL", len(frontier), "UNRESOLVED", len(unresolved))
    removed = set()
    for r in data.get("final_bridges", []):
        state = key(r["u"], r["v"])
        assert state in frontier and state not in removed
        removed.add(state)
        bridge(r)
    frontier -= removed
    for k in BRIDGES:
        assert k in SEEDS, (
            "an AP existence dependency lacks its explicit checked witness"
        )
    declared = [key(x["u"], x["v"]) for x in data["frontier"]]
    assert len(declared) == len(set(declared)) and set(declared) == frontier
    declared_unresolved = {
        (key(x["u"], x["v"]), x["level"]) for x in data["unresolved"]
    }
    assert declared_unresolved == unresolved == set()
    assert frontier == {
        (tuple(range(13)), tuple(range(10)) + t)
        for t in [(10, 11), (10, 12), (10, 13), (11, 12)]
    }
    print("COUNTS", json.dumps(dict(COUNTS), sort_keys=True))
    print("FINAL FRONTIER", len(frontier))
    for u, v in sorted(frontier):
        print("U =", u, "V =", v)
    print("UNRESOLVED PREFIXES", len(unresolved))
    for (u, v), lev in sorted(unresolved):
        print("LEVEL", lev, "U =", u, "V =", v)


if __name__ == "__main__":
    main()
