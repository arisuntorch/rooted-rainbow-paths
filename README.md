# Rooted Hamiltonian paths with distinct absolute differences

Computational supplement, version 1.0.0. This repository contains the proof checks and certificates for rooted rainbow paths in additively coloured complete bipartite graphs. The finite-order result covers matrix orders up to 21, corresponding to sets of at most 42 real numbers. It does not decide the general conjecture.

## Reproduce the calculations

Use a clean checkout or extract the whole archive first. Run **python -B -X utf8 verify.py** in this directory with standard CPython 3.12. No packages, server, solver, random seed, network connection or access to the path discovery programs are needed. Keep assertions enabled. The runner checks SHA256SUMS, then launches each stage in its own interpreter. A successful run ends with **PASS: all computational proof checks.** An assertion or nonzero exit invalidates the run. Logs include intermediate reductions, so a message about a remaining state in one stage can refer to input of the following stage.

## What is checked

A matrix has increasing real row and column coordinates u and v. Edge A_i B_j has colour u_i + v_j. A two-corner path visits each vertex once, alternates, has distinct colours and uses both extreme edges A_1 B_1 and A_m B_m. The mathematical reductions, including how paths in smaller matrices are used, are in the accompanying paper. The checks certify the finite parts of those arguments.

| Entry point | Proof obligation |
| --- | --- |
| row4.py | 35 extension instances and 7 terminal instances. In row4.tbl the two digit strings give the row and column orders to interleave. The remaining fields encode z, y-z and y collision values, or just z for a terminal. |
| row5.py and row5_data.py | Family I, 29 states, 84 paths, 21 transitions and 7 joins. |
| verify_fifth_row_direct_families.py | The 6 + 11 + 11 cover and 24 path instances on the latter two families. |
| avoid/check_exact.py | Six base cases and two local covers in the avoidance lemma. The eight compressed JSON proofs have 2,818 nodes in total. |
| central11.py | The 13 by 13 prefix comparison with rational scales for the central sixth row, yielding 193 cases. |
| sixth-row-b-verify.py | Class B, 537 affine pair tests. |
| verify_sixth_row_a_completion.py | Runs the prefix and four-state modules, then checks the remaining fixed and affine branches and all final joins. |
| seventh-row-nonap-verify.py | The 14 exceptional seventh-row shapes, with 18 initial and 8 follow-up instances. |
| verify_seventh_row_a_prefixes.py | The other 15 shapes, 208 path families, 452 templates, 32 joins, four surviving prefixes. |
| finite.py | Reconstructs the prefix lists, links the order-six and order-seven inputs to the earlier checks, reproduces the scales, and checks the terminal paths. |

## Reading the finite data

The S lists are ordered lexicographically by the pair of coordinate tuples. Their sizes from 2 through 12 are 1, 1, 3, 28, 16, 29, 53, 83, 131, 274, 365. S8.json through S12.json store **positive exclusions**, not the surviving lists. Paths in finite.py use zero-based positions in the concatenated row and column arrays, with all rows first. The other verifiers define their local conventions explicitly.

The frontier files encode witnesses used to intersect possible next gaps. The n16 and n17-m18-central files determine y for roots 8 and 9. The n17-near and n18-near files determine z and w at root 8. The two n19-prefix files supply the next row restrictions at length 10, also used at orders 20 and 21.

For m15.json each entry gives two prefix pairs, scale and path. For M files at root 7 each entry gives full rational coordinates and a path. All other M files contain a path dictionary followed by records with the left list index, zero, two or four left gaps, the right list index, scale and path index. Indices start at zero. The program tests all necessary keys, removes the matching records and checks that nothing is left. A failed path search is never a reason to discard a candidate.

| Order | Number of terminal keys, starting at root 7 | Total |
| --- | --- | ---: |
| 13 | 1 | 1 |
| 14 | 2 | 2 |
| 15 | 3, 4166 | 4169 |
| 16 | 4, 19235 | 19239 |
| 17 | 6, 7742, 9098 | 16846 |
| 18 | 8, 31904, 70316 | 102228 |
| 19 | 12, 9026, 29864, 30484 | 69386 |
| 20 | 13, 18397, 58565, 57458 | 134433 |
| 21 | 20, 29908, 93134, 83155, 111624 | 317841 |

The ten root-7 cases through order 16 are checked against the hypotheses of the paired-block theorem. All other terminal keys have explicit paths. Counts are by root and do not measure the number of real input sets. The calculations use exact integer or rational arithmetic. Claude (Anthropic) and ChatGPT / Codex (OpenAI) assisted with programming, checking and documentation. The verifiers check the mathematical witnesses directly.

To cite this material, give the repository URL and the release tag v1.0.0 or the full commit hash.
