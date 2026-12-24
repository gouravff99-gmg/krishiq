"""Exact (sha256) and near-duplicate (perceptual-hash) detection over inventory.csv.

Near-duplicate pairs (Hamming distance <= NEAR_DUP_BITS on a 64-bit pHash) are joined with
union-find into *duplicate groups*. The group id is what the splitter keeps together, so
near-identical shots can never land in both train and test.

Outputs:
  dataset/metadata/inventory.csv        (+ dup_group column)
  reports/dataset/duplicate_report.csv  (every pair found, with distance and labels)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ml.paths import METADATA, REPORTS

NEAR_DUP_BITS = 6  # out of 64; conservative: same scene / re-encoded / slightly cropped


def phash_bits(hexes: pd.Series) -> np.ndarray:
    return np.array([np.unpackbits(np.frombuffer(bytes.fromhex(h), dtype=np.uint8)) for h in hexes], dtype=np.uint8)


def near_pairs(bits: np.ndarray, max_bits: int, block: int = 2048) -> list[tuple[int, int, int]]:
    """All i<j pairs within max_bits Hamming distance. O(n^2) but vectorised; fine for ~20k images."""
    b = bits.astype(np.float32)
    pairs = []
    for s in range(0, len(b), block):
        # hamming = popcount(x) + popcount(y) - 2*popcount(x&y)
        d = b[s : s + block].sum(1, keepdims=True) + b.sum(1)[None, :] - 2 * (b[s : s + block] @ b.T)
        ii, jj = np.nonzero(d <= max_bits)
        for i, j in zip(ii + s, jj):
            if i < j:
                pairs.append((int(i), int(j), int(d[i - s, j])))
    return pairs


def union_find(n: int, edges) -> np.ndarray:
    parent = np.arange(n)

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i, j in edges:
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[max(ri, rj)] = min(ri, rj)
    return np.array([find(i) for i in range(n)])


def main() -> None:
    inv = pd.read_csv(METADATA / "inventory.csv")
    ok = inv[inv.readable].reset_index()
    pairs = near_pairs(phash_bits(ok.phash), NEAR_DUP_BITS)
    exact = ok.sha256.values
    roots = union_find(len(ok), [(i, j) for i, j, _ in pairs])
    inv["dup_group"] = -1
    inv.loc[ok["index"], "dup_group"] = roots
    # unreadable files get their own singleton groups
    bad = inv.dup_group < 0
    inv.loc[bad, "dup_group"] = np.arange(bad.sum()) + len(ok)
    inv.to_csv(METADATA / "inventory.csv", index=False)

    rows = []
    for i, j, d in pairs:
        a, b = ok.iloc[i], ok.iloc[j]
        rows.append(
            {
                "path_a": a.path, "path_b": b.path, "hamming": d,
                "exact": exact[i] == exact[j],
                "source_a": a.source, "source_b": b.source,
                "label_a": a.original_label, "label_b": b.original_label,
                "label_conflict": a.original_label != b.original_label,
                "cross_source": a.source != b.source,
            }
        )
    rep = pd.DataFrame(rows)
    (REPORTS / "dataset").mkdir(parents=True, exist_ok=True)
    rep.to_csv(REPORTS / "dataset" / "duplicate_report.csv", index=False)
    if len(rep):
        print(f"{len(rep)} near/exact pairs; exact={rep.exact.sum()} "
              f"label_conflicts={rep.label_conflict.sum()} cross_source={rep.cross_source.sum()}")
    sizes = pd.Series(roots).value_counts()
    print(f"{len(ok)} readable images -> {len(sizes)} groups ({(sizes > 1).sum()} with >1 member)")


if __name__ == "__main__":
    main()
