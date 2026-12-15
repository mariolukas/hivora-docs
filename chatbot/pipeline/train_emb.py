"""Distill the base model and save it for `pipeline.export`.

Usage: python -m pipeline.train_emb <base-model> <out-dir> [dims]
"""
import sys
import time
from pathlib import Path

from .embed import check_base, distill

if __name__ == "__main__":
    base, out = sys.argv[1], Path(sys.argv[2])
    dims = int(sys.argv[3]) if len(sys.argv) > 3 else 256
    print(check_base(base))
    t0 = time.time()
    model = distill(base, dims)
    model.save_pretrained(out)
    print(f"distilled {base} -> {out}: {model.embedding.shape}, {time.time() - t0:.0f} s")
