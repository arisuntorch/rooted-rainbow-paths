#!/usr/bin/env python3
"""Independent exact verification of the order-eleven positive certificate.

No generator/search import, no floats, no assertions about untested reals.
The proof reduces all possible real counterexamples to this EXACT rational set.
The generator enumerates scales from the left bridge; here we enumerate them
from the reflected right bridge and intersect with the left condition.
"""

from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import json

BASE = Path(__file__).resolve().parent


def prefixes():
    common = (0, 1, 2, 3, 4)
    pairs = (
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
    )
    result = [(common + (p,), common + (q,)) for p, q in pairs]
    result += [((0, 1, 2, 3, 5, p), common + (q,)) for p, q in ((6, 5), (6, 6), (7, 5))]
    assert len(set(result)) == 13
    return result


def edges(path):
    for a, b in zip(path, path[1:]):
        assert a[0] != b[0]
        yield (
            (int(a[1:]) - 1, int(b[1:]) - 1)
            if a[0] == "A"
            else (int(b[1:]) - 1, int(a[1:]) - 1)
        )


def old_colors(u, v):
    # Recompute the actual descending path rather than copying the generator's
    # two set-comprehension formula.
    path = [f"{side}{i}" for i in range(6, 0, -1) for side in ("A", "B")]
    colors = tuple(u[i] + v[j] for i, j in edges(path))
    assert len(set(colors)) == 11 and all(a > b for a, b in zip(colors, colors[1:]))
    return set(colors)


def expected_universe():
    expected = {}
    for (left_u, left_v), (right_u, right_v) in product(prefixes(), repeat=2):
        for color in old_colors(right_u, right_v):
            if color <= right_u[5]:
                continue
            scale = Q(left_u[5] - left_u[4], color - right_u[5])
            bridge = left_u[5] + scale * (right_u[5] - right_u[4])
            if bridge not in old_colors(left_u, left_v):
                continue
            u, v = [], []
            for i in range(1, 12):
                if i <= 6:
                    u.append(Q(left_u[i - 1]))
                    v.append(Q(left_v[i - 1]))
                else:
                    u.append(Q(left_u[5]) + scale * (right_u[5] - right_u[11 - i]))
                    v.append(Q(left_v[5]) + scale * (right_v[5] - right_v[11 - i]))
            key = (left_u, left_v, right_u, right_v, scale)
            assert key not in expected
            expected[key] = (tuple(u), tuple(v))
    return expected


def main():
    expected = expected_universe()
    data = json.loads((BASE / "central-eleven-certificates.json").read_text())
    assert data["order"] == 11 and data["root"] == "A6"
    assert len(data["candidates"]) == data["candidate_count"] == len(expected) == 193
    required = {f"{side}{i}" for side in ("A", "B") for i in range(1, 12)}
    seen = set()
    matrices = set()
    rows = []
    for item in data["candidates"]:
        lu, lv = map(tuple, item["left"])
        ru, rv = map(tuple, item["right"])
        scale = Q(item["scale"])
        key = (lu, lv, ru, rv, scale)
        assert key in expected and key not in seen
        seen.add(key)
        u, v = expected[key]
        assert (tuple(map(Q, item["u"])), tuple(map(Q, item["v"]))) == (u, v)
        assert all(a < b for a, b in zip(u, u[1:])) and all(
            a < b for a, b in zip(v, v[1:])
        )
        assert tuple((u[-1] - u[-1 - i]) / scale for i in range(6)) == ru
        assert tuple((v[-1] - v[-1 - i]) / scale for i in range(6)) == rv
        path = item["path"]
        assert len(path) == 22 and set(path) == required and path[0] == "A6"
        path_edges = list(edges(path))
        assert (0, 0) in path_edges and (10, 10) in path_edges
        colors = [u[i] + v[j] for i, j in path_edges]
        assert len(colors) == len(set(colors)) == 21
        matrices.add((u, v))
        rows.append(
            "| "
            + " | ".join(
                [
                    str(len(rows) + 1),
                    ",".join(map(str, lu)),
                    ",".join(map(str, lv)),
                    ",".join(map(str, ru)),
                    ",".join(map(str, rv)),
                    str(scale),
                    " ".join(path),
                    ",".join(map(str, colors)),
                ]
            )
            + " |"
        )
    assert seen == set(expected) and len(matrices) == data["distinct_matrices"] == 193
    print("PASS: all 193 rational order-eleven matrices, 4053 exact colours.")


if __name__ == "__main__":
    main()
