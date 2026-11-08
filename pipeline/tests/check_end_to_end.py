"""Run calibrated full-body camera observations through the CLI, Blender and Babylon."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import sys

import numpy as np

from check_avatar_controller import check as check_controller
from check_export import check as check_export
from make_motion import fixture
from test_geometry import cameras, projection
from kickit_pipeline.session import JOINTS, WORLD, read_json, validate_motion, write_json


def prepare(directory):
    motion = fixture()
    calibration = cameras(3)
    write_json(directory / "calibration.json", {
        "format": "kickit-calibration", "version": 1, "calibration_id": "synthetic-full-body-calibration",
        "world": WORLD, "cameras": list(calibration.values())
    })
    sources = []
    for index, (identity, camera) in enumerate(calibration.items()):
        frames = []
        for frame_index, frame in enumerate(motion["frames"]):
            if index == 2 and frame_index < 2:
                continue
            landmarks = []
            for name in JOINTS:
                point = frame["joints"][name]["xyz"]
                xy = projection(camera, point) if point is not None else [0, 0]
                landmarks.append({"x": xy[0] / 1280, "y": xy[1] / 720, "visibility": 1 if point is not None else 0})
            frames.append({"timeSeconds": frame["timeSeconds"], "landmarks": landmarks})
        name = f"{identity}.json"
        write_json(directory / name, {
            "format": "kickit-pose-landmarks", "version": 1,
            "capture": {k: v for k, v in camera["profile"].items() if k != "id"},
            "synchronization": {"sessionId": motion["session_id"]}, "frames": frames
        })
        sources.append({"id": identity, "type": "pose-json", "path": name, "profile": camera["profile"],
                        "time_offset_seconds": 0, "time_scale": 1})
    write_json(directory / "session.json", {
        "format": "kickit-session", "version": 1, "session_id": motion["session_id"],
        "fps": motion["fps"], "calibration": "calibration.json", "cameras": sources
    })
    return motion


def check(directory, blender, babylon):
    directory = Path(directory).resolve()
    if directory.exists():
        raise ValueError("End-to-end output directory must be absent; nothing is overwritten")
    if not Path(blender).is_file() or not Path(babylon).is_file():
        raise ValueError("Explicit Blender executable and local Babylon library required")
    directory.mkdir(parents=True, mode=0o700)
    reference = prepare(directory)
    originals = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in directory.glob("*.json")}
    subprocess.run([sys.executable, "-c", "from kickit_pipeline.cli import main; main()", "reconstruct",
                    str(directory / "session.json"), str(directory / "reconstruction"),
                    "--cache", str(directory / "cache"), "--workers", "2"], check=True)
    reconstructed = validate_motion(read_json(directory / "reconstruction/motion.json"))
    assert len(reconstructed["frames"]) == len(reference["frames"])
    maximum = 0
    for actual, expected in zip(reconstructed["frames"], reference["frames"]):
        assert abs(actual["timeSeconds"] - expected["timeSeconds"]) < 1e-8
        for name in JOINTS:
            point = actual["joints"][name]
            wanted = expected["joints"][name]["xyz"]
            if wanted is None:
                assert point["xyz"] is None and point["status"] == "missing"
            else:
                assert point["status"] == "observed"
                maximum = max(maximum, float(np.linalg.norm(np.asarray(point["xyz"]) - wanted)))
    assert maximum < .001
    bake = Path(__file__).parents[1] / "blender_bake.py"
    subprocess.run([str(Path(blender).resolve()), "--background", "--python-exit-code", "1",
                    "--python", str(bake), "--", "--motion", str(directory / "reconstruction/motion.json"),
                    "--output", str(directory / "avatar"), "--test-rig"], check=True)
    animation = read_json(directory / "avatar/bone-animation.json")
    assert len(animation["clips"]) == 2
    assert [i for i, frame in enumerate(animation["frames"]) if not frame["valid"]] == [4, 5]
    assert animation["provenance"]["calibration_id"] == "synthetic-full-body-calibration"
    assert len(animation["provenance"]["source_summary"]["active_camera_ids"]) == 3
    check_export(directory / "avatar")
    check_controller(directory / "avatar", babylon)
    for path, digest in originals.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, "Source overwritten"
    print(f"Full calibrated CLI -> Blender -> Babylon chain: PASS; max reconstruction error {maximum:.9f} m")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--blender", required=True)
    parser.add_argument("--babylon", required=True)
    args = parser.parse_args()
    check(args.output, args.blender, args.babylon)
