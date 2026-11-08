"""Small end-to-end JSON-adapter/reconstruction benchmark, run each N in a fresh process."""
import argparse
import json
import resource
import sys
import tempfile
import time
from pathlib import Path

from kickit_pipeline.detections import extract
from kickit_pipeline.motion import reconstruct
from test_adapters import fixture


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cameras", type=int, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="kickit-benchmark-") as directory:
        root = Path(directory)
        start = time.perf_counter()
        session = fixture(root, args.cameras)
        paths = extract(session, root / "cache", workers=2)
        _, report = reconstruct(session, paths, root / "out")
        elapsed = time.perf_counter() - start
        maximum = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        children = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        divisor = 1024 ** 2 if sys.platform == "darwin" else 1024
        print(json.dumps({"cameras": args.cameras, "frames": report["frames"], "workers": 2,
                          "chunk_frames": session["settings"]["chunk_frames"],
                          "seconds": round(elapsed, 3), "parent_peak_MiB": round(maximum / divisor, 2),
                          "child_peak_MiB": round(children / divisor, 2)}))
