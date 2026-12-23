#!/usr/bin/env python3
"""Replay the next-row templates and AP bridges after the 13-state reduction."""

import json
import hashlib
from pathlib import Path
import verify_sixth_row_a_prefixes as core

ROOT = Path(__file__).resolve().parent


def main():
    core.main()
    previous = json.loads((ROOT / "sixth-row-a-propagation-templates.json").read_text())
    expected = {core.key(x["u"], x["v"]) for x in previous["frontier"]}
    name = "sixth-row-a-eleventh-row-templates.json"
    raw = (ROOT / name).read_bytes()
    data = json.loads(raw)
    print("SHA256", name, hashlib.sha256(raw).hexdigest())
    seen = set()
    frontier = set()
    for r in data["records"]:
        u, v = r["u"], r["v"]
        k = core.key(u, v)
        assert k in expected and k not in seen and len(u) == len(v) == 10
        seen.add(k)
        assert r["next"] == "u"
        frontier |= core.family(u, v, r["templates"], "bad", r["bad_values"])
    assert seen == expected
    print("After A11: residual states", len(frontier))
    seeds = {}
    for s in data["ap_seeds"]:
        k = s["k"]
        path = s["path"]
        assert 6 <= k <= 9 and k not in seeds
        vertices = {f"{side}{i}" for side in ("A", "B") for i in range(1, k + 1)}
        assert len(path) == 2 * k and set(path) == vertices and path[0] == "A6"
        assert path[-1] == f"B{k - 5}"
        colors = []
        for a, b in zip(path, path[1:]):
            assert a[0] != b[0]
            colors.append(int(a[1:]) + int(b[1:]) - 2)
        assert colors == s["colors"] and sorted(colors) == list(range(2 * k - 1))
        seeds[k] = path
    assert set(seeds) == {6, 7, 8, 9}
    excluded = set()
    for x in data["excluded"]:
        u, v = x["u"], x["v"]
        state = core.key(u, v)
        k, j = x["k"], x["j"]
        assert state in frontier and state not in excluded and k in seeds
        assert len(u) == 11 and len(v) == 10
        assert u[:k] == v[:k] == list(range(k))
        assert k + 1 <= j <= min(k + 5, 11) and u[j - 1] == k + 5
        assert u[k] + v[k] > 2 * k - 1
        # The bridge color is (k-6)+(k+5)=2k-1;
        # the suffix root rank j-k is <=5, an already proved all-order theorem.
        excluded.add(state)
    final = [core.key(x["u"], x["v"]) for x in data["frontier"]]
    assert len(set(final)) == len(final) and set(final) == frontier - excluded
    intended = {
        (tuple(range(11)), tuple(range(8)) + tail)
        for tail in ((8, 9), (8, 10), (8, 11), (9, 10))
    }
    assert set(final) == intended
    print("AP bridges eliminate", len(excluded), "states; four exact surviving states:")
    for u, v in sorted(final):
        print("U =", u, "V =", v)
    print(
        "PASS: all-real four-state reduction for m >= 11; lower-root theorem explicitly used."
    )


if __name__ == "__main__":
    main()
