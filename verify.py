"""One-command replay of the computational proofs. No network or dependencies."""

import sys, subprocess, hashlib
from pathlib import Path

if not __debug__:
    raise RuntimeError("Run without -O or -OO.")
base = Path(__file__).resolve().parent
for line in (base / "SHA256SUMS").read_text(encoding="utf8").splitlines():
    digest, name = line.split("  ", 1)
    assert hashlib.sha256((base / name).read_bytes()).hexdigest() == digest, name
print("PASS: file integrity", flush=True)
for file in [
    "row4.py",
    "row5.py",
    "verify_fifth_row_direct_families.py",
    "avoid/check_exact.py",
    "central11.py",
    "sixth-row-b-verify.py",
    "verify_sixth_row_a_completion.py",
    "seventh-row-nonap-verify.py",
    "verify_seventh_row_a_prefixes.py",
    "finite.py",
]:
    print("\nRunning", file, flush=True)
    subprocess.run([sys.executable, "-B", "-X", "utf8", file], check=True, cwd=base)
print("PASS: all computational proof checks.")
